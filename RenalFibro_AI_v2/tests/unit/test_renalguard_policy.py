from __future__ import annotations

import json
from dataclasses import replace

import pytest

from renalguard.policy import (
    CheckpointIntegrityEvidence,
    DecisionStatus,
    MeasurementEvidence,
    MeasurementKind,
    ReliabilityStatus,
    decide_measurement,
)


_VALID_HASH = "a" * 64


def _evidence(**overrides) -> MeasurementEvidence:
    base = MeasurementEvidence(
        input_sha256=_VALID_HASH,
        input_hash_verified=True,
        stain_type="massons_trichrome",
        fibrosis_stain_compatible=True,
        collagen_stain_compatible=True,
        tissue_mask_available=True,
        eligible_tissue_pixels=100,
        whole_image_pixels=200,
        checkpoint=CheckpointIntegrityEvidence(_VALID_HASH, _VALID_HASH, verified_by_loader=True),
        collagen_method_available=True,
        calibration_verified=True,
        mpp_x=4.1,
        mpp_y=4.1,
        calibration_source="header_ome_xml",
        calibration_scope="wsi_level0_header",
        calibration_id="cal-01",
        selected_level=2,
        level_downsample_x=4.0,
        level_downsample_y=4.0,
        cortex_mask_available=True,
        cortex_pixels=50,
        interstitium_mask_available=True,
        interstitium_pixels=25,
        fibrosis_reliability=ReliabilityStatus.ACCEPTED,
        collagen_reliability=ReliabilityStatus.ACCEPTED,
        fibrosis_reliability_policy_validated=True,
        collagen_reliability_policy_validated=True,
    )
    return replace(base, **overrides)


def test_complete_evidence_reports_metric_with_digest_and_denominator() -> None:
    decision = decide_measurement(
        MeasurementKind.FIBROSIS_TISSUE_AREA_MM2,
        0.12,
        _evidence(),
    )

    assert decision.status is DecisionStatus.REPORTED
    assert decision.value == pytest.approx(0.12)
    assert decision.unit == "mm2"
    assert decision.evidence["checkpoint_verified"] is True
    assert decision.evidence["input_sha256"] == _VALID_HASH
    assert decision.evidence["calibration_scope"] == "wsi_level0_header"
    json.dumps(decision.to_dict(), sort_keys=True)


def test_missing_mpp_suppresses_area_but_not_tissue_percentage() -> None:
    evidence = _evidence(
        calibration_verified=False,
        mpp_x=None,
        mpp_y=None,
        calibration_source=None,
        calibration_scope=None,
    )

    area = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_AREA_MM2, 0.12, evidence)
    percent = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 12.0, evidence)

    assert area.status is DecisionStatus.SUPPRESSED
    assert area.value is None
    assert percent.status is DecisionStatus.REPORTED
    assert percent.value == pytest.approx(12.0)


def test_missing_cortex_suppresses_cortex_only() -> None:
    evidence = _evidence(cortex_mask_available=False, cortex_pixels=None)

    cortex = decide_measurement(MeasurementKind.FIBROSIS_CORTEX_PERCENT, 8.0, evidence)
    tissue = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 10.0, evidence)

    assert cortex.status is DecisionStatus.SUPPRESSED
    assert cortex.value is None
    assert tissue.status is DecisionStatus.REPORTED


def test_unsupported_collagen_stain_does_not_suppress_fibrosis() -> None:
    evidence = _evidence(collagen_stain_compatible=False)

    collagen = decide_measurement(MeasurementKind.COLLAGEN_TISSUE_PERCENT, 22.0, evidence)
    fibrosis = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 11.0, evidence)

    assert collagen.status is DecisionStatus.SUPPRESSED
    assert collagen.value is None
    assert fibrosis.status is DecisionStatus.REPORTED


