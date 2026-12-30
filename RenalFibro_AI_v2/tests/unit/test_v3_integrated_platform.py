"""RenalFibro-AI v3 Comprehensive Software Verification Suite (Stages V3-A, V3-B, V3-C, V3-D).

All test inputs in this file are explicitly SYNTHETIC_SOFTWARE_TEST_ONLY fixtures
used exclusively to verify software correctness, mathematical exactness, missing-data
resilience, blinding/privacy guards, and export parity — NEVER as biological validation.
"""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import replace
from pathlib import Path

import anndata as ad
import h5py
import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image
from scipy import io as sp_io
from scipy import sparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from annotation.io import rasterize_hierarchical_masks
from annotation.models import (
    HIERARCHICAL_TAXONOMY,
    AnnotationClass,
    AnnotationGeometryType,
    CoordinateSpace,
    PathologistAnnotation,
    SlideAnnotationPackage,
)
from annotation.workflow import BlindingMode, CaseAnnotationSession
import application.pipeline as pipeline_module
from application.v3_orchestrator import V3ExecutionMode, run_v3_integrated_analysis
from data_model import (
    CaseRecord,
    RenalFibroV3Database,
    assert_no_direct_pii,
    verify_explicit_sample_pairing,
)
from dataset_registry import AnnotationTier, DatasetRecord, DatasetRegistry
from ingestion.loader import SampleMetadata
from measurement.engine import compute_quantitative_measurements
from molecular_integration import (
    ExpressionScale,
    MultimodalPredictionDisabledError,
    compute_histology_molecular_associations,
    extract_candidate_panel_profile,
    load_anndata_h5ad,
    load_bulk_expression_table,
    load_visium_h5,
    load_visium_mtx_dir,
    map_gene_identifiers,
    map_spots_to_anatomical_regions,
    normalize_expression,
    predict_genes_from_histology,
    run_batch_diagnostics,
    run_differential_expression,
    run_molecular_qc,
    summarize_regional_expression,
)
from provenance import FeatureReadinessState, ValueProvenance
from reporting.v3_integrated_report import export_v3_integrated_report
from tissue_segmentation.compartments import (
    CompartmentAvailabilityStatus,
    segment_compartments,
    segment_compartments_tiled,
)
from tissue_segmentation.trainer import (
    CompartmentTrainer,
    CompartmentTrainingConfig,
    build_compartment_model,
    compute_multiclass_metrics,
)


