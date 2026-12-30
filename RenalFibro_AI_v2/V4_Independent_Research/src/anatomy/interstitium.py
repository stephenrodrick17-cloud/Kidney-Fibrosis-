"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Candidate interstitial region construction and structural exclusion logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from .base import BaseAnatomicalSegmentationModule
from .contracts import AnatomicalSegmentationResult, CoordinateSpace


@dataclass(frozen=True)
class CandidateInterstitialResult:
    """Detailed anatomical decomposition of the candidate interstitial compartment."""

    candidate_interstitium_mask: np.ndarray  # bool (H, W)
    excluded_mask: np.ndarray                # bool (H, W) - glomeruli | tubules | vessels | artefacts
    unknown_mask: np.ndarray                 # bool (H, W) - unclassified tissue preserved separately
    tissue_mask: np.ndarray                  # bool (H, W) - total tissue foreground
    
    # Quantitative pixel metrics
    candidate_pixel_count: int
    excluded_pixel_count: int
    unknown_pixel_count: int
    tissue_pixel_count: int
    candidate_fraction_of_tissue: float
    
    # Overlap diagnostics
    overlap_diagnostics: dict[str, int] = field(default_factory=dict)
    provenance: str = "COMPARTMENT_EXCLUSION_CALCULATED"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_pixel_count": self.candidate_pixel_count,
            "excluded_pixel_count": self.excluded_pixel_count,
            "unknown_pixel_count": self.unknown_pixel_count,
            "tissue_pixel_count": self.tissue_pixel_count,
            "candidate_fraction_of_tissue": self.candidate_fraction_of_tissue,
            "overlap_diagnostics": self.overlap_diagnostics,
            "provenance": self.provenance,
            "notes": self.notes,
        }


def construct_candidate_interstitium(
    *,
    tissue_mask: np.ndarray,
    glomerulus_mask: np.ndarray | None = None,
    tubule_mask: np.ndarray | None = None,
    vessel_mask: np.ndarray | None = None,
    artefact_mask: np.ndarray | None = None,
    unknown_mask: np.ndarray | None = None,
) -> CandidateInterstitialResult:
    r"""Construct candidate interstitial mask by strictly excluding defined compartments and preserving unknown regions.
    
    Mathematical Definition:
      M_excluded = M_glomeruli ∪ M_tubules ∪ M_vessels ∪ M_artefacts
      M_candidate_interstitium = M_tissue \ (M_excluded ∪ M_unknown)
    
    Critical Safeguards:
      1. Named strictly `candidate_interstitium`, NEVER `confirmed_interstitium`.
      2. Unknown/unclassified pixels are NEVER silently absorbed into candidate interstitium.
      3. Overlaps between input masks are quantified and reported rather than silently suppressed.
    """
    shape = tissue_mask.shape
    if tissue_mask.ndim != 2:
        raise ValueError(f"tissue_mask must be 2D (H, W), got {tissue_mask.shape}")
    
    h, w = shape

    def _ensure_mask(m: np.ndarray | None, name: str) -> np.ndarray:
        if m is None:
            return np.zeros(shape, dtype=bool)
        if m.shape != shape:
            raise ValueError(f"{name} shape {m.shape} != tissue_mask shape {shape}")
        return m.astype(bool)

    t_mask = tissue_mask.astype(bool)
    g_mask = _ensure_mask(glomerulus_mask, "glomerulus_mask")
    u_tub_mask = _ensure_mask(tubule_mask, "tubule_mask")
    v_mask = _ensure_mask(vessel_mask, "vessel_mask")
    art_mask = _ensure_mask(artefact_mask, "artefact_mask")
    unk_mask = _ensure_mask(unknown_mask, "unknown_mask")

    # Record overlaps between anatomical compartments
    overlap_diag = {
        "glomerulus_vessel_overlap_px": int((g_mask & v_mask).sum()),
        "glomerulus_tubule_overlap_px": int((g_mask & u_tub_mask).sum()),
        "tubule_vessel_overlap_px": int((u_tub_mask & v_mask).sum()),
        "artefact_tissue_overlap_px": int((art_mask & t_mask).sum()),
        "unknown_tissue_overlap_px": int((unk_mask & t_mask).sum()),
    }

    # Construct excluded mask (all structural compartments to be removed from interstitium)
    excluded_mask = g_mask | u_tub_mask | v_mask | art_mask

    # Candidate interstitium must be tissue, NOT excluded, and NOT unknown
    candidate_mask = t_mask & (~excluded_mask) & (~unk_mask)

    t_px = int(t_mask.sum())
    cand_px = int(candidate_mask.sum())
    exc_px = int((excluded_mask & t_mask).sum())
    unk_px = int((unk_mask & t_mask).sum())

    cand_frac = float(cand_px) / float(max(t_px, 1))

    notes = (
        f"Candidate interstitium constructed: {cand_px:,} px ({cand_frac*100:.1f}% of tissue). "
        f"Excluded structural: {exc_px:,} px. Unclassified tissue: {unk_px:,} px."
    )

    return CandidateInterstitialResult(
        candidate_interstitium_mask=candidate_mask,
        excluded_mask=excluded_mask,
        unknown_mask=unk_mask,
        tissue_mask=t_mask,
        candidate_pixel_count=cand_px,
        excluded_pixel_count=exc_px,
        unknown_pixel_count=unk_px,
        tissue_pixel_count=t_px,
        candidate_fraction_of_tissue=cand_frac,
        overlap_diagnostics=overlap_diag,
        provenance="ANATOMICAL_SUBTRACTION_FORMULA",
        notes=notes,
    )


