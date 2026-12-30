from __future__ import annotations

from typing import Any

from application.dashboard_presentation import measurement_display_rows, safe_report_payload
from application.v3_orchestrator import V3ExecutionMode, V3IntegratedResult
from renalguard.policy import MeasurementKind


def _decision_payload() -> dict[str, Any]:
    decisions = []
    for kind in MeasurementKind:
        status = "DOWNGRADED" if kind is MeasurementKind.COLLAGEN_TISSUE_PERCENT else "SUPPRESSED"
        value = 7.0 if status == "DOWNGRADED" else None
        decisions.append(
            {
                "measurement_id": kind.value,
                "measurement": kind.value,
                "status": status,
                "value": value,
                "candidate_value": value,
                "unit": "%",
                "denominator": "eligible_tissue",
                "denominator_identity": "eligible_tissue",
                "calibration_status": "UNAVAILABLE",
                "reason_codes": [],
                "reasons": [],
                "evidence": {},
            }
        )
    return {
        "enabled": True,
        "schema_version": "1.0",
        "decisions": decisions,
        "summary": {"REPORTED": 0, "DOWNGRADED": 1, "SUPPRESSED": len(decisions) - 1},
    }


def _denominator(name: str) -> dict[str, Any]:
    return {
        "denominator_name": name,
        "available": True,
        "denominator_pixels": 100,
        "denominator_area_mm2": 1.0,
        "fibrosis_positive_pixels": 12,
        "fibrosis_area_mm2": 0.12,
        "fibrosis_area_um2": 120000.0,
        "fibrosis_area_percent": {"value": 12.0, "unit": "%", "provenance": "AI_ESTIMATE"},
        "collagen_positive_pixels": 7,
        "collagen_area_mm2": 0.07,
        "collagen_area_um2": 70000.0,
        "collagen_area_percent": {"value": 7.0, "unit": "%", "provenance": "CLASSICAL_ESTIMATE"},
    }


def _result() -> V3IntegratedResult:
    renalguard = _decision_payload()
    denominators = {
        name: _denominator(name)
        for name in ("whole_image", "eligible_tissue", "eligible_cortex", "eligible_interstitium")
    }
    payload = {
        "renalguard": renalguard,
        "section_2_fibrosis_quantification": {
            "available": True,
            "fibrosis_positive_pixels_eligible_tissue": 12,
            "whole_image_fibrosis_pct": {"value": 12.0, "provenance": "AI_ESTIMATE"},
            "eligible_tissue_fibrosis_pct": {"value": 12.0, "provenance": "AI_ESTIMATE"},
            "fibrosis_area_um2": 120000.0,
            "fibrosis_area_mm2": 0.12,
            "denominators": denominators,
            "ai_vs_collagen_disagreement": {"available": True, "dice": 0.5},
        },
        "section_3_collagen_staining": {
            "available": True,
            "collagen_area_um2": 70000.0,
            "collagen_area_mm2": 0.07,
            "collagen_pct_whole_image": {"value": 7.0, "provenance": "CLASSICAL_ESTIMATE"},
            "collagen_pct_eligible_tissue": {"value": 7.0, "provenance": "CLASSICAL_ESTIMATE"},
        },
        "section_4_renal_compartment_analysis": {
            "compartments": {
                "cortex": denominators["eligible_cortex"],
                "interstitium": denominators["eligible_interstitium"],
            }
        },
        "section_7_reliability_and_provenance": {
            "measurement_decision": "REJECTED",
            "renalguard": renalguard,
            "reliability_components": {
                "tissue_denominator": {"value": {"fibrosis_positive_pixels": 12}}
            },
        },
    }
    return V3IntegratedResult(
        report_id="rg-report",
        case_id="rg-case",
        execution_mode=V3ExecutionMode.HISTOLOGY_ONLY,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        payload=payload,
    )


def test_v3_report_and_dashboard_release_metrics_independently() -> None:
    result = _result()

    safe_payload = safe_report_payload(result)
    row = next(
        row
        for row in measurement_display_rows(result)
        if row.denominator == "eligible_tissue"
    )

    assert safe_payload["section_2_fibrosis_quantification"]["eligible_tissue_fibrosis_pct"]["value"] is None
    assert safe_payload["section_3_collagen_staining"]["collagen_pct_eligible_tissue"]["value"] == 7.0
    assert row.fibrosis_percent is None
    assert row.collagen_percent == 7.0
    assert row.collagen_positive_pixels == 7
