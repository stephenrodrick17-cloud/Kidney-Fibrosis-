from __future__ import annotations

from typing import Any

from renalguard.policy import MeasurementKind
from reporting.safety import redact_rejected_pipeline_payload


def _decisions() -> list[dict[str, Any]]:
    result = []
    for kind in MeasurementKind:
        released = kind is MeasurementKind.COLLAGEN_TISSUE_PERCENT
        result.append(
            {
                "measurement_id": kind.value,
                "measurement": kind.value,
                "status": "DOWNGRADED" if released else "SUPPRESSED",
                "value": 7.0 if released else 91.0,
                "candidate_value": 7.0 if released else 91.0,
                "unit": "%",
                "denominator_identity": "eligible_tissue",
                "calibration_status": "UNAVAILABLE",
                "reason_codes": [],
                "reasons": [],
                "evidence": {},
            }
        )
    return result


def test_suppressed_metric_is_redacted_without_erasing_independent_collagen() -> None:
    payload = {
        "renalguard": {"enabled": True, "decisions": _decisions()},
        "reliability": {
            "decision_status": "REJECTED",
            "components": {
                "tissue_denominator": {
                    "value": {"fibrosis_positive_pixels": 12}
                }
            },
        },
        "measurements": {
            "denominators": {
                "eligible_tissue": {
                    "available": True,
                    "fibrosis_positive_pixels": 12,
                    "fibrosis_area_mm2": 0.12,
                    "fibrosis_area_percent": {"value": 12.0, "provenance": "AI_ESTIMATE"},
                    "collagen_positive_pixels": 7,
                    "collagen_area_mm2": 0.07,
                    "collagen_area_percent": {"value": 7.0, "provenance": "CLASSICAL_ESTIMATE"},
                }
            }
        },
        "fibrosis": {"mean_probability": 0.8},
        "collagen": {"stained_area_fraction_eligible_tissue": 0.07},
        "resolution_metadata": {
            "tile_manifest": [
                {"eligible_tissue_pixels": 90, "fibrosis_pixels": 12, "collagen_pixels": 7}
            ]
        },
        "report_comparison": {"rows": [{"image_derived_value": 12.0}]},
    }

    safe = redact_rejected_pipeline_payload(payload)

    denominator = safe["measurements"]["denominators"]["eligible_tissue"]
    assert denominator["fibrosis_area_percent"]["value"] is None
    assert denominator["fibrosis_positive_pixels"] is None
    assert denominator["collagen_area_percent"]["value"] == 7.0
    assert safe["renalguard"]["decisions"][0]["value"] is None
    assert safe["renalguard"]["decisions"][0]["candidate_value"] is None
    assert safe["fibrosis"]["mean_probability"] is None
    assert safe["collagen"]["stained_area_fraction_eligible_tissue"] == 0.07
    assert "fibrosis_pixels" not in safe["resolution_metadata"]["tile_manifest"][0]
    assert safe["resolution_metadata"]["tile_manifest"][0]["collagen_pixels"] == 7
    assert safe["report_comparison"]["rows"][0]["image_derived_value"] is None
    assert payload["measurements"]["denominators"]["eligible_tissue"]["fibrosis_area_percent"]["value"] == 12.0


def test_enabled_payload_missing_decision_records_fails_closed() -> None:
    try:
        redact_rejected_pipeline_payload({"renalguard": {"enabled": True, "decisions": []}})
    except ValueError as error:
        assert "every supported metric" in str(error)
    else:
        raise AssertionError("Malformed enabled RenalGuard payload was accepted.")
