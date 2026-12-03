"""Unit and regression tests for RenalFibro-AI V3-F1 evaluation workflow."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = PROJECT_ROOT / "V3F1_SAMPLE_MANIFEST.csv"
SUMMARY_PATH = PROJECT_ROOT / "outputs" / "v3f1_evaluation_summary.json"


def test_v3f1_manifest_row_count_and_columns() -> None:
    """Ensure manifest exists, contains exactly 20 image records and all required columns."""
    assert MANIFEST_PATH.is_file(), f"Missing manifest at {MANIFEST_PATH}"
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 20, f"Expected 20 rows, found {len(rows)}"

    required_cols = [
        "image_id",
        "source_dataset",
        "patient_id",
        "slide_id",
        "licence",
        "stain_reported",
        "image_dimensions_hw",
        "total_pixels",
        "eligible_tissue_pixels",
        "eligible_tissue_fraction",
        "scanner_magnification",
        "known_mpp",
        "calibration_status",
        "ood_status",
        "ood_max_abs_z",
        "ai_fibrosis_pct_eligible",
        "ai_fibrosis_pct_whole",
        "collagen_pct_eligible",
        "collagen_pct_whole",
        "algo_dice",
        "algo_iou",
        "algo_disagreement_pp",
        "ai_only_fraction_tissue",
        "collagen_only_fraction_tissue",
        "disagreement_flagged",
        "reference_annotation_available",
        "pathologist_ref_dice",
        "pathologist_ref_iou",
        "pathologist_ref_precision",
        "pathologist_ref_recall",
        "pathologist_ref_fibrosis_pct",
        "rejection_status",
        "rejection_recommended",
        "rejection_reasons",
        "fibrosis_area_mm2",
        "collagen_area_mm2",
        "eligible_tissue_area_mm2",
        "source_sha256",
        "notes",
    ]
    for col in required_cols:
        assert col in reader.fieldnames, f"Missing required column: {col}"


def test_v3f1_provenance_and_patient_identity_rules() -> None:
    """Verify that patient IDs are not fabricated and multi-cohort diversity is maintained."""
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Verify cohort partition
    user_rows = [r for r in rows if r["source_dataset"] == "USER_UPLOAD_SCRATCH"]
    kpmp_rows = [r for r in rows if r["source_dataset"] == "KPMP_LOCAL_TRI_WSI"]
    renfast_rows = [r for r in rows if r["source_dataset"] == "RENFAST_FIBROSIS_V1"]

    assert len(user_rows) == 4
    assert len(kpmp_rows) == 8
    assert len(renfast_rows) == 8

    # Check KPMP participants: must be 8 distinct participants
    kpmp_pts = set(r["patient_id"] for r in kpmp_rows)
    assert len(kpmp_pts) == 8, f"KPMP participants not distinct: {kpmp_pts}"
    for pid in kpmp_pts:
        assert pid.startswith("KPMP_PARTICIPANT_")

    # Check RENFAST families: must be 8 distinct cluster families without invented patient IDs
    renfast_families = set(r["patient_id"] for r in renfast_rows)
    assert len(renfast_families) == 8
    for fid in renfast_families:
        assert fid.startswith("UNVERIFIED_CLUSTER_FAMILY_")

    # Check user uploads: must be explicitly designated unknown external patient
    for r in user_rows:
        assert r["patient_id"].startswith("UNKNOWN_EXTERNAL_PATIENT_")


def test_v3f1_denominator_consistency_and_physical_calibration_gate() -> None:
    """Verify that physical areas in mm2 are strictly blocked when calibration is unverified."""
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        cal_status = r["calibration_status"]
        fib_mm2 = r["fibrosis_area_mm2"]
        col_mm2 = r["collagen_area_mm2"]

        if cal_status in {"VERIFIED", "ANISOTROPIC_VERIFIED"}:
            assert fib_mm2 != "", f"Expected physical mm2 for calibrated sample {r['image_id']}"
            assert col_mm2 != "", f"Expected physical mm2 for calibrated sample {r['image_id']}"
            assert float(fib_mm2) >= 0.0
            assert float(col_mm2) >= 0.0
        else:
            assert fib_mm2 == "", f"Physical mm2 must be empty for uncalibrated sample {r['image_id']}"
            assert col_mm2 == "", f"Physical mm2 must be empty for uncalibrated sample {r['image_id']}"

        # Check explicit eligible tissue denominator counts
        el_px = int(r["eligible_tissue_pixels"])
        tot_px = int(r["total_pixels"])
        assert 0 < el_px <= tot_px
        el_frac = float(r["eligible_tissue_fraction"])
        assert round(el_px / tot_px, 4) == pytest.approx(el_frac, abs=1e-4)


def test_v3f1_rejection_and_ood_preservation() -> None:
    """Confirm that rejected and OOD cases are preserved in the manifest without silent omission."""
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    rejected_rows = [r for r in rows if r["rejection_recommended"] == "True"]
    assert len(rejected_rows) > 0, "No rejected rows found; filtering might have occurred."

    # Check OOD status
    ood_rows = [r for r in rows if r["ood_status"] == "UNUSUAL"]
    assert len(ood_rows) == 8, f"Expected 8 OOD rows (all KPMP TRI), found {len(ood_rows)}"

    # Confirm all OOD rows carry an explicit rejection reason
    for r in ood_rows:
        assert r["rejection_recommended"] == "True"
        assert "OOD" in r["rejection_reasons"]


def test_v3f1_algorithm_vs_pathologist_metrics_separation() -> None:
    """Verify clear distinction between algorithm-to-algorithm agreement and expert ground truth."""
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        # Algorithm-to-algorithm metrics must always exist
        assert r["algo_dice"] != ""
        assert r["algo_iou"] != ""
        assert float(r["algo_disagreement_pp"]) >= 0.0

        # Expert reference metrics exist ONLY if reference_annotation_available is True
        if r["reference_annotation_available"] == "True":
            assert r["pathologist_ref_dice"] != ""
            assert r["pathologist_ref_iou"] != ""
            assert r["pathologist_ref_precision"] != ""
            assert r["pathologist_ref_recall"] != ""
            assert float(r["pathologist_ref_dice"]) > 0.80  # RENFAST test set baseline performance
        else:
            assert r["pathologist_ref_dice"] == ""
            assert r["pathologist_ref_iou"] == ""
            assert r["pathologist_ref_precision"] == ""
            assert r["pathologist_ref_recall"] == ""


def test_v3f1_frozen_checkpoints_immutability() -> None:
    """Ensure that frozen baseline checkpoints and Phase C seeds have not been modified."""
    import hashlib

    expected = {
        PROJECT_ROOT.parent / "stage2A_audit" / "renfast_baseline_run" / "checkpoint_best.pt": "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_UNET_seed_20261122_checkpoint.pt": "df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b",
        PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_UNET_seed_20261123_checkpoint.pt": "0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38",
    }
    for p, exp_hash in expected.items():
        assert p.is_file(), f"Missing checkpoint: {p}"
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual == exp_hash, f"Checkpoint hash mismatch for {p}: expected {exp_hash}, got {actual}"
