"""RenalFibro-AI V4 — Stage 2.1.2: Independent Forensic Verification Tests.

Executes strictly independent assertions on stored Stage 2.1.1 release artifacts,
masks, partition closure, concordance metrics, stain deconvolution condition, and frozen hashes.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


ROOT = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research")
MASKS_DIR = ROOT / "outputs" / "V4_STAGE2_1_1_CORRECTED" / "masks"
OUTPUTS_DIR = ROOT / "outputs" / "V4_STAGE2_1_1_CORRECTED"
SRC_IMG = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729/.user_uploaded/media_1795233174672_824b6430.jpg")


def test_independent_source_image_and_mask_dimensions():
    """Verify source image and all 10 masks share identical 1024x682 dimensions."""
    assert SRC_IMG.is_file()
    img = cv2.imread(str(SRC_IMG))
    assert img.shape == (682, 1024, 3)

    masks = [
        "tissue_mask", "lumen_void_mask", "dark_artefact_mask", "unclassified_boundary_mask",
        "ai_in_tissue_mask", "collagen_in_tissue_mask", "consensus_fibrosis_mask",
        "ai_only_mask", "collagen_only_mask", "neither_detected_mask"
    ]
    for m in masks:
        npy_path = MASKS_DIR / f"{m}.npy"
        png_path = MASKS_DIR / f"{m}.png"
        assert npy_path.is_file(), f"Missing {npy_path}"
        assert png_path.is_file(), f"Missing {png_path}"

        arr = np.load(npy_path)
        assert arr.shape == (682, 1024), f"Dimension mismatch in {m}: {arr.shape}"
        assert arr.dtype == bool or arr.dtype == np.uint8, f"Unexpected dtype in {m}: {arr.dtype}"


def test_independent_whole_field_partition_exhaustiveness():
    """Verify 4-way whole field partition sums to exactly 698,368 pixels."""
    t = np.load(MASKS_DIR / "tissue_mask.npy").astype(bool)
    v = np.load(MASKS_DIR / "lumen_void_mask.npy").astype(bool)
    a = np.load(MASKS_DIR / "dark_artefact_mask.npy").astype(bool)
    u = np.load(MASKS_DIR / "unclassified_boundary_mask.npy").astype(bool)

    assert int(t.sum()) == 623432
    assert int(v.sum()) == 71774
    assert int(a.sum()) == 28
    assert int(u.sum()) == 3134

    total_sum = int(t.sum()) + int(v.sum()) + int(a.sum()) + int(u.sum())
    assert total_sum == 698368
    assert (t.sum() / 698368.0) * 100.0 == pytest.approx(89.2698, abs=1e-3)


def test_independent_pairwise_mutual_exclusivity():
    """Verify all 6 pairwise category intersections are strictly 0."""
    t = np.load(MASKS_DIR / "tissue_mask.npy").astype(bool)
    v = np.load(MASKS_DIR / "lumen_void_mask.npy").astype(bool)
    a = np.load(MASKS_DIR / "dark_artefact_mask.npy").astype(bool)
    u = np.load(MASKS_DIR / "unclassified_boundary_mask.npy").astype(bool)

    assert int((t & v).sum()) == 0
    assert int((t & a).sum()) == 0
    assert int((t & u).sum()) == 0
    assert int((v & a).sum()) == 0
    assert int((v & u).sum()) == 0
    assert int((a & u).sum()) == 0

    # Exhaustive single assignment
    cov = t.astype(int) + v.astype(int) + a.astype(int) + u.astype(int)
    assert cov.min() == 1
    assert cov.max() == 1


def test_independent_four_region_tissue_decomposition():
    """Verify 4-region internal tissue decomposition closure within T."""
    t = np.load(MASKS_DIR / "tissue_mask.npy").astype(bool)
    c = np.load(MASKS_DIR / "consensus_fibrosis_mask.npy").astype(bool)
    ai_only = np.load(MASKS_DIR / "ai_only_mask.npy").astype(bool)
    col_only = np.load(MASKS_DIR / "collagen_only_mask.npy").astype(bool)
    neither = np.load(MASKS_DIR / "neither_detected_mask.npy").astype(bool)

    assert int(c.sum()) == 119379
    assert int(ai_only.sum()) == 35487
    assert int(col_only.sum()) == 17308
    assert int(neither.sum()) == 451258

    t_decomp_sum = int(c.sum()) + int(ai_only.sum()) + int(col_only.sum()) + int(neither.sum())
    assert t_decomp_sum == int(t.sum()) == 623432


def test_independent_dice_iou_analytical_identity():
    """Verify Dice and IoU calculations and the identity Dice = 2*IoU/(1+IoU)."""
    c = np.load(MASKS_DIR / "consensus_fibrosis_mask.npy").astype(bool)
    ai_in_t = np.load(MASKS_DIR / "ai_in_tissue_mask.npy").astype(bool)
    col_in_t = np.load(MASKS_DIR / "collagen_in_tissue_mask.npy").astype(bool)

    intersection = int(c.sum())
    ai_sum = int(ai_in_t.sum())
    col_sum = int(col_in_t.sum())
    union = ai_sum + col_sum - intersection

    dice = (2.0 * intersection) / (ai_sum + col_sum)
    iou = float(intersection) / float(union)

    assert round(dice, 4) == 0.8189
    assert round(iou, 4) == 0.6934

    expected_dice = (2.0 * iou) / (1.0 + iou)
    assert abs(dice - expected_dice) < 1e-6


def test_independent_stain_matrix_invertibility():
    """Verify Masson's Trichrome stain matrix is invertible and well-conditioned."""
    cfg_p = Path("D:/patent/RenalFibro_AI_v2/config/stain_config.yaml")
    cfg = yaml.safe_load(cfg_p.read_text(encoding="utf-8"))["stains"]["massons_trichrome"]
    mat = np.array(cfg["stain_matrix"], dtype=np.float64)

    # Normalize rows
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norm_mat = mat / norms

    det = np.linalg.det(norm_mat)
    cond = np.linalg.cond(norm_mat)

    assert abs(det) > 1e-3, f"Singular matrix: det={det}"
    assert cond < 100.0, f"Ill-conditioned matrix: cond={cond}"


def test_independent_frozen_checkpoint_immutability():
    """Verify frozen baseline checkpoint has not been altered."""
    ckpt_path = Path("D:/patent/stage2A_audit/renfast_baseline_run/checkpoint_best.pt")
    assert ckpt_path.is_file()
    actual_hash = sha256_file(ckpt_path)
    expected_hash = "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb"
    assert actual_hash.lower() == expected_hash.lower(), f"Baseline checkpoint hash mismatch: {actual_hash}"
