"""Unit and regression tests for RenalFibro-AI V3-F1.1 Forensic Reconciliation."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DELIVERABLES = [
    PROJECT_ROOT / "V3F1_1_COHORT_IDENTITY_AUDIT.md",
    PROJECT_ROOT / "V3F1_1_REFERENCE_MASK_PROVENANCE.md",
    PROJECT_ROOT / "V3F1_1_OOD_RECONCILIATION.md",
    PROJECT_ROOT / "V3F1_1_REJECTION_DECOMPOSITION.csv",
    PROJECT_ROOT / "V3F1_1_CALIBRATION_AUDIT.md",
    PROJECT_ROOT / "V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md",
]


def test_v3f1_1_deliverables_exist() -> None:
    """Ensure all six V3-F1.1 deliverables exist with substantial content."""
    for path in DELIVERABLES:
        assert path.is_file(), f"Missing required deliverable: {path}"
        assert path.stat().st_size > 500, f"Deliverable too small or empty: {path}"


def test_v3f1_1_rejection_decomposition_table_integrity() -> None:
    """Validate decomposition CSV structure and exact gating counts."""
    decomp_path = PROJECT_ROOT / "V3F1_1_REJECTION_DECOMPOSITION.csv"
    with open(decomp_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 20, f"Expected 20 rows, found {len(rows)}"

    # Check required columns
    expected_cols = [
        "image_id",
        "source_dataset",
        "sample_type",
        "physical_calibration_missing",
        "ood_flag",
        "ai_classical_disagreement",
        "qc_failure",
        "missing_compartment_model",
        "other_rejection_reasons",
        "primary_rejection_reason",
        "secondary_rejection_reasons",
        "eligible_for_pixel_exploratory",
    ]
    for col in expected_cols:
        assert col in rows[0].keys(), f"Missing column: {col}"

    # Verify exact gate counts
    cal_eligible = sum(r["physical_calibration_missing"] == "False" for r in rows)
    ood_eligible = sum(r["ood_flag"] == "False" for r in rows)
    disagree_eligible = sum(r["ai_classical_disagreement"] == "False" for r in rows)
    qc_eligible = sum(r["qc_failure"] == "False" for r in rows)
    comp_eligible = sum(r["missing_compartment_model"] == "False" for r in rows)
    pixel_exploratory_eligible = sum(r["eligible_for_pixel_exploratory"] == "True" for r in rows)

    assert cal_eligible == 8, f"Expected 8 calibration eligible (KPMP), got {cal_eligible}"
    assert ood_eligible == 12, f"Expected 12 in-distribution eligible, got {ood_eligible}"
    assert disagree_eligible == 18, f"Expected 18 agreement eligible, got {disagree_eligible}"
    assert qc_eligible == 20, f"Expected 20 QC eligible, got {qc_eligible}"
    assert comp_eligible == 0, f"Expected 0 compartment eligible, got {comp_eligible}"
    assert pixel_exploratory_eligible == 10, f"Expected 10 pixel exploratory eligible, got {pixel_exploratory_eligible}"


def test_v3f1_1_ood_mathematical_reconciliation() -> None:
    """Verify numerical reproduction of the OOD shift on sample 7e638a91."""
    img_path = Path(
        r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795087389635_7e638a91.jpg"
    )
    assert img_path.is_file(), f"Sample image missing: {img_path}"
    rgb = np.asarray(Image.open(img_path).convert("RGB"))

    stats_path = PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_ood_feature_stats.json"
    assert stats_path.is_file()
    ood_stats = json.loads(stats_path.read_text(encoding="utf-8"))
    b_mean_ref = ood_stats["mean"][2]
    b_sd_ref = ood_stats["sd"][2]

    # Case A: Whole canvas
    ch_whole = np.moveaxis(rgb.astype(np.float64), 2, 0)
    b_mean_whole = float(ch_whole[2].mean())
    z_b_whole = (b_mean_whole - b_mean_ref) / b_sd_ref
    assert round(z_b_whole, 3) == 3.086, f"Expected Case A z=3.086, got {z_b_whole}"
    assert z_b_whole > 3.0, "Case A must be OOD UNUSUAL"

    # Case B: Foreground tissue only
    fg_mask = rgb.mean(axis=2) < 245.0
    fg_rgb = rgb[fg_mask].astype(np.float64)
    b_mean_fg = float(fg_rgb[:, 2].mean())
    z_b_fg = (b_mean_fg - b_mean_ref) / b_sd_ref
    assert round(z_b_fg, 3) == 2.879, f"Expected Case B z=2.879, got {z_b_fg}"
    assert z_b_fg <= 3.0, "Case B must be IN_RANGE"


def test_v3f1_1_cohort_identity_categorization() -> None:
    """Verify strict partition into Verified Patient, Family Cluster, and Unknown Identity."""
    decomp_path = PROJECT_ROOT / "V3F1_1_REJECTION_DECOMPOSITION.csv"
    with open(decomp_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    patient_samples = [r for r in rows if r["sample_type"] == "Verified patient-level sample"]
    family_samples = [r for r in rows if r["sample_type"] == "Filename-family cluster"]
    unknown_samples = [r for r in rows if r["sample_type"] == "Image-level sample (Unknown identity)"]

    assert len(patient_samples) == 8, f"Expected 8 verified patients, got {len(patient_samples)}"
    assert len(family_samples) == 8, f"Expected 8 family clusters, got {len(family_samples)}"
    assert len(unknown_samples) == 4, f"Expected 4 unknown identity samples, got {len(unknown_samples)}"


def test_v3f1_1_frozen_checkpoints_immutability() -> None:
    """Verify all eight frozen checkpoints and baseline scripts remain untouched."""
    import hashlib

    expected = {
        PROJECT_ROOT.parent / "stage2A_audit" / "renfast_baseline_run" / "checkpoint_best.pt": "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_UNET_seed_20261122_checkpoint.pt": "df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b",
        PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_UNET_seed_20261123_checkpoint.pt": "0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38",
        PROJECT_ROOT.parent / "stage1d_freeze" / "frozen_model_state.pt": "c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53",
        PROJECT_ROOT.parent / "stage1_expression" / "model_cache" / "checkpoints" / "resnet50-11ad3fa6.pth": "11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca",
        PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_ood_feature_stats.json": "b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29",
        PROJECT_ROOT.parent / "prototype" / "PROTO_VALIDATE.py": "0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73",
        PROJECT_ROOT.parent / "prototype" / "PROTO_TESTS.py": "4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07",
    }
    for p, exp_hash in expected.items():
        assert p.is_file(), f"Missing checkpoint: {p}"
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual == exp_hash, f"Hash mismatch for {p}"
