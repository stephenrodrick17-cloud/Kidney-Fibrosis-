"""Deterministic, measurement-specific release decisions for research outputs."""

from __future__ import annotations

import hmac
import math
import re
from dataclasses import asdict, dataclass
from enum import Enum
from numbers import Integral, Real
from typing import Any, TypeGuard

from ingestion.calibration import is_valid_mpp


_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


class MeasurementKind(str, Enum):
    FIBROSIS_WHOLE_IMAGE_PERCENT = "fibrosis_whole_image_percent"
    FIBROSIS_WHOLE_IMAGE_AREA_MM2 = "fibrosis_whole_image_area_mm2"
    FIBROSIS_TISSUE_PERCENT = "fibrosis_tissue_percent"
    FIBROSIS_TISSUE_AREA_MM2 = "fibrosis_tissue_area_mm2"
    FIBROSIS_CORTEX_PERCENT = "fibrosis_cortex_percent"
    FIBROSIS_CORTEX_AREA_MM2 = "fibrosis_cortex_area_mm2"
    FIBROSIS_INTERSTITIUM_PERCENT = "fibrosis_interstitium_percent"
    FIBROSIS_INTERSTITIUM_AREA_MM2 = "fibrosis_interstitium_area_mm2"
    COLLAGEN_WHOLE_IMAGE_PERCENT = "collagen_whole_image_percent"
    COLLAGEN_WHOLE_IMAGE_AREA_MM2 = "collagen_whole_image_area_mm2"
    COLLAGEN_TISSUE_PERCENT = "collagen_tissue_percent"
    COLLAGEN_TISSUE_AREA_MM2 = "collagen_tissue_area_mm2"
    COLLAGEN_CORTEX_PERCENT = "collagen_cortex_percent"
    COLLAGEN_CORTEX_AREA_MM2 = "collagen_cortex_area_mm2"
    COLLAGEN_INTERSTITIUM_PERCENT = "collagen_interstitium_percent"
    COLLAGEN_INTERSTITIUM_AREA_MM2 = "collagen_interstitium_area_mm2"


class DecisionStatus(str, Enum):
    REPORTED = "REPORTED"
    DOWNGRADED = "DOWNGRADED"
    SUPPRESSED = "SUPPRESSED"


class ReliabilityStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    QUALIFIED = "QUALIFIED"
    REJECTED = "REJECTED"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class CheckpointIntegrityEvidence:
    expected_sha256: str | None
    observed_sha256: str
    verified_by_loader: bool = False

    @property
    def verified(self) -> bool:
        if self.verified_by_loader is not True or not _is_sha256(self.observed_sha256):
            return False
        if self.expected_sha256 is None:
            return True
        if not _is_sha256(self.expected_sha256):
            return False
        return hmac.compare_digest(
            self.expected_sha256.lower(), self.observed_sha256.lower()
        )


@dataclass(frozen=True)
class MeasurementEvidence:
    input_sha256: str | None
    input_hash_verified: bool
    stain_type: str
    fibrosis_stain_compatible: bool
    collagen_stain_compatible: bool
    tissue_mask_available: bool
    eligible_tissue_pixels: int | None
    whole_image_pixels: int | None = None
    checkpoint: CheckpointIntegrityEvidence | None = None
    collagen_method_available: bool = False
    calibration_verified: bool = False
    mpp_x: float | None = None
    mpp_y: float | None = None
    calibration_source: str | None = None
    calibration_scope: str | None = None
    calibration_id: str | None = None
    selected_level: int | None = None
    level_downsample_x: float | None = None
    level_downsample_y: float | None = None
    cortex_mask_available: bool = False
    cortex_pixels: int | None = None
    interstitium_mask_available: bool = False
    interstitium_pixels: int | None = None
    fibrosis_reliability: ReliabilityStatus = ReliabilityStatus.UNAVAILABLE
    collagen_reliability: ReliabilityStatus = ReliabilityStatus.UNAVAILABLE
    fibrosis_reliability_policy_validated: bool = False
    collagen_reliability_policy_validated: bool = False


@dataclass(frozen=True)
class MeasurementDecision:
    measurement: MeasurementKind
    status: DecisionStatus
    value: float | None
    unit: str
    denominator: str
    reasons: tuple[str, ...]
    evidence: dict[str, Any]
    interpretation: str = "Research software release state; not clinical validation."
    candidate_value: float | None = None
    measurement_id: str = ""
    denominator_identity: str = ""
    prerequisites: tuple[str, ...] = ()
    failed_prerequisites: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()
    calibration_status: str = "UNAVAILABLE"
    image_reference: str | None = None
    model_reference: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["measurement"] = self.measurement.value
        result["status"] = self.status.value
        return result


