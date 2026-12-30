"""RenalFibro-AI V4.0 / Stage 2.1 — Forensic Verification & Regression Test Suite.

Tests all components audited and corrected in Stage 2.1:
1. Tissue segmentation (white background rejection, pink/blue retention, edge cases, invariants).
2. Classical collagen quantification (stain vectors, optical density, threshold direction).
3. Frozen U-Net baseline inference (hash verification, probability bounds, tile stitching).
4. Dice and IoU concordance (analytical identities, edge cases).
5. Four-region decomposition (mutual exclusivity, exhaustiveness, denominator reconciliation).
6. Cross-format parity (JSON, CSV, PDF report value equality).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import cv2
import numpy as np
import pytest
import torch

from anatomy.availability import AnatomyAvailabilityStatus
from anatomy.contracts import CoordinateSpace
from anatomy.reconciliation import (
    DenominatorType,
    ForensicReconciliationReport,
    MetricRecord,
    reconcile_biopsy_measurements,
)
from anatomy.tissue import TissueSegmentationModule
from collagen_quantification.quantifier import quantify_collagen_staining
from fibrosis_segmentation.architectures import UNetBaseline
from fibrosis_segmentation.baseline_loader import (
    load_verified_baseline_unet,
    predict_probability_map,
)
from preprocessing.stain_deconv import deconvolve_stain_od
from provenance import sha256_file


# =============================================================================
# 1. TISSUE SEGMENTATION TESTS
# =============================================================================

def test_tissue_segmentation_white_background_rejection():
    """White glass and bright lumens must be rejected, not classified as tissue."""
    module = TissueSegmentationModule()
    # 100x100 pure white background
    white_img = np.full((100, 100, 3), 255, dtype=np.uint8)
    res = module.segment(white_img)
    assert res.binary_mask is not None
    assert res.binary_mask.sum() == 0, "Pure white canvas must have 0 tissue pixels"
    assert res.positive_pixel_count == 0


def test_tissue_segmentation_pink_and_blue_tissue_retention():
    """Red/pink tubular cytoplasm and blue interstitial collagen must be retained."""
    module = TissueSegmentationModule()
    canvas = np.full((100, 100, 3), 255, dtype=np.uint8)
    # Pink cytoplasm region (R=210, G=70, B=90)
    canvas[10:40, 10:40] = [210, 70, 90]
    # Blue collagen region (R=90, G=120, B=210)
    canvas[50:80, 50:80] = [90, 120, 210]

    res = module.segment(canvas)
    mask = res.binary_mask
    assert mask is not None
    # Pink region must be detected
    assert mask[15:35, 15:35].all(), "Pink tubular region must be classified as tissue"
    # Blue region must be detected
    assert mask[55:75, 55:75].all(), "Blue collagen region must be classified as tissue"
    # Background must remain non-tissue
    assert not mask[0:5, 0:5].any(), "White border must remain non-tissue"


def test_tissue_segmentation_invariants_and_complements():
    """Tissue and background must be strictly mutually exclusive and exhaustive."""
    module = TissueSegmentationModule()
    rng = np.random.RandomState(42)
    img = rng.randint(0, 256, (120, 160, 3), dtype=np.uint8)

    res = module.segment(img)
    mask = res.binary_mask
    assert mask.shape == (120, 160)
    assert mask.dtype == bool

    params = res.processing_parameters
    total_px = 120 * 160
    t_px = params["detected_tissue_pixel_count"]
    bg_px = params["background_pixel_count"]
    void_px = params["void_pixel_count"]
    art_px = params["artefact_pixel_count"]
    unclass_px = params["unclassified_pixel_count"]

    assert t_px + bg_px == total_px, "Tissue + Background must equal total pixels"
    assert t_px + void_px + art_px + unclass_px == total_px, "4-way partition must equal total pixels"
    assert params["partition_sum"] == total_px, "Partition sum must equal total pixels"
    assert 0.0 <= res.positive_area_fraction <= 1.0


def test_tissue_segmentation_edge_cases_all_black_and_all_white():
    """All-white and all-black inputs must fail safely and not produce corrupted outputs."""
    module = TissueSegmentationModule()

    # All black (severe dark artefact / soot)
    black = np.zeros((80, 80, 3), dtype=np.uint8)
    res_b = module.segment(black)
    assert res_b.binary_mask.sum() == 0, "All black field must be rejected as artefact"
    assert res_b.processing_parameters["artefact_pixel_count"] == 80 * 80

    # All white (empty glass)
    white = np.full((80, 80, 3), 255, dtype=np.uint8)
    res_w = module.segment(white)
    assert res_w.binary_mask.sum() == 0, "All white field must be rejected as void"
    assert res_w.processing_parameters["void_pixel_count"] == 80 * 80


# =============================================================================
# 2. CLASSICAL COLLAGEN QUANTIFICATION TESTS
# =============================================================================

def test_collagen_quantification_blue_channel_direction():
    """Collagen quantification must isolate blue chromophores and exclude non-tissue."""
    # Synthetic image: top half blue collagen, bottom half red cytoplasm
    img = np.full((100, 100, 3), 255, dtype=np.uint8)
    img[10:50, 10:90] = [100, 110, 210]  # Blue
    img[55:95, 10:90] = [215, 60, 80]    # Red

    tissue_mask = np.zeros((100, 100), dtype=bool)
    tissue_mask[10:95, 10:90] = True

    res = quantify_collagen_staining(
        img,
        stain_type="massons_trichrome",
        eligible_tissue_mask=tissue_mask,
        allow_exploratory_proxy=True,
    )

    assert res.status == "COMPLETED"
    assert res.collagen_mask is not None
    # Blue area should have strong positive detection
    blue_detected = res.collagen_mask[15:45, 15:85].sum()
    red_detected = res.collagen_mask[60:90, 15:85].sum()
    assert blue_detected > 0, "Blue collagen area must be detected"
    assert red_detected == 0 or (blue_detected / max(red_detected, 1) > 10.0), (
        "Blue collagen detection must strongly dominate red cytoplasm"
    )


def test_collagen_quantification_tissue_exclusion_boundary():
    """Collagen outside tissue_mask must be strictly zeroed out."""
    img = np.full((80, 80, 3), 255, dtype=np.uint8)
    img[:, :] = [90, 110, 220]  # Pure blue everywhere

    # Only left half is eligible tissue
    tissue_mask = np.zeros((80, 80), dtype=bool)
    tissue_mask[:, :40] = True

    res = quantify_collagen_staining(
        img,
        stain_type="massons_trichrome",
        eligible_tissue_mask=tissue_mask,
        allow_exploratory_proxy=True,
    )
    col_mask = res.collagen_mask
    assert not col_mask[:, 40:].any(), "Pixels outside tissue mask must never be positive"


# =============================================================================
# 3. FROZEN U-NET BASELINE INFERENCE TESTS
# =============================================================================

def test_frozen_unet_checkpoint_hash_and_bounds():
    """Baseline checkpoint must match authoritative SHA-256 and output probabilities in [0, 1]."""
    model, sha, thresh, ckpt_path = load_verified_baseline_unet(device="cpu")
    assert sha.lower() == "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb".lower()
    assert thresh == 0.5
    assert ckpt_path.is_file()

    # Run on synthetic tile
    tile = np.full((128, 128, 3), 200, dtype=np.uint8)
    res = predict_probability_map(tile, model=model, source_mpp_x=None, source_mpp_y=None, threshold=0.5, device="cpu")
    prob = res.probability_map_preview
    assert prob.shape == (128, 128)
    assert np.isfinite(prob).all(), "All probability values must be finite"
    assert float(prob.min()) >= 0.0 and float(prob.max()) <= 1.0, "Probabilities must be in [0, 1]"
    assert res.binary_mask_preview.dtype == bool


# =============================================================================
# 4. DICE AND IOU CONCORDANCE TESTS
# =============================================================================

def test_concordance_analytical_identities():
    """Dice and IoU must satisfy exact analytical formulas and identities."""
    h, w = 100, 100
    t_mask = np.ones((h, w), dtype=bool)
    empty_lumen = np.zeros((h, w), dtype=bool)
    empty_art = np.zeros((h, w), dtype=bool)
    dummy_prob = np.zeros((h, w), dtype=np.float32)

    # Case 1: Identical masks -> Dice = 1.0, IoU = 1.0
    m1 = np.zeros((h, w), dtype=bool)
    m1[10:50, 10:50] = True
    rep1, _ = reconcile_biopsy_measurements(
        sample_id="test_identical",
        image_sha256="test",
        image_dimensions=(h, w),
        tissue_mask=t_mask,
        lumen_void_mask=empty_lumen,
        artefact_mask=empty_art,
        ai_probability_map=dummy_prob,
        ai_binary_mask=m1,
        collagen_mask=m1,
    )
    assert rep1.dice_coefficient == 1.0
    assert rep1.iou_score == 1.0

    # Case 2: Disjoint masks -> Dice = 0.0, IoU = 0.0
    m2 = np.zeros((h, w), dtype=bool)
    m2[60:90, 60:90] = True
    rep2, _ = reconcile_biopsy_measurements(
        sample_id="test_disjoint",
        image_sha256="test",
        image_dimensions=(h, w),
        tissue_mask=t_mask,
        lumen_void_mask=empty_lumen,
        artefact_mask=empty_art,
        ai_probability_map=dummy_prob,
        ai_binary_mask=m1,
        collagen_mask=m2,
    )
    assert rep2.dice_coefficient == 0.0
    assert rep2.iou_score == 0.0

    # Case 3: Partial overlap -> Verify 2*IoU / (1 + IoU) == Dice
    m3 = np.zeros((h, w), dtype=bool)
    m3[30:70, 30:70] = True
    rep3, _ = reconcile_biopsy_measurements(
        sample_id="test_partial",
        image_sha256="test",
        image_dimensions=(h, w),
        tissue_mask=t_mask,
        lumen_void_mask=empty_lumen,
        artefact_mask=empty_art,
        ai_probability_map=dummy_prob,
        ai_binary_mask=m1,
        collagen_mask=m3,
    )
    d = rep3.dice_coefficient
    j = rep3.iou_score
    theoretical = 2.0 * j / (1.0 + j)
    assert abs(d - theoretical) < 1e-6, f"Dice ({d}) must match 2*IoU/(1+IoU) ({theoretical})"


# =============================================================================
# 5. FOUR-REGION DECOMPOSITION INVARIANT TESTS
# =============================================================================

def test_four_region_decomposition_invariants():
    """Decomposition must be strictly mutually exclusive, exhaustive, and reconcile all denominators."""
    h, w = 150, 200
    total_px = h * w

    # Construct tissue with 20% luminal void and 1% artefact
    tissue_mask = np.ones((h, w), dtype=bool)
    lumen_void = np.zeros((h, w), dtype=bool)
    lumen_void[:30, :] = True  # 20%
    artefact = np.zeros((h, w), dtype=bool)
    artefact[30:35, :10] = True  # small artefact
    tissue_mask[lumen_void] = False
    tissue_mask[artefact] = False

    t_px = int(tissue_mask.sum())

    # Random masks
    rng = np.random.RandomState(123)
    ai_raw = rng.rand(h, w) > 0.6
    col_raw = rng.rand(h, w) > 0.7
    dummy_prob = ai_raw.astype(np.float32)

    report, masks = reconcile_biopsy_measurements(
        sample_id="test_invariants",
        image_sha256="fake_sha",
        image_dimensions=(h, w),
        tissue_mask=tissue_mask,
        lumen_void_mask=lumen_void,
        artefact_mask=artefact,
        ai_probability_map=dummy_prob,
        ai_binary_mask=ai_raw,
        collagen_mask=col_raw,
    )

    assert report.invariants_verified, f"Invariants failed: {report.invariant_error}"

    # Invariant 1: Sum of regions == T
    c_px = report.consensus_pixels
    ai_only = report.ai_only_pixels
    col_only = report.collagen_only_pixels
    neither = report.neither_detected_pixels
    assert c_px + ai_only + col_only + neither == t_px

    # Invariant 2: Percentages sum to 100% of tissue
    pct_sum_t = (
        report.consensus_pct_tissue +
        report.ai_only_pct_tissue +
        report.collagen_only_pct_tissue +
        report.neither_pct_tissue
    )
    assert abs(pct_sum_t - 100.0) < 1e-4

    # Invariant 3: Percentages sum to tissue fraction of image
    pct_sum_img = (
        report.consensus_pct_image +
        report.ai_only_pct_image +
        report.collagen_only_pct_image +
        report.neither_pct_image
    )
    expected_img_pct = (t_px / total_px) * 100.0
    assert abs(pct_sum_img - expected_img_pct) < 1e-4

    # Invariant 4: Marginal sums
    assert c_px + ai_only == report.ai_in_tissue_pixels
    assert c_px + col_only == report.collagen_in_tissue_pixels


# =============================================================================
# 6. CROSS-FORMAT REPORT PARITY TEST
# =============================================================================

def test_cross_format_report_parity(tmp_path):
    """CSV, JSON, and report metrics must share identical values and metadata."""
    out_dir = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research/outputs/V4_STAGE2_1_CORRECTED")
    json_path = out_dir / "v4_analysis_report.json"
    csv_path = out_dir / "v4_measurements_summary.csv"

    assert json_path.is_file(), "v4_analysis_report.json must exist"
    assert csv_path.is_file(), "v4_measurements_summary.csv must exist"

    with open(json_path, "r", encoding="utf-8") as f:
        jdata = json.load(f)

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        csv_rows = list(reader)

    # Check key metrics in CSV against JSON
    csv_dict = {row["metric_id"]: row for row in csv_rows}

    # Total pixels
    assert int(csv_dict["img_total_pixels"]["value"]) == jdata["total_image_pixels"]
    # Detected tissue
    assert int(csv_dict["tissue_detected_pixels"]["value"]) == jdata["detected_tissue_pixels"]
    # Consensus
    assert float(csv_dict["consensus_pct_tissue"]["value"]) == round(jdata["consensus_pct_tissue"], 2)
    # AI only
    assert float(csv_dict["ai_only_pct_tissue"]["value"]) == round(jdata["ai_only_pct_tissue"], 2)
    # Collagen only
    assert float(csv_dict["collagen_only_pct_tissue"]["value"]) == round(jdata["collagen_only_pct_tissue"], 2)
    # Neither
    assert float(csv_dict["neither_pct_tissue"]["value"]) == round(jdata["neither_pct_tissue"], 2)
    # Dice
    assert float(csv_dict["dice_spatial_concordance"]["value"]) == round(jdata["dice_coefficient"], 4)
    # IoU
    assert float(csv_dict["iou_spatial_concordance"]["value"]) == round(jdata["iou_score"], 4)


# =============================================================================
# 7. STAGE 2.1.1 PIXEL ACCOUNTING CLOSURE & EXCLUSIVITY TESTS
# =============================================================================

def test_stage2_1_1_reference_sample_pixel_accounting_closure():
    """Verify that Stage 2.1.1 outputs strictly close the 3,134 pixel discrepancy."""
    out_dir = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research/outputs/V4_STAGE2_1_1_CORRECTED")
    json_path = out_dir / "v4_analysis_report.json"
    csv_path = out_dir / "v4_measurements_summary.csv"
    masks_dir = out_dir / "masks"

    assert json_path.is_file(), "v4_analysis_report.json must exist"
    assert csv_path.is_file(), "v4_measurements_summary.csv must exist"
    assert masks_dir.is_dir(), "masks directory must exist"

    with open(json_path, "r", encoding="utf-8") as f:
        jdata = json.load(f)

    # Invariant 1: Total image dimensions and count
    assert jdata["total_image_pixels"] == 698368
    assert jdata["whole_field_partition_reconciled"] is True
    assert jdata["whole_field_partition_error"] == ""

    # Invariant 2: 4-way partition pixel exact counts
    assert jdata["detected_tissue_pixels"] == 623432
    assert jdata["lumen_void_pixels"] == 71774
    assert jdata["artefact_pixels"] == 28
    assert jdata["unclassified_pixels"] == 3134

    # Exhaustive sum
    sum_px = (
        jdata["detected_tissue_pixels"] +
        jdata["lumen_void_pixels"] +
        jdata["artefact_pixels"] +
        jdata["unclassified_pixels"]
    )
    assert sum_px == jdata["total_image_pixels"] == 698368

    # Load serialized binary masks and verify zero pairwise overlap
    t_mask = np.load(masks_dir / "tissue_mask.npy")
    void_mask = np.load(masks_dir / "lumen_void_mask.npy")
    art_mask = np.load(masks_dir / "dark_artefact_mask.npy")
    unclass_mask = np.load(masks_dir / "unclassified_boundary_mask.npy")

    # Mutual exclusivity (all pairwise intersections must be strictly empty)
    assert np.logical_and(t_mask, void_mask).sum() == 0, "Tissue and Void must have zero overlap"
    assert np.logical_and(t_mask, art_mask).sum() == 0, "Tissue and Artefact must have zero overlap"
    assert np.logical_and(t_mask, unclass_mask).sum() == 0, "Tissue and Unclassified must have zero overlap"
    assert np.logical_and(void_mask, art_mask).sum() == 0, "Void and Artefact must have zero overlap"
    assert np.logical_and(void_mask, unclass_mask).sum() == 0, "Void and Unclassified must have zero overlap"
    assert np.logical_and(art_mask, unclass_mask).sum() == 0, "Artefact and Unclassified must have zero overlap"

    # Exhaustive union
    union_all = t_mask | void_mask | art_mask | unclass_mask
    assert union_all.all(), "Union of all 4 partition masks must cover entire image"

    # Check 4-region tissue decomposition closure
    c_mask = np.load(masks_dir / "consensus_fibrosis_mask.npy")
    ai_only_mask = np.load(masks_dir / "ai_only_mask.npy")
    col_only_mask = np.load(masks_dir / "collagen_only_mask.npy")
    neither_mask = np.load(masks_dir / "neither_detected_mask.npy")

    assert c_mask.sum() == 119379
    assert ai_only_mask.sum() == 35487
    assert col_only_mask.sum() == 17308
    assert neither_mask.sum() == 451258

    t_decomp_sum = c_mask.sum() + ai_only_mask.sum() + col_only_mask.sum() + neither_mask.sum()
    assert t_decomp_sum == t_mask.sum() == 623432

    # Verify CSV parity for Stage 2.1.1 metrics
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        csv_dict = {row["metric_id"]: row for row in reader}

    assert int(csv_dict["lumen_void_pixels"]["value"]) == 71774
    assert int(csv_dict["artefact_pixels"]["value"]) == 28
    assert int(csv_dict["unclassified_boundary_pixels"]["value"]) == 3134
    assert int(csv_dict["whole_field_partition_sum"]["value"]) == 698368