class _SynthFibModel(torch.nn.Module):
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, _, h, w = x.shape
        out = torch.full((b, 1, h, w), -2.5, dtype=x.dtype, device=x.device)
        out[:, :, : h // 2, :] = 2.5
        return out


def _synth_rgb(h: int = 128, w: int = 128) -> np.ndarray:
    img = np.full((h, w, 3), 248, dtype=np.uint8)
    img[16 : h - 16, 16 : w - 16] = [185, 85, 110]
    img[16 : h - 16, 16 : w // 2] = [45, 95, 195]
    yy, xx = np.mgrid[16 : h - 16, 16 : w - 16]
    noise = (((yy * 7 + xx * 13) % 19) - 9).astype(np.int16)
    img[16 : h - 16, 16 : w - 16] = np.clip(img[16 : h - 16, 16 : w - 16].astype(np.int16) + noise[:, :, None], 0, 255).astype(np.uint8)
    return img


# =============================================================================
# STAGE V3-A — UNIFIED 15-TABLE DATABASE, PII GUARD, PAIRING & MEASUREMENTS
# =============================================================================


def test_v3a_database_15_tables_and_hash_chain_tamper_detection(tmp_path: Path) -> None:
    db_path = tmp_path / "v3_test.db"
    db = RenalFibroV3Database(db_path)
    tables = set(db.list_tables())
    expected_15 = {
        "cases",
        "tissue_samples",
        "slides",
        "images",
        "wsi_tiles",
        "calibration_records",
        "annotations",
        "model_inferences",
        "physical_measurements",
        "molecular_samples",
        "gene_expressions",
        "spatial_spots",
        "histology_molecular_associations",
        "integrated_reports",
        "execution_provenance",
    }
    assert expected_15 == tables

    db.upsert_case(CaseRecord(case_id="CASE_PSEUDO_01", study_id="STUDY_V3"))
    db.append_execution_provenance(
        case_id="CASE_PSEUDO_01",
        software_version="3.0.0-dev",
        git_commit="abc1234",
        checkpoint_sha256="deadbeef",
        config={"step": 1},
    )
    db.append_execution_provenance(
        case_id="CASE_PSEUDO_01",
        software_version="3.0.0-dev",
        git_commit="abc1234",
        checkpoint_sha256="deadbeef",
        config={"step": 2},
    )
    ok, count = db.verify_provenance_chain()
    assert ok is True and count == 2

    # Simulate direct SQL tampering and verify local hash chain detects it
    with db._connect() as conn:
        conn.execute("UPDATE execution_provenance SET software_version = 'TAMPERED' WHERE rowid = 1")
    ok_after, _ = db.verify_provenance_chain()
    assert ok_after is False


def test_v3_database_migrates_legacy_inference_decision_column(tmp_path: Path) -> None:
    import sqlite3

    db_path = tmp_path / "legacy_v3.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE model_inferences (
                inference_id TEXT PRIMARY KEY,
                image_id TEXT NOT NULL,
                model_name TEXT NOT NULL,
                checkpoint_sha256 TEXT NOT NULL,
                threshold REAL,
                validation_mode TEXT NOT NULL,
                streaming_mode INTEGER NOT NULL DEFAULT 0,
                quality_score REAL,
                reliability_tier TEXT NOT NULL,
                rejection_recommended INTEGER NOT NULL,
                rejection_reasons TEXT,
                created_at_utc TEXT NOT NULL
            )
            """
        )

    RenalFibroV3Database(db_path)
    with sqlite3.connect(db_path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(model_inferences)")}
    assert "measurement_decision" in columns


def test_v3a_pii_guard_and_explicit_sample_pairing_guard() -> None:
    with pytest.raises(ValueError, match="Direct identifier key"):
        assert_no_direct_pii({"patient_name": "Jane Doe"})
    with pytest.raises(ValueError, match="Direct identifier key"):
        assert_no_direct_pii({"mrn": "123456"})
    with pytest.raises(ValueError, match="Email-like"):
        assert_no_direct_pii({"notes": "contact clinician@hospital.org"})
    assert_no_direct_pii({"case_id": "CASE_001", "cohort": "pilot_a"})

    ok1, _ = verify_explicit_sample_pairing(
        histology_case_id="CASE_01",
        histology_sample_id="S1",
        molecular_case_id="CASE_02",
        molecular_sample_id="S1",
    )
    assert ok1 is False

    ok2, _ = verify_explicit_sample_pairing(
        histology_case_id="CASE_01",
        histology_sample_id="BIOPSY_A",
        molecular_case_id="CASE_01",
        molecular_sample_id="RNA_B",
        pairing_provenance=None,
    )
    assert ok2 is False

    ok3, reason3 = verify_explicit_sample_pairing(
        histology_case_id="CASE_01",
        histology_sample_id="BIOPSY_A",
        molecular_case_id="CASE_01",
        molecular_sample_id="RNA_B",
        pairing_provenance="same_core_bisected_manifest_v1",
    )
    assert ok3 is True and "same_core_bisected" in reason3


def test_v3a_extended_compartment_and_structural_measurements() -> None:
    rgb = _synth_rgb(64, 64)
    # Without reference mask -> all compartments & structures UNAVAILABLE
    comp_none = segment_compartments(rgb)
    meas_none = compute_quantitative_measurements(
        (64, 64),
        eligible_tissue_mask=np.ones((64, 64), dtype=bool),
        compartments=comp_none,
        fibrosis_mask=np.zeros((64, 64), dtype=bool),
        collagen_mask=None,
        mpp_x=4.0,
        mpp_y=4.0,
        calibration_verified=True,
    )
    assert meas_none.additional_compartments["eligible_medulla"].available is False
    assert meas_none.structural_measurements["glomeruli"]["available"] is False

    # With synthetic reference map -> medulla + glomeruli + tubules + vessels measured in um2/mm2
    cmap = np.zeros((64, 64), dtype=np.int32)
    cmap[4:60, 4:32] = 1  # cortex
    cmap[10:18, 10:18] = 3  # glomerulus (1 component, 64 px)
    cmap[24:32, 10:18] = 4  # cortical tubule
    cmap[4:60, 36:60] = 2  # medulla
    cmap[10:18, 42:50] = 5  # medullary vessel
    comp_ref = segment_compartments(rgb, reference_compartment_mask=cmap)
    fib = np.zeros((64, 64), dtype=bool)
    fib[4:30, 4:60] = True
    meas_ref = compute_quantitative_measurements(
        (64, 64),
        eligible_tissue_mask=np.ones((64, 64), dtype=bool),
        compartments=comp_ref,
        fibrosis_mask=fib,
        collagen_mask=None,
        mpp_x=2.0,
        mpp_y=2.0,
        calibration_verified=True,
    )
    assert meas_ref.additional_compartments["eligible_medulla"].available is True
    assert meas_ref.structural_measurements["glomeruli"]["available"] is True
    assert meas_ref.structural_measurements["glomeruli"]["component_count"] == 1
    assert meas_ref.structural_measurements["glomeruli"]["area_um2"] == pytest.approx(64 * 4.0)


# =============================================================================
# STAGE V3-B — HIERARCHICAL ANNOTATION, ADJUDICATION & COMPARTMENT TRAINER
# =============================================================================


def test_v3b_hierarchical_taxonomy_and_overlapping_rasterization() -> None:
    assert AnnotationClass.MEDULLA in HIERARCHICAL_TAXONOMY["macro_anatomical"]
    assert AnnotationClass.CAPSULE_PERIRENAL in HIERARCHICAL_TAXONOMY["macro_anatomical"]
    assert AnnotationClass.OTHER_RENAL_STRUCTURE in HIERARCHICAL_TAXONOMY["micro_anatomical"]

    def _ann(aid: str, cls: AnnotationClass, coords: list[tuple[float, float]]) -> PathologistAnnotation:
        return PathologistAnnotation(
            annotation_id=aid,
            study_id="S3B",
            patient_id="P1",
            slide_id="SL1",
            image_id="IM1",
            annotator_id="PATH_A",
            annotation_timestamp="2026-11-19T00:00:00+00:00",
            stain="Masson Trichrome",
            native_mpp_x=1.0,
            native_mpp_y=1.0,
            selected_level=0,
            selected_level_mpp_x=1.0,
            selected_level_mpp_y=1.0,
            annotation_class=cls,
            geometry_type=AnnotationGeometryType.POLYGON,
            coordinates=[coords],
            coordinate_space=CoordinateSpace.LEVEL_0,
        )

    pkg = SlideAnnotationPackage(
        study_id="S3B",
        patient_id="P1",
        slide_id="SL1",
        image_id="IM1",
        stain="Masson Trichrome",
        native_mpp_x=1.0,
        native_mpp_y=1.0,
        slide_width_level0=100,
        slide_height_level0=100,
        annotations=[
            _ann("a1", AnnotationClass.CORTEX, [(10, 10), (90, 10), (90, 90), (10, 90), (10, 10)]),
            _ann("a2", AnnotationClass.GLOMERULI, [(20, 20), (40, 20), (40, 40), (20, 40), (20, 20)]),
            # Overlapping pathological fibrosis inside cortex & interstitium
            _ann("a3", AnnotationClass.FIBROSIS_POSITIVE, [(50, 50), (80, 50), (80, 80), (50, 80), (50, 50)]),
            # Excluded artefact region inside cortex
            _ann("a4", AnnotationClass.EXCLUDED_OR_ARTEFACTUAL, [(10, 70), (25, 70), (25, 90), (10, 90), (10, 70)]),
        ],
    )
    layers = rasterize_hierarchical_masks(pkg, (100, 100), 1.0, 1.0)
    # Overlap preserved: pixel (65, 65) is simultaneously in eligible_cortex, eligible_interstitium, AND fibrosis_positive
    assert bool(layers["eligible_cortex_mask"][65, 65]) is True
    assert bool(layers["eligible_interstitium_mask"][65, 65]) is True
    assert bool(layers["pathological_masks"]["fibrosis_positive"][65, 65]) is True
    # Glomerulus excluded from interstitium, kept in eligible_cortex
    assert bool(layers["eligible_cortex_mask"][30, 30]) is True
    assert bool(layers["eligible_interstitium_mask"][30, 30]) is False
    # Artefact excluded from eligible_cortex
    assert bool(layers["eligible_cortex_mask"][80, 18]) is False


def test_v3b_adjudicator_dual_package_blinding_and_tiled_unavailable() -> None:
    pkg1 = SlideAnnotationPackage("S", "P1", "SL1", "IM1", "Masson Trichrome", 0.5, 0.5, 100, 100)
    pkg2 = SlideAnnotationPackage("S", "P1", "SL1", "IM1", "Masson Trichrome", 0.5, 0.5, 100, 100)
    sess = CaseAnnotationSession(case_id="C1", slide_id="SL1", study_id="S", blinding_mode=BlindingMode.DOUBLE_BLINDED)
    sess.submit_rater_package(pkg1, rater_id="RATER_A", is_rater_1=True)

    # Adjudicator blocked until Rater 2 finishes
    with pytest.raises(PermissionError, match="incomplete blinded sessions"):
        sess.get_adjudicator_packages("ADJ_X")

    sess.submit_rater_package(pkg2, rater_id="RATER_B", is_rater_1=False)
    # Self-adjudication by either rater blocked
    with pytest.raises(PermissionError, match="Conflict of Interest"):
        sess.get_adjudicator_packages("RATER_A")

    pkgs = sess.get_adjudicator_packages("ADJ_X")
    assert pkgs["rater_1"] is pkg1 and pkgs["rater_2"] is pkg2

    # Tiled compartment inference without checkpoint immediately returns UNAVAILABLE
    tiled_res = segment_compartments_tiled(iter([_synth_rgb(64, 64)]), compartment_checkpoint_path=None)
    assert tiled_res["status"] == CompartmentAvailabilityStatus.UNAVAILABLE.value
    assert tiled_res["tiles_processed"] == 0


def test_v3b_compartment_trainer_gates_architectures_and_synthetic_smoke(tmp_path: Path) -> None:
    # Verify candidate architectures instantiate cleanly (including MONAI UNet)
    for arch in ("compartment_unet", "attention_unet", "unet_plus_plus", "monai_unet"):
        m = build_compartment_model(arch, n_classes=7, base_channels=8)
        out = m(torch.randn(1, 3, 64, 64))
        assert out.shape == (1, 7, 64, 64)

    # Build temporary registry with 1 blocked dataset and 1 synthetic test-only eligible record
    reg = DatasetRegistry(tmp_path / "reg.json")
    reg.register(
        DatasetRecord(
            dataset_id="BLOCKED_DS",
            dataset_name="Blocked",
            source="test",
            doi_or_accession="none",
            download_date="2026-11-19",
            version="1",
            licence="UNRESOLVED",
            commercial_use_permitted=False,
            patent_reuse_permitted=False,
            image_format="TIFF",
            stain="Masson Trichrome",
            stain_confirmed=True,
            n_images=4,
            n_patients=2,
            patient_ids_verified=True,
            n_slides=2,
            annotation_source="test",
            annotation_tier=int(AnnotationTier.PATHOLOGIST_ANNOTATED),
            annotation_type="polygon",
            pixel_spacing_um="0.5",
            pixel_spacing_verified=True,
            scanner_info="test",
            inclusion_exclusion_notes="test",
            eligibility_class="D",
        )
    )
    reg.register(
        DatasetRecord(
            dataset_id="SYNTH_SMOKE_DS",
            dataset_name="Synthetic Smoke Test Only",
            source="synthetic",
            doi_or_accession="none",
            download_date="2026-11-19",
            version="1",
            licence="SYNTHETIC_INTERNAL_TEST",
            commercial_use_permitted=True,
            patent_reuse_permitted=True,
            image_format="TIFF",
            stain="Masson Trichrome",
            stain_confirmed=True,
            n_images=4,
            n_patients=4,
            patient_ids_verified=True,
            n_slides=4,
            annotation_source="synthetic_test_only",
            annotation_tier=int(AnnotationTier.RESEARCHER_ANNOTATED),
            annotation_type="mask",
            pixel_spacing_um="0.5",
            pixel_spacing_verified=True,
            scanner_info="synthetic",
            inclusion_exclusion_notes="software smoke test only",
            eligibility_class="A",
        )
    )

    imgs = np.random.default_rng(0).integers(0, 255, size=(2, 32, 32, 3), dtype=np.uint8)
    masks = np.random.default_rng(1).integers(0, 7, size=(2, 32, 32), dtype=np.int64)

    # Gate 1: Blocked dataset refused
    trainer_blocked = CompartmentTrainer(CompartmentTrainingConfig(dataset_id="BLOCKED_DS", max_epochs=1), registry=reg)
    with pytest.raises(PermissionError, match="refused for training"):
        trainer_blocked.train(
            train_images=imgs,
            train_masks=masks,
            val_images=imgs,
            val_masks=masks,
            split_metadata={"train": [{"patient_id": "P1"}], "val": [{"patient_id": "P2"}]},
            output_dir=tmp_path / "blk",
        )

    # Gate 2: Patient leakage refused
    trainer_leak = CompartmentTrainer(CompartmentTrainingConfig(dataset_id="SYNTH_SMOKE_DS", max_epochs=1), registry=reg)
    with pytest.raises(ValueError, match="split leakage"):
        trainer_leak.train(
            train_images=imgs,
            train_masks=masks,
            val_images=imgs,
            val_masks=masks,
            split_metadata={"train": [{"patient_id": "P1"}], "val": [{"patient_id": "P1"}]},
            output_dir=tmp_path / "leak",
        )

    # Clean 1-epoch synthetic smoke run verifies metrics, grad accumulation, and checkpoint SHA-256
    cfg = CompartmentTrainingConfig(
        dataset_id="SYNTH_SMOKE_DS",
        architecture="compartment_unet",
        base_channels=8,
        batch_size=1,
        grad_accum_steps=2,
        max_epochs=1,
        synthetic_smoke_test_only=True,
    )
    summary = CompartmentTrainer(cfg, registry=reg).train(
        train_images=imgs,
        train_masks=masks,
        val_images=imgs,
        val_masks=masks,
        split_metadata={"train": [{"patient_id": "P1"}, {"patient_id": "P2"}], "val": [{"patient_id": "P3"}, {"patient_id": "P4"}]},
        val_patient_ids=["P3", "P4"],
        output_dir=tmp_path / "smoke_ckpt",
    )
    assert summary["status"] == "completed_synthetic_smoke_test"
    assert summary["biologically_validated"] is False
    assert len(summary["checkpoint_sha256"]) == 64
    assert summary["best_metrics"]["patient_macro_dice"] is not None


# =============================================================================
# STAGE V3-C — MOLECULAR BIOINFORMATICS & ASSOCIATION ENGINE
# =============================================================================


def test_v3c_bulk_mapping_normalization_batch_and_bh_fdr_de(tmp_path: Path) -> None:
    # Synthetic bulk RNA-seq counts with Ensembl versioned IDs + duplicate COL1A1 + 2 biological groups + 2 batches
    genes = [
        "ENSG00000108821.14",  # COL1A1
        "COL1A1",              # duplicate to verify raw-count sum vs TPM mean
        "ENSG00000164692.10",  # COL1A2
        "ENSG00000168542",     # COL3A1
        "ACTA2",
        "TGFB1",
        "FN1",
        "POSTN",
        "TIMP1",
        "HOUSEKEEP1",
    ]
    data = {
        "gene_id": genes,
        "S1_FIB": [500, 100, 420, 380, 260, 210, 330, 290, 250, 1000],
        "S2_FIB": [540, 110, 450, 410, 280, 230, 350, 310, 270, 1020],
        "S3_FIB": [510, 105, 430, 390, 270, 220, 340, 300, 260, 980],
        "S4_CTL": [40, 10, 50, 45, 60, 55, 70, 30, 40, 1010],
        "S5_CTL": [35, 12, 48, 40, 58, 52, 68, 28, 38, 995],
        "S6_CTL": [42, 8, 52, 46, 62, 54, 72, 32, 42, 1005],
    }
    csv_p = tmp_path / "bulk_counts.csv"
    pd.DataFrame(data).to_csv(csv_p, index=False)

    ds_raw = load_bulk_expression_table(csv_p, scale=ExpressionScale.RAW_COUNTS)
    ds_mapped, map_rep = map_gene_identifiers(ds_raw)
    assert map_rep["n_ensembl_mapped"] == 3
    assert map_rep["n_duplicates_collapsed"] == 1
    assert map_rep["duplicate_policy"] == "sum_raw_counts"
    assert ds_mapped.expression_df.loc["S1_FIB", "COL1A1"] == pytest.approx(600.0)

    # Verify TPM duplicate policy averages instead of summing!
    ds_tpm = load_bulk_expression_table(csv_p, scale=ExpressionScale.TPM)
    ds_tpm_mapped, tpm_rep = map_gene_identifiers(ds_tpm)
    assert tpm_rep["duplicate_policy"] == "mean_non_count_scale"
    assert ds_tpm_mapped.expression_df.loc["S1_FIB", "COL1A1"] == pytest.approx(300.0)
    ds_tpm_norm = normalize_expression(ds_tpm_mapped)
    assert ds_tpm_norm.normalization_method == "log2_tpm_plus1"

    qc = run_molecular_qc(ds_mapped)
    assert qc.qc_status == "PASS"

    ds_norm = normalize_expression(ds_mapped)
    assert ds_norm.normalization_method == "log1p_cpm"

    batch_diag = run_batch_diagnostics(ds_norm.expression_df, ["B1", "B1", "B1", "B2", "B2", "B2"])
    assert batch_diag["available"] is True
    assert batch_diag["batch_effect_detected"] is True

    de = run_differential_expression(
        ds_norm,
        ["fibrotic", "fibrotic", "fibrotic", "control", "control", "control"],
        case_group="fibrotic",
        control_group="control",
        method="welch_t",
    )
    assert "fdr_q_value" in de.columns
    col1a1_row = de[de["gene_symbol"] == "COL1A1"].iloc[0]
    assert col1a1_row["log2_fold_change"] > 2.0
    assert col1a1_row["fdr_q_value"] < 0.05
    assert col1a1_row["direction"] == "UP"

    panel = extract_candidate_panel_profile(ds_norm, de_results=de, qc_report=qc)
    assert len(panel) == 8
    assert all(p["provenance"] == ValueProvenance.MEASURED.value for p in panel)


def test_v3c_visium_h5_mtx_and_h5ad_loaders_plus_spatial_mapping(tmp_path: Path) -> None:
    # 1. Synthetic 10x Visium .h5 + tissue_positions.csv
    h5_path = tmp_path / "visium_synth.h5"
    barcodes = [b"BC_1", b"BC_2", b"BC_3", b"BC_4"]
    feat_ids = [b"ENSG00000108821", b"ENSG00000107796", b"ENSG00000102265"]
    feat_names = [b"COL1A1", b"ACTA2", b"TIMP1"]
    # (n_features=3, n_barcodes=4)
    mat = sparse.csc_matrix(np.array([[10, 50, 80, 5], [5, 15, 25, 2], [8, 20, 40, 3]], dtype=np.int32))
    with h5py.File(h5_path, "w") as hf:
        g = hf.create_group("matrix")
        g.create_dataset("data", data=mat.data)
        g.create_dataset("indices", data=mat.indices)
        g.create_dataset("indptr", data=mat.indptr)
        g.create_dataset("shape", data=np.array(mat.shape, dtype=np.int64))
        g.create_dataset("barcodes", data=np.array(barcodes))
        fg = g.create_group("features")
        fg.create_dataset("id", data=np.array(feat_ids))
        fg.create_dataset("name", data=np.array(feat_names))

    pos_path = tmp_path / "tissue_positions.csv"
    pd.DataFrame(
        {
            "barcode": ["BC_1", "BC_2", "BC_3", "BC_4"],
            "in_tissue": [1, 1, 1, 0],
            "pxl_col_in_fullres": [10, 20, 45, 55],
            "pxl_row_in_fullres": [10, 20, 45, 55],
        }
    ).to_csv(pos_path, index=False)

    ds_h5 = load_visium_h5(h5_path, spatial_positions_path=pos_path)
    assert ds_h5.assay_type == "spatial_visium"
    assert ds_h5.n_observations == 4 and ds_h5.n_genes == 3

    # Map spots without compartment mask -> UNAVAILABLE region
    spots_unavail = map_spots_to_anatomical_regions(ds_h5, compartment_class_map=None)
    assert set(spots_unavail["anatomical_region"]) == {"UNAVAILABLE"}

    # Map spots with synthetic compartment map -> cortex vs medulla
    cmap = np.zeros((64, 64), dtype=np.int32)
    cmap[:32, :32] = 1  # cortex
    cmap[32:, 32:] = 2  # medulla
    spots_mapped = map_spots_to_anatomical_regions(ds_h5, compartment_class_map=cmap)
    reg_sum = summarize_regional_expression(ds_h5, annotated_spots=spots_mapped)
    assert reg_sum["available"] is True
    assert "cortex" in reg_sum["regions"] and "medulla" in reg_sum["regions"]
    assert "multi-cellular" in reg_sum["disclaimer"].lower()

    # 2. Synthetic 10x .mtx directory
    mtx_dir = tmp_path / "visium_mtx"
    mtx_dir.mkdir()
    sp_io.mmwrite(str(mtx_dir / "matrix.mtx"), mat)
    pd.DataFrame({"id": ["ENSG00000108821", "ENSG00000107796", "ENSG00000102265"], "name": ["COL1A1", "ACTA2", "TIMP1"]}).to_csv(
        mtx_dir / "features.tsv", sep="\t", header=False, index=False
    )
    pd.DataFrame({"bc": ["BC_1", "BC_2", "BC_3", "BC_4"]}).to_csv(
        mtx_dir / "barcodes.tsv", sep="\t", header=False, index=False
    )
    ds_mtx = load_visium_mtx_dir(mtx_dir, spatial_positions_path=pos_path)
    assert ds_mtx.n_observations == 4 and ds_mtx.n_genes == 3

    # 3. Synthetic .h5ad AnnData
    h5ad_path = tmp_path / "synth_spatial.h5ad"
    adata = ad.AnnData(
        X=mat.T.toarray().astype(np.float32),
        obs=pd.DataFrame({"in_tissue": [1, 1, 1, 0]}, index=["BC_1", "BC_2", "BC_3", "BC_4"]),
        var=pd.DataFrame(index=["COL1A1", "ACTA2", "TIMP1"]),
        obsm={"spatial": np.array([[10, 10], [20, 20], [45, 45], [55, 55]], dtype=np.float32)},
    )
    adata.write_h5ad(str(h5ad_path))
    ds_ad = load_anndata_h5ad(h5ad_path, scale=ExpressionScale.RAW_COUNTS)
    assert ds_ad.assay_type == "spatial_visium"
    assert ds_ad.spatial_coords is not None and len(ds_ad.spatial_coords) == 4


def test_v3c_patient_level_association_spatial_blocks_and_disabled_multimodal() -> None:
    # 6 independent patients with 3 tiles each (18 rows) -> MUST aggregate to n_patients=6, NOT 18!
    rows = []
    for i in range(6):
        fib = 5.0 + i * 8.0
        for t in range(3):
            rows.append(
                {
                    "patient_id": f"PT_{i}",
                    "fibrosis_pct": fib + t * 0.2,
                    "COL1A1": 2.0 + i * 1.1 + t * 0.05,
                    "TIMP1": 1.5 + i * 0.7 - t * 0.02,
                }
            )
    df = pd.DataFrame(rows)
    res = compute_histology_molecular_associations(
        df,
        histology_metrics=("fibrosis_pct",),
        candidate_genes=("COL1A1", "TIMP1"),
        patient_id_col="patient_id",
        n_bootstrap=60,
        n_permutations=40,
    )
    assert res["available"] is True
    assert res["aggregation_level"] == "patient_macro"
    assert res["n_patients"] == 6
    for r in res["rows"]:
        assert r["n_observations"] == 6
        assert r["n_patients"] == 6
        assert r["statistic"] > 0.95
        assert r["fdr_q_value"] is not None
        assert r["provenance"] == ValueProvenance.STATISTICALLY_ASSOCIATED.value

    # Missing patient_id raises ValueError so tiles are never treated as independent patients
    with pytest.raises(ValueError, match="patient_id"):
        compute_histology_molecular_associations(df.drop(columns=["patient_id"]))

    # Image-to-gene multimodal prediction is permanently DISABLED
    with pytest.raises(MultimodalPredictionDisabledError):
        predict_genes_from_histology(np.zeros((64, 64, 3), dtype=np.uint8))


# =============================================================================
# STAGE V3-D — ALL 4 INDEPENDENT MODES & 8-SECTION EXPORT PARITY
# =============================================================================


def test_v3d_all_four_independent_modes_and_synchronized_exports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_evaluate = pipeline_module.evaluate_quality_control

    def evaluate(*args, **kwargs):
        qc = original_evaluate(*args, **kwargs)
        return replace(
            qc,
            image_quality_score=max(qc.image_quality_score, 70.0),
            rgb_ood_status="IN_RANGE",
            rgb_ood_z_scores={},
        )

    monkeypatch.setattr(pipeline_module, "evaluate_quality_control", evaluate)
    img_path = tmp_path / "biopsy_cal.png"
    Image.fromarray(_synth_rgb(128, 128)).save(img_path)

    mol_df = pd.DataFrame(
        {
            "gene_id": ["COL1A1", "COL1A2", "COL3A1", "ACTA2", "TGFB1", "FN1", "POSTN", "TIMP1"],
            "S1": [400, 350, 300, 200, 150, 280, 210, 190],
            "S2": [420, 360, 310, 210, 160, 290, 220, 195],
        }
    )
    mol_ds = load_bulk_expression_table(mol_df, scale=ExpressionScale.RAW_COUNTS)

    db_path = tmp_path / "renalfibro_v3.db"

    # Mode 1: HISTOLOGY_ONLY (no molecular crash; Sections 5-6 UNAVAILABLE)
    r_hist = run_v3_integrated_analysis(
        case_id="CASE_HIST_ONLY",
        image_source=img_path,
        sample_metadata=SampleMetadata(stain_type="Masson Trichrome", user_mpp_x=4.0, user_mpp_y=4.0),
        fibrosis_model=_SynthFibModel(),
        db_path=db_path,
    )
    assert r_hist.execution_mode == V3ExecutionMode.HISTOLOGY_ONLY
    assert r_hist.payload["section_2_fibrosis_quantification"]["available"] is True
    assert r_hist.payload["section_5_molecular_profile"]["available"] is False
    assert r_hist.payload["section_5_molecular_profile"]["provenance"] == ValueProvenance.UNAVAILABLE.value

    # Mode 2: MOLECULAR_ONLY (no image crash; Sections 1-4 UNAVAILABLE)
    r_mol = run_v3_integrated_analysis(
        case_id="CASE_MOL_ONLY",
        molecular_dataset=mol_ds,
        db_path=db_path,
    )
    assert r_mol.execution_mode == V3ExecutionMode.MOLECULAR_ONLY
    assert r_mol.payload["section_1_case_and_image_metadata"]["available"] is False
    assert r_mol.payload["section_5_molecular_profile"]["available"] is True
    exp_mol = export_v3_integrated_report(r_mol, output_dir=tmp_path / "exp_mol", db_path=db_path)
    assert Path(exp_mol["pdf"]).stat().st_size > 1000
    assert Path(exp_mol["csv"]).is_file()

    # Mode 3: HISTOLOGY_AND_MOLECULAR_UNPAIRED (missing pairing provenance -> refuses association)
    r_unpaired = run_v3_integrated_analysis(
        case_id="CASE_UNP",
        image_source=img_path,
        sample_metadata=SampleMetadata(stain_type="Masson Trichrome", user_mpp_x=4.0, user_mpp_y=4.0),
        fibrosis_model=_SynthFibModel(),
        molecular_dataset=mol_ds,
        molecular_case_id="DIFFERENT_CASE",
    )
    assert r_unpaired.execution_mode == V3ExecutionMode.HISTOLOGY_AND_MOLECULAR_UNPAIRED
    assert r_unpaired.payload["section_6_histology_molecular_associations"]["available"] is False

    # Mode 4: FULL_INTEGRATED with explicit verified pairing & cohort association -> PDF/JSON/CSV/SQLite parity
    cohort_df = pd.DataFrame(
        {
            "patient_id": [f"P{i}" for i in range(6)],
            "fibrosis_pct": [10.0, 18.0, 25.0, 35.0, 48.0, 62.0],
            "COL1A1": [3.0, 4.1, 5.2, 6.0, 7.3, 8.8],
            "TIMP1": [2.2, 2.9, 3.8, 4.5, 5.4, 6.9],
        }
    )
    r_full = run_v3_integrated_analysis(
        case_id="CASE_FULL_01",
        image_source=img_path,
        histology_sample_id="CORE_01_HIST",
        sample_metadata=SampleMetadata(stain_type="Masson Trichrome", user_mpp_x=4.0, user_mpp_y=4.0),
        fibrosis_model=_SynthFibModel(),
        molecular_dataset=mol_ds,
        molecular_case_id="CASE_FULL_01",
        molecular_sample_id="CORE_01_RNA",
        pairing_provenance="bisected_core_manifest_verified",
        paired_cohort_df=cohort_df,
        db_path=db_path,
    )
    assert r_full.execution_mode == V3ExecutionMode.FULL_INTEGRATED
    assert r_full.payload["section_2_fibrosis_quantification"]["available"] is True
    assert r_full.payload["section_5_molecular_profile"]["available"] is True
    assert r_full.payload["section_6_histology_molecular_associations"]["available"] is True
    assert r_full.payload["section_4_renal_compartment_analysis"]["status"] == "UNAVAILABLE"

    exp_full = export_v3_integrated_report(r_full, output_dir=tmp_path / "exp_full", db_path=db_path)
    assert Path(exp_full["pdf"]).stat().st_size > 2000
    loaded_json = json.loads(Path(exp_full["json"]).read_text(encoding="utf-8"))
    with Path(exp_full["csv"]).open("r", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))

    # Cross-check exact JSON vs CSV numeric parity on eligible_tissue fibrosis % & mm2
    et_json = loaded_json["section_2_fibrosis_quantification"]["denominators"]["eligible_tissue"]
    et_csv = next(r for r in csv_rows if r["metric_name"] == "fibrosis_pct_eligible_tissue")
    assert float(et_csv["value"]) == pytest.approx(et_json["fibrosis_area_percent"]["value"], abs=1e-6)
    assert float(et_csv["area_mm2"]) == pytest.approx(et_json["fibrosis_area_mm2"], abs=1e-9)

    # Verify UNAVAILABLE cortex is never replaced with 0 in CSV
    cx_csv = next(r for r in csv_rows if r["metric_name"] == "fibrosis_pct_eligible_cortex")
    assert cx_csv["available"] == "False"
    assert cx_csv["value"] == "UNAVAILABLE"
    assert cx_csv["area_mm2"] == "UNAVAILABLE"

    # Verify unified SQLite database chain integrity across all persisted runs
    db = RenalFibroV3Database(db_path)
    ok_chain, n_exec = db.verify_provenance_chain()
    assert ok_chain is True and n_exec == 3
    with db._connect() as conn:
        persisted_decision = conn.execute(
            "SELECT measurement_decision FROM model_inferences ORDER BY rowid DESC LIMIT 1"
        ).fetchone()["measurement_decision"]
    assert persisted_decision == r_full.payload["section_7_reliability_and_provenance"]["measurement_decision"]
    case_sum = db.fetch_case_summary("CASE_FULL_01")
    assert len(case_sum["integrated_reports"]) >= 1
    assert len(case_sum["molecular_samples"]) == 1
