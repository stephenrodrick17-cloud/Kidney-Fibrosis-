"""Integration tests: full A-I pipeline, PDF/JSON/CSV/SQLite exports, Scratch isolation, and synthetic training."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application.pipeline import run_analysis_pipeline
from dataset_registry import DatasetRecord, DatasetRegistry, AnnotationTier
from fibrosis_segmentation.architectures import UNetBaseline
from fibrosis_segmentation.trainer import FibrosisTrainer, TrainingConfig
from ingestion.loader import SampleMetadata
from provenance import ValidationMode, ValueProvenance
from reporting.exporter import export_analysis_outputs


def test_full_calibrated_pipeline_and_exports(
    tmp_path: Path,
    anisotropic_trichrome_tiff_path: Path,
    synthetic_docx_report_path: Path,
    synthetic_molecular_df: pd.DataFrame,
) -> None:
    meta = SampleMetadata(specimen_id="BX-2026-0419", stain_type="massons_trichrome")
    model = UNetBaseline().eval()  # Deterministic small offline unit/integration check

    res = run_analysis_pipeline(
        anisotropic_trichrome_tiff_path,
        metadata=meta,
        allow_scratch_mode=False,
        run_tta=True,
        fibrosis_model=model,
        biopsy_report_path=synthetic_docx_report_path,
        molecular_df=synthetic_molecular_df,
        molecular_sample_id="BX-2026-0419",
    )

    assert res.mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}
    assert res.measurements is not None
    assert res.measurements.calibration_verified
    # Anisotropic scaling factor must keep cortex & interstitium strictly unavailable
    assert not res.measurements.denominators["eligible_cortex"].available
    assert not res.measurements.denominators["eligible_interstitium"].available
    assert res.payload["report_comparison"] is not None
    assert res.payload["molecular"]["status"] == "COMPLETED_EXPERIMENTAL"

    out_dir = tmp_path / "exports"
    ledger_db = tmp_path / "ledger.db"
    exported = export_analysis_outputs(
        res.payload,
        raw_rgb=res.rgb_preview,
        fibrosis_mask=res.fibrosis_mask,
        collagen_mask=res.collagen_mask,
        uncertainty_map=res.uncertainty_heatmap,
        output_dir=out_dir,
        ledger_db_path=ledger_db,
    )
    assert Path(exported["pdf"]).stat().st_size > 2000
    assert Path(exported["panel_png"]).is_file()
    assert Path(exported["csv"]).is_file()
    parsed_json = json.loads(Path(exported["json"]).read_text(encoding="utf-8"))
    assert parsed_json["run_id"] == res.run_id

    with sqlite3.connect(ledger_db) as conn:
        count = conn.execute("SELECT COUNT(*) FROM analysis_runs WHERE run_id = ?", (res.run_id,)).fetchone()[0]
        assert count == 1


def test_scratch_mode_suppresses_validated_numbers(
    tmp_path: Path,
    synthetic_trichrome_rgb: np.ndarray,
    encode_rgba_png,
) -> None:
    uncal_bytes = encode_rgba_png(synthetic_trichrome_rgb)
    meta = SampleMetadata(specimen_id="UN_CAL_1", stain_type="unknown")
    res = run_analysis_pipeline(
        uncal_bytes,
        metadata=meta,
        source_name="uncalibrated.png",
        allow_scratch_mode=True,
        fibrosis_model=UNetBaseline().eval(),
    )
    assert res.mode == ValidationMode.SCRATCH_VISUALIZATION
    assert res.measurements is not None
    assert not res.measurements.calibration_verified
    assert res.measurements.pixel_area_um2 is None
    assert res.measurements.denominators["eligible_tissue"].denominator_area_mm2 is None
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_percent.provenance == ValueProvenance.SCRATCH_UNCALIBRATED
    assert not res.measurements.denominators["eligible_cortex"].available
    assert not res.measurements.denominators["eligible_interstitium"].available
    assert res.payload["fibrosis"]["status"] == "SCRATCH_UNCALIBRATED"

    exported = export_analysis_outputs(
        res.payload,
        raw_rgb=res.rgb_preview,
        fibrosis_mask=res.fibrosis_mask,
        collagen_mask=res.collagen_mask,
        uncertainty_map=res.uncertainty_heatmap,
        output_dir=tmp_path / "scratch_exp",
    )
    assert Path(exported["pdf"]).is_file()


def test_synthetic_gated_trainer_smoke_test(tmp_path: Path) -> None:
    reg_path = tmp_path / "reg.json"
    reg = DatasetRegistry(reg_path)
    reg.register(
        DatasetRecord(
            dataset_id="SYNTHETIC_UNIT_TEST_DS",
            dataset_name="Synthetic Fibrosis Verification Toy Set",
            source="unit_test_generator",
            doi_or_accession="N/A",
            download_date="2026-11-19",
            version="1.0",
            licence="MIT-Test",
            commercial_use_permitted=True,
            patent_reuse_permitted=True,
            image_format="in-memory",
            stain="Masson's Trichrome",
            stain_confirmed=True,
            n_images=6,
            n_patients=3,
            patient_ids_verified=True,
            n_slides=3,
            annotation_source="synthetic_ground_truth",
            annotation_tier=int(AnnotationTier.PATHOLOGIST_ANNOTATED),
            annotation_type="binary_mask",
            pixel_spacing_um="4.1",
            pixel_spacing_verified=True,
            scanner_info="synthetic",
            inclusion_exclusion_notes="Synthetic smoke test only.",
            eligibility_class="A",
        )
    )
    reg.save()

    rng = np.random.default_rng(7)
    imgs = rng.integers(50, 220, size=(4, 64, 64, 3), dtype=np.uint8)
    masks = (rng.random((4, 64, 64)) > 0.7).astype(np.uint8)
    val_imgs = rng.integers(50, 220, size=(2, 64, 64, 3), dtype=np.uint8)
    val_masks = (rng.random((2, 64, 64)) > 0.7).astype(np.uint8)

    trainer = FibrosisTrainer(
        TrainingConfig(
            dataset_id="SYNTHETIC_UNIT_TEST_DS",
            architecture="unet_baseline",
            max_epochs=2,
            batch_size=2,
        ),
        registry=reg,
    )
    summary = trainer.train(
        train_images=imgs,
        train_masks=masks,
        val_images=val_imgs,
        val_masks=val_masks,
        split_metadata={
            "train": [{"patient_id": "P1"}, {"patient_id": "P1"}, {"patient_id": "P2"}, {"patient_id": "P2"}],
            "val": [{"patient_id": "P3"}, {"patient_id": "P3"}],
            "test": [],
        },
        output_dir=tmp_path / "train_out",
    )
    assert summary["status"] == "completed"
    assert Path(summary["checkpoint_path"]).is_file()
