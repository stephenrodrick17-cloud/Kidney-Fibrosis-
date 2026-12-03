"""Inter-rater reliability analysis engine for independent renal pathologists.

Implements rigorous concordance metrics between two independent raters:
- Spatial overlap: Dice Similarity Coefficient (DSC), Intersection over Union (IoU).
- Area agreement: Absolute area difference (pp), Relative difference (%), Bland-Altman LoA.
- Statistical agreement: Cohen's kappa (for binary/pixel classification), Lin's CCC.
- Hierarchical aggregation: Patient-level aggregation preserving independent patient statistics.
- Strict non-assumption of missing annotations: flags unavailable classes without false zeros.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple
import numpy as np


@dataclass
class InterRaterComparisonResult:
    """Class-by-class agreement between two independent pathologist annotators on one slide/image."""
    class_name: str
    available: bool  # False if either rater omitted this class
    status: str  # EVALUATED, UNAVAILABLE_MISSING_RATER, REFUSED_EMPTY_TISSUE
    rater_1_id: str
    rater_2_id: str
    patient_id: Optional[str] = None
    slide_id: Optional[str] = None
    tissue_pixels: int = 0
    rater_1_positive_pixels: int = 0
    rater_2_positive_pixels: int = 0
    concordant_positive_pixels: int = 0  # TP intersection
    rater_1_area_fraction: Optional[float] = None  # in % [0.0 - 100.0]
    rater_2_area_fraction: Optional[float] = None  # in % [0.0 - 100.0]
    absolute_area_difference: Optional[float] = None  # in percentage points |A1 - A2|
    relative_area_difference_pct: Optional[float] = None  # |A1 - A2| / max(A1, A2) * 100
    dice: Optional[float] = None
    iou: Optional[float] = None
    cohens_kappa: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "available": self.available,
            "status": self.status,
            "rater_1_id": self.rater_1_id,
            "rater_2_id": self.rater_2_id,
            "patient_id": self.patient_id,
            "slide_id": self.slide_id,
            "tissue_pixels": self.tissue_pixels,
            "rater_1_positive_pixels": self.rater_1_positive_pixels,
            "rater_2_positive_pixels": self.rater_2_positive_pixels,
            "concordant_positive_pixels": self.concordant_positive_pixels,
            "rater_1_area_fraction": self.rater_1_area_fraction,
            "rater_2_area_fraction": self.rater_2_area_fraction,
            "absolute_area_difference": self.absolute_area_difference,
            "relative_area_difference_pct": self.relative_area_difference_pct,
            "dice": self.dice,
            "iou": self.iou,
            "cohens_kappa": self.cohens_kappa,
            "notes": self.notes,
        }


@dataclass
class CohortInterRaterSummary:
    """Cohort-level summary of agreement between independent pathologist annotators."""
    class_name: str
    n_total_samples: int
    n_evaluated_samples: int
    n_missing_samples: int
    status: str
    n_unique_patients: int = 0
    image_macro_dice: Optional[float] = None
    image_macro_iou: Optional[float] = None
    patient_macro_dice: Optional[float] = None
    patient_macro_iou: Optional[float] = None
    mean_absolute_difference: Optional[float] = None  # in pp
    mean_bias: Optional[float] = None  # rater_1 - rater_2 in pp
    bland_altman_bias: Optional[float] = None
    bland_altman_loa_lower: Optional[float] = None
    bland_altman_loa_upper: Optional[float] = None
    bland_altman_bias_ci_lower: Optional[float] = None
    bland_altman_bias_ci_upper: Optional[float] = None
    mean_cohens_kappa: Optional[float] = None
    lin_ccc: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "n_total_samples": self.n_total_samples,
            "n_evaluated_samples": self.n_evaluated_samples,
            "n_missing_samples": self.n_missing_samples,
            "n_unique_patients": self.n_unique_patients,
            "status": self.status,
            "image_macro_dice": self.image_macro_dice,
            "image_macro_iou": self.image_macro_iou,
            "patient_macro_dice": self.patient_macro_dice,
            "patient_macro_iou": self.patient_macro_iou,
            "mean_absolute_difference": self.mean_absolute_difference,
            "mean_bias": self.mean_bias,
            "bland_altman_bias": self.bland_altman_bias,
            "bland_altman_loa_lower": self.bland_altman_loa_lower,
            "bland_altman_loa_upper": self.bland_altman_loa_upper,
            "bland_altman_bias_ci_lower": self.bland_altman_bias_ci_lower,
            "bland_altman_bias_ci_upper": self.bland_altman_bias_ci_upper,
            "mean_cohens_kappa": self.mean_cohens_kappa,
            "lin_ccc": self.lin_ccc,
            "notes": self.notes,
        }


def compute_pixel_cohens_kappa(
    m1_bool: np.ndarray,
    m2_bool: np.ndarray,
    eval_pixels: int,
) -> float:
    """Calculate Cohen's kappa for binary pixel agreement."""
    if eval_pixels <= 0:
        return 0.0

    a = int(np.logical_and(m1_bool, m2_bool).sum())       # both positive
    b = int(np.logical_and(m1_bool, ~m2_bool).sum())      # r1 positive, r2 negative
    c = int(np.logical_and(~m1_bool, m2_bool).sum())      # r1 negative, r2 positive
    d = eval_pixels - (a + b + c)                         # both negative

    po = float(a + d) / float(eval_pixels)

    # Marginals
    p_r1_pos = float(a + b) / float(eval_pixels)
    p_r1_neg = float(c + d) / float(eval_pixels)
    p_r2_pos = float(a + c) / float(eval_pixels)
    p_r2_neg = float(b + d) / float(eval_pixels)

    pe = (p_r1_pos * p_r2_pos) + (p_r1_neg * p_r2_neg)

    if pe >= 1.0 - 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-6 else 0.0
    return float((po - pe) / (1.0 - pe))