class InterstitiumSegmentationModule(BaseAnatomicalSegmentationModule):
    """Module responsible for deriving the candidate interstitial compartment."""

    @property
    def module_id(self) -> str:
        return "interstitium_segmentation_v4"

    @property
    def target_class(self) -> SemanticClass:
        return SemanticClass.CANDIDATE_INTERSTITIUM

    @property
    def supported_stains(self) -> tuple[str, ...]:
        return ("massons_trichrome", "pas", "he", "sirius_red")

    def segment(
        self,
        image_rgb: np.ndarray,
        *,
        sample_id: str = "SAMPLE_UNKNOWN",
        image_id: str = "IMG_UNKNOWN",
        stain_type: str = "unknown",
        pixel_spacing_mpp: tuple[float, float] | None = None,
        tile_origin_level0: tuple[int, int] | None = None,
        pyramid_level: int = 0,
        reference_mask: np.ndarray | None = None,
        parameters: dict | None = None,
        tissue_mask: np.ndarray | None = None,
        glomerulus_mask: np.ndarray | None = None,
        tubule_mask: np.ndarray | None = None,
        vessel_mask: np.ndarray | None = None,
        artefact_mask: np.ndarray | None = None,
        unknown_mask: np.ndarray | None = None,
    ) -> AnatomicalSegmentationResult:
        self.validate_input(image_rgb)
        h, w = image_rgb.shape[:2]

        # Case 1: An external verified reference mask is supplied
        if reference_mask is not None:
            if reference_mask.shape != (h, w):
                raise ValueError(f"reference_mask shape {reference_mask.shape} != image {(h, w)}")
            bin_mask = reference_mask.astype(bool)
            prob_map = bin_mask.astype(np.float32)
            pos_px = int(bin_mask.sum())
            frac = float(pos_px) / float(h * w)

            mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
            area_mm2 = None
            if mpp_x and mpp_y and mpp_x > 0 and mpp_y > 0:
                area_mm2 = float(pos_px) * (mpp_x * 1e-3) * (mpp_y * 1e-3)

            return AnatomicalSegmentationResult(
                sample_id=sample_id,
                image_id=image_id,
                module_id=self.module_id,
                module_version=self.module_version,
                semantic_class=self.target_class,
                model_id="reference_annotation",
                provenance="EXTERNAL_REFERENCE_ANNOTATION",
                input_dimensions=(h, w),
                mask_dimensions=(h, w),
                coordinate_space=CoordinateSpace.TILE_PIXELS,
                pyramid_level=pyramid_level,
                tile_origin_level0=tile_origin_level0,
                mpp_x=mpp_x,
                mpp_y=mpp_y,
                probability_map=prob_map,
                binary_mask=bin_mask,
                availability_status=AnatomyAvailabilityStatus.AVAILABLE,
                confidence_status=ConfidenceStatus.HIGH,
                qc_status="PASS",
                region_count=1,
                positive_pixel_count=pos_px,
                positive_area_fraction=frac,
                positive_area_mm2=area_mm2,
                notes=f"Candidate interstitium from external reference: {pos_px:,} px.",
            )

        # Case 2: Multi-compartment masks provided for candidate calculation
        if tissue_mask is not None and (glomerulus_mask is not None or tubule_mask is not None or vessel_mask is not None):
            res = construct_candidate_interstitium(
                tissue_mask=tissue_mask,
                glomerulus_mask=glomerulus_mask,
                tubule_mask=tubule_mask,
                vessel_mask=vessel_mask,
                artefact_mask=artefact_mask,
                unknown_mask=unknown_mask,
            )

            mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
            area_mm2 = None
            if mpp_x and mpp_y and mpp_x > 0 and mpp_y > 0:
                area_mm2 = float(res.candidate_pixel_count) * (mpp_x * 1e-3) * (mpp_y * 1e-3)

            return AnatomicalSegmentationResult(
                sample_id=sample_id,
                image_id=image_id,
                module_id=self.module_id,
                module_version=self.module_version,
                semantic_class=self.target_class,
                model_id="candidate_interstitial_subtraction_v4",
                provenance="CALCULATED_ANATOMICAL_EXCLUSION",
                input_dimensions=(h, w),
                mask_dimensions=(h, w),
                coordinate_space=CoordinateSpace.TILE_PIXELS,
                pyramid_level=pyramid_level,
                tile_origin_level0=tile_origin_level0,
                mpp_x=mpp_x,
                mpp_y=mpp_y,
                probability_map=res.candidate_interstitium_mask.astype(np.float32),
                binary_mask=res.candidate_interstitium_mask,
                availability_status=AnatomyAvailabilityStatus.AVAILABLE,
                confidence_status=ConfidenceStatus.MODERATE,
                qc_status="PASS",
                region_count=1,
                positive_pixel_count=res.candidate_pixel_count,
                positive_area_fraction=res.candidate_fraction_of_tissue,
                positive_area_mm2=area_mm2,
                processing_parameters=res.to_dict(),
                notes=res.notes,
            )

        # Case 3: Required anatomical compartments are unavailable
        reason = (
            "Cannot construct candidate interstitium: at least one verified compartment mask "
            "(glomeruli, tubules, or vessels) is required to perform structural exclusion."
        )
        return self.build_unavailable_result(
            sample_id=sample_id,
            image_id=image_id,
            reason=reason,
            status=AnatomyAvailabilityStatus.UNAVAILABLE,
            input_dimensions=(h, w),
            pixel_spacing_mpp=pixel_spacing_mpp,
            tile_origin_level0=tile_origin_level0,
            pyramid_level=pyramid_level,
        )
