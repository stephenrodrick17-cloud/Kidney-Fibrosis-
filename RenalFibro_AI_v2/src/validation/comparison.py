"""Pathologist expert reference versus AI validation comparison engine.

Calculates rigorous class-by-class agreement metrics between expert pathologist annotations
and automated AI predictions:
- Segmentation metrics: Dice, IoU, Precision, Recall, Specificity.
- Area fraction metrics: Reference area %, Predicted area %, Bias (pp), MAE (pp).
- Cohort agreement: Image-macro, Patient-macro, MAE, RMSE, Pearson r, Spearman rho,
  Lin's Concordance Correlation Coefficient (CCC), and Bland-Altman Limits of Agreement (LoA).
- Strictly handles missing annotations by flagging unavailable classes without inserting false zeros.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple
import numpy as np


@dataclass
class ClassValidationResult:
    """Validation comparison result for a single class on a single image/slide."""
    class_name: str
    available: bool  # False if expert reference was not provided for this class
    status: str  # EVALUATED, UNAVAILABLE_NO_REFERENCE, REFUSED_EMPTY_TISSUE
    patient_id: Optional[str] = None
    slide_id: Optional[str] = None
    tissue_pixels: int = 0
    tp_pixels: int = 0
    fp_pixels: int = 0
    fn_pixels: int = 0
    tn_pixels: int = 0
    dice: Optional[float] = None
    iou: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    specificity: Optional[float] = None
    reference_area_fraction: Optional[float] = None  # in percent [0.0 - 100.0]
    predicted_area_fraction: Optional[float] = None  # in percent [0.0 - 100.0]
    area_fraction_bias: Optional[float] = None  # pred - ref in percentage points
    absolute_area_error: Optional[float] = None  # |pred - ref| in percentage points
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "available": self.available,
            "status": self.status,
            "patient_id": self.patient_id,
            "slide_id": self.slide_id,
            "tissue_pixels": self.tissue_pixels,
            "tp_pixels": self.tp_pixels,
            "fp_pixels": self.fp_pixels,
            "fn_pixels": self.fn_pixels,
            "tn_pixels": self.tn_pixels,
            "dice": self.dice,
            "iou": self.iou,
            "precision": self.precision,
            "recall": self.recall,
            "specificity": self.specificity,
            "reference_area_fraction": self.reference_area_fraction,
            "predicted_area_fraction": self.predicted_area_fraction,
            "area_fraction_bias": self.area_fraction_bias,
            "absolute_area_error": self.absolute_area_error,
            "notes": self.notes,
        }


@dataclass
class CohortValidationSummary:
    """Cohort-level summary of agreement between expert annotations and AI predictions."""
    class_name: str
    n_total_samples: int
    n_evaluated_samples: int
    n_missing_samples: int
    status: str
    image_macro_dice: Optional[float] = None
    image_macro_iou: Optional[float] = None
    image_macro_precision: Optional[float] = None
    image_macro_recall: Optional[float] = None
    patient_macro_dice: Optional[float] = None
    patient_macro_iou: Optional[float] = None
    mean_absolute_error_area: Optional[float] = None
    root_mean_square_error_area: Optional[float] = None
    mean_bias_area: Optional[float] = None
    pearson_r: Optional[float] = None
    spearman_rho: Optional[float] = None
    lin_ccc: Optional[float] = None
    bland_altman_bias: Optional[float] = None
    bland_altman_loa_lower: Optional[float] = None
    bland_altman_loa_upper: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "n_total_samples": self.n_total_samples,
            "n_evaluated_samples": self.n_evaluated_samples,
            "n_missing_samples": self.n_missing_samples,
            "status": self.status,
            "image_macro_dice": self.image_macro_dice,
            "image_macro_iou": self.image_macro_iou,
            "image_macro_precision": self.image_macro_precision,
            "image_macro_recall": self.image_macro_recall,
            "patient_macro_dice": self.patient_macro_dice,
            "patient_macro_iou": self.patient_macro_iou,
            "mean_absolute_error_area": self.mean_absolute_error_area,
            "root_mean_square_error_area": self.root_mean_square_error_area,
            "mean_bias_area": self.mean_bias_area,
            "pearson_r": self.pearson_r,
            "spearman_rho": self.spearman_rho,
            "lin_ccc": self.lin_ccc,
            "bland_altman_bias": self.bland_altman_bias,
            "bland_altman_loa_lower": self.bland_altman_loa_lower,
            "bland_altman_loa_upper": self.bland_altman_loa_upper,
            "notes": self.notes,
        }


def compare_expert_vs_ai(
    pred_mask: np.ndarray,
    ref_mask: Optional[np.ndarray],
    class_name: str,
    *,
    tissue_mask: Optional[np.ndarray] = None,
    patient_id: Optional[str] = None,
    slide_id: Optional[str] = None,
) -> ClassValidationResult:
    """Compare automated AI prediction against expert reference mask for one class.
    
    If ref_mask is None, records available=False and does NOT compute false zeros.
    All evaluations are constrained to tissue_mask if provided.
    """
    if ref_mask is None:
        return ClassValidationResult(
            class_name=class_name,
            available=False,
            status="UNAVAILABLE_NO_REFERENCE",
            patient_id=patient_id,
            slide_id=slide_id,
            notes="Expert reference annotation was not provided for this class on this sample.",
        )

    if pred_mask.shape != ref_mask.shape:
        raise ValueError(
            f"Shape mismatch: pred_mask {pred_mask.shape} != ref_mask {ref_mask.shape}"
        )

    p_bool = pred_mask.astype(bool)
    r_bool = ref_mask.astype(bool)

    if tissue_mask is not None:
        if tissue_mask.shape != pred_mask.shape:
            raise ValueError(
                f"Shape mismatch: tissue_mask {tissue_mask.shape} != pred_mask {pred_mask.shape}"
            )
        t_bool = tissue_mask.astype(bool)
        p_bool = p_bool & t_bool
        r_bool = r_bool & t_bool
        eval_pixels = int(t_bool.sum())
    else:
        eval_pixels = pred_mask.size

    if eval_pixels == 0:
        return ClassValidationResult(
            class_name=class_name,
            available=True,
            status="REFUSED_EMPTY_TISSUE",
            patient_id=patient_id,
            slide_id=slide_id,
            tissue_pixels=0,
            notes="Evaluated tissue area is zero.",
        )

    tp = int(np.logical_and(p_bool, r_bool).sum())
    fp = int(np.logical_and(p_bool, ~r_bool).sum())
    fn = int(np.logical_and(~p_bool, r_bool).sum())
    tn = eval_pixels - (tp + fp + fn)

    ref_pos = tp + fn
    pred_pos = tp + fp

    # Dice coefficient
    if ref_pos == 0 and pred_pos == 0:
        dice = 1.0  # Perfect agreement on true negative absence
        iou = 1.0
        precision = 1.0
        recall = 1.0
    elif ref_pos == 0 or pred_pos == 0:
        dice = 0.0
        iou = 0.0
        precision = 0.0 if pred_pos > 0 else 1.0
        recall = 0.0 if ref_pos > 0 else 1.0
    else:
        dice = float((2.0 * tp) / ((2.0 * tp) + fp + fn))
        iou = float(tp / (tp + fp + fn))
        precision = float(tp / (tp + fp))
        recall = float(tp / (tp + fn))

    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 1.0

    ref_frac = float(ref_pos / eval_pixels) * 100.0
    pred_frac = float(pred_pos / eval_pixels) * 100.0
    bias = pred_frac - ref_frac
    abs_err = abs(bias)

    return ClassValidationResult(
        class_name=class_name,
        available=True,
        status="EVALUATED",
        patient_id=patient_id,
        slide_id=slide_id,
        tissue_pixels=eval_pixels,
        tp_pixels=tp,
        fp_pixels=fp,
        fn_pixels=fn,
        tn_pixels=tn,
        dice=round(dice, 6),
        iou=round(iou, 6),
        precision=round(precision, 6),
        recall=round(recall, 6),
        specificity=round(spec, 6),
        reference_area_fraction=round(ref_frac, 4),
        predicted_area_fraction=round(pred_frac, 4),
        area_fraction_bias=round(bias, 4),
        absolute_area_error=round(abs_err, 4),
        notes="Evaluated against expert reference mask.",
    )


def _average_ranks(arr: np.ndarray) -> np.ndarray:
    """Compute tie-aware average ranks matching scipy.stats.rankdata(method='average')."""
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    sorted_vals = arr[order]
    n = len(arr)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def compute_lin_ccc(x: np.ndarray, y: np.ndarray) -> Optional[float]:
    """Compute Lin's Concordance Correlation Coefficient (CCC)."""
    if len(x) < 2 or len(y) < 2:
        return None
    mean_x = float(np.mean(x))
    mean_y = float(np.mean(y))
    var_x = float(np.var(x, ddof=0))
    var_y = float(np.var(y, ddof=0))
    cov_xy = float(np.mean((x - mean_x) * (y - mean_y)))

    denom = var_x + var_y + ((mean_x - mean_y) ** 2)
    if denom <= 1e-12:
        return 1.0 if abs(mean_x - mean_y) < 1e-6 else 0.0
    return float((2.0 * cov_xy) / denom)


