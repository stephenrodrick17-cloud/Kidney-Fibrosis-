"""Module F — TTA / Ensemble Uncertainty, OOD Screening & Automated Rejection Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

import numpy as np
import torch

from fibrosis_segmentation.baseline_loader import load_ensemble_unets, predict_probability_map
from measurement.engine import MaskAgreementResult
from quality_control.qc_engine import QualityControlReport


class ReliabilityTier(str, Enum):
    HIGH_CONFIDENCE_EXPLORATORY = "HIGH_CONFIDENCE_EXPLORATORY"
    UNCERTAIN = "UNCERTAIN"
    LOW_QUALITY = "LOW_QUALITY"
    OUT_OF_DISTRIBUTION = "OUT_OF_DISTRIBUTION"
    REFUSED = "REFUSED"


@dataclass(frozen=True)
class ReliabilityAssessment:
    tier: ReliabilityTier
    rejection_recommended: bool
    uncertainty_score_0_to_1: float
    mean_predictive_entropy: float
    mean_tta_std: float | None
    tta_mask_iou_stability: float | None
    ensemble_std_mean: float | None
    uncertainty_heatmap: np.ndarray | None  # float32 (H, W)
    reasons: tuple[str, ...]
    notes: str

    def to_summary_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["tier"] = self.tier.value
        payload.pop("uncertainty_heatmap", None)
        return payload


def _binary_entropy(probs: np.ndarray) -> np.ndarray:
    p = np.clip(probs.astype(np.float64), 1e-6, 1.0 - 1e-6)
    ent = -(p * np.log2(p) + (1.0 - p) * np.log2(1.0 - p))
    return ent.astype(np.float32)


def compute_tta_uncertainty(
    rgb: np.ndarray,
    model: torch.nn.Module,
    *,
    source_mpp_x: float | None = None,
    source_mpp_y: float | None = None,
    target_mpp: float = 4.1,
    threshold: float = 0.5,
    device: str = "cpu",
) -> dict[str, Any]:
    """Compute 4-fold symmetry Test-Time Augmentation uncertainty (id, hflip, vflip, rot90)."""
    # 0: identity, 1: hflip, 2: vflip, 3: rot90
    transforms = [
        ("identity", lambda im: im, lambda pr: pr),
        ("hflip", lambda im: np.fliplr(im).copy(), lambda pr: np.fliplr(pr).copy()),
        ("vflip", lambda im: np.flipud(im).copy(), lambda pr: np.flipud(pr).copy()),
        ("rot90", lambda im: np.rot90(im, k=1).copy(), lambda pr: np.rot90(pr, k=3).copy()),
    ]
    prob_maps: list[np.ndarray] = []
    masks: list[np.ndarray] = []

    for name, fwd, inv in transforms:
        aug = fwd(rgb)
        if name == "rot90" and source_mpp_x is not None and source_mpp_y is not None:
            sx, sy = source_mpp_y, source_mpp_x
        else:
            sx, sy = source_mpp_x, source_mpp_y
        res = predict_probability_map(
            aug,
            model=model,
            source_mpp_x=sx,
            source_mpp_y=sy,
            target_mpp=target_mpp,
            threshold=threshold,
            device=device,
        )
        p_back = inv(res.probability_map_preview)
        prob_maps.append(p_back)
        masks.append(p_back >= threshold)

    stack = np.stack(prob_maps, axis=0)
    std_map = stack.std(axis=0).astype(np.float32)
    base_m = masks[0]
    ious: list[float] = []
    for m in masks[1:]:
        inter = int(np.logical_and(base_m, m).sum())
        union = int(np.logical_or(base_m, m).sum())
        ious.append(inter / union if union > 0 else 1.0)

    return {
        "mean_tta_prob": stack.mean(axis=0).astype(np.float32),
        "std_map": std_map,
        "mean_std": float(std_map.mean()),
        "mask_iou_stability": float(np.mean(ious)) if ious else 1.0,
    }


def compute_ensemble_uncertainty(
    rgb: np.ndarray,
    *,
    source_mpp_x: float | None = None,
    source_mpp_y: float | None = None,
    target_mpp: float = 4.1,
    threshold: float = 0.5,
    device: str = "cpu",
) -> dict[str, Any]:
    """Compute predictive variance across the frozen baseline U-Net and verified Phase-C seeds."""
    ensemble = load_ensemble_unets(device=device)
    maps: list[np.ndarray] = []
    names: list[str] = []
    for model, name, _ in ensemble:
        res = predict_probability_map(
            rgb,
            model=model,
            source_mpp_x=source_mpp_x,
            source_mpp_y=source_mpp_y,
            target_mpp=target_mpp,
            threshold=threshold,
            device=device,
        )
        maps.append(res.probability_map_preview)
        names.append(name)

    stack = np.stack(maps, axis=0)
    std_map = stack.std(axis=0).astype(np.float32)
    return {
        "models": names,
        "mean_ensemble_prob": stack.mean(axis=0).astype(np.float32),
        "std_map": std_map,
        "mean_std": float(std_map.mean()),
    }


def assess_prediction_reliability(
    qc: QualityControlReport,
    *,
    probability_map: np.ndarray | None,
    agreement: MaskAgreementResult | None = None,
    tta_stats: dict[str, Any] | None = None,
    ensemble_stats: dict[str, Any] | None = None,
    uncertain_std_threshold: float = 0.08,
    uncertain_entropy_threshold: float = 0.30,
    mean_entropy_override: float | None = None,
    probability_produced: bool = False,
) -> ReliabilityAssessment:
    """Combine QC, RGB OOD, TTA/ensemble variance & mask discordance into a rejection gate.

    For bounded-memory streaming WSI runs where a full-resolution probability canvas is omitted,
    callers may supply `mean_entropy_override` and `probability_produced=True` so large slides
    are evaluated accurately instead of being falsely marked REFUSED.
    """
    reasons: list[str] = []
    has_prob = (probability_map is not None) or (probability_produced and mean_entropy_override is not None)

    if qc.processing_eligibility.value == "REFUSED" or not has_prob:
        reasons.extend(qc.refusal_reasons)
        if not has_prob and not reasons:
            reasons.append("No fibrosis probability map was produced.")
        return ReliabilityAssessment(
            tier=ReliabilityTier.REFUSED,
            rejection_recommended=True,
            uncertainty_score_0_to_1=1.0,
            mean_predictive_entropy=1.0,
            mean_tta_std=None,
            tta_mask_iou_stability=None,
            ensemble_std_mean=None,
            uncertainty_heatmap=None,
            reasons=tuple(reasons),
            notes="Prediction REFUSED at pre-inference / eligibility gate.",
        )

    if probability_map is not None:
        ent_map: np.ndarray | None = _binary_entropy(probability_map)
        mean_ent = float(ent_map.mean())
        heat: np.ndarray | None = ent_map.copy()
    else:
        ent_map = None
        mean_ent = float(np.clip(mean_entropy_override, 0.0, 1.0))  # type: ignore[arg-type]
        heat = None

    tta_std = float(tta_stats["mean_std"]) if tta_stats is not None else None
    tta_iou = float(tta_stats["mask_iou_stability"]) if tta_stats is not None else None
    ens_std = float(ensemble_stats["mean_std"]) if ensemble_stats is not None else None

    if ent_map is not None:
        if tta_stats is not None and "std_map" in tta_stats:
            heat = np.clip(0.5 * ent_map + 0.5 * (tta_stats["std_map"] / 0.25), 0.0, 1.0).astype(np.float32)
        elif ensemble_stats is not None and "std_map" in ensemble_stats:
            heat = np.clip(0.5 * ent_map + 0.5 * (ensemble_stats["std_map"] / 0.25), 0.0, 1.0).astype(np.float32)

    score_terms = [min(1.0, mean_ent)]
    if tta_std is not None:
        score_terms.append(min(1.0, tta_std / 0.15))
    if ens_std is not None:
        score_terms.append(min(1.0, ens_std / 0.15))
    unc_score = float(np.mean(score_terms))

    if qc.calibration_status not in {"VERIFIED", "ANISOTROPIC_VERIFIED"}:
        reasons.append(f"Unverified/out-of-range calibration ({qc.calibration_status}).")
    if qc.rgb_ood_status == "UNUSUAL":
        reasons.append(f"RGB distribution OOD relative to RENFAST (z-scores: {qc.rgb_ood_z_scores}).")
    if qc.tissue_suitability != "SUITABLE" or qc.image_quality_score < 50.0:
        reasons.append(
            f"Low image/tissue quality (score={qc.image_quality_score:.1f}, tissue={qc.tissue_suitability})."
        )
    if agreement is not None and agreement.disagreement_flagged:
        reasons.append(
            f"High AI fibrosis vs chromophore collagen disagreement ({agreement.disagreement_pp:.1f} pp)."
        )
    if tta_std is not None and tta_std > uncertain_std_threshold:
        reasons.append(f"Elevated TTA instability (mean std={tta_std:.4f} > {uncertain_std_threshold}).")
    if ens_std is not None and ens_std > uncertain_std_threshold:
        reasons.append(f"Elevated ensemble variance (mean std={ens_std:.4f} > {uncertain_std_threshold}).")
    if mean_ent > uncertain_entropy_threshold:
        reasons.append(f"Elevated predictive entropy ({mean_ent:.4f} > {uncertain_entropy_threshold}).")

    # Priority order for tier assignment
    if qc.image_quality_score < 50.0 or qc.tissue_suitability in {"LOW_TISSUE", "UNSUITABLE"}:
        tier = ReliabilityTier.LOW_QUALITY
        reject = True
    elif qc.rgb_ood_status == "UNUSUAL":
        tier = ReliabilityTier.OUT_OF_DISTRIBUTION
        reject = True
    elif len(reasons) > 0:
        tier = ReliabilityTier.UNCERTAIN
        reject = qc.calibration_status not in {"VERIFIED", "ANISOTROPIC_VERIFIED"}
    else:
        tier = ReliabilityTier.HIGH_CONFIDENCE_EXPLORATORY
        reject = False

    return ReliabilityAssessment(
        tier=tier,
        rejection_recommended=reject,
        uncertainty_score_0_to_1=round(unc_score, 4),
        mean_predictive_entropy=round(mean_ent, 4),
        mean_tta_std=round(tta_std, 4) if tta_std is not None else None,
        tta_mask_iou_stability=round(tta_iou, 4) if tta_iou is not None else None,
        ensemble_std_mean=round(ens_std, 4) if ens_std is not None else None,
        uncertainty_heatmap=heat,
        reasons=tuple(reasons),
        notes=(
            "Exploratory prediction reliability assessed; clinical reliability requires multi-centre external validation."
        ),
    )
