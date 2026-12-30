"""Module F — TTA / Ensemble Uncertainty, OOD Screening & Automated Rejection Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

import numpy as np
import torch

from fibrosis_segmentation.baseline_loader import load_ensemble_unets, predict_probability_map
from measurement.engine import DenominatorMeasurement, MaskAgreementResult
from quality_control.qc_engine import QualityControlReport


class MeasurementDecisionStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    QUALIFIED = "QUALIFIED"
    REJECTED = "REJECTED"


class ReliabilityComponentStatus(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    UNAVAILABLE = "UNAVAILABLE"


class ReliabilityTier(str, Enum):
    HIGH_CONFIDENCE_EXPLORATORY = "HIGH_CONFIDENCE_EXPLORATORY"
    UNCERTAIN = "UNCERTAIN"
    LOW_QUALITY = "LOW_QUALITY"
    OUT_OF_DISTRIBUTION = "OUT_OF_DISTRIBUTION"
    REFUSED = "REFUSED"


@dataclass(frozen=True)
class ReliabilityComponent:
    status: ReliabilityComponentStatus
    value: Any = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "value": self.value,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ReliabilityAssessment:
    tier: ReliabilityTier
    rejection_recommended: bool
    uncertainty_score_0_to_1: float | None
    mean_predictive_entropy: float
    mean_tta_std: float | None
    tta_mask_iou_stability: float | None
    ensemble_std_mean: float | None
    uncertainty_heatmap: np.ndarray | None  # float32 (H, W)
    reasons: tuple[str, ...]
    notes: str
    decision_status: MeasurementDecisionStatus = MeasurementDecisionStatus.QUALIFIED
    components: dict[str, ReliabilityComponent] | None = None

    def to_summary_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["tier"] = self.tier.value
        payload["decision_status"] = self.decision_status.value
        payload["components"] = {
            name: component.to_dict() for name, component in (self.components or {}).items()
        }
        payload["uncertainty_score_status"] = "NOT_CALIBRATED"
        payload.pop("uncertainty_heatmap", None)
        return payload


def _binary_entropy(probs: np.ndarray) -> np.ndarray:
    p = np.clip(probs.astype(np.float64), 1e-6, 1.0 - 1e-6)
    ent = -(p * np.log2(p) + (1.0 - p) * np.log2(1.0 - p))
    return ent.astype(np.float32)


def _finite_bounded_stat(
    stats: dict[str, Any] | None,
    key: str,
    *,
    minimum: float = 0.0,
    maximum: float = 1.0,
) -> float | None:
    if stats is None or key not in stats:
        return None
    try:
        value = float(stats[key])
    except (TypeError, ValueError):
        return None
    if not np.isfinite(value) or not minimum <= value <= maximum:
        return None
    return value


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
    denominator_measurement: DenominatorMeasurement | None = None,
    tta_stats: dict[str, Any] | None = None,
    ensemble_stats: dict[str, Any] | None = None,
    uncertain_std_threshold: float = 0.08,
    uncertain_entropy_threshold: float = 0.30,
    mean_entropy_override: float | None = None,
    probability_produced: bool = False,
) -> ReliabilityAssessment:
    """Assess reliability components without presenting heuristic values as calibrated confidence.

    For bounded-memory streaming WSI runs where a full-resolution probability canvas is omitted,
    callers may supply `mean_entropy_override` and `probability_produced=True` so large slides
    are evaluated accurately instead of being falsely marked REFUSED. ACCEPTED is intentionally
    unavailable until a validation-calibrated acceptance policy is supported by evidence.
    """
    reasons: list[str] = []
    has_prob = (probability_map is not None) or (probability_produced and mean_entropy_override is not None)

    if probability_map is not None:
        try:
            candidate = np.asarray(probability_map, dtype=np.float64)
        except (TypeError, ValueError):
            candidate = np.asarray([])
        if candidate.size == 0 or candidate.ndim != 2:
            reasons.append("Fibrosis probability map must be a non-empty 2D array.")
            has_prob = False
        elif not np.isfinite(candidate).all() or np.any(candidate < 0.0) or np.any(candidate > 1.0):
            reasons.append("Fibrosis probability map contains non-finite values or probabilities outside [0, 1].")
            has_prob = False

    if probability_map is None and probability_produced:
        try:
            entropy_is_valid = (
                mean_entropy_override is not None
                and np.isfinite(float(mean_entropy_override))
                and 0.0 <= float(mean_entropy_override) <= 1.0
            )
        except (TypeError, ValueError):
            entropy_is_valid = False
        if not entropy_is_valid:
            reasons.append("Streaming prediction entropy must be finite and within [0, 1].")
            has_prob = False

    if qc.processing_eligibility.value == "REFUSED" or not has_prob:
        reasons.extend(qc.refusal_reasons)
        if not has_prob and not reasons:
            reasons.append("No fibrosis probability map was produced.")
        return ReliabilityAssessment(
            tier=ReliabilityTier.REFUSED,
            rejection_recommended=True,
            uncertainty_score_0_to_1=None,
            mean_predictive_entropy=1.0,
            mean_tta_std=None,
            tta_mask_iou_stability=None,
            ensemble_std_mean=None,
            uncertainty_heatmap=None,
            reasons=tuple(reasons),
            notes="Prediction REFUSED at pre-inference / eligibility gate.",
            decision_status=MeasurementDecisionStatus.REJECTED,
            components={
                "image_eligibility": ReliabilityComponent(
                    ReliabilityComponentStatus.FAIL,
                    qc.processing_eligibility.value,
                    "Input eligibility or prediction availability failed.",
                ),
                "acceptance_policy": ReliabilityComponent(
                    ReliabilityComponentStatus.UNAVAILABLE,
                    None,
                    "No validation-calibrated acceptance policy is available.",
                ),
                "model_training_scale": ReliabilityComponent(
                    ReliabilityComponentStatus.UNAVAILABLE,
                    None,
                    "Training inputs and checkpoint metadata do not establish physical MPP; the configured "
                    "4.1 µm/px target and the separate 0.50 µm/px documentation claim are not verified "
                    "training-scale evidence.",
                ),
            },
        )

    if probability_map is not None:
        ent_map: np.ndarray | None = _binary_entropy(np.asarray(probability_map))
        mean_ent = float(ent_map.mean())
        heat: np.ndarray | None = ent_map.copy()
    else:
        ent_map = None
        mean_ent = float(np.clip(float(mean_entropy_override), 0.0, 1.0))
        heat = None

    tta_std = _finite_bounded_stat(tta_stats, "mean_std")
    tta_iou = _finite_bounded_stat(tta_stats, "mask_iou_stability")
    ens_std = _finite_bounded_stat(ensemble_stats, "mean_std")
    if tta_stats is not None and "mean_std" in tta_stats and tta_std is None:
        reasons.append("TTA mean standard deviation is invalid or outside [0, 1].")
    if tta_stats is not None and "mask_iou_stability" in tta_stats and tta_iou is None:
        reasons.append("TTA mask-IoU stability is invalid or outside [0, 1].")
    if ensemble_stats is not None and "mean_std" in ensemble_stats and ens_std is None:
        reasons.append("Ensemble mean standard deviation is invalid or outside [0, 1].")

    if ent_map is not None:
        if tta_stats is not None and "std_map" in tta_stats:
            try:
                std_map = np.asarray(tta_stats["std_map"], dtype=np.float32)
            except (TypeError, ValueError):
                std_map = np.asarray([])
            if (
                std_map.shape == ent_map.shape
                and np.isfinite(std_map).all()
                and np.all((std_map >= 0.0) & (std_map <= 1.0))
            ):
                heat = np.clip(0.5 * ent_map + 0.5 * (std_map / 0.25), 0.0, 1.0).astype(np.float32)
            else:
                reasons.append("TTA standard-deviation map is invalid or does not match the probability map.")
        elif ensemble_stats is not None and "std_map" in ensemble_stats:
            try:
                std_map = np.asarray(ensemble_stats["std_map"], dtype=np.float32)
            except (TypeError, ValueError):
                std_map = np.asarray([])
            if (
                std_map.shape == ent_map.shape
                and np.isfinite(std_map).all()
                and np.all((std_map >= 0.0) & (std_map <= 1.0))
            ):
                heat = np.clip(0.5 * ent_map + 0.5 * (std_map / 0.25), 0.0, 1.0).astype(np.float32)
            else:
                reasons.append("Ensemble standard-deviation map is invalid or does not match the probability map.")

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

    for warning in qc.artefact_warnings:
        reasons.append(f"Image QC warning: {warning}")

    if denominator_measurement is None:
        denominator_component = ReliabilityComponent(
            ReliabilityComponentStatus.UNAVAILABLE,
            None,
            "Eligible-tissue denominator integrity was not supplied to reliability assessment.",
        )
    else:
        denominator_px = denominator_measurement.denominator_pixels
        fibrosis_px = denominator_measurement.fibrosis_positive_pixels
        denominator_ok = (
            denominator_measurement.available
            and denominator_px is not None
            and denominator_px > 0
            and (fibrosis_px is None or 0 <= fibrosis_px <= denominator_px)
        )
        denominator_component = ReliabilityComponent(
            ReliabilityComponentStatus.PASS if denominator_ok else ReliabilityComponentStatus.FAIL,
            {
                "available": denominator_measurement.available,
                "denominator_pixels": denominator_px,
                "fibrosis_positive_pixels": fibrosis_px,
            },
            None if denominator_ok else "Eligible-tissue denominator is empty, unavailable, or inconsistent.",
        )

    low_quality = qc.image_quality_score < 50.0 or qc.tissue_suitability in {"LOW_TISSUE", "UNSUITABLE"}
    out_of_distribution = qc.rgb_ood_status == "UNUSUAL"
    calibration_ok = qc.calibration_status in {"VERIFIED", "ANISOTROPIC_VERIFIED"}
    scratch_mode = qc.processing_eligibility.value == "SCRATCH_VISUALIZATION"

    if low_quality:
        tier = ReliabilityTier.LOW_QUALITY
    elif out_of_distribution:
        tier = ReliabilityTier.OUT_OF_DISTRIBUTION
    elif len(reasons) > 0:
        tier = ReliabilityTier.UNCERTAIN
    else:
        tier = ReliabilityTier.HIGH_CONFIDENCE_EXPLORATORY

    rejection_reasons: list[str] = []
    if low_quality:
        rejection_reasons.append("Input quality or tissue eligibility failed.")
    if out_of_distribution:
        rejection_reasons.append("RGB distribution is outside the configured training-reference range.")
    if not calibration_ok and not scratch_mode:
        rejection_reasons.append("Physical scale is not verified for calibrated measurement.")
    if denominator_component.status == ReliabilityComponentStatus.FAIL:
        rejection_reasons.append(denominator_component.reason or "Eligible-tissue denominator integrity failed.")

    decision_status = (
        MeasurementDecisionStatus.REJECTED
        if rejection_reasons
        else MeasurementDecisionStatus.QUALIFIED
    )
    reasons.extend(rejection_reasons)
    if decision_status == MeasurementDecisionStatus.QUALIFIED:
        reasons.append(
            "QUALIFIED only: no validation-calibrated acceptance policy exists; this is not clinical confidence."
        )

    image_status = (
        ReliabilityComponentStatus.FAIL
        if low_quality
        else ReliabilityComponentStatus.WARNING
        if qc.artefact_warnings
        else ReliabilityComponentStatus.PASS
    )
    scale_status = (
        ReliabilityComponentStatus.PASS
        if calibration_ok
        else ReliabilityComponentStatus.WARNING
        if scratch_mode
        else ReliabilityComponentStatus.FAIL
    )
    ood_status = {
        "IN_RANGE": ReliabilityComponentStatus.PASS,
        "UNUSUAL": ReliabilityComponentStatus.FAIL,
        "UNAVAILABLE": ReliabilityComponentStatus.UNAVAILABLE,
    }.get(qc.rgb_ood_status, ReliabilityComponentStatus.UNAVAILABLE)
    uncertainty_observed = {
        "mean_predictive_entropy": round(mean_ent, 6),
        "mean_tta_std": round(tta_std, 6) if tta_std is not None else None,
        "tta_mask_iou_stability": round(tta_iou, 6) if tta_iou is not None else None,
        "ensemble_std_mean": round(ens_std, 6) if ens_std is not None else None,
    }
    agreement_value = agreement.to_dict() if agreement is not None else None
    agreement_status = (
        ReliabilityComponentStatus.UNAVAILABLE
        if agreement is None or not agreement.available
        else ReliabilityComponentStatus.WARNING
        if agreement.disagreement_flagged
        else ReliabilityComponentStatus.PASS
    )
    components = {
        "image_eligibility": ReliabilityComponent(
            image_status,
            {
                "processing_eligibility": qc.processing_eligibility.value,
                "tissue_suitability": qc.tissue_suitability,
                "tissue_fraction": qc.tissue_fraction,
                "quality_warnings": list(qc.artefact_warnings),
            },
            "Image eligibility is governed by configured QC checks; thresholds are not clinical criteria.",
        ),
        "physical_scale": ReliabilityComponent(
            scale_status,
            {
                "calibration_status": qc.calibration_status,
                "mpp_x": qc.mpp_x,
                "mpp_y": qc.mpp_y,
                "mpp_scope": qc.mpp_scope,
            },
            None if calibration_ok else "Physical area is unavailable unless calibration is verified.",
        ),
        "tissue_denominator": denominator_component,
        "out_of_distribution": ReliabilityComponent(
            ood_status,
            {"status": qc.rgb_ood_status, "z_scores": qc.rgb_ood_z_scores},
            "OOD screening is a configured screening heuristic, not a validated error probability."
            if qc.rgb_ood_status != "IN_RANGE"
            else None,
        ),
        "segmentation_uncertainty": ReliabilityComponent(
            ReliabilityComponentStatus.WARNING,
            uncertainty_observed,
            "Entropy/TTA/ensemble values are uncalibrated indicators; existing cutoffs are exploratory only.",
        ),
        "measurement_stability": ReliabilityComponent(
            ReliabilityComponentStatus.WARNING
            if tta_iou is not None
            else ReliabilityComponentStatus.UNAVAILABLE,
            {"tta_mask_iou_stability": uncertainty_observed["tta_mask_iou_stability"]},
            "No validation-calibrated perturbation-stability acceptance limit is configured.",
        ),
        "cross_method_agreement": ReliabilityComponent(
            agreement_status,
            agreement_value,
            "AI fibrosis and classical stain-area agreement is a diagnostic indicator, not a validated accuracy measure."
            if agreement_status != ReliabilityComponentStatus.UNAVAILABLE
            else "Cross-method agreement was not available.",
        ),
        "acceptance_policy": ReliabilityComponent(
            ReliabilityComponentStatus.UNAVAILABLE,
            None,
            "ACCEPTED is disabled until acceptance thresholds are calibrated on training/validation data and independently verified.",
        ),
        "model_training_scale": ReliabilityComponent(
            ReliabilityComponentStatus.UNAVAILABLE,
            None,
            "Training inputs and checkpoint metadata do not establish physical MPP; the configured "
            "4.1 µm/px target and the separate 0.50 µm/px documentation claim are not verified training-scale evidence.",
        ),
    }

    return ReliabilityAssessment(
        tier=tier,
        rejection_recommended=decision_status == MeasurementDecisionStatus.REJECTED,
        uncertainty_score_0_to_1=None,
        mean_predictive_entropy=round(mean_ent, 4),
        mean_tta_std=round(tta_std, 4) if tta_std is not None else None,
        tta_mask_iou_stability=round(tta_iou, 4) if tta_iou is not None else None,
        ensemble_std_mean=round(ens_std, 4) if ens_std is not None else None,
        uncertainty_heatmap=heat,
        reasons=tuple(reasons),
        notes=(
            "No result is ACCEPTED by this uncalibrated policy. Qualified output is research-only; clinical reliability "
            "requires validation-calibrated thresholds and multi-centre external validation."
        ),
        decision_status=decision_status,
        components=components,
    )
