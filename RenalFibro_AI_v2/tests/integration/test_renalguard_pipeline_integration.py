from __future__ import annotations

import csv
import json
import sqlite3
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from application import pipeline as pipeline_module
from application.pipeline import run_analysis_pipeline
from data_model.database import RenalFibroV3Database
from data_model.schema import CaseRecord, ImageRecord, SlideRecord, TissueSampleRecord
from fibrosis_segmentation.architectures import UNetBaseline
from ingestion.loader import SampleMetadata
from provenance import ValidationMode
from reporting.exporter import export_analysis_outputs
from uncertainty.reliability import MeasurementDecisionStatus


def _patch_qc_as_eligible(monkeypatch: pytest.MonkeyPatch) -> None:
    original = pipeline_module.evaluate_quality_control

    def evaluate(*args, **kwargs):
        report = original(*args, **kwargs)
        return replace(
            report,
            image_quality_score=max(report.image_quality_score, 70.0),
            rgb_ood_status="IN_RANGE",
            rgb_ood_z_scores={},
        )

    monkeypatch.setattr(pipeline_module, "evaluate_quality_control", evaluate)


def _force_rejected_reliability(monkeypatch: pytest.MonkeyPatch) -> None:
    original = pipeline_module.assess_prediction_reliability

    def reject(*args, **kwargs):
        assessment = original(*args, **kwargs)
        return replace(
            assessment,
            decision_status=MeasurementDecisionStatus.REJECTED,
            rejection_recommended=True,
            reasons=("Integration failure-injection test.",),
        )

    monkeypatch.setattr(pipeline_module, "assess_prediction_reliability", reject)