def compare_inter_rater_annotations(
    mask_rater_1: Optional[np.ndarray],
    mask_rater_2: Optional[np.ndarray],
    class_name: str,
    rater_1_id: str,
    rater_2_id: str,
    *,
    tissue_mask: Optional[np.ndarray] = None,
    patient_id: Optional[str] = None,
    slide_id: Optional[str] = None,
) -> InterRaterComparisonResult:
    """Compare annotations from two independent raters for a single class on an image."""
    if mask_rater_1 is None or mask_rater_2 is None:
        missing_raters = []
        if mask_rater_1 is None:
            missing_raters.append(rater_1_id)
        if mask_rater_2 is None:
            missing_raters.append(rater_2_id)
        return InterRaterComparisonResult(
            class_name=class_name,
            available=False,
            status="UNAVAILABLE_MISSING_RATER",
            rater_1_id=rater_1_id,
            rater_2_id=rater_2_id,
            patient_id=patient_id,
            slide_id=slide_id,
            notes=f"Missing annotation from rater(s): {', '.join(missing_raters)}.",
        )

    if mask_rater_1.shape != mask_rater_2.shape:
        raise ValueError(
            f"Dimension mismatch between raters: {mask_rater_1.shape} != {mask_rater_2.shape}"
        )

    m1_bool = mask_rater_1.astype(bool)
    m2_bool = mask_rater_2.astype(bool)

    if tissue_mask is not None:
        if tissue_mask.shape != m1_bool.shape:
            raise ValueError(
                f"Dimension mismatch: tissue_mask {tissue_mask.shape} != rater mask {m1_bool.shape}"
            )
        t_bool = tissue_mask.astype(bool)
        m1_bool = m1_bool & t_bool
        m2_bool = m2_bool & t_bool
        eval_pixels = int(t_bool.sum())
    else:
        eval_pixels = m1_bool.size

    if eval_pixels == 0:
        return InterRaterComparisonResult(
            class_name=class_name,
            available=True,
            status="REFUSED_EMPTY_TISSUE",
            rater_1_id=rater_1_id,
            rater_2_id=rater_2_id,
            patient_id=patient_id,
            slide_id=slide_id,
            tissue_pixels=0,
            notes="Evaluated tissue area is zero pixels.",
        )

    r1_pos = int(m1_bool.sum())
    r2_pos = int(m2_bool.sum())
    concordant_pos = int(np.logical_and(m1_bool, m2_bool).sum())
    total_union = int(np.logical_or(m1_bool, m2_bool).sum())

    # Dice & IoU
    if r1_pos == 0 and r2_pos == 0:
        dice = 1.0  # Perfect agreement on mutual absence
        iou = 1.0
    elif r1_pos == 0 or r2_pos == 0:
        dice = 0.0
        iou = 0.0
    else:
        dice = float((2.0 * concordant_pos) / (r1_pos + r2_pos))
        iou = float(concordant_pos / total_union) if total_union > 0 else 1.0

    kappa = compute_pixel_cohens_kappa(m1_bool, m2_bool, eval_pixels)

    r1_frac = float(r1_pos / eval_pixels) * 100.0
    r2_frac = float(r2_pos / eval_pixels) * 100.0
    abs_diff = abs(r1_frac - r2_frac)
    denom_rel = max(r1_frac, r2_frac)
    rel_diff_pct = float(abs_diff / denom_rel * 100.0) if denom_rel > 1e-6 else 0.0

    return InterRaterComparisonResult(
        class_name=class_name,
        available=True,
        status="EVALUATED",
        rater_1_id=rater_1_id,
        rater_2_id=rater_2_id,
        patient_id=patient_id,
        slide_id=slide_id,
        tissue_pixels=eval_pixels,
        rater_1_positive_pixels=r1_pos,
        rater_2_positive_pixels=r2_pos,
        concordant_positive_pixels=concordant_pos,
        rater_1_area_fraction=round(r1_frac, 4),
        rater_2_area_fraction=round(r2_frac, 4),
        absolute_area_difference=round(abs_diff, 4),
        relative_area_difference_pct=round(rel_diff_pct, 4),
        dice=round(dice, 6),
        iou=round(iou, 6),
        cohens_kappa=round(kappa, 6),
        notes="Evaluated between independent raters on verified tissue.",
    )


