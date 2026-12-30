from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace

from application.dashboard_presentation import (
    measurement_display_rows,
    safe_report_payload,
    tile_display_rows,
)
from application.v3_orchestrator import V3ExecutionMode, V3IntegratedResult
from data_model.database import RenalFibroV3Database
from data_model.schema import CaseRecord, ImageRecord, SlideRecord, TissueSampleRecord
from reporting.safety import redact_rejected_pipeline_payload


def _result(payload: dict, histology_result=None) -> V3IntegratedResult:
    return V3IntegratedResult(
        report_id="report-test",
        case_id="case-test",
        execution_mode=V3ExecutionMode.HISTOLOGY_ONLY,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        payload=payload,
        histology_result=histology_result,
    )


def _v3_payload(decision: str) -> dict:
    return {
        "section_2_fibrosis_quantification": {
            "available": True,
            "fibrosis_positive_pixels_eligible_tissue": 12,
            "eligible_tissue_fibrosis_pct": {"value": 12.0, "provenance": "AI_ESTIMATE"},
            "denominators": {
                "eligible_tissue": {
                    "available": True,
                    "denominator_pixels": 100,
                    "fibrosis_positive_pixels": 12,
                    "fibrosis_area_um2": 120.0,
                    "fibrosis_area_mm2": 0.00012,
                    "fibrosis_area_percent": {"value": 12.0, "provenance": "AI_ESTIMATE"},
                    "collagen_positive_pixels": 7,
                    "collagen_area_um2": 70.0,
                    "collagen_area_mm2": 0.00007,
                    "collagen_area_percent": {"value": 7.0, "provenance": "CLASSICAL_ESTIMATE"},
                }
            },
        },
        "section_3_collagen_staining": {
            "available": True,
            "collagen_area_um2": 70.0,
            "collagen_area_mm2": 0.00007,
            "collagen_pct_whole_image": {"value": 5.0, "provenance": "CLASSICAL_ESTIMATE"},
            "collagen_pct_eligible_tissue": {"value": 7.0, "provenance": "CLASSICAL_ESTIMATE"},
        },
        "section_4_renal_compartment_analysis": {
            "compartments": {
                "cortex": {
                    "available": True,
                    "fibrosis_area_mm2": 0.00003,
                    "fibrosis_area_percent": {"value": 10.0, "provenance": "AI_ESTIMATE"},
                }
            }
        },
        "section_5_molecular_profile": {"available": True, "candidate_gene_profile": [{"gene_symbol": "SYN1"}]},
        "section_7_reliability_and_provenance": {
            "measurement_decision": decision,
            "reliability_components": {
                "tissue_denominator": {
                    "status": "PASS",
                    "value": {"denominator_pixels": 100, "fibrosis_positive_pixels": 12},
                }
            },
        },
    }


def test_rejected_pipeline_payload_redacts_measurements_without_mutating_source() -> None:
    payload = {
        "measurements": {"denominators": {"eligible_tissue": {"fibrosis_area_percent": 12.0}}},
        "fibrosis": {"mean_probability": 0.8},
        "collagen": {
            "stained_area_fraction_eligible_tissue": 0.07,
            "mean_collagen_od_in_positive": 0.3,
        },
        "reliability": {
            "decision_status": "REJECTED",
            "components": {
                "tissue_denominator": {
                    "value": {"denominator_pixels": 100, "fibrosis_positive_pixels": 12}
                }
            },
        },
        "resolution_metadata": {
            "tile_manifest": [
                {
                    "tile_index": 0,
                    "eligible_tissue_pixels": 90,
                    "fibrosis_pixels": 12,
                    "collagen_pixels": 7,
                }
            ]
        },
        "report_comparison": {"rows": [{"image_derived_value": 12.0}]},
    }

    safe_payload = redact_rejected_pipeline_payload(payload)

    assert safe_payload["measurements"] is None
    assert safe_payload["fibrosis"]["mean_probability"] is None
    assert safe_payload["collagen"]["stained_area_fraction_eligible_tissue"] is None
    assert safe_payload["collagen"]["mean_collagen_od_in_positive"] is None
    assert safe_payload["reliability"]["components"]["tissue_denominator"]["value"]["fibrosis_positive_pixels"] is None
    assert "collagen_pixels" not in safe_payload["resolution_metadata"]["tile_manifest"][0]
    assert safe_payload["report_comparison"]["rows"][0]["image_derived_value"] is None
    assert payload["measurements"]["denominators"]["eligible_tissue"]["fibrosis_area_percent"] == 12.0
    assert payload["resolution_metadata"]["tile_manifest"][0]["collagen_pixels"] == 7


def test_rejected_v3_measurements_are_withheld_but_diagnostics_remain() -> None:
    payload = _v3_payload("REJECTED")
    result = _result(payload)

    safe_payload = safe_report_payload(result)
    rows = measurement_display_rows(result)

    assert safe_payload["section_2_fibrosis_quantification"]["available"] is False
    assert safe_payload["section_2_fibrosis_quantification"]["eligible_tissue_fibrosis_pct"]["value"] is None
    assert safe_payload["section_2_fibrosis_quantification"]["denominators"]["eligible_tissue"]["fibrosis_positive_pixels"] is None
    assert safe_payload["section_3_collagen_staining"]["collagen_pct_eligible_tissue"]["value"] is None
    assert safe_payload["section_4_renal_compartment_analysis"]["compartments"]["cortex"]["fibrosis_area_mm2"] is None
    assert safe_payload["section_5_molecular_profile"]["candidate_gene_profile"][0]["gene_symbol"] == "SYN1"
    assert rows and all(row.fibrosis_percent is None and row.collagen_percent is None for row in rows)
    assert payload["section_2_fibrosis_quantification"]["denominators"]["eligible_tissue"]["fibrosis_positive_pixels"] == 12