def summarize_cohort_validation(
    results: Sequence[ClassValidationResult],
    class_name: str,
) -> CohortValidationSummary:
    """Summarize validation performance across a cohort of evaluated images."""
    total = len(results)
    evaluated = [r for r in results if r.available and r.status == "EVALUATED"]
    n_eval = len(evaluated)
    n_miss = total - n_eval

    if n_eval == 0:
        return CohortValidationSummary(
            class_name=class_name,
            n_total_samples=total,
            n_evaluated_samples=0,
            n_missing_samples=n_miss,
            status="UNAVAILABLE_NO_EVALUATED_SAMPLES",
            notes="No evaluated samples available with expert reference annotations.",
        )

    dices = [r.dice for r in evaluated if r.dice is not None]
    ious = [r.iou for r in evaluated if r.iou is not None]
    precs = [r.precision for r in evaluated if r.precision is not None]
    recs = [r.recall for r in evaluated if r.recall is not None]

    img_dice = float(np.mean(dices)) if dices else None
    img_iou = float(np.mean(ious)) if ious else None
    img_prec = float(np.mean(precs)) if precs else None
    img_rec = float(np.mean(recs)) if recs else None

    # Patient-macro aggregation if patient_id is present
    patients: Dict[str, List[float]] = {}
    patient_ious: Dict[str, List[float]] = {}
    for idx, r in enumerate(evaluated):
        pid = r.patient_id or r.slide_id or f"unspecified_sample_{idx}"
        if r.dice is not None:
            patients.setdefault(pid, []).append(r.dice)
        if r.iou is not None:
            patient_ious.setdefault(pid, []).append(r.iou)

    pat_dice_means = [float(np.mean(v)) for v in patients.values()] if patients else []
    pat_iou_means = [float(np.mean(v)) for v in patient_ious.values()] if patient_ious else []
    pat_dice = float(np.mean(pat_dice_means)) if pat_dice_means else img_dice
    pat_iou = float(np.mean(pat_iou_means)) if pat_iou_means else img_iou

    # Area agreement metrics
    ref_areas = np.array([r.reference_area_fraction for r in evaluated if r.reference_area_fraction is not None])
    pred_areas = np.array([r.predicted_area_fraction for r in evaluated if r.predicted_area_fraction is not None])

    if len(ref_areas) > 0 and len(ref_areas) == len(pred_areas):
        diffs = pred_areas - ref_areas
        mae = float(np.mean(np.abs(diffs)))
        rmse = float(np.sqrt(np.mean(diffs ** 2)))
        mean_bias = float(np.mean(diffs))

        if len(ref_areas) >= 2 and np.std(ref_areas) > 1e-8 and np.std(pred_areas) > 1e-8:
            pearson = float(np.corrcoef(ref_areas, pred_areas)[0, 1])
            # Tie-aware Spearman rank correlation
            ref_rank = _average_ranks(ref_areas)
            pred_rank = _average_ranks(pred_areas)
            spearman = float(np.corrcoef(ref_rank, pred_rank)[0, 1])
            lin = compute_lin_ccc(pred_areas, ref_areas)
        else:
            pearson = None
            spearman = None
            lin = 1.0 if np.allclose(ref_areas, pred_areas) else None

        sd_diff = float(np.std(diffs, ddof=1)) if len(diffs) >= 2 else 0.0
        ba_bias = mean_bias
        ba_loa_low = ba_bias - (1.96 * sd_diff)
        ba_loa_high = ba_bias + (1.96 * sd_diff)
    else:
        mae = None
        rmse = None
        mean_bias = None
        pearson = None
        spearman = None
        lin = None
        ba_bias = None
        ba_loa_low = None
        ba_loa_high = None

    return CohortValidationSummary(
        class_name=class_name,
        n_total_samples=total,
        n_evaluated_samples=n_eval,
        n_missing_samples=n_miss,
        status="COMPLETED",
        image_macro_dice=round(img_dice, 6) if img_dice is not None else None,
        image_macro_iou=round(img_iou, 6) if img_iou is not None else None,
        image_macro_precision=round(img_prec, 6) if img_prec is not None else None,
        image_macro_recall=round(img_rec, 6) if img_rec is not None else None,
        patient_macro_dice=round(pat_dice, 6) if pat_dice is not None else None,
        patient_macro_iou=round(pat_iou, 6) if pat_iou is not None else None,
        mean_absolute_error_area=round(mae, 4) if mae is not None else None,
        root_mean_square_error_area=round(rmse, 4) if rmse is not None else None,
        mean_bias_area=round(mean_bias, 4) if mean_bias is not None else None,
        pearson_r=round(pearson, 4) if pearson is not None else None,
        spearman_rho=round(spearman, 4) if spearman is not None else None,
        lin_ccc=round(lin, 4) if lin is not None else None,
        bland_altman_bias=round(ba_bias, 4) if ba_bias is not None else None,
        bland_altman_loa_lower=round(ba_loa_low, 4) if ba_loa_low is not None else None,
        bland_altman_loa_upper=round(ba_loa_high, 4) if ba_loa_high is not None else None,
        notes=f"Evaluated across {n_eval} samples ({len(patients)} patients); {n_miss} missing annotations.",
    )


