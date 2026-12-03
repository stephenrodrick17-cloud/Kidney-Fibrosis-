"""Module E — Multi-Denominator Quantitative Measurement & Calibration-Aware Area Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import cv2
import numpy as np

from ingestion.calibration import compute_physical_area, is_valid_mpp
from provenance import TrackedValue, ValueProvenance
from tissue_segmentation.compartments import CompartmentAvailabilityStatus, CompartmentSegmentationResult


@dataclass(frozen=True)
class DenominatorMeasurement:
    denominator_name: str  # whole_image, eligible_tissue, eligible_cortex, eligible_interstitium
    available: bool
    denominator_pixels: int | None
    denominator_area_mm2: float | None
    fibrosis_positive_pixels: int | None
    fibrosis_area_mm2: float | None
    fibrosis_area_percent: TrackedValue
    collagen_positive_pixels: int | None
    collagen_area_mm2: float | None
    collagen_area_percent: TrackedValue
    notes: str = ""
    denominator_area_um2: float | None = None
    fibrosis_area_um2: float | None = None
    collagen_area_um2: float | None = None
    denominator_area_uncertainty_mm2: float | None = None
    fibrosis_area_uncertainty_mm2: float | None = None
    collagen_area_uncertainty_mm2: float | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["fibrosis_area_percent"] = self.fibrosis_area_percent.to_dict()
        payload["collagen_area_percent"] = self.collagen_area_percent.to_dict()
        return payload


@dataclass(frozen=True)
class MaskAgreementResult:
    available: bool
    dice: float | None
    iou: float | None
    disagreement_pp: float | None
    fibrosis_only_fraction_of_tissue: float | None
    collagen_only_fraction_of_tissue: float | None
    disagreement_flagged: bool
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class QuantificationAgreementStats:
    n_samples: int
    mae_pp: float
    rmse_pp: float
    mean_bias_pp: float
    pearson_r: float | None
    spearman_rho: float | None
    lins_ccc: float | None
    bland_altman_loa_low_pp: float
    bland_altman_loa_high_pp: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class QuantitativeMeasurementReport:
    calibration_verified: bool
    mpp_x: float | None  # actual pixel spacing of analysed array
    mpp_y: float | None  # actual pixel spacing of analysed array
    pixel_area_um2: float | None
    denominators: dict[str, DenominatorMeasurement]
    fibrosis_vs_collagen_agreement: MaskAgreementResult
    native_mpp_x: float | None = None
    native_mpp_y: float | None = None
    selected_level: int | None = None
    level_downsample_x: float | None = None
    level_downsample_y: float | None = None
    mpp_scope: str = "native_single_level"
    calibration_source: str = "UNAVAILABLE"
    calibration_id: str | None = None
    calibrated_at_utc: str | None = None
    calibration_uncertainty_rel: float | None = None
    calibration_invalid_reason: str | None = None
    additional_compartments: dict[str, DenominatorMeasurement] = field(default_factory=dict)
    structural_measurements: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "calibration_verified": self.calibration_verified,
            "mpp_x": self.mpp_x,
            "mpp_y": self.mpp_y,
            "native_mpp_x": self.native_mpp_x,
            "native_mpp_y": self.native_mpp_y,
            "selected_level": self.selected_level,
            "level_downsample_x": self.level_downsample_x,
            "level_downsample_y": self.level_downsample_y,
            "mpp_scope": self.mpp_scope,
            "calibration_source": self.calibration_source,
            "calibration_id": self.calibration_id,
            "calibrated_at_utc": self.calibrated_at_utc,
            "calibration_uncertainty_rel": self.calibration_uncertainty_rel,
            "calibration_invalid_reason": self.calibration_invalid_reason,
            "pixel_area_um2": self.pixel_area_um2,
            "denominators": {k: v.to_dict() for k, v in self.denominators.items()},
            "additional_compartments": {k: v.to_dict() for k, v in self.additional_compartments.items()},
            "structural_measurements": self.structural_measurements,
            "fibrosis_vs_collagen_agreement": self.fibrosis_vs_collagen_agreement.to_dict(),
        }


def _px_to_um2(pixels: int | None, pixel_area_um2: float | None) -> float | None:
    if pixels is None or pixel_area_um2 is None:
        return None
    return float(pixels) * float(pixel_area_um2)


def _px_to_mm2(pixels: int | None, pixel_area_um2: float | None) -> float | None:
    if pixels is None or pixel_area_um2 is None:
        return None
    return float(pixels) * float(pixel_area_um2) / 1_000_000.0


def _px_to_unc_mm2(
    pixels: int | None,
    pixel_area_um2: float | None,
    rel_unc: float | None,
) -> float | None:
    mm2 = _px_to_mm2(pixels, pixel_area_um2)
    if mm2 is None or rel_unc is None or rel_unc < 0:
        return None
    return mm2 * float(rel_unc)


def _measure_one_denominator(
    name: str,
    denom_mask: np.ndarray | None,
    fib_mask: np.ndarray | None,
    col_mask: np.ndarray | None,
    *,
    pixel_area_um2: float | None,
    fib_prov: ValueProvenance,
    col_prov: ValueProvenance,
    unavailable_reason: str = "",
    calibration_uncertainty_rel: float | None = None,
) -> DenominatorMeasurement:
    if denom_mask is None:
        return DenominatorMeasurement(
            denominator_name=name,
            available=False,
            denominator_pixels=None,
            denominator_area_mm2=None,
            fibrosis_positive_pixels=None,
            fibrosis_area_mm2=None,
            fibrosis_area_percent=TrackedValue(
                name=f"fibrosis_pct_{name}",
                value=None,
                unit="%",
                provenance=ValueProvenance.UNAVAILABLE,
                source="measurement_engine",
                notes=unavailable_reason,
            ),
            collagen_positive_pixels=None,
            collagen_area_mm2=None,
            collagen_area_percent=TrackedValue(
                name=f"collagen_pct_{name}",
                value=None,
                unit="%",
                provenance=ValueProvenance.UNAVAILABLE,
                source="measurement_engine",
                notes=unavailable_reason,
            ),
            notes=unavailable_reason,
        )

    denom_b = denom_mask.astype(bool)
    denom_px = int(denom_b.sum())
    denom_mm2 = _px_to_mm2(denom_px, pixel_area_um2)

    if denom_px == 0:
        return DenominatorMeasurement(
            denominator_name=name,
            available=False,
            denominator_pixels=0,
            denominator_area_mm2=0.0 if pixel_area_um2 is not None else None,
            fibrosis_positive_pixels=None,
            fibrosis_area_mm2=None,
            fibrosis_area_percent=TrackedValue(
                name=f"fibrosis_pct_{name}",
                value=None,
                unit="%",
                provenance=ValueProvenance.UNAVAILABLE,
                source="measurement_engine",
                notes=f"Denominator '{name}' has zero pixels.",
            ),
            collagen_positive_pixels=None,
            collagen_area_mm2=None,
            collagen_area_percent=TrackedValue(
                name=f"collagen_pct_{name}",
                value=None,
                unit="%",
                provenance=ValueProvenance.UNAVAILABLE,
                source="measurement_engine",
                notes=f"Denominator '{name}' has zero pixels.",
            ),
            notes=f"Zero-pixel denominator '{name}'.",
        )

    if fib_mask is not None:
        fib_px = int(np.logical_and(fib_mask, denom_b).sum())
        fib_pct = (100.0 * fib_px) / float(denom_px)
        fib_tracked = TrackedValue(
            name=f"fibrosis_pct_{name}",
            value=round(fib_pct, 4),
            unit="%",
            provenance=fib_prov,
            source="module_c_unet",
            notes=f"Denominator: {name}",
        )
    else:
        fib_px = None
        fib_tracked = TrackedValue(
            name=f"fibrosis_pct_{name}",
            value=None,
            unit="%",
            provenance=ValueProvenance.UNAVAILABLE,
            source="module_c_unet",
            notes="No eligible fibrosis mask produced.",
        )

    if col_mask is not None:
        col_px = int(np.logical_and(col_mask, denom_b).sum())
        col_pct = (100.0 * col_px) / float(denom_px)
        col_tracked = TrackedValue(
            name=f"collagen_pct_{name}",
            value=round(col_pct, 4),
            unit="%",
            provenance=col_prov,
            source="module_d_collagen_od",
            notes=f"Denominator: {name}",
        )
    else:
        col_px = None
        col_tracked = TrackedValue(
            name=f"collagen_pct_{name}",
            value=None,
            unit="%",
            provenance=ValueProvenance.UNAVAILABLE,
            source="module_d_collagen_od",
            notes="No eligible collagen mask produced.",
        )

    return DenominatorMeasurement(
        denominator_name=name,
        available=True,
        denominator_pixels=denom_px,
        denominator_area_mm2=denom_mm2,
        fibrosis_positive_pixels=fib_px,
        fibrosis_area_mm2=_px_to_mm2(fib_px, pixel_area_um2),
        fibrosis_area_percent=fib_tracked,
        collagen_positive_pixels=col_px,
        collagen_area_mm2=_px_to_mm2(col_px, pixel_area_um2),
        collagen_area_percent=col_tracked,
        notes=f"Exact anisotropic physical area computed: {pixel_area_um2 is not None}",
        denominator_area_um2=_px_to_um2(denom_px, pixel_area_um2),
        fibrosis_area_um2=_px_to_um2(fib_px, pixel_area_um2),
        collagen_area_um2=_px_to_um2(col_px, pixel_area_um2),
        denominator_area_uncertainty_mm2=_px_to_unc_mm2(denom_px, pixel_area_um2, calibration_uncertainty_rel),
        fibrosis_area_uncertainty_mm2=_px_to_unc_mm2(fib_px, pixel_area_um2, calibration_uncertainty_rel),
        collagen_area_uncertainty_mm2=_px_to_unc_mm2(col_px, pixel_area_um2, calibration_uncertainty_rel),
    )


def compute_mask_spatial_agreement(
    fib_mask: np.ndarray | None,
    col_mask: np.ndarray | None,
    eligible_tissue_mask: np.ndarray,
    *,
    disagreement_pp_threshold: float = 15.0,
) -> MaskAgreementResult:
    """Measure overlap and discordance between AI fibrosis mask and stain collagen mask."""
    if fib_mask is None or col_mask is None:
        return MaskAgreementResult(
            available=False,
            dice=None,
            iou=None,
            disagreement_pp=None,
            fibrosis_only_fraction_of_tissue=None,
            collagen_only_fraction_of_tissue=None,
            disagreement_flagged=False,
            notes="Cannot compare masks because one or both masks are unavailable.",
        )

    t = eligible_tissue_mask.astype(bool)
    f = np.logical_and(fib_mask.astype(bool), t)
    c = np.logical_and(col_mask.astype(bool), t)
    t_px = max(1, int(t.sum()))
    inter = int(np.logical_and(f, c).sum())
    f_px = int(f.sum())
    c_px = int(c.sum())
    union = int(np.logical_or(f, c).sum())

    dice = (2.0 * inter) / max(1, f_px + c_px) if (f_px + c_px) > 0 else 1.0
    iou = inter / max(1, union) if union > 0 else 1.0
    fib_pct = 100.0 * f_px / t_px
    col_pct = 100.0 * c_px / t_px
    diff_pp = abs(fib_pct - col_pct)
    fib_only = int(np.logical_and(f, ~c).sum()) / t_px
    col_only = int(np.logical_and(c, ~f).sum()) / t_px
    flagged = diff_pp > disagreement_pp_threshold

    return MaskAgreementResult(
        available=True,
        dice=float(dice),
        iou=float(iou),
        disagreement_pp=float(diff_pp),
        fibrosis_only_fraction_of_tissue=float(fib_only),
        collagen_only_fraction_of_tissue=float(col_only),
        disagreement_flagged=flagged,
        notes=(
            f"Disagreement {diff_pp:.2f} pp exceeds threshold {disagreement_pp_threshold:.1f} pp."
            if flagged
            else f"Disagreement {diff_pp:.2f} pp within threshold {disagreement_pp_threshold:.1f} pp."
        ),
    )


def compute_quantitative_measurements(
    image_shape: tuple[int, int],
    *,
    eligible_tissue_mask: np.ndarray,
    compartments: CompartmentSegmentationResult,
    fibrosis_mask: np.ndarray | None,
    collagen_mask: np.ndarray | None,
    mpp_x: float | None,
    mpp_y: float | None,
    calibration_verified: bool,
    fibrosis_provenance: ValueProvenance = ValueProvenance.AI_ESTIMATE,
    collagen_provenance: ValueProvenance = ValueProvenance.CLASSICAL_ESTIMATE,
    disagreement_pp_threshold: float = 15.0,
    native_mpp_x: float | None = None,
    native_mpp_y: float | None = None,
    selected_level: int | None = None,
    level_downsample_x: float | None = None,
    level_downsample_y: float | None = None,
    mpp_scope: str = "native_single_level",
    calibration_source: str = "UNAVAILABLE",
    calibration_id: str | None = None,
    calibrated_at_utc: str | None = None,
    calibration_uncertainty_rel: float | None = None,
    calibration_invalid_reason: str | None = None,
) -> QuantitativeMeasurementReport:
    """Compute strictly separated multi-denominator measurements without denominator conflation."""
    h, w = image_shape
    whole_mask = np.ones((h, w), dtype=bool)
    cal_ok = bool(calibration_verified and is_valid_mpp(mpp_x) and is_valid_mpp(mpp_y))
    pixel_area_um2 = float(mpp_x) * float(mpp_y) if cal_ok else None
    eff_mpp_x = float(mpp_x) if cal_ok else None
    eff_mpp_y = float(mpp_y) if cal_ok else None
    eff_unc = calibration_uncertainty_rel if cal_ok else None

    unavail_comp = compartments.reason or (
        f"Compartment status={compartments.status.value}: cortical/interstitial masks unavailable."
    )

    denominators = {
        "whole_image": _measure_one_denominator(
            "whole_image",
            whole_mask,
            fibrosis_mask,
            collagen_mask,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_tissue": _measure_one_denominator(
            "eligible_tissue",
            eligible_tissue_mask,
            fibrosis_mask,
            collagen_mask,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_cortex": _measure_one_denominator(
            "eligible_cortex",
            compartments.eligible_cortex_mask,
            fibrosis_mask,
            collagen_mask,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            unavailable_reason=unavail_comp,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_interstitium": _measure_one_denominator(
            "eligible_interstitium",
            compartments.eligible_interstitium_mask,
            fibrosis_mask,
            collagen_mask,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            unavailable_reason=unavail_comp,
            calibration_uncertainty_rel=eff_unc,
        ),
    }

    additional_compartments = {
        "eligible_medulla": _measure_one_denominator(
            "eligible_medulla",
            getattr(compartments, "eligible_medulla_mask", None),
            fibrosis_mask,
            collagen_mask,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            unavailable_reason=unavail_comp,
            calibration_uncertainty_rel=eff_unc,
        ),
    }

    structural_measurements: dict[str, dict[str, Any]] = {}
    for struct_name, attr_name in (
        ("glomeruli", "glomeruli_mask"),
        ("tubules", "tubules_mask"),
        ("blood_vessels", "vessels_mask"),
    ):
        smask = getattr(compartments, attr_name, None)
        if smask is None:
            structural_measurements[struct_name] = {
                "available": False,
                "pixels": None,
                "component_count": None,
                "area_um2": None,
                "area_mm2": None,
                "provenance": ValueProvenance.UNAVAILABLE.value,
                "notes": unavail_comp,
            }
        else:
            sb = smask.astype(bool)
            px = int(sb.sum())
            n_labels = int(cv2.connectedComponents(sb.astype(np.uint8), connectivity=8)[0]) - 1 if px > 0 else 0
            structural_measurements[struct_name] = {
                "available": True,
                "pixels": px,
                "component_count": n_labels,
                "area_um2": _px_to_um2(px, pixel_area_um2),
                "area_mm2": _px_to_mm2(px, pixel_area_um2),
                "provenance": compartments.provenance.value,
                "notes": f"Derived from compartment status={compartments.status.value}.",
            }

    agreement = compute_mask_spatial_agreement(
        fibrosis_mask,
        collagen_mask,
        eligible_tissue_mask,
        disagreement_pp_threshold=disagreement_pp_threshold,
    )

    return QuantitativeMeasurementReport(
        calibration_verified=cal_ok,
        mpp_x=eff_mpp_x,
        mpp_y=eff_mpp_y,
        pixel_area_um2=pixel_area_um2,
        denominators=denominators,
        fibrosis_vs_collagen_agreement=agreement,
        native_mpp_x=native_mpp_x,
        native_mpp_y=native_mpp_y,
        selected_level=selected_level,
        level_downsample_x=level_downsample_x,
        level_downsample_y=level_downsample_y,
        mpp_scope=mpp_scope,
        calibration_source=calibration_source if cal_ok else "UNAVAILABLE",
        calibration_id=calibration_id,
        calibrated_at_utc=calibrated_at_utc,
        calibration_uncertainty_rel=eff_unc,
        calibration_invalid_reason=None if cal_ok else (calibration_invalid_reason or "Calibration missing, invalid, or unverified."),
        additional_compartments=additional_compartments,
        structural_measurements=structural_measurements,
    )


def _measure_from_counts(
    name: str,
    denom_px: int,
    fib_px: int | None,
    col_px: int | None,
    *,
    pixel_area_um2: float | None,
    fib_prov: ValueProvenance,
    col_prov: ValueProvenance,
    calibration_uncertainty_rel: float | None = None,
) -> DenominatorMeasurement:
    if denom_px == 0:
        return _measure_one_denominator(
            name,
            np.zeros((1, 1), dtype=bool),
            None,
            None,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fib_prov,
            col_prov=col_prov,
            calibration_uncertainty_rel=calibration_uncertainty_rel,
        )
    fib_pct = (100.0 * fib_px) / float(denom_px) if fib_px is not None else None
    col_pct = (100.0 * col_px) / float(denom_px) if col_px is not None else None
    return DenominatorMeasurement(
        denominator_name=name,
        available=True,
        denominator_pixels=denom_px,
        denominator_area_mm2=_px_to_mm2(denom_px, pixel_area_um2),
        fibrosis_positive_pixels=fib_px,
        fibrosis_area_mm2=_px_to_mm2(fib_px, pixel_area_um2),
        fibrosis_area_percent=TrackedValue(
            name=f"fibrosis_pct_{name}",
            value=round(fib_pct, 4) if fib_pct is not None else None,
            unit="%",
            provenance=fib_prov if fib_pct is not None else ValueProvenance.UNAVAILABLE,
            source="module_c_unet",
            notes=f"Tiled aggregation denominator: {name}",
        ),
        collagen_positive_pixels=col_px,
        collagen_area_mm2=_px_to_mm2(col_px, pixel_area_um2),
        collagen_area_percent=TrackedValue(
            name=f"collagen_pct_{name}",
            value=round(col_pct, 4) if col_pct is not None else None,
            unit="%",
            provenance=col_prov if col_pct is not None else ValueProvenance.UNAVAILABLE,
            source="module_d_collagen_od",
            notes=f"Tiled aggregation denominator: {name}",
        ),
        notes=f"Exact anisotropic tiled physical area computed: {pixel_area_um2 is not None}",
        denominator_area_um2=_px_to_um2(denom_px, pixel_area_um2),
        fibrosis_area_um2=_px_to_um2(fib_px, pixel_area_um2),
        collagen_area_um2=_px_to_um2(col_px, pixel_area_um2),
        denominator_area_uncertainty_mm2=_px_to_unc_mm2(denom_px, pixel_area_um2, calibration_uncertainty_rel),
        fibrosis_area_uncertainty_mm2=_px_to_unc_mm2(fib_px, pixel_area_um2, calibration_uncertainty_rel),
        collagen_area_uncertainty_mm2=_px_to_unc_mm2(col_px, pixel_area_um2, calibration_uncertainty_rel),
    )


def aggregate_tiled_measurements(
    *,
    whole_pixels: int,
    eligible_tissue_pixels: int,
    fibrosis_pixels_whole: int | None,
    fibrosis_pixels_tissue: int | None,
    collagen_pixels_whole: int | None,
    collagen_pixels_tissue: int | None,
    overlap_intersection_tissue_px: int,
    tile_mpp_x: float | None,
    tile_mpp_y: float | None,
    calibration_verified: bool,
    compartments_reason: str = "Compartment segmentation UNAVAILABLE in tiled WSI mode.",
    fibrosis_provenance: ValueProvenance = ValueProvenance.AI_ESTIMATE,
    collagen_provenance: ValueProvenance = ValueProvenance.CLASSICAL_ESTIMATE,
    disagreement_pp_threshold: float = 15.0,
    native_mpp_x: float | None = None,
    native_mpp_y: float | None = None,
    selected_level: int | None = None,
    level_downsample_x: float | None = None,
    level_downsample_y: float | None = None,
    calibration_source: str = "UNAVAILABLE",
    calibration_id: str | None = None,
    calibrated_at_utc: str | None = None,
    calibration_uncertainty_rel: float | None = None,
    calibration_invalid_reason: str | None = None,
) -> QuantitativeMeasurementReport:
    """Aggregate exact pixel-count & calibrated physical-area sums over WSI pyramid tiles."""
    cal_ok = bool(calibration_verified and is_valid_mpp(tile_mpp_x) and is_valid_mpp(tile_mpp_y))
    pixel_area_um2 = float(tile_mpp_x) * float(tile_mpp_y) if cal_ok else None
    eff_mpp_x = float(tile_mpp_x) if cal_ok else None
    eff_mpp_y = float(tile_mpp_y) if cal_ok else None
    eff_unc = calibration_uncertainty_rel if cal_ok else None
    denominators = {
        "whole_image": _measure_from_counts(
            "whole_image",
            whole_pixels,
            fibrosis_pixels_whole,
            collagen_pixels_whole,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_tissue": _measure_from_counts(
            "eligible_tissue",
            eligible_tissue_pixels,
            fibrosis_pixels_tissue,
            collagen_pixels_tissue,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_cortex": _measure_one_denominator(
            "eligible_cortex",
            None,
            None,
            None,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            unavailable_reason=compartments_reason,
            calibration_uncertainty_rel=eff_unc,
        ),
        "eligible_interstitium": _measure_one_denominator(
            "eligible_interstitium",
            None,
            None,
            None,
            pixel_area_um2=pixel_area_um2,
            fib_prov=fibrosis_provenance,
            col_prov=collagen_provenance,
            unavailable_reason=compartments_reason,
            calibration_uncertainty_rel=eff_unc,
        ),
    }

    if fibrosis_pixels_tissue is not None and collagen_pixels_tissue is not None and eligible_tissue_pixels > 0:
        f_px = fibrosis_pixels_tissue
        c_px = collagen_pixels_tissue
        inter = overlap_intersection_tissue_px
        union = f_px + c_px - inter
        dice = (2.0 * inter) / max(1, f_px + c_px) if (f_px + c_px) > 0 else 1.0
        iou = inter / max(1, union) if union > 0 else 1.0
        diff_pp = abs((100.0 * f_px / eligible_tissue_pixels) - (100.0 * c_px / eligible_tissue_pixels))
        flagged = diff_pp > disagreement_pp_threshold
        agreement = MaskAgreementResult(
            available=True,
            dice=float(dice),
            iou=float(iou),
            disagreement_pp=float(diff_pp),
            fibrosis_only_fraction_of_tissue=float(max(0, f_px - inter) / eligible_tissue_pixels),
            collagen_only_fraction_of_tissue=float(max(0, c_px - inter) / eligible_tissue_pixels),
            disagreement_flagged=flagged,
            notes=(
                f"Disagreement {diff_pp:.2f} pp exceeds threshold {disagreement_pp_threshold:.1f} pp."
                if flagged
                else f"Disagreement {diff_pp:.2f} pp within threshold {disagreement_pp_threshold:.1f} pp."
            ),
        )
    else:
        agreement = MaskAgreementResult(
            available=False,
            dice=None,
            iou=None,
            disagreement_pp=None,
            fibrosis_only_fraction_of_tissue=None,
            collagen_only_fraction_of_tissue=None,
            disagreement_flagged=False,
            notes="Cannot compare tiled masks because one or both masks are unavailable.",
        )

    return QuantitativeMeasurementReport(
        calibration_verified=cal_ok,
        mpp_x=eff_mpp_x,
        mpp_y=eff_mpp_y,
        pixel_area_um2=pixel_area_um2,
        denominators=denominators,
        fibrosis_vs_collagen_agreement=agreement,
        native_mpp_x=native_mpp_x,
        native_mpp_y=native_mpp_y,
        selected_level=selected_level,
        level_downsample_x=level_downsample_x,
        level_downsample_y=level_downsample_y,
        mpp_scope="tiled_pyramid_level",
        calibration_source=calibration_source if cal_ok else "UNAVAILABLE",
        calibration_id=calibration_id,
        calibrated_at_utc=calibrated_at_utc,
        calibration_uncertainty_rel=eff_unc,
        calibration_invalid_reason=None if cal_ok else (calibration_invalid_reason or "Calibration missing, invalid, or unverified."),
    )


def _rankdata_simple(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    sorted_x = x[order]
    n = len(x)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sorted_x[j + 1] == sorted_x[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def compute_quantification_agreement(
    predicted_pct: np.ndarray | list[float],
    reference_pct: np.ndarray | list[float],
) -> QuantificationAgreementStats:
    """Compute MAE, RMSE, bias, Pearson r, Spearman rho, Lin's CCC, and Bland-Altman limits."""
    y_pred = np.asarray(predicted_pct, dtype=np.float64)
    y_ref = np.asarray(reference_pct, dtype=np.float64)
    if y_pred.shape != y_ref.shape or y_pred.ndim != 1 or y_pred.size == 0:
        raise ValueError("predicted_pct and reference_pct must be non-empty 1D arrays of matching shape.")

    diff = y_pred - y_ref
    mae = float(np.mean(np.abs(diff)))
    rmse = float(np.sqrt(np.mean(diff**2)))
    bias = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1)) if diff.size > 1 else 0.0
    loa_lo = bias - 1.96 * sd_diff
    loa_hi = bias + 1.96 * sd_diff

    if y_pred.size >= 2 and np.std(y_pred) > 1e-12 and np.std(y_ref) > 1e-12:
        pearson = float(np.corrcoef(y_pred, y_ref)[0, 1])
        spearman = float(np.corrcoef(_rankdata_simple(y_pred), _rankdata_simple(y_ref))[0, 1])
        mu_p = float(np.mean(y_pred))
        mu_r = float(np.mean(y_ref))
        var_p = float(np.var(y_pred, ddof=0))
        var_r = float(np.var(y_ref, ddof=0))
        cov = float(np.mean((y_pred - mu_p) * (y_ref - mu_r)))
        denom = var_p + var_r + (mu_p - mu_r) ** 2
        ccc = (2.0 * cov) / denom if denom > 1e-12 else None
    else:
        pearson = None
        spearman = None
        ccc = None

    return QuantificationAgreementStats(
        n_samples=int(y_pred.size),
        mae_pp=mae,
        rmse_pp=rmse,
        mean_bias_pp=bias,
        pearson_r=pearson,
        spearman_rho=spearman,
        lins_ccc=ccc,
        bland_altman_loa_low_pp=float(loa_lo),
        bland_altman_loa_high_pp=float(loa_hi),
    )