def test_only_qualified_values_are_presented() -> None:
    qualified = _result(_v3_payload("QUALIFIED"))
    row = measurement_display_rows(qualified)[0]
    assert row.available is True
    assert row.denominator_pixels == 100
    assert row.fibrosis_positive_pixels == 12
    assert row.fibrosis_percent == 12.0
    assert row.collagen_positive_pixels == 7
    assert row.collagen_percent == 7.0

    unsupported = _result(_v3_payload("ACCEPTED"))
    safe_payload = safe_report_payload(unsupported)
    unsupported_row = measurement_display_rows(unsupported)[0]
    assert safe_payload["section_7_reliability_and_provenance"]["measurement_decision"] == "UNAVAILABLE"
    assert unsupported_row.fibrosis_percent is None
    assert unsupported_row.collagen_percent is None


def test_rejected_tile_summaries_keep_coordinates_but_not_counts() -> None:
    pipeline_payload = {
        "reliability": {"decision_status": "REJECTED"},
        "resolution_metadata": {
            "tile_manifest": [
                {
                    "tile_index": 3,
                    "selected_level": 1,
                    "level_x": 512,
                    "level_y": 0,
                    "tile_w": 256,
                    "tile_h": 256,
                    "eligible_tissue_pixels": 200,
                    "fibrosis_pixels": 12,
                    "collagen_pixels": 7,
                }
            ]
        },
    }
    result = _result(
        _v3_payload("QUALIFIED"),
        histology_result=SimpleNamespace(payload=pipeline_payload),
    )

    rows = tile_display_rows(result)

    assert rows[0].tile_index == 3
    assert rows[0].x == 512
    assert rows[0].fibrosis_pixels is None
    assert rows[0].collagen_pixels is None
    assert rows[0].eligible_tissue_pixels is None


def test_sqlite_does_not_persist_rejected_aggregate_or_tile_counts(tmp_path: Path) -> None:
    db_path = tmp_path / "rejected.db"
    database = RenalFibroV3Database(db_path)
    database.upsert_case(CaseRecord(case_id="case-test", study_id="study-test"))
    database.upsert_tissue_sample(
        TissueSampleRecord(sample_id="sample-test", case_id="case-test", modality_scope="histology_only")
    )
    database.upsert_slide(
        SlideRecord(slide_id="slide-test", sample_id="sample-test", case_id="case-test")
    )
    database.upsert_image(
        ImageRecord(
            image_id="image-test",
            slide_id="slide-test",
            source_name="synthetic.png",
            input_sha256="synthetic",
            image_format="png",
            width_px=256,
            height_px=256,
            is_wsi=True,
        )
    )
    tile_manifest = [
        {
            "tile_index": 0,
            "selected_level": 0,
            "level_x": 0,
            "level_y": 0,
            "tile_w": 256,
            "tile_h": 256,
            "tile_mpp_x": 4.1,
            "tile_mpp_y": 4.1,
            "eligible_tissue_pixels": 200,
            "fibrosis_pixels": 12,
            "collagen_pixels": 7,
        }
    ]

    database.record_wsi_tiles("image-test", tile_manifest, measurement_decision="REJECTED")
    database.record_inference_and_measurements(
        inference_id="inference-test",
        image_id="image-test",
        payload={
            "mode": "STRICT",
            "fibrosis": {"checkpoint": "frozen", "checkpoint_sha256": "abc", "threshold": 0.5},
            "quality_control": {"image_quality_score": 70.0},
            "reliability": {
                "tier": "REJECTED",
                "rejection_recommended": True,
                "decision_status": "REJECTED",
                "reasons": ["synthetic test"],
            },
            "measurements": {"denominators": {"eligible_tissue": {"available": True}}},
        },
    )

    with sqlite3.connect(db_path) as connection:
        tile_counts = connection.execute(
            "SELECT eligible_tissue_pixels, fibrosis_pixels, collagen_pixels FROM wsi_tiles"
        ).fetchone()
        measurement_count = connection.execute("SELECT COUNT(*) FROM physical_measurements").fetchone()[0]
    assert tile_counts == (None, None, None)
    assert measurement_count == 0


def test_streamlit_dashboard_loads_all_navigation_sections() -> None:
    from streamlit.testing.v1 import AppTest

    project_root = Path(__file__).resolve().parents[2]
    app_path = project_root / "src" / "application" / "streamlit_app.py"
    app = AppTest.from_file(str(app_path), default_timeout=30).run()
    assert not app.exception
    for page in (
        "Overview",
        "New Sample Analysis",
        "Image Visualization",
        "Fibrosis Quantification",
        "Collagen Analysis",
        "Quality and Reliability",
        "Whole-Slide Analysis",
        "Molecular Analysis",
        "Reports and Exports",
        "System Information",
    ):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f"Page failed to load: {page}"