@dataclass(frozen=True)
class _MetricPolicy:
    unit: str
    denominator: str
    source: str
    requires_physical_scale: bool = False


_POLICIES = {
    MeasurementKind.FIBROSIS_WHOLE_IMAGE_PERCENT: _MetricPolicy("%", "whole_image", "fibrosis"),
    MeasurementKind.FIBROSIS_WHOLE_IMAGE_AREA_MM2: _MetricPolicy(
        "mm2", "whole_image", "fibrosis", requires_physical_scale=True
    ),
    MeasurementKind.FIBROSIS_TISSUE_PERCENT: _MetricPolicy("%", "eligible_tissue", "fibrosis"),
    MeasurementKind.FIBROSIS_TISSUE_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_tissue", "fibrosis", requires_physical_scale=True
    ),
    MeasurementKind.FIBROSIS_CORTEX_PERCENT: _MetricPolicy(
        "%", "eligible_cortex", "fibrosis"
    ),
    MeasurementKind.FIBROSIS_CORTEX_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_cortex", "fibrosis", requires_physical_scale=True
    ),
    MeasurementKind.FIBROSIS_INTERSTITIUM_PERCENT: _MetricPolicy(
        "%", "eligible_interstitium", "fibrosis"
    ),
    MeasurementKind.FIBROSIS_INTERSTITIUM_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_interstitium", "fibrosis", requires_physical_scale=True
    ),
    MeasurementKind.COLLAGEN_WHOLE_IMAGE_PERCENT: _MetricPolicy("%", "whole_image", "collagen"),
    MeasurementKind.COLLAGEN_WHOLE_IMAGE_AREA_MM2: _MetricPolicy(
        "mm2", "whole_image", "collagen", requires_physical_scale=True
    ),
    MeasurementKind.COLLAGEN_TISSUE_PERCENT: _MetricPolicy("%", "eligible_tissue", "collagen"),
    MeasurementKind.COLLAGEN_TISSUE_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_tissue", "collagen", requires_physical_scale=True
    ),
    MeasurementKind.COLLAGEN_CORTEX_PERCENT: _MetricPolicy("%", "eligible_cortex", "collagen"),
    MeasurementKind.COLLAGEN_CORTEX_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_cortex", "collagen", requires_physical_scale=True
    ),
    MeasurementKind.COLLAGEN_INTERSTITIUM_PERCENT: _MetricPolicy("%", "eligible_interstitium", "collagen"),
    MeasurementKind.COLLAGEN_INTERSTITIUM_AREA_MM2: _MetricPolicy(
        "mm2", "eligible_interstitium", "collagen", requires_physical_scale=True
    ),
}


def _valid_positive_mpp(mpp: float | None) -> bool:
    if not isinstance(mpp, Real) or isinstance(mpp, bool) or not _is_finite_number(mpp):
        return False
    return is_valid_mpp(float(mpp))


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_RE.fullmatch(value) is not None


def _positive_pixel_count(value: int | None) -> int | None:
    if isinstance(value, Integral) and not isinstance(value, bool) and value > 0:
        return int(value)
    return None


def _is_positive_pixel_count(value: int | None) -> bool:
    return _positive_pixel_count(value) is not None


def _is_finite_number(value: object) -> TypeGuard[Real]:
    if not isinstance(value, Real) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


def _finite_float(value: object) -> float | None:
    if not _is_finite_number(value):
        return None
    return float(value)


def _valid_mpp_float(value: float | None) -> float | None:
    return float(value) if value is not None and _valid_positive_mpp(value) else None


def _selected_level_int(value: int | None) -> int | None:
    return (
        int(value)
        if value is not None and isinstance(value, Integral) and not isinstance(value, bool)
        else None
    )