def test_opt_in_pipeline_keeps_independent_collagen_decision_and_exports(
    tmp_path: Path,
    anisotropic_trichrome_tiff_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_qc_as_eligible(monkeypatch)
    _force_rejected_reliability(monkeypatch)
    result = run_analysis_pipeline(
        anisotropic_trichrome_tiff_path,
        metadata=SampleMetadata(stain_type="massons_trichrome"),
        fibrosis_model=UNetBaseline().eval(),
        enable_renalguard=True,
    )

    assert result.mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}
    assert result.payload["reliability"]["decision_status"] == "REJECTED"
    assert result.payload["measurements"] is not None
    assert result.measurements is not None

    decisions = {
        item["measurement_id"]: item
        for item in result.payload["renalguard"]["decisions"]
    }
    fibrosis = decisions["fibrosis_tissue_percent"]
    collagen = decisions["collagen_tissue_percent"]
    assert fibrosis["status"] == "SUPPRESSED"
    assert fibrosis["value"] is None
    assert "FROZEN_MODEL_INTEGRITY_UNVERIFIED" in fibrosis["reason_codes"]
    assert collagen["status"] == "DOWNGRADED"
    assert collagen["value"] is not None

    tissue = result.payload["measurements"]["denominators"]["eligible_tissue"]
    assert tissue["fibrosis_area_percent"]["value"] is None
    assert tissue["collagen_area_percent"]["value"] is not None
    assert result.fibrosis_mask is None
    assert result.collagen_mask is not None
    assert result.payload["fibrosis"]["mean_probability"] is None

    ledger_path = tmp_path / "renalguard-ledger.db"
    exported = export_analysis_outputs(
        result.payload,
        raw_rgb=result.rgb_preview,
        fibrosis_mask=result.fibrosis_mask,
        collagen_mask=result.collagen_mask,
        uncertainty_map=result.uncertainty_heatmap,
        output_dir=tmp_path / "renalguard-exports",
        ledger_db_path=ledger_path,
    )
    assert Path(exported["pdf"]).stat().st_size > 2000
    assert Path(exported["decision_csv"]).is_file()
    parsed = json.loads(Path(exported["json"]).read_text(encoding="utf-8"))
    assert parsed["renalguard"]["decisions"][0]["measurement_id"]

    with Path(exported["decision_csv"]).open("r", encoding="utf-8", newline="") as decision_file:
        rows = list(csv.DictReader(decision_file))
    assert len(rows) == 16
    fibrosis_row = next(row for row in rows if row["measurement_id"] == "fibrosis_tissue_percent")
    collagen_row = next(row for row in rows if row["measurement_id"] == "collagen_tissue_percent")
    assert fibrosis_row["decision_state"] == "SUPPRESSED"
    assert fibrosis_row["released_value"] == ""
    assert collagen_row["decision_state"] == "DOWNGRADED"
    assert collagen_row["released_value"] != ""

    with sqlite3.connect(ledger_path) as connection:
        decision_count = connection.execute(
            "SELECT COUNT(*) FROM renalguard_measurement_decisions WHERE run_id = ?",
            (result.run_id,),
        ).fetchone()[0]
        suppressed_value = connection.execute(
            """
            SELECT released_value FROM renalguard_measurement_decisions
            WHERE run_id = ? AND measurement_id = 'fibrosis_tissue_percent'
            """,
            (result.run_id,),
        ).fetchone()[0]
    assert decision_count == 16
    assert suppressed_value is None

    v3_database = RenalFibroV3Database(tmp_path / "v3-renalg.db")
    v3_database.upsert_case(CaseRecord(case_id="rg-case", study_id="rg-study"))
    v3_database.upsert_tissue_sample(
        TissueSampleRecord(sample_id="rg-sample", case_id="rg-case", modality_scope="histology_only")
    )
    v3_database.upsert_slide(SlideRecord(slide_id="rg-slide", sample_id="rg-sample", case_id="rg-case"))
    v3_database.upsert_image(
        ImageRecord(
            image_id="rg-image",
            slide_id="rg-slide",
            source_name="synthetic.tif",
            input_sha256=result.payload["ingestion"]["input_sha256"],
            image_format="tiff",
            width_px=result.rgb_preview.shape[1],
            height_px=result.rgb_preview.shape[0],
            is_wsi=False,
        )
    )
    v3_database.record_inference_and_measurements(
        inference_id="rg-inference",
        image_id="rg-image",
        payload=result.payload,
    )
    v3_database.record_wsi_tiles(
        "rg-image",
        [{
            "tile_index": 0,
            "eligible_tissue_pixels": 100,
            "fibrosis_pixels": 12,
            "collagen_pixels": 7,
        }],
        measurement_decision="REJECTED",
        renalguard_decisions={
            item["measurement_id"]: item["status"]
            for item in result.payload["renalguard"]["decisions"]
        },
    )
    with sqlite3.connect(tmp_path / "v3-renalg.db") as connection:
        persisted_metrics = connection.execute(
            """
            SELECT fibrosis_pct, collagen_pct FROM physical_measurements
            WHERE inference_id = 'rg-inference' AND denominator_name = 'eligible_tissue'
            """
        ).fetchone()
        persisted_decisions = connection.execute(
            "SELECT COUNT(*) FROM renalguard_measurement_decisions WHERE inference_id = 'rg-inference'"
        ).fetchone()[0]
        persisted_tile_counts = connection.execute(
            "SELECT fibrosis_pixels, collagen_pixels FROM wsi_tiles WHERE image_id = 'rg-image'"
        ).fetchone()
    assert persisted_metrics[0] is None
    assert persisted_metrics[1] is not None
    assert persisted_decisions == 16
    assert persisted_tile_counts == (None, 7)


def test_feature_flag_is_disabled_by_default(
    tmp_path: Path,
    anisotropic_trichrome_tiff_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_qc_as_eligible(monkeypatch)
    _force_rejected_reliability(monkeypatch)
    result = run_analysis_pipeline(
        anisotropic_trichrome_tiff_path,
        metadata=SampleMetadata(stain_type="massons_trichrome"),
        fibrosis_model=UNetBaseline().eval(),
    )

    assert "renalguard" not in result.payload
    assert result.measurements is None
    assert result.payload["measurements"] is None
    exported = export_analysis_outputs(
        result.payload,
        raw_rgb=result.rgb_preview,
        fibrosis_mask=result.fibrosis_mask,
        collagen_mask=result.collagen_mask,
        uncertainty_map=result.uncertainty_heatmap,
        output_dir=tmp_path / "legacy-exports",
    )
    assert "decision_csv" not in exported
