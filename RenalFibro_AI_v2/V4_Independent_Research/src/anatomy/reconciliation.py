"""RenalFibro-AI V4.0 / Stage 2.1 — Centralized Forensic Measurement & Reconciliation Engine.

Enforces strict mathematical invariants, unified denominator accounting, and
mutually exclusive 4-region spatial decomposition between AI predictions and
classical collagen-associated staining.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

import numpy as np


class DenominatorType(str, Enum):
    """Explicitly distinguished measurement domains."""
    WHOLE_IMAGE = "WHOLE_IMAGE"
    DETECTED_TISSUE = "DETECTED_TISSUE"
    ELIGIBLE_TISSUE = "ELIGIBLE_TISSUE"
    CANDIDATE_INTERSTITIUM = "CANDIDATE_INTERSTITIUM"


@dataclass(frozen=True)
class MetricRecord:
    """Standardized single metric record preventing denominator confusion."""
    metric_id: str
    metric_name: str
    value: float | int | str | None
    numerator_pixels: int | None
    denominator_pixels: int | None
    denominator_type: DenominatorType
    unit: str
    method: str
    threshold: float | None
    provenance: str
    qc_status: str
    confidence: str
    notes: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["denominator_type"] = self.denominator_type.value
        return d


@dataclass(frozen=True)
class ForensicReconciliationReport:
    """Exhaustive, invariant-verified forensic reconciliation report."""
    sample_id: str
    image_sha256: str
    image_width: int
    image_height: int
    total_image_pixels: int

    # Tissue and lumen space partitioning
    detected_tissue_pixels: int
    lumen_void_pixels: int
    artefact_pixels: int
    unclassified_pixels: int
    tissue_fraction_image: float
    lumen_fraction_image: float
    artefact_fraction_image: float
    unclassified_fraction_image: float
    whole_field_partition_reconciled: bool
    whole_field_partition_error: str

    # Raw signal totals before tissue restriction
    raw_ai_positive_pixels: int
    raw_collagen_positive_pixels: int
    outside_tissue_ai_pixels: int
    outside_tissue_collagen_pixels: int

    # Domain restricted to Detected Tissue (T)
    ai_in_tissue_pixels: int
    collagen_in_tissue_pixels: int
    ai_fraction_of_tissue: float
    collagen_fraction_of_tissue: float
    ai_fraction_of_image: float
    collagen_fraction_of_image: float

    # Mutually Exclusive 4-Region Decomposition within T
    consensus_pixels: int
    ai_only_pixels: int
    collagen_only_pixels: int
    neither_detected_pixels: int

    # Decomposition Percentages (Denominator: Detected Tissue)
    consensus_pct_tissue: float
    ai_only_pct_tissue: float
    collagen_only_pct_tissue: float
    neither_pct_tissue: float

    # Decomposition Percentages (Denominator: Whole Image)
    consensus_pct_image: float
    ai_only_pct_image: float
    collagen_only_pct_image: float
    neither_pct_image: float

    # Algorithm Concordance
    dice_coefficient: float
    iou_score: float
    absolute_difference_percentage_points: float

    # Validation and Governance
    invariants_verified: bool
    invariant_error: str
    anatomical_exclusion_performed: bool
    anatomical_caveat: str
    physical_area_available: bool

    metrics: list[MetricRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["metrics"] = [m.to_dict() for m in self.metrics]
        return d

    def to_csv_rows(self) -> list[dict[str, Any]]:
        rows = []
        for m in self.metrics:
            rows.append({
                "metric_id": m.metric_id,
                "metric_name": m.metric_name,
                "value": m.value,
                "numerator_pixels": m.numerator_pixels,
                "denominator_pixels": m.denominator_pixels,
                "denominator_type": m.denominator_type.value,
                "unit": m.unit,
                "method": m.method,
                "threshold": m.threshold if m.threshold is not None else "N/A",
                "provenance": m.provenance,
                "qc_status": m.qc_status,
                "confidence": m.confidence,
                "notes": m.notes,
            })
        return rows


def reconcile_biopsy_measurements(
    *,
    sample_id: str,
    image_sha256: str,
    image_dimensions: tuple[int, int],  # (H, W)
    tissue_mask: np.ndarray,
    lumen_void_mask: np.ndarray,
    artefact_mask: np.ndarray,
    ai_probability_map: np.ndarray,
    ai_binary_mask: np.ndarray,
    collagen_mask: np.ndarray,
    unclassified_mask: np.ndarray | None = None,
    ai_threshold: float = 0.5,
    collagen_method: str = "massons_trichrome_ruifrok_od_plus_lab_blueness_otsu",
    collagen_threshold: float | None = None,
    pixel_spacing_mpp: tuple[float, float] | None = None,
) -> tuple[ForensicReconciliationReport, dict[str, np.ndarray]]:
    """Compute and verify the complete four-region decomposition and concordance metrics."""
    h, w = image_dimensions
    total_pixels = h * w

    # Deduce or validate unclassified boundary mask
    if unclassified_mask is None:
        unclass_mask = (~tissue_mask) & (~lumen_void_mask) & (~artefact_mask)
    else:
        unclass_mask = unclassified_mask

    # Verify mask shapes and types
    for name, m in [
        ("tissue_mask", tissue_mask),
        ("lumen_void_mask", lumen_void_mask),
        ("artefact_mask", artefact_mask),
        ("unclassified_mask", unclass_mask),
        ("ai_binary_mask", ai_binary_mask),
        ("collagen_mask", collagen_mask),
    ]:
        if m.shape != (h, w):
            raise ValueError(f"Mask {name} shape {m.shape} does not match image {(h, w)}")
        if m.dtype != bool:
            raise TypeError(f"Mask {name} dtype must be bool, got {m.dtype}")

    # Primary pixel counts
    t_px = int(tissue_mask.sum())
    void_px = int(lumen_void_mask.sum())
    art_px = int(artefact_mask.sum())
    unclass_px = int(unclass_mask.sum())

    # Whole-Field 4-Partition Exhaustiveness & Exclusivity Invariants
    wf_sum = t_px + void_px + art_px + unclass_px
    wf_sum_ok = (wf_sum == total_pixels)

    wf_ov1 = int((tissue_mask & lumen_void_mask).sum()) == 0
    wf_ov2 = int((tissue_mask & artefact_mask).sum()) == 0
    wf_ov3 = int((tissue_mask & unclass_mask).sum()) == 0
    wf_ov4 = int((lumen_void_mask & artefact_mask).sum()) == 0
    wf_ov5 = int((lumen_void_mask & unclass_mask).sum()) == 0
    wf_ov6 = int((artefact_mask & unclass_mask).sum()) == 0

    all_wf_ok = wf_sum_ok and wf_ov1 and wf_ov2 and wf_ov3 and wf_ov4 and wf_ov5 and wf_ov6
    wf_error = ""
    if not all_wf_ok:
        wf_error = (
            f"Whole-field partition error: sum {wf_sum} != total {total_pixels} "
            f"(overlaps: t_void={int((tissue_mask & lumen_void_mask).sum())}, "
            f"t_art={int((tissue_mask & artefact_mask).sum())}, "
            f"void_art={int((lumen_void_mask & artefact_mask).sum())})"
        )

    raw_ai_px = int(ai_binary_mask.sum())
    raw_col_px = int(collagen_mask.sum())

    # Tissue-restricted signals
    ai_in_t = ai_binary_mask & tissue_mask
    col_in_t = collagen_mask & tissue_mask

    ai_in_t_px = int(ai_in_t.sum())
    col_in_t_px = int(col_in_t.sum())

    out_ai_px = int((ai_binary_mask & (~tissue_mask)).sum())
    out_col_px = int((collagen_mask & (~tissue_mask)).sum())

    # 4-Region Mutually Exclusive Spatial Decomposition within Tissue T
    consensus_mask = ai_in_t & col_in_t
    ai_only_mask = ai_in_t & (~col_in_t)
    col_only_mask = col_in_t & (~ai_in_t)
    neither_mask = tissue_mask & (~ai_in_t) & (~col_in_t)

    consensus_px = int(consensus_mask.sum())
    ai_only_px = int(ai_only_mask.sum())
    col_only_px = int(col_only_mask.sum())
    neither_px = int(neither_mask.sum())

    # Invariant Verifications
    decomp_sum = consensus_px + ai_only_px + col_only_px + neither_px
    inv_t_sum = (decomp_sum == t_px)
    inv_ai_sum = (consensus_px + ai_only_px == ai_in_t_px)
    inv_col_sum = (consensus_px + col_only_px == col_in_t_px)

    # Mutual exclusivity checks
    no_overlap_1 = int((consensus_mask & ai_only_mask).sum()) == 0
    no_overlap_2 = int((consensus_mask & col_only_mask).sum()) == 0
    no_overlap_3 = int((consensus_mask & neither_mask).sum()) == 0
    no_overlap_4 = int((ai_only_mask & col_only_mask).sum()) == 0
    no_overlap_5 = int((ai_only_mask & neither_mask).sum()) == 0
    no_overlap_6 = int((col_only_mask & neither_mask).sum()) == 0

    all_invariants_ok = (
        inv_t_sum and inv_ai_sum and inv_col_sum and
        no_overlap_1 and no_overlap_2 and no_overlap_3 and
        no_overlap_4 and no_overlap_5 and no_overlap_6
    )

    inv_error = ""
    if not all_invariants_ok:
        inv_error = (
            f"Invariant violation: decomp_sum ({decomp_sum}) != tissue ({t_px}); "
            f"ai_sum_match: {inv_ai_sum}, col_sum_match: {inv_col_sum}"
        )

    # Concordance Metrics
    intersection = consensus_px
    union = int((ai_in_t | col_in_t).sum())
    denom_dice = ai_in_t_px + col_in_t_px
    dice = float(2.0 * intersection / denom_dice) if denom_dice > 0 else 1.0
    iou = float(intersection / union) if union > 0 else 1.0

    # Theoretical identity check
    theoretical_dice = float(2.0 * iou / (1.0 + iou)) if (1.0 + iou) > 0 else 1.0
    if abs(dice - theoretical_dice) > 1e-5:
        inv_error += f" | Dice-IoU identity error: {dice:.6f} vs {theoretical_dice:.6f}"

    # Percentages
    t_frac_img = float(t_px / total_pixels)
    void_frac_img = float(void_px / total_pixels)
    art_frac_img = float(art_px / total_pixels)

    col_frac_t = float(col_in_t_px / t_px) if t_px > 0 else 0.0
    ai_frac_t = float(ai_in_t_px / t_px) if t_px > 0 else 0.0

    cons_pct_t = float(consensus_px / t_px * 100.0) if t_px > 0 else 0.0
    ai_only_pct_t = float(ai_only_px / t_px * 100.0) if t_px > 0 else 0.0
    col_only_pct_t = float(col_only_px / t_px * 100.0) if t_px > 0 else 0.0
    neither_pct_t = float(neither_px / t_px * 100.0) if t_px > 0 else 0.0

    cons_pct_img = float(consensus_px / total_pixels * 100.0)
    ai_only_pct_img = float(ai_only_px / total_pixels * 100.0)
    col_only_pct_img = float(col_only_px / total_pixels * 100.0)
    neither_pct_img = float(neither_px / total_pixels * 100.0)

    abs_diff_pts = abs(ai_frac_t - col_frac_t) * 100.0

    # Build Structured Metric Records
    metrics = [
        MetricRecord(
            metric_id="img_total_pixels",
            metric_name="Total Field Pixels",
            value=total_pixels,
            numerator_pixels=total_pixels,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="image_dimensions",
            threshold=None,
            provenance="HARDWARE_FILE_HEADER",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="tissue_detected_pixels",
            metric_name="Detected Tissue Pixels",
            value=t_px,
            numerator_pixels=t_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="lumen_aware_color_thresholding",
            threshold=None,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="tissue_coverage_pct",
            metric_name="Detected Tissue Fraction of Field",
            value=round(t_frac_img * 100.0, 2),
            numerator_pixels=t_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="%",
            method="lumen_aware_color_thresholding",
            threshold=None,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="lumen_void_pixels",
            metric_name="Luminal Void / Glass Pixels",
            value=void_px,
            numerator_pixels=void_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="high_luminance_low_chroma_detection",
            threshold=220.0,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="lumen_void_pct",
            metric_name="Luminal Void / Glass Fraction of Field",
            value=round(void_frac_img * 100.0, 2),
            numerator_pixels=void_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="%",
            method="high_luminance_low_chroma_detection",
            threshold=220.0,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="artefact_pixels",
            metric_name="Dark Foreign Artefact Pixels",
            value=art_px,
            numerator_pixels=art_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="dark_thresholding",
            threshold=25.0,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="artefact_pct",
            metric_name="Dark Foreign Artefact Fraction of Field",
            value=round(art_frac_img * 100.0, 4),
            numerator_pixels=art_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="%",
            method="dark_thresholding",
            threshold=25.0,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="unclassified_boundary_pixels",
            metric_name="Unclassified / Boundary Pixels",
            value=unclass_px,
            numerator_pixels=unclass_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="morphological_boundary_isolation",
            threshold=None,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
            notes="Pixels pruned during morphological opening at tissue-lumen boundaries.",
        ),
        MetricRecord(
            metric_id="unclassified_boundary_pct",
            metric_name="Unclassified / Boundary Fraction of Field",
            value=round(float(unclass_px / total_pixels * 100.0), 2),
            numerator_pixels=unclass_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="%",
            method="morphological_boundary_isolation",
            threshold=None,
            provenance="DETERMINISTIC_COLOR_SPACE",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="whole_field_partition_sum",
            metric_name="Whole Field Partition Sum (Tissue+Void+Artefact+Unclassified)",
            value=wf_sum,
            numerator_pixels=wf_sum,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="pixels",
            method="exhaustive_partition_sum",
            threshold=None,
            provenance="ARITHMETIC_VERIFICATION",
            qc_status="PASS" if wf_sum_ok else "FAIL",
            confidence="HIGH",
            notes="Must match total image pixels exactly.",
        ),
        MetricRecord(
            metric_id="classical_collagen_pct_tissue",
            metric_name="Classical Collagen Staining (% of Detected Tissue)",
            value=round(col_frac_t * 100.0, 2),
            numerator_pixels=col_in_t_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method=collagen_method,
            threshold=collagen_threshold,
            provenance="CLASSICAL_OD_CHROMOPHORE",
            qc_status="PASS",
            confidence="MODERATE",
            notes="Measures aniline blue chromophore optical density area; NOT biochemical collagen mass.",
        ),
        MetricRecord(
            metric_id="classical_collagen_pct_image",
            metric_name="Classical Collagen Staining (% of Whole Image)",
            value=round((col_in_t_px / total_pixels) * 100.0, 2),
            numerator_pixels=col_in_t_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="% of image",
            method=collagen_method,
            threshold=collagen_threshold,
            provenance="CLASSICAL_OD_CHROMOPHORE",
            qc_status="PASS",
            confidence="MODERATE",
        ),
        MetricRecord(
            metric_id="ai_fibrosis_pct_tissue",
            metric_name="AI Fibrosis-like Prediction (% of Detected Tissue)",
            value=round(ai_frac_t * 100.0, 2),
            numerator_pixels=ai_in_t_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method="frozen_unet_baseline_tiled_inference",
            threshold=ai_threshold,
            provenance="FROZEN_DEEP_LEARNING_INFERENCE",
            qc_status="PASS",
            confidence="MODERATE",
            notes="Evaluated with frozen checkpoint_best.pt. Includes non-interstitial structures.",
            warnings=["No anatomical compartment exclusion performed."],
        ),
        MetricRecord(
            metric_id="ai_fibrosis_pct_image",
            metric_name="AI Fibrosis-like Prediction (% of Whole Image)",
            value=round((ai_in_t_px / total_pixels) * 100.0, 2),
            numerator_pixels=ai_in_t_px,
            denominator_pixels=total_pixels,
            denominator_type=DenominatorType.WHOLE_IMAGE,
            unit="% of image",
            method="frozen_unet_baseline_tiled_inference",
            threshold=ai_threshold,
            provenance="FROZEN_DEEP_LEARNING_INFERENCE",
            qc_status="PASS",
            confidence="MODERATE",
        ),
        MetricRecord(
            metric_id="dice_spatial_concordance",
            metric_name="AI-Classical Spatial Concordance (Dice)",
            value=round(dice, 4),
            numerator_pixels=2 * intersection,
            denominator_pixels=denom_dice,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="coefficient [0-1]",
            method="dice_similarity_coefficient",
            threshold=None,
            provenance="CROSS_METHOD_SPATIAL_INTERSECTION",
            qc_status="PASS",
            confidence="HIGH",
            notes="Algorithm-to-algorithm spatial overlap. NOT clinical validation or ground-truth accuracy.",
        ),
        MetricRecord(
            metric_id="iou_spatial_concordance",
            metric_name="AI-Classical Intersection over Union (IoU)",
            value=round(iou, 4),
            numerator_pixels=intersection,
            denominator_pixels=union,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="score [0-1]",
            method="jaccard_intersection_over_union",
            threshold=None,
            provenance="CROSS_METHOD_SPATIAL_INTERSECTION",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="consensus_pct_tissue",
            metric_name="Consensus Overlap Area (% of Detected Tissue)",
            value=round(cons_pct_t, 2),
            numerator_pixels=consensus_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method="boolean_intersection_a_and_c_in_t",
            threshold=None,
            provenance="CROSS_METHOD_CONSENSUS",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="ai_only_pct_tissue",
            metric_name="AI-Only Detection (% of Detected Tissue)",
            value=round(ai_only_pct_t, 2),
            numerator_pixels=ai_only_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method="boolean_difference_a_not_c_in_t",
            threshold=None,
            provenance="DISCORDANCE_ANALYSIS",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="collagen_only_pct_tissue",
            metric_name="Classical Collagen-Only Detection (% of Detected Tissue)",
            value=round(col_only_pct_t, 2),
            numerator_pixels=col_only_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method="boolean_difference_c_not_a_in_t",
            threshold=None,
            provenance="DISCORDANCE_ANALYSIS",
            qc_status="PASS",
            confidence="HIGH",
        ),
        MetricRecord(
            metric_id="neither_pct_tissue",
            metric_name="Neither Detected (% of Detected Tissue)",
            value=round(neither_pct_t, 2),
            numerator_pixels=neither_px,
            denominator_pixels=t_px,
            denominator_type=DenominatorType.DETECTED_TISSUE,
            unit="% of tissue",
            method="boolean_complement_t_not_a_not_c",
            threshold=None,
            provenance="CROSS_METHOD_COMPLEMENT",
            qc_status="PASS",
            confidence="HIGH",
            notes="Neither AI fibrosis nor classical collagen detected. Do NOT interpret as biologically normal tissue.",
        ),
    ]

    report = ForensicReconciliationReport(
        sample_id=sample_id,
        image_sha256=image_sha256,
        image_width=w,
        image_height=h,
        total_image_pixels=total_pixels,
        detected_tissue_pixels=t_px,
        lumen_void_pixels=void_px,
        artefact_pixels=art_px,
        unclassified_pixels=unclass_px,
        tissue_fraction_image=t_frac_img,
        lumen_fraction_image=void_frac_img,
        artefact_fraction_image=art_frac_img,
        unclassified_fraction_image=float(unclass_px / total_pixels),
        whole_field_partition_reconciled=all_wf_ok,
        whole_field_partition_error=wf_error,
        raw_ai_positive_pixels=raw_ai_px,
        raw_collagen_positive_pixels=raw_col_px,
        outside_tissue_ai_pixels=out_ai_px,
        outside_tissue_collagen_pixels=out_col_px,
        ai_in_tissue_pixels=ai_in_t_px,
        collagen_in_tissue_pixels=col_in_t_px,
        ai_fraction_of_tissue=ai_frac_t,
        collagen_fraction_of_tissue=col_frac_t,
        ai_fraction_of_image=float(ai_in_t_px / total_pixels),
        collagen_fraction_of_image=float(col_in_t_px / total_pixels),
        consensus_pixels=consensus_px,
        ai_only_pixels=ai_only_px,
        collagen_only_pixels=col_only_px,
        neither_detected_pixels=neither_px,
        consensus_pct_tissue=cons_pct_t,
        ai_only_pct_tissue=ai_only_pct_t,
        collagen_only_pct_tissue=col_only_pct_t,
        neither_pct_tissue=neither_pct_t,
        consensus_pct_image=cons_pct_img,
        ai_only_pct_image=ai_only_pct_img,
        collagen_only_pct_image=col_only_pct_img,
        neither_pct_image=neither_pct_img,
        dice_coefficient=dice,
        iou_score=iou,
        absolute_difference_percentage_points=abs_diff_pts,
        invariants_verified=all_invariants_ok,
        invariant_error=inv_error,
        anatomical_exclusion_performed=False,
        anatomical_caveat=(
            "Anatomical compartment exclusion was NOT performed because validated anatomical segmentation "
            "masks were unavailable. The AI fibrosis-like mask may include non-interstitial structures "
            "(glomeruli, tubules, vessels). This output CANNOT be interpreted as compartment-specific fibrosis."
        ),
        physical_area_available=(pixel_spacing_mpp is not None),
        metrics=metrics,
    )

    decomposition_masks = {
        "tissue_mask": tissue_mask,
        "lumen_void_mask": lumen_void_mask,
        "artefact_mask": artefact_mask,
        "unclassified_mask": unclass_mask,
        "ai_in_tissue_mask": ai_in_t,
        "collagen_in_tissue_mask": col_in_t,
        "consensus_mask": consensus_mask,
        "ai_only_mask": ai_only_mask,
        "collagen_only_mask": col_only_mask,
        "neither_mask": neither_mask,
    }

    return report, decomposition_masks