def _evidence_summary(
    evidence: MeasurementEvidence,
    policy: _MetricPolicy,
    denominator_pixels: int | None,
) -> dict[str, Any]:
    checkpoint = (
        evidence.checkpoint
        if isinstance(evidence.checkpoint, CheckpointIntegrityEvidence)
        else None
    )
    return {
        "input_sha256": evidence.input_sha256 if _is_sha256(evidence.input_sha256) else None,
        "input_hash_verified": evidence.input_hash_verified is True,
        "checkpoint_expected_sha256": (
            checkpoint.expected_sha256 if checkpoint and _is_sha256(checkpoint.expected_sha256) else None
        ),
        "checkpoint_sha256": (
            checkpoint.observed_sha256 if checkpoint and _is_sha256(checkpoint.observed_sha256) else None
        ),
        "checkpoint_verified": checkpoint.verified if checkpoint else None,
        "stain_type": evidence.stain_type if isinstance(evidence.stain_type, str) else None,
        "denominator": policy.denominator,
        "denominator_pixels": _positive_pixel_count(denominator_pixels),
        "tissue_mask_available": evidence.tissue_mask_available is True,
        "calibration_verified": evidence.calibration_verified is True,
        "mpp_x": _valid_mpp_float(evidence.mpp_x),
        "mpp_y": _valid_mpp_float(evidence.mpp_y),
        "calibration_source": (
            evidence.calibration_source if isinstance(evidence.calibration_source, str) else None
        ),
        "calibration_scope": (
            evidence.calibration_scope if isinstance(evidence.calibration_scope, str) else None
        ),
        "calibration_id": evidence.calibration_id if isinstance(evidence.calibration_id, str) else None,
        "selected_level": _selected_level_int(evidence.selected_level),
        "level_downsample_x": _finite_float(evidence.level_downsample_x),
        "level_downsample_y": _finite_float(evidence.level_downsample_y),
        "reliability_status": (
            evidence.fibrosis_reliability.value
            if policy.source == "fibrosis" and isinstance(evidence.fibrosis_reliability, ReliabilityStatus)
            else (
                evidence.collagen_reliability.value
                if policy.source == "collagen" and isinstance(evidence.collagen_reliability, ReliabilityStatus)
                else None
            )
        ),
        "reliability_policy_validated": (
            evidence.fibrosis_reliability_policy_validated is True
            if policy.source == "fibrosis"
            else evidence.collagen_reliability_policy_validated is True
        ),
    }