def test_checkpoint_mismatch_suppresses_fibrosis_but_not_collagen() -> None:
    evidence = _evidence(
        checkpoint=CheckpointIntegrityEvidence(
            _VALID_HASH, "b" * 64, verified_by_loader=True
        ),
    )

    fibrosis = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 11.0, evidence)
    collagen = decide_measurement(MeasurementKind.COLLAGEN_TISSUE_PERCENT, 22.0, evidence)

    assert fibrosis.status is DecisionStatus.SUPPRESSED
    assert fibrosis.value is None
    assert collagen.status is DecisionStatus.REPORTED


def test_rejected_ai_reliability_does_not_suppress_collagen() -> None:
    evidence = _evidence(fibrosis_reliability=ReliabilityStatus.REJECTED)

    fibrosis = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 11.0, evidence)
    collagen = decide_measurement(MeasurementKind.COLLAGEN_TISSUE_PERCENT, 22.0, evidence)

    assert fibrosis.status is DecisionStatus.SUPPRESSED
    assert collagen.status is DecisionStatus.REPORTED


@pytest.mark.parametrize(
    ("overrides", "value"),
    [
        ({"input_hash_verified": False}, 12.0),
        ({"eligible_tissue_pixels": 0}, 12.0),
        ({}, float("nan")),
    ],
)
def test_missing_or_invalid_mandatory_evidence_suppresses(overrides, value) -> None:
    decision = decide_measurement(
        MeasurementKind.FIBROSIS_TISSUE_PERCENT,
        value,
        _evidence(**overrides),
    )

    assert decision.status is DecisionStatus.SUPPRESSED
    assert decision.value is None
    assert decision.reasons


def test_qualified_reliability_downgrades_without_hiding_value() -> None:
    decision = decide_measurement(
        MeasurementKind.FIBROSIS_TISSUE_PERCENT,
        12.0,
        _evidence(
            fibrosis_reliability=ReliabilityStatus.QUALIFIED,
            fibrosis_reliability_policy_validated=False,
        ),
    )

    assert decision.status is DecisionStatus.DOWNGRADED
    assert decision.value == pytest.approx(12.0)
    assert "A validated acceptance policy is unavailable." in decision.reasons


@pytest.mark.parametrize(
    ("measurement", "value", "denominator"),
    [
        (MeasurementKind.FIBROSIS_WHOLE_IMAGE_PERCENT, 6.0, "whole_image"),
        (MeasurementKind.COLLAGEN_CORTEX_PERCENT, 4.0, "eligible_cortex"),
        (MeasurementKind.FIBROSIS_INTERSTITIUM_AREA_MM2, 0.02, "eligible_interstitium"),
    ],
)
def test_extended_denominators_are_decided_independently(measurement, value, denominator) -> None:
    decision = decide_measurement(measurement, value, _evidence())

    assert decision.status is DecisionStatus.REPORTED
    assert decision.denominator_identity == denominator
    assert decision.measurement_id == measurement.value
    assert decision.candidate_value == pytest.approx(value)
    assert decision.failed_prerequisites == ()


def test_checkpoint_digest_requires_explicit_loader_verification() -> None:
    evidence = _evidence(
        checkpoint=CheckpointIntegrityEvidence(_VALID_HASH, _VALID_HASH),
    )

    decision = decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, 11.0, evidence)

    assert decision.status is DecisionStatus.SUPPRESSED
    assert "FROZEN_MODEL_INTEGRITY_UNVERIFIED" in decision.reason_codes


@pytest.mark.parametrize(
    ("measurement", "value", "evidence"),
    [
        (
            MeasurementKind.FIBROSIS_TISSUE_AREA_MM2,
            0.1,
            {"calibration_scope": ""},
        ),
        (
            MeasurementKind.FIBROSIS_TISSUE_AREA_MM2,
            0.1,
            {"mpp_x": 1e-10},
        ),
        (MeasurementKind.FIBROSIS_TISSUE_PERCENT, 101.0, {}),
        (MeasurementKind.COLLAGEN_TISSUE_AREA_MM2, -0.1, {}),
    ],
)
def test_invalid_scale_or_candidate_values_are_suppressed(measurement, value, evidence) -> None:
    decision = decide_measurement(measurement, value, _evidence(**evidence))

    assert decision.status is DecisionStatus.SUPPRESSED
    assert decision.value is None
