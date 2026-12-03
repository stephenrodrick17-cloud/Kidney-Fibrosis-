"""Module D — Stain-specific Collagen-Associated Staining Quantification Engine.

Produces spatial probability/intensity maps and summary statistics of collagen-associated
chromophore staining (Masson's Trichrome aniline blue or Picrosirius Red) strictly
separated from U-Net fibrosis inference. Never reports biochemical collagen mass.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np

from preprocessing.stain_deconv import (
    compute_tissue_and_artefact_masks,
    deconvolve_stain_od,
)
from provenance import ValueProvenance
from quality_control.qc_engine import normalize_stain_key


@dataclass(frozen=True)
class CollagenQuantificationResult:
    status: str  # COMPLETED, REFUSED_UNSUPPORTED_STAIN, EXPLORATORY_PROXY_ONLY
    provenance: ValueProvenance
    stain_type: str
    method: str
    collagen_mask: np.ndarray | None  # bool (H, W)
    collagen_intensity_map: np.ndarray | None  # float32 (H, W) in [0, 1]
    classical_blue_minus_red_mask: np.ndarray | None  # bool (H, W) for baseline comparison
    stained_area_fraction_eligible_tissue: float | None
    classical_area_fraction_eligible_tissue: float | None
    mean_collagen_od_in_positive: float | None
    p90_collagen_od_in_tissue: float | None
    od_histogram_bins: tuple[float, ...]
    od_histogram_counts: tuple[int, ...]
    notes: str
    od_measurement_policy: str = "standard_4_0"
    max_collagen_od_in_tissue: float | None = None
    od_saturation_cap: float | None = None

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "provenance": self.provenance.value,
            "stain_type": self.stain_type,
            "method": self.method,
            "stained_area_fraction_eligible_tissue": self.stained_area_fraction_eligible_tissue,
            "classical_area_fraction_eligible_tissue": self.classical_area_fraction_eligible_tissue,
            "mean_collagen_od_in_positive": self.mean_collagen_od_in_positive,
            "p90_collagen_od_in_tissue": self.p90_collagen_od_in_tissue,
            "od_histogram_bins": list(self.od_histogram_bins),
            "od_histogram_counts": list(self.od_histogram_counts),
            "od_measurement_policy": self.od_measurement_policy,
            "max_collagen_od_in_tissue": self.max_collagen_od_in_tissue,
            "od_saturation_cap": self.od_saturation_cap,
            "notes": self.notes,
        }


def _otsu_on_masked_values(values: np.ndarray, mask: np.ndarray, *, min_thresh: float) -> float:
    masked = values[mask]
    if masked.size < 16:
        return min_thresh
    lo = float(masked.min())
    hi = float(masked.max())
    if hi - lo < 1e-6:
        return min_thresh
    scaled = np.clip(((masked - lo) / (hi - lo)) * 255.0, 0, 255).astype(np.uint8)
    otsu_byte, _ = cv2.threshold(scaled.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thresh = lo + (float(otsu_byte) / 255.0) * (hi - lo)
    return max(min_thresh, thresh)


def quantify_collagen_staining(
    rgb: np.ndarray,
    stain_type: str,
    *,
    eligible_tissue_mask: np.ndarray | None = None,
    allow_exploratory_proxy: bool = False,
    od_measurement_policy: str = "standard_4_0",
) -> CollagenQuantificationResult:
    """Quantify collagen-associated staining on eligible tissue for Trichrome or Sirius Red.
    
    od_measurement_policy:
      - 'standard_4_0': dynamic range [0.0, 4.0] with 16 bins (bin width 0.25).
      - 'legacy_2_0': legacy dynamic range [0.0, 2.0] with 8 bins (bin width 0.25).
    """
    canon_stain = normalize_stain_key(stain_type)
    masks = compute_tissue_and_artefact_masks(rgb)
    tissue_mask = (
        eligible_tissue_mask.astype(bool)
        if eligible_tissue_mask is not None
        else masks["tissue_eligible_mask"]
    )
    if tissue_mask.shape != rgb.shape[:2]:
        raise ValueError(f"eligible_tissue_mask shape {tissue_mask.shape} != image {rgb.shape[:2]}.")

    tissue_pixels = int(tissue_mask.sum())
    if tissue_pixels == 0:
        return CollagenQuantificationResult(
            status="REFUSED_EMPTY_TISSUE",
            provenance=ValueProvenance.UNAVAILABLE,
            stain_type=canon_stain,
            method="ruifrok_johnston_od_otsu",
            collagen_mask=np.zeros(rgb.shape[:2], dtype=bool),
            collagen_intensity_map=np.zeros(rgb.shape[:2], dtype=np.float32),
            classical_blue_minus_red_mask=np.zeros(rgb.shape[:2], dtype=bool),
            stained_area_fraction_eligible_tissue=None,
            classical_area_fraction_eligible_tissue=None,
            mean_collagen_od_in_positive=None,
            p90_collagen_od_in_tissue=None,
            od_histogram_bins=(),
            od_histogram_counts=(),
            notes="No eligible non-artefact tissue pixels found for collagen quantification.",
            od_measurement_policy=od_measurement_policy,
            max_collagen_od_in_tissue=None,
            od_saturation_cap=None,
        )

    if canon_stain not in {"massons_trichrome", "sirius_red"}:
        if not allow_exploratory_proxy:
            return CollagenQuantificationResult(
                status="REFUSED_UNSUPPORTED_STAIN",
                provenance=ValueProvenance.UNAVAILABLE,
                stain_type=canon_stain,
                method="none",
                collagen_mask=None,
                collagen_intensity_map=None,
                classical_blue_minus_red_mask=None,
                stained_area_fraction_eligible_tissue=None,
                classical_area_fraction_eligible_tissue=None,
                mean_collagen_od_in_positive=None,
                p90_collagen_od_in_tissue=None,
                od_histogram_bins=(),
                od_histogram_counts=(),
                notes=(
                    f"Collagen quantification refused for unsupported/unconfirmed stain '{stain_type}'. "
                    "Supported stains: massons_trichrome, sirius_red."
                ),
                od_measurement_policy=od_measurement_policy,
                max_collagen_od_in_tissue=None,
                od_saturation_cap=None,
            )
        # Uncalibrated RGB chromophore proxy ONLY for explicit diagnostic exploration
        rgb_i = rgb.astype(np.int32)
        b_minus_r = (rgb_i[:, :, 2] - rgb_i[:, :, 0] >= 2) & tissue_mask
        frac = float(b_minus_r.sum()) / float(tissue_pixels)
        return CollagenQuantificationResult(
            status="EXPLORATORY_PROXY_ONLY",
            provenance=ValueProvenance.SCRATCH_UNCALIBRATED,
            stain_type=canon_stain,
            method="rgb_blue_minus_red_proxy_unvalidated",
            collagen_mask=b_minus_r,
            collagen_intensity_map=np.clip((rgb_i[:, :, 2] - rgb_i[:, :, 0]) / 80.0, 0.0, 1.0).astype(np.float32),
            classical_blue_minus_red_mask=b_minus_r,
            stained_area_fraction_eligible_tissue=frac,
            classical_area_fraction_eligible_tissue=frac,
            mean_collagen_od_in_positive=None,
            p90_collagen_od_in_tissue=None,
            od_histogram_bins=(),
            od_histogram_counts=(),
            notes=(
                "UNVALIDATED EXPLORATORY COLOUR PROXY on unconfirmed/unsupported stain. "
                "Do NOT interpret as Masson's Trichrome collagen fibrosis."
            ),
            od_measurement_policy=od_measurement_policy,
            max_collagen_od_in_tissue=None,
            od_saturation_cap=None,
        )

    deconv = deconvolve_stain_od(rgb, canon_stain)
    od_map = deconv.collagen_od_map
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    rgb_i = rgb.astype(np.int32)
    classical_rule = (rgb_i[:, :, 2] - rgb_i[:, :, 0] >= 2) & tissue_mask

    if canon_stain == "massons_trichrome":
        # Aniline blue collagen: strong deconvolved blue OD AND chromophore blueness (Lab b* < 128)
        # and blue exceeds red channel cleanly; excludes dark nuclei/folds.
        blueness_lab = np.clip((128.0 - lab[:, :, 2]) / 45.0, 0.0, 1.0)
        blue_dom = (rgb_i[:, :, 2] - rgb_i[:, :, 0] >= 2) & (rgb_i[:, :, 2] >= rgb_i[:, :, 1] - 12)
        combined_score = np.clip(0.65 * np.clip(od_map / 1.0, 0.0, 1.0) + 0.35 * blueness_lab, 0.0, 1.0)
        thresh = _otsu_on_masked_values(combined_score, tissue_mask & blue_dom, min_thresh=0.14)
        collagen_mask = tissue_mask & blue_dom & (combined_score >= thresh)
        method_name = "massons_trichrome_ruifrok_od_plus_lab_blueness_otsu"
    else:
        # Picrosirius Red collagen: strong deconvolved Sirius Red OD AND positive redness (Lab a* > 134, R > B)
        redness_lab = np.clip((lab[:, :, 1] - 128.0) / 50.0, 0.0, 1.0)
        red_dom = (rgb_i[:, :, 0] - rgb_i[:, :, 2] >= 12) & (rgb_i[:, :, 0] - rgb_i[:, :, 1] >= 8)
        combined_score = np.clip(0.65 * np.clip(od_map / 1.0, 0.0, 1.0) + 0.35 * redness_lab, 0.0, 1.0)
        thresh = _otsu_on_masked_values(combined_score, tissue_mask & red_dom, min_thresh=0.14)
        collagen_mask = tissue_mask & red_dom & (combined_score >= thresh)
        method_name = "sirius_red_ruifrok_od_plus_lab_redness_otsu"

    intensity_norm = np.clip(combined_score, 0.0, 1.0).astype(np.float32) * tissue_mask.astype(np.float32)
    stained_frac = float(collagen_mask.sum()) / float(tissue_pixels)
    classical_frac = float(classical_rule.sum()) / float(tissue_pixels)

    od_in_tissue = od_map[tissue_mask]
    mean_od_pos = float(od_map[collagen_mask].mean()) if collagen_mask.any() else 0.0
    p90_od = float(np.percentile(od_in_tissue, 90)) if od_in_tissue.size else 0.0
    max_od = float(np.max(od_in_tissue)) if od_in_tissue.size else 0.0

    if od_measurement_policy == "legacy_2_0":
        od_cap = 2.0
        hist_counts, hist_edges = np.histogram(np.clip(od_in_tissue, 0.0, 2.0), bins=8, range=(0.0, 2.0))
    else:
        od_cap = 4.0
        hist_counts, hist_edges = np.histogram(np.clip(od_in_tissue, 0.0, 4.0), bins=16, range=(0.0, 4.0))

    return CollagenQuantificationResult(
        status="COMPLETED",
        provenance=ValueProvenance.CLASSICAL_ESTIMATE,
        stain_type=canon_stain,
        method=method_name,
        collagen_mask=collagen_mask,
        collagen_intensity_map=intensity_norm,
        classical_blue_minus_red_mask=classical_rule if canon_stain == "massons_trichrome" else None,
        stained_area_fraction_eligible_tissue=stained_frac,
        classical_area_fraction_eligible_tissue=classical_frac if canon_stain == "massons_trichrome" else None,
        mean_collagen_od_in_positive=mean_od_pos,
        p90_collagen_od_in_tissue=p90_od,
        od_histogram_bins=tuple(float(round(x, 4)) for x in hist_edges.tolist()),
        od_histogram_counts=tuple(int(c) for c in hist_counts.tolist()),
        od_measurement_policy=od_measurement_policy,
        max_collagen_od_in_tissue=max_od,
        od_saturation_cap=od_cap,
        notes=(
            f"Collagen-associated staining area index computed strictly on eligible non-artefact tissue "
            f"(Otsu+dominance threshold={thresh:.3f}). Measures chromophore optical density area, NOT biochemical mass."
        ),
    )