def decide_measurement(
    measurement: MeasurementKind,
    value: float | None,
    evidence: MeasurementEvidence,
) -> MeasurementDecision:
    """Decide release state for one already-computed metric without changing other metrics."""
    policy = _POLICIES[measurement]
    reasons: list[str] = []
    failed_prerequisites: list[str] = []
    reason_codes: list[str] = []

    def fail(prerequisite: str, reason_code: str, reason: str) -> None:
        failed_prerequisites.append(prerequisite)
        reason_codes.append(reason_code)
        reasons.append(reason)

    if evidence.input_hash_verified is not True or not _is_sha256(evidence.input_sha256):
        fail("verified_input_hash", "INPUT_HASH_MISSING_OR_INVALID", "Verified input SHA-256 evidence is missing or invalid.")

    candidate_value = _finite_float(value)
    if candidate_value is None:
        fail("candidate_measurement", "CANDIDATE_MISSING_OR_INVALID", "Candidate measurement is missing or non-finite.")
    elif policy.unit == "%" and not 0.0 <= candidate_value <= 100.0:
        fail("candidate_measurement", "PERCENTAGE_OUT_OF_RANGE", "Percentage candidate is outside [0, 100].")
    elif policy.unit == "mm2" and candidate_value < 0.0:
        fail("candidate_measurement", "AREA_NEGATIVE", "Physical-area candidate is negative.")

    if evidence.tissue_mask_available is not True:
        fail("eligible_tissue_mask", "TISSUE_MASK_UNAVAILABLE", "Eligible-tissue mask is unavailable.")
    if not _is_positive_pixel_count(evidence.eligible_tissue_pixels):
        fail("eligible_tissue_denominator", "ELIGIBLE_TISSUE_DENOMINATOR_UNAVAILABLE", "Eligible-tissue denominator is missing or empty.")

    denominator_pixels = {
        "whole_image": _positive_pixel_count(evidence.whole_image_pixels),
        "eligible_tissue": _positive_pixel_count(evidence.eligible_tissue_pixels),
        "eligible_cortex": _positive_pixel_count(evidence.cortex_pixels),
        "eligible_interstitium": _positive_pixel_count(evidence.interstitium_pixels),
    }[policy.denominator]
    denominator_mask_available = {
        "whole_image": denominator_pixels is not None,
        "eligible_tissue": evidence.tissue_mask_available is True,
        "eligible_cortex": evidence.cortex_mask_available is True,
        "eligible_interstitium": evidence.interstitium_mask_available is True,
    }[policy.denominator]
    if not denominator_mask_available or denominator_pixels is None:
        code = {
            "whole_image": "WHOLE_IMAGE_DENOMINATOR_UNAVAILABLE",
            "eligible_tissue": "ELIGIBLE_TISSUE_DENOMINATOR_UNAVAILABLE",
            "eligible_cortex": "CORTEX_DENOMINATOR_UNAVAILABLE",
            "eligible_interstitium": "INTERSTITIUM_DENOMINATOR_UNAVAILABLE",
        }[policy.denominator]
        prerequisite = f"{policy.denominator}_denominator"
        reason = f"{policy.denominator.replace('_', ' ').capitalize()} denominator evidence is missing or empty."
        if prerequisite not in failed_prerequisites:
            fail(prerequisite, code, reason)

    if policy.source == "fibrosis":
        if evidence.fibrosis_stain_compatible is not True:
            fail("fibrosis_stain_compatibility", "FIBROSIS_STAIN_UNSUPPORTED", "Stain is not compatible with the fibrosis model.")
        if (
            not isinstance(evidence.checkpoint, CheckpointIntegrityEvidence)
            or not evidence.checkpoint.verified
        ):
            fail("frozen_model_integrity", "FROZEN_MODEL_INTEGRITY_UNVERIFIED", "Frozen-model checkpoint integrity is not verified.")
        reliability = evidence.fibrosis_reliability
        policy_validated = evidence.fibrosis_reliability_policy_validated
    else:
        if evidence.collagen_stain_compatible is not True:
            fail("collagen_stain_compatibility", "COLLAGEN_STAIN_UNSUPPORTED", "Stain is not compatible with collagen-associated quantification.")
        if evidence.collagen_method_available is not True:
            fail("collagen_method", "COLLAGEN_METHOD_UNAVAILABLE", "Collagen-associated quantification method is unavailable.")
        reliability = evidence.collagen_reliability
        policy_validated = evidence.collagen_reliability_policy_validated

    calibration_verified = (
        evidence.calibration_verified is True
        and _valid_positive_mpp(evidence.mpp_x)
        and _valid_positive_mpp(evidence.mpp_y)
        and isinstance(evidence.calibration_source, str)
        and bool(evidence.calibration_source.strip())
        and isinstance(evidence.calibration_scope, str)
        and bool(evidence.calibration_scope.strip())
    )
    if policy.requires_physical_scale and not calibration_verified:
        fail(
            "physical_calibration",
            "PHYSICAL_CALIBRATION_UNVERIFIED",
            "Verified physical calibration, valid x/y MPP, source, and scope are required.",
        )

    if not isinstance(reliability, ReliabilityStatus):
        fail("reliability_decision", "RELIABILITY_STATUS_INVALID", f"{policy.source.capitalize()} reliability status is invalid.")
    elif reliability == ReliabilityStatus.REJECTED:
        fail("reliability_decision", "RELIABILITY_REJECTED", f"{policy.source.capitalize()} reliability policy rejected this measurement.")

    if isinstance(reliability, ReliabilityStatus) and reliability == ReliabilityStatus.UNAVAILABLE:
        reason_codes.append("RELIABILITY_UNAVAILABLE")
    if policy_validated is not True:
        reason_codes.append("ACCEPTANCE_POLICY_UNVALIDATED")

    prerequisites = [
        "verified_input_hash",
        "eligible_tissue_mask",
        f"{policy.denominator}_denominator",
        "candidate_measurement",
        "reliability_decision",
    ]
    prerequisites.append("frozen_model_integrity" if policy.source == "fibrosis" else "collagen_method")
    prerequisites.append("fibrosis_stain_compatibility" if policy.source == "fibrosis" else "collagen_stain_compatibility")
    if policy.requires_physical_scale:
        prerequisites.append("physical_calibration")

    if failed_prerequisites or candidate_value is None:
        status = DecisionStatus.SUPPRESSED
        released_value = None
    else:
        if reliability != ReliabilityStatus.ACCEPTED:
            if reliability != ReliabilityStatus.UNAVAILABLE:
                reasons.append(f"{policy.source.capitalize()} reliability is {reliability.value}.")
        if policy_validated is not True:
            reasons.append("A validated acceptance policy is unavailable.")
        if reliability == ReliabilityStatus.ACCEPTED and policy_validated is True:
            status = DecisionStatus.REPORTED
            released_value = candidate_value
        else:
            status = DecisionStatus.DOWNGRADED
            released_value = candidate_value

    calibration_status = (
        "VERIFIED"
        if calibration_verified
        else ("INVALID" if evidence.calibration_verified is True else "UNAVAILABLE")
    )
    return MeasurementDecision(
        measurement=measurement,
        status=status,
        value=released_value,
        unit=policy.unit,
        denominator=policy.denominator,
        reasons=tuple(reasons),
        evidence=_evidence_summary(evidence, policy, denominator_pixels),
        candidate_value=released_value,
        measurement_id=measurement.value,
        denominator_identity=policy.denominator,
        prerequisites=tuple(prerequisites),
        failed_prerequisites=tuple(dict.fromkeys(failed_prerequisites)),
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        calibration_status=calibration_status,
        image_reference=evidence.input_sha256 if _is_sha256(evidence.input_sha256) else None,
        model_reference=(
            evidence.checkpoint.observed_sha256
            if policy.source == "fibrosis"
            and isinstance(evidence.checkpoint, CheckpointIntegrityEvidence)
            and _is_sha256(evidence.checkpoint.observed_sha256)
            else None
        ),
    )
