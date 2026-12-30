"""Adapters between pipeline evidence and RenalGuard measurement decisions."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from measurement.engine import (
    DenominatorMeasurement,
    MaskAgreementResult,
    QuantitativeMeasurementReport,
)
from provenance import TrackedValue, ValueProvenance

from .policy import (
    CheckpointIntegrityEvidence,
    DecisionStatus,
    MeasurementDecision,
    MeasurementEvidence,
    MeasurementKind,
    ReliabilityStatus,
    decide_measurement,
)


_KINDS: dict[tuple[str, str, str], MeasurementKind] = {
    ("fibrosis", "whole_image", "percent"): MeasurementKind.FIBROSIS_WHOLE_IMAGE_PERCENT,
    ("fibrosis", "whole_image", "area"): MeasurementKind.FIBROSIS_WHOLE_IMAGE_AREA_MM2,
    ("fibrosis", "eligible_tissue", "percent"): MeasurementKind.FIBROSIS_TISSUE_PERCENT,
    ("fibrosis", "eligible_tissue", "area"): MeasurementKind.FIBROSIS_TISSUE_AREA_MM2,
    ("fibrosis", "eligible_cortex", "percent"): MeasurementKind.FIBROSIS_CORTEX_PERCENT,
    ("fibrosis", "eligible_cortex", "area"): MeasurementKind.FIBROSIS_CORTEX_AREA_MM2,
    ("fibrosis", "eligible_interstitium", "percent"): MeasurementKind.FIBROSIS_INTERSTITIUM_PERCENT,
    ("fibrosis", "eligible_interstitium", "area"): MeasurementKind.FIBROSIS_INTERSTITIUM_AREA_MM2,
    ("collagen", "whole_image", "percent"): MeasurementKind.COLLAGEN_WHOLE_IMAGE_PERCENT,
    ("collagen", "whole_image", "area"): MeasurementKind.COLLAGEN_WHOLE_IMAGE_AREA_MM2,
    ("collagen", "eligible_tissue", "percent"): MeasurementKind.COLLAGEN_TISSUE_PERCENT,
    ("collagen", "eligible_tissue", "area"): MeasurementKind.COLLAGEN_TISSUE_AREA_MM2,
    ("collagen", "eligible_cortex", "percent"): MeasurementKind.COLLAGEN_CORTEX_PERCENT,
    ("collagen", "eligible_cortex", "area"): MeasurementKind.COLLAGEN_CORTEX_AREA_MM2,
    ("collagen", "eligible_interstitium", "percent"): MeasurementKind.COLLAGEN_INTERSTITIUM_PERCENT,
    ("collagen", "eligible_interstitium", "area"): MeasurementKind.COLLAGEN_INTERSTITIUM_AREA_MM2,
}

_DENOMINATORS = ("whole_image", "eligible_tissue", "eligible_cortex", "eligible_interstitium")
_MISSING = object()


def _reliability_status(value: object) -> ReliabilityStatus:
    if isinstance(value, ReliabilityStatus):
        return value
    status = getattr(value, "value", value)
    try:
        return ReliabilityStatus(str(status))
    except ValueError:
        return ReliabilityStatus.UNAVAILABLE


def _denominator_measurement(
    report: QuantitativeMeasurementReport | None,
    denominator: str,
) -> DenominatorMeasurement | None:
    if report is None:
        return None
    return report.denominators.get(denominator) or report.additional_compartments.get(denominator)


def build_measurement_evidence(
    *,
    measurements: QuantitativeMeasurementReport | None,
    ingestion: dict[str, Any],
    quality_control: dict[str, Any],
    compartments: dict[str, Any],
    fibrosis: dict[str, Any],
    collagen: dict[str, Any],
    reliability_status: object,
    tissue_mask_available: bool,
) -> MeasurementEvidence:
    """Map only pipeline-produced values and explicit provenance into policy evidence."""
    whole_image = _denominator_measurement(measurements, "whole_image")
    eligible_tissue = _denominator_measurement(measurements, "eligible_tissue")
    cortex = _denominator_measurement(measurements, "eligible_cortex")
    interstitium = _denominator_measurement(measurements, "eligible_interstitium")
    image_hash = ingestion.get("input_sha256")
    image_hash_verified = isinstance(image_hash, str) and len(image_hash) == 64 and all(
        character in "0123456789abcdefABCDEF" for character in image_hash
    )
    checkpoint_hash = fibrosis.get("checkpoint_sha256")
    checkpoint_verified = fibrosis.get("integrity_verified") is True
    checkpoint = (
        CheckpointIntegrityEvidence(
            expected_sha256=(
                fibrosis.get("expected_checkpoint_sha256")
                if isinstance(fibrosis.get("expected_checkpoint_sha256"), str)
                else None
            ),
            observed_sha256=checkpoint_hash,
            verified_by_loader=True,
        )
        if checkpoint_verified and isinstance(checkpoint_hash, str)
        else None
    )

    calibration_verified = bool(measurements and measurements.calibration_verified)
    qc_stain_compatible = quality_control.get("stain_compatibility_status") == "COMPATIBLE"
    fibrosis_stain_compatible = qc_stain_compatible and fibrosis.get("status") == "COMPLETED"
    collagen_method_available = collagen.get("status") == "COMPLETED"
    collagen_stain_compatible = (
        bool(quality_control.get("collagen_quantification_allowed"))
        and collagen_method_available
    )

    return MeasurementEvidence(
        input_sha256=image_hash if isinstance(image_hash, str) else None,
        input_hash_verified=image_hash_verified,
        stain_type=str(quality_control.get("stain_type") or "unknown"),
        fibrosis_stain_compatible=fibrosis_stain_compatible,
        collagen_stain_compatible=collagen_stain_compatible,
        tissue_mask_available=tissue_mask_available,
        eligible_tissue_pixels=(
            eligible_tissue.denominator_pixels if eligible_tissue is not None else None
        ),
        whole_image_pixels=whole_image.denominator_pixels if whole_image is not None else None,
        checkpoint=checkpoint,
        collagen_method_available=collagen_method_available,
        calibration_verified=calibration_verified,
        mpp_x=measurements.mpp_x if measurements else None,
        mpp_y=measurements.mpp_y if measurements else None,
        calibration_source=measurements.calibration_source if measurements else None,
        calibration_scope=measurements.mpp_scope if measurements else None,
        calibration_id=measurements.calibration_id if measurements else None,
        selected_level=measurements.selected_level if measurements else None,
        level_downsample_x=measurements.level_downsample_x if measurements else None,
        level_downsample_y=measurements.level_downsample_y if measurements else None,
        cortex_mask_available=bool(compartments.get("eligible_cortex_available")),
        cortex_pixels=cortex.denominator_pixels if cortex is not None else None,
        interstitium_mask_available=bool(compartments.get("eligible_interstitium_available")),
        interstitium_pixels=interstitium.denominator_pixels if interstitium is not None else None,
        fibrosis_reliability=_reliability_status(reliability_status),
        collagen_reliability=ReliabilityStatus.UNAVAILABLE,
        fibrosis_reliability_policy_validated=False,
        collagen_reliability_policy_validated=False,
    )


def evaluate_pipeline_measurements(
    measurements: QuantitativeMeasurementReport | None,
    evidence: MeasurementEvidence,
) -> tuple[MeasurementDecision, ...]:
    decisions: list[MeasurementDecision] = []
    for denominator in _DENOMINATORS:
        source_measurement = _denominator_measurement(measurements, denominator)
        for source in ("fibrosis", "collagen"):
            for value_kind in ("percent", "area"):
                kind = _KINDS[(source, denominator, value_kind)]
                if source_measurement is None:
                    candidate = None
                elif value_kind == "percent":
                    candidate = getattr(source_measurement, f"{source}_area_percent").value
                else:
                    candidate = getattr(source_measurement, f"{source}_area_mm2")
                decisions.append(decide_measurement(kind, candidate, evidence))
    return tuple(decisions)


def decision_payload(decisions: tuple[MeasurementDecision, ...]) -> dict[str, Any]:
    counts = {status.value: 0 for status in DecisionStatus}
    for decision in decisions:
        counts[decision.status.value] += 1
    return {
        "enabled": True,
        "schema_version": "1.0",
        "disclaimer": "Research measurement release control; not clinical validation.",
        "decisions": [decision.to_dict() for decision in decisions],
        "summary": counts,
    }


def _decision_lookup(
    decisions: tuple[MeasurementDecision, ...] | list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for decision in decisions:
        if isinstance(decision, MeasurementDecision):
            result[decision.measurement_id] = decision.to_dict()
        elif isinstance(decision, dict) and isinstance(decision.get("measurement_id"), str):
            result[decision["measurement_id"]] = decision
    return result


def _is_suppressed(decisions: dict[str, dict[str, Any]], kind: MeasurementKind) -> bool:
    decision = decisions.get(kind.value)
    return decision is None or decision.get("status") == DecisionStatus.SUPPRESSED.value


def _withheld_value(value: TrackedValue, decision: dict[str, Any] | None) -> TrackedValue:
    reasons = decision.get("reasons", []) if decision else ["RenalGuard decision is unavailable."]
    return replace(
        value,
        value=None,
        provenance=ValueProvenance.UNAVAILABLE,
        source="renalguard",
        notes=" ".join(str(reason) for reason in reasons),
    )


def _sanitize_denominator(
    value: DenominatorMeasurement,
    decisions: dict[str, dict[str, Any]],
) -> DenominatorMeasurement:
    name = value.denominator_name
    fib_percent_kind = _KINDS[("fibrosis", name, "percent")]
    fib_area_kind = _KINDS[("fibrosis", name, "area")]
    col_percent_kind = _KINDS[("collagen", name, "percent")]
    col_area_kind = _KINDS[("collagen", name, "area")]
    fib_percent_decision = decisions.get(fib_percent_kind.value)
    fib_area_decision = decisions.get(fib_area_kind.value)
    col_percent_decision = decisions.get(col_percent_kind.value)
    col_area_decision = decisions.get(col_area_kind.value)

    fib_percent_suppressed = _is_suppressed(decisions, fib_percent_kind)
    fib_area_suppressed = _is_suppressed(decisions, fib_area_kind)
    col_percent_suppressed = _is_suppressed(decisions, col_percent_kind)
    col_area_suppressed = _is_suppressed(decisions, col_area_kind)
    return replace(
        value,
        fibrosis_positive_pixels=(
            None if fib_percent_suppressed else value.fibrosis_positive_pixels
        ),
        fibrosis_area_mm2=(
            None if fib_area_suppressed or fib_percent_suppressed else value.fibrosis_area_mm2
        ),
        fibrosis_area_um2=(
            None if fib_area_suppressed or fib_percent_suppressed else value.fibrosis_area_um2
        ),
        fibrosis_area_uncertainty_mm2=(
            None
            if fib_area_suppressed or fib_percent_suppressed
            else value.fibrosis_area_uncertainty_mm2
        ),
        fibrosis_area_percent=(
            _withheld_value(value.fibrosis_area_percent, fib_percent_decision)
            if fib_percent_suppressed
            else value.fibrosis_area_percent
        ),
        collagen_positive_pixels=(
            None if col_percent_suppressed else value.collagen_positive_pixels
        ),
        collagen_area_mm2=(
            None if col_area_suppressed or col_percent_suppressed else value.collagen_area_mm2
        ),
        collagen_area_um2=(
            None if col_area_suppressed or col_percent_suppressed else value.collagen_area_um2
        ),
        collagen_area_uncertainty_mm2=(
            None
            if col_area_suppressed or col_percent_suppressed
            else value.collagen_area_uncertainty_mm2
        ),
        collagen_area_percent=(
            _withheld_value(value.collagen_area_percent, col_percent_decision)
            if col_percent_suppressed
            else value.collagen_area_percent
        ),
    )


def sanitize_measurement_report(
    report: QuantitativeMeasurementReport | None,
    decisions: tuple[MeasurementDecision, ...],
) -> QuantitativeMeasurementReport | None:
    if report is None:
        return None
    lookup = _decision_lookup(decisions)
    denominators = {
        name: _sanitize_denominator(value, lookup)
        for name, value in report.denominators.items()
    }
    additional = {
        name: _sanitize_denominator(value, lookup)
        for name, value in report.additional_compartments.items()
        if name in _DENOMINATORS
    }
    tissue_fibrosis_suppressed = _is_suppressed(
        lookup, MeasurementKind.FIBROSIS_TISSUE_PERCENT
    )
    tissue_collagen_suppressed = _is_suppressed(
        lookup, MeasurementKind.COLLAGEN_TISSUE_PERCENT
    )
    agreement = report.fibrosis_vs_collagen_agreement
    if tissue_fibrosis_suppressed or tissue_collagen_suppressed:
        agreement = MaskAgreementResult(
            available=False,
            dice=None,
            iou=None,
            disagreement_pp=None,
            fibrosis_only_fraction_of_tissue=None,
            collagen_only_fraction_of_tissue=None,
            disagreement_flagged=False,
            notes="Withheld because a required RenalGuard tissue measurement was suppressed.",
        )
    return replace(
        report,
        denominators=denominators,
        additional_compartments=additional,
        fibrosis_vs_collagen_agreement=agreement,
    )


def sanitize_renalguard_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Defensively remove suppressed candidate values from pipeline/report payloads."""
    import copy

    safe_payload = copy.deepcopy(payload)
    renalguard = safe_payload.get("renalguard")
    if not isinstance(renalguard, dict) or renalguard.get("enabled") is not True:
        return safe_payload
    raw_decisions = renalguard.get("decisions")
    if not isinstance(raw_decisions, list):
        raise ValueError("Enabled RenalGuard payload is missing its decision records.")
    decisions = _decision_lookup(raw_decisions)
    if len(decisions) != len(raw_decisions):
        raise ValueError("Enabled RenalGuard payload contains malformed or duplicate decisions.")
    expected_ids = {kind.value for kind in _KINDS.values()}
    if set(decisions) != expected_ids:
        raise ValueError("Enabled RenalGuard payload must contain one decision for every supported metric.")
    for decision in decisions.values():
        if decision.get("status") not in {status.value for status in DecisionStatus}:
            raise ValueError("Enabled RenalGuard payload contains an unsupported decision state.")
        if decision["status"] == DecisionStatus.SUPPRESSED.value:
            decision["value"] = None
            decision["candidate_value"] = None

    measurements = safe_payload.get("measurements")
    if isinstance(measurements, dict):
        for collection_name in ("denominators", "additional_compartments"):
            collection = measurements.get(collection_name)
            if not isinstance(collection, dict):
                continue
            for name, denominator in collection.items():
                if name not in _DENOMINATORS or not isinstance(denominator, dict):
                    continue
                for source in ("fibrosis", "collagen"):
                    percent_kind = _KINDS[(source, name, "percent")]
                    area_kind = _KINDS[(source, name, "area")]
                    if _is_suppressed(decisions, percent_kind):
                        denominator[f"{source}_positive_pixels"] = None
                        current = denominator.get(f"{source}_area_percent")
                        provenance = (
                            current.get("original_provenance")
                            if isinstance(current, dict) and current.get("original_provenance")
                            else
                            current.get("provenance", "UNAVAILABLE")
                            if isinstance(current, dict)
                            else "UNAVAILABLE"
                        )
                        denominator[f"{source}_area_percent"] = {
                            "value": None,
                            "unit": "%",
                            "provenance": ValueProvenance.UNAVAILABLE.value,
                            "source": "renalguard",
                            "notes": " ".join(
                                str(reason)
                                for reason in decisions.get(percent_kind.value, {}).get("reasons", [])
                            ),
                            "original_provenance": provenance,
                        }
                    if _is_suppressed(decisions, area_kind) or _is_suppressed(decisions, percent_kind):
                        for suffix in ("area_mm2", "area_um2", "area_uncertainty_mm2"):
                            key = f"{source}_{suffix}"
                            if key in denominator:
                                denominator[key] = None

    fibrosis_suppressed = _is_suppressed(decisions, MeasurementKind.FIBROSIS_TISSUE_PERCENT)
    collagen_suppressed = _is_suppressed(decisions, MeasurementKind.COLLAGEN_TISSUE_PERCENT)
    if fibrosis_suppressed:
        fibrosis = safe_payload.get("fibrosis")
        if isinstance(fibrosis, dict):
            for key in ("mean_probability", "mean_confidence"):
                if key in fibrosis:
                    fibrosis[key] = None
        resolution = safe_payload.get("resolution_metadata")
        manifest = resolution.get("tile_manifest") if isinstance(resolution, dict) else None
        if isinstance(manifest, list):
            for tile in manifest:
                if isinstance(tile, dict):
                    tile.pop("fibrosis_pixels", None)
        reliability = safe_payload.get("reliability")
        components = reliability.get("components") if isinstance(reliability, dict) else None
        tissue_denominator = components.get("tissue_denominator") if isinstance(components, dict) else None
        component_value = tissue_denominator.get("value") if isinstance(tissue_denominator, dict) else None
        if isinstance(component_value, dict):
            component_value["fibrosis_positive_pixels"] = None
    if collagen_suppressed:
        collagen = safe_payload.get("collagen")
        if isinstance(collagen, dict):
            for key, value in tuple(collagen.items()):
                if any(token in key for token in ("fraction", "area", "od", "histogram", "pixel")):
                    collagen[key] = None
        resolution = safe_payload.get("resolution_metadata")
        manifest = resolution.get("tile_manifest") if isinstance(resolution, dict) else None
        if isinstance(manifest, list):
            for tile in manifest:
                if isinstance(tile, dict):
                    tile.pop("collagen_pixels", None)

    report_comparison = safe_payload.get("report_comparison")
    if (fibrosis_suppressed or collagen_suppressed) and isinstance(report_comparison, dict):
        for row in report_comparison.get("rows") or []:
            if isinstance(row, dict):
                row["image_derived_value"] = None
    return safe_payload
