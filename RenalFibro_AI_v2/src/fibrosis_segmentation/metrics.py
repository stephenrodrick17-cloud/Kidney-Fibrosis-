"""Comprehensive binary & boundary segmentation evaluation metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np


@dataclass(frozen=True)
class SegmentationMetrics:
    dice: float
    iou: float
    precision: float
    recall_sensitivity: float
    specificity: float
    accuracy: float
    predicted_positive_fraction: float
    gt_positive_fraction: float
    volume_difference_pp: float
    boundary_f1_2px: float | None
    hausdorff_95_px: float | None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _extract_boundary(mask: np.ndarray) -> np.ndarray:
    m_u8 = mask.astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    eroded = cv2.erode(m_u8, kernel, iterations=1)
    return (m_u8 - eroded) > 0


def compute_binary_segmentation_metrics(
    pred_mask: np.ndarray,
    gt_mask: np.ndarray,
    *,
    boundary_tolerance_px: int = 2,
) -> SegmentationMetrics:
    """Compute pixel, confusion-matrix, boundary F1, and HD95 metrics without silent masking."""
    pred = np.asarray(pred_mask, dtype=bool)
    gt = np.asarray(gt_mask, dtype=bool)
    if pred.shape != gt.shape:
        raise ValueError(f"Shape mismatch: pred={pred.shape} vs gt={gt.shape}.")

    total = max(1, pred.size)
    tp = int(np.logical_and(pred, gt).sum())
    fp = int(np.logical_and(pred, ~gt).sum())
    fn = int(np.logical_and(~pred, gt).sum())
    tn = int(np.logical_and(~pred, ~gt).sum())

    if pred.sum() == 0 and gt.sum() == 0:
        dice = 1.0
        iou = 1.0
        precision = 1.0
        recall = 1.0
        notes = "Both masks are empty (all-negative agreement)."
    else:
        dice = (2.0 * tp) / max(1, (2 * tp + fp + fn))
        iou = tp / max(1, (tp + fp + fn))
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        notes = ""

    specificity = tn / (tn + fp) if (tn + fp) > 0 else 1.0
    accuracy = (tp + tn) / total
    pred_frac = float(pred.mean())
    gt_frac = float(gt.mean())
    vol_diff_pp = (pred_frac - gt_frac) * 100.0

    # Boundary metrics
    pred_b = _extract_boundary(pred)
    gt_b = _extract_boundary(gt)
    if not pred_b.any() and not gt_b.any():
        bf1: float | None = 1.0
        hd95: float | None = 0.0
    elif not pred_b.any() or not gt_b.any():
        bf1 = 0.0
        hd95 = None
        notes = (notes + " " if notes else "") + "HD95 undefined because one boundary is empty."
    else:
        # Distance from every pixel to nearest boundary pixel
        dt_gt = cv2.distanceTransform((~gt_b).astype(np.uint8), cv2.DIST_L2, 5)
        dt_pred = cv2.distanceTransform((~pred_b).astype(np.uint8), cv2.DIST_L2, 5)
        d_p2g = dt_gt[pred_b]
        d_g2p = dt_pred[gt_b]
        b_prec = float((d_p2g <= boundary_tolerance_px).mean())
        b_rec = float((d_g2p <= boundary_tolerance_px).mean())
        bf1 = (2.0 * b_prec * b_rec) / (b_prec + b_rec) if (b_prec + b_rec) > 0 else 0.0
        hd95 = float(max(np.percentile(d_p2g, 95), np.percentile(d_g2p, 95)))

    return SegmentationMetrics(
        dice=float(dice),
        iou=float(iou),
        precision=float(precision),
        recall_sensitivity=float(recall),
        specificity=float(specificity),
        accuracy=float(accuracy),
        predicted_positive_fraction=pred_frac,
        gt_positive_fraction=gt_frac,
        volume_difference_pp=float(vol_diff_pp),
        boundary_f1_2px=bf1,
        hausdorff_95_px=hd95,
        notes=notes,
    )