def align_and_compare_expert_vs_ai(
    pred_mask: np.ndarray,
    ref_mask: Optional[np.ndarray],
    class_name: str,
    *,
    tissue_mask: Optional[np.ndarray] = None,
    patient_id: Optional[str] = None,
    slide_id: Optional[str] = None,
    allow_resampling: bool = True,
) -> ClassValidationResult:
    """Compare expert reference against AI mask, handling multi-resolution alignment safely.
    
    If allow_resampling is False and shapes differ, refuses cleanly without error.
    If allow_resampling is True, nearest-neighbor resamples ref_mask to pred_mask shape.
    """
    if ref_mask is None:
        return compare_expert_vs_ai(
            pred_mask=pred_mask,
            ref_mask=None,
            class_name=class_name,
            tissue_mask=tissue_mask,
            patient_id=patient_id,
            slide_id=slide_id,
        )

    if pred_mask.shape != ref_mask.shape:
        if not allow_resampling:
            return ClassValidationResult(
                class_name=class_name,
                available=True,
                status="REFUSED_SHAPE_MISMATCH",
                patient_id=patient_id,
                slide_id=slide_id,
                notes=f"Shape mismatch: pred {pred_mask.shape} != ref {ref_mask.shape} and allow_resampling is False.",
            )
        import cv2
        h_pred, w_pred = pred_mask.shape[:2]
        ref_resized = cv2.resize(
            ref_mask.astype(np.uint8),
            (w_pred, h_pred),
            interpolation=cv2.INTER_NEAREST,
        ).astype(bool)

        res = compare_expert_vs_ai(
            pred_mask=pred_mask,
            ref_mask=ref_resized,
            class_name=class_name,
            tissue_mask=tissue_mask,
            patient_id=patient_id,
            slide_id=slide_id,
        )
        res.notes = f"Resampled reference from {ref_mask.shape} to {pred_mask.shape}. {res.notes}"
        return res

    return compare_expert_vs_ai(
        pred_mask=pred_mask,
        ref_mask=ref_mask,
        class_name=class_name,
        tissue_mask=tissue_mask,
        patient_id=patient_id,
        slide_id=slide_id,
    )