def summarize_cohort_inter_rater_agreement(
    results: Sequence[InterRaterComparisonResult],
    class_name: str,
) -> CohortInterRaterSummary:
    """Summarize inter-rater agreement across a cohort with patient-level grouping."""
    total = len(results)
    evaluated = [r for r in results if r.available and r.status == "EVALUATED"]
    n_eval = len(evaluated)
    n_miss = total - n_eval

    if n_eval == 0:
        return CohortInterRaterSummary(
            class_name=class_name,
            n_total_samples=total,
            n_evaluated_samples=0,
            n_missing_samples=n_miss,
            status="UNAVAILABLE_NO_EVALUATED_SAMPLES",
            notes="No evaluated samples with both independent rater annotations.",
        )

    dices = [r.dice for r in evaluated if r.dice is not None]
    ious = [r.iou for r in evaluated if r.iou is not None]
    kappas = [r.cohens_kappa for r in evaluated if r.cohens_kappa is not None]

    img_dice = float(np.mean(dices)) if dices else None
    img_iou = float(np.mean(ious)) if ious else None
    mean_kappa = float(np.mean(kappas)) if kappas else None

    # Patient-level aggregation: group by patient_id first so multi-image patients don't bias
    patient_dices: Dict[str, List[float]] = {}
    patient_ious: Dict[str, List[float]] = {}
    for idx, r in enumerate(evaluated):
        pid = r.patient_id or r.slide_id or f"unspecified_sample_{idx}"
        if r.dice is not None:
            patient_dices.setdefault(pid, []).append(r.dice)
        if r.iou is not None:
            patient_ious.setdefault(pid, []).append(r.iou)

    pat_dice_means = [float(np.mean(v)) for v in patient_dices.values()] if patient_dices else []
    pat_iou_means = [float(np.mean(v)) for v in patient_ious.values()] if patient_ious else []
    pat_dice = float(np.mean(pat_dice_means)) if pat_dice_means else img_dice
    pat_iou = float(np.mean(pat_iou_means)) if pat_iou_means else img_iou

    # Area differences and Bland-Altman
    r1_areas = np.array([r.rater_1_area_fraction for r in evaluated if r.rater_1_area_fraction is not None])
    r2_areas = np.array([r.rater_2_area_fraction for r in evaluated if r.rater_2_area_fraction is not None])

    if len(r1_areas) > 0 and len(r1_areas) == len(r2_areas):
        diffs = r1_areas - r2_areas  # bias (rater_1 - rater_2)
        abs_diffs = np.abs(diffs)
        mean_abs_diff = float(np.mean(abs_diffs))
        mean_bias = float(np.mean(diffs))

        sd_diff = float(np.std(diffs, ddof=1)) if len(diffs) >= 2 else 0.0
        ba_bias = mean_bias
        ba_loa_low = ba_bias - (1.96 * sd_diff)
        ba_loa_high = ba_bias + (1.96 * sd_diff)

        # 95% Confidence interval for mean bias
        if len(diffs) >= 2 and sd_diff > 1e-12:
            se_bias = sd_diff / math.sqrt(len(diffs))
            ba_bias_ci_low = mean_bias - (1.96 * se_bias)
            ba_bias_ci_high = mean_bias + (1.96 * se_bias)
        else:
            ba_bias_ci_low = mean_bias
            ba_bias_ci_high = mean_bias

        # Lin's CCC
        from .comparison import compute_lin_ccc
        lin = compute_lin_ccc(r1_areas, r2_areas)
    else:
        mean_abs_diff = None
        mean_bias = None
        ba_bias = None
        ba_loa_low = None
        ba_loa_high = None
        ba_bias_ci_low = None
        ba_bias_ci_high = None
        lin = None

    n_unique_patients = len(patient_dices)

    return CohortInterRaterSummary(
        class_name=class_name,
        n_total_samples=total,
        n_evaluated_samples=n_eval,
        n_missing_samples=n_miss,
        n_unique_patients=n_unique_patients,
        status="COMPLETED",
        image_macro_dice=round(img_dice, 6) if img_dice is not None else None,
        image_macro_iou=round(img_iou, 6) if img_iou is not None else None,
        patient_macro_dice=round(pat_dice, 6) if pat_dice is not None else None,
        patient_macro_iou=round(pat_iou, 6) if pat_iou is not None else None,
        mean_absolute_difference=round(mean_abs_diff, 4) if mean_abs_diff is not None else None,
        mean_bias=round(mean_bias, 4) if mean_bias is not None else None,
        bland_altman_bias=round(ba_bias, 4) if ba_bias is not None else None,
        bland_altman_loa_lower=round(ba_loa_low, 4) if ba_loa_low is not None else None,
        bland_altman_loa_upper=round(ba_loa_high, 4) if ba_loa_high is not None else None,
        bland_altman_bias_ci_lower=round(ba_bias_ci_low, 4) if ba_bias_ci_low is not None else None,
        bland_altman_bias_ci_upper=round(ba_bias_ci_high, 4) if ba_bias_ci_high is not None else None,
        mean_cohens_kappa=round(mean_kappa, 6) if mean_kappa is not None else None,
        lin_ccc=round(lin, 4) if lin is not None else None,
        notes=f"Inter-rater summary across {n_eval} samples ({n_unique_patients} independent patients); {n_miss} missing.",
    )
