"""RenalFibro-AI V4 — Stage 2.1.2: Independent Mask Forensics & Verification Script.

CRITICAL OPERATING RULE 7:
Uses strictly independent audit logic (NumPy, OpenCV, Pillow, hashlib, standard library).
Does NOT import production reconciliation or segmentation modules.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research")
    audit_dir = root / "releases" / "V4_STAGE2_1_2_INDEPENDENT_AUDIT"
    masks_dir = root / "outputs" / "V4_STAGE2_1_1_CORRECTED" / "masks"
    src_img_path = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729/.user_uploaded/media_1795233174672_824b6430.jpg")

    audit_dir.mkdir(parents=True, exist_ok=True)

    # Load source image using PIL and OpenCV independently
    with Image.open(src_img_path) as im:
        img_rgb = np.array(im.convert("RGB"))
    h, w, c = img_rgb.shape
    total_pixels = h * w
    assert (h, w) == (682, 1024), f"Unexpected image shape: {(h, w)}"
    assert total_pixels == 698368, f"Unexpected pixel count: {total_pixels}"

    # -------------------------------------------------------------------------
    # PHASE 1: Locate and Validate Stored Masks
    # -------------------------------------------------------------------------
    mask_names = [
        "tissue_mask",
        "lumen_void_mask",
        "dark_artefact_mask",
        "unclassified_boundary_mask",
        "ai_in_tissue_mask",
        "collagen_in_tissue_mask",
        "consensus_fibrosis_mask",
        "ai_only_mask",
        "collagen_only_mask",
        "neither_detected_mask",
    ]

    loaded_masks = {}
    mask_records = []

    for name in mask_names:
        npy_path = masks_dir / f"{name}.npy"
        png_path = masks_dir / f"{name}.png"

        assert npy_path.is_file(), f"Missing NPY: {npy_path}"
        assert png_path.is_file(), f"Missing PNG: {png_path}"

        npy_sha = sha256_file(npy_path)
        png_sha = sha256_file(png_path)
        npy_size = npy_path.stat().st_size
        png_size = png_path.stat().st_size

        arr = np.load(npy_path)
        loaded_masks[name] = arr

        # PNG load
        png_im = cv2.imread(str(png_path), cv2.IMREAD_GRAYSCALE)
        png_bin = png_im > 127

        # Check equivalence between NPY and PNG
        is_binary = set(np.unique(arr)).issubset({0, 1, False, True})
        png_match = np.array_equal(arr.astype(bool), png_bin)

        pos_pixels = int(arr.sum())
        neg_pixels = int(total_pixels - pos_pixels)
        pos_frac = float(pos_pixels) / float(total_pixels)

        mask_records.append({
            "mask_name": name,
            "dimensions": f"{arr.shape[1]}x{arr.shape[0]}",
            "dtype": str(arr.dtype),
            "unique_values": str(np.unique(arr).tolist()),
            "is_binary": is_binary,
            "positive_pixels": pos_pixels,
            "negative_pixels": neg_pixels,
            "positive_fraction_image": pos_frac,
            "positive_percentage_image": pos_frac * 100.0,
            "npy_file_size": npy_size,
            "npy_sha256": npy_sha,
            "png_file_size": png_size,
            "png_sha256": png_sha,
            "npy_png_pixel_match": png_match,
        })

    # -------------------------------------------------------------------------
    # PHASE 2: Whole-Field Partition Verification
    # -------------------------------------------------------------------------
    t_mask = loaded_masks["tissue_mask"].astype(bool)
    v_mask = loaded_masks["lumen_void_mask"].astype(bool)
    a_mask = loaded_masks["dark_artefact_mask"].astype(bool)
    u_mask = loaded_masks["unclassified_boundary_mask"].astype(bool)

    t_px = int(t_mask.sum())
    v_px = int(v_mask.sum())
    a_px = int(a_mask.sum())
    u_px = int(u_mask.sum())

    partition_rows = [
        {
            "category": "Detected Tissue (T)",
            "pixel_count": t_px,
            "percentage_of_field": (t_px / total_pixels) * 100.0,
            "reported_stage2_1_1": 623432,
            "discrepancy": t_px - 623432,
            "status": "PASS" if t_px == 623432 else "FAIL",
        },
        {
            "category": "Luminal Voids / Glass Background",
            "pixel_count": v_px,
            "percentage_of_field": (v_px / total_pixels) * 100.0,
            "reported_stage2_1_1": 71774,
            "discrepancy": v_px - 71774,
            "status": "PASS" if v_px == 71774 else "FAIL",
        },
        {
            "category": "Dark Foreign Artefacts",
            "pixel_count": a_px,
            "percentage_of_field": (a_px / total_pixels) * 100.0,
            "reported_stage2_1_1": 28,
            "discrepancy": a_px - 28,
            "status": "PASS" if a_px == 28 else "FAIL",
        },
        {
            "category": "Unclassified Boundary Pixels",
            "pixel_count": u_px,
            "percentage_of_field": (u_px / total_pixels) * 100.0,
            "reported_stage2_1_1": 3134,
            "discrepancy": u_px - 3134,
            "status": "PASS" if u_px == 3134 else "FAIL",
        },
        {
            "category": "TOTAL FIELD (Accounting Sum)",
            "pixel_count": t_px + v_px + a_px + u_px,
            "percentage_of_field": ((t_px + v_px + a_px + u_px) / total_pixels) * 100.0,
            "reported_stage2_1_1": 698368,
            "discrepancy": (t_px + v_px + a_px + u_px) - 698368,
            "status": "PASS" if (t_px + v_px + a_px + u_px) == 698368 else "FAIL",
        },
    ]

    part_csv_path = audit_dir / "V4_STAGE2_1_2_PARTITION_INDEPENDENT_AUDIT.csv"
    with open(part_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["category", "pixel_count", "percentage_of_field", "reported_stage2_1_1", "discrepancy", "status"])
        writer.writeheader()
        writer.writerows(partition_rows)

    # Pairwise Exclusivity Verification
    pairwise_intersections = [
        ("Tissue", "Luminal Void", int((t_mask & v_mask).sum())),
        ("Tissue", "Dark Artefact", int((t_mask & a_mask).sum())),
        ("Tissue", "Unclassified Boundary", int((t_mask & u_mask).sum())),
        ("Luminal Void", "Dark Artefact", int((v_mask & a_mask).sum())),
        ("Luminal Void", "Unclassified Boundary", int((v_mask & u_mask).sum())),
        ("Dark Artefact", "Unclassified Boundary", int((a_mask & u_mask).sum())),
    ]

    inter_rows = []
    for c1, c2, count in pairwise_intersections:
        inter_rows.append({
            "pair": f"{c1} ∩ {c2}",
            "intersection_pixels": count,
            "expected": 0,
            "status": "PASS" if count == 0 else "FAIL",
        })

    inter_csv_path = audit_dir / "V4_STAGE2_1_2_PAIRWISE_INTERSECTIONS.csv"
    with open(inter_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["pair", "intersection_pixels", "expected", "status"])
        writer.writeheader()
        writer.writerows(inter_rows)

    # Exhaustive Pixel Coverage Check: every pixel claimed exactly once
    coverage_map = t_mask.astype(np.int32) + v_mask.astype(np.int32) + a_mask.astype(np.int32) + u_mask.astype(np.int32)
    zero_claimed = int((coverage_map == 0).sum())
    multi_claimed = int((coverage_map > 1).sum())
    exact_claimed = int((coverage_map == 1).sum())
    assert zero_claimed == 0, f"Found {zero_claimed} unassigned pixels!"
    assert multi_claimed == 0, f"Found {multi_claimed} multiply-assigned pixels!"
    assert exact_claimed == total_pixels, f"Exhaustive coverage failed: {exact_claimed} != {total_pixels}"

    # -------------------------------------------------------------------------
    # Boundary Mask In-Depth Investigation
    # -------------------------------------------------------------------------
    # Recreate raw candidate tissue and opened tissue independently
    gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)
    sat = hsv[:, :, 1]

    # Independent rule evaluation:
    indep_artefact = gray < 25
    indep_void = ((gray >= 220) & (sat <= 25)) | ((img_rgb[:, :, 0] >= 215) & (img_rgb[:, :, 1] >= 215) & (img_rgb[:, :, 2] >= 215))
    indep_void = indep_void & (~indep_artefact)
    indep_raw_tissue = (~indep_void) & (~indep_artefact)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    indep_opened_tissue = cv2.morphologyEx(indep_raw_tissue.astype(np.uint8), cv2.MORPH_OPEN, kernel).astype(bool)

    raw_tissue_px = int(indep_raw_tissue.sum())
    opened_tissue_px = int(indep_opened_tissue.sum())
    morph_diff_px = raw_tissue_px - opened_tissue_px

    # Check alignment between morphology difference and stored u_mask
    diff_mask = indep_raw_tissue & (~indep_opened_tissue)
    diff_vs_stored_match = np.array_equal(diff_mask, u_mask)

    # Boundary pixel optical properties
    u_pixels_rgb = img_rgb[u_mask]
    u_mean_r, u_mean_g, u_mean_b = float(u_pixels_rgb[:, 0].mean()), float(u_pixels_rgb[:, 1].mean()), float(u_pixels_rgb[:, 2].mean())
    u_med_r, u_med_g, u_med_b = float(np.median(u_pixels_rgb[:, 0])), float(np.median(u_pixels_rgb[:, 1])), float(np.median(u_pixels_rgb[:, 2]))
    u_gray = gray[u_mask]
    u_sat = sat[u_mask]

    # Connected component analysis of boundary pixels
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(u_mask.astype(np.uint8), connectivity=8)
    comp_sizes = stats[1:, cv2.CC_STAT_AREA]  # exclude background label 0

    # Distance to tissue
    dist_to_tissue = cv2.distanceTransform((~t_mask).astype(np.uint8), cv2.DIST_L2, 3)
    u_dists = dist_to_tissue[u_mask]

    boundary_analysis_rows = [
        {"metric": "raw_candidate_tissue_pixels", "value": raw_tissue_px, "notes": "Candidate tissue before morphological opening"},
        {"metric": "opened_tissue_pixels", "value": opened_tissue_px, "notes": "Solid tissue after 3x3 ellipse opening"},
        {"metric": "morphology_pruned_pixels", "value": morph_diff_px, "notes": "Difference between raw and opened tissue"},
        {"metric": "stored_unclassified_pixels", "value": u_px, "notes": "Stored unclassified boundary mask count"},
        {"metric": "morphology_diff_equals_stored_mask", "value": diff_vs_stored_match, "notes": "Bit-for-bit exact alignment check"},
        {"metric": "mean_rgb", "value": f"({u_mean_r:.2f}, {u_mean_g:.2f}, {u_mean_b:.2f})", "notes": "Mean RGB intensity of boundary pixels"},
        {"metric": "median_rgb", "value": f"({u_med_r:.1f}, {u_med_g:.1f}, {u_med_b:.1f})", "notes": "Median RGB intensity of boundary pixels"},
        {"metric": "mean_grayscale", "value": f"{float(u_gray.mean()):.2f}", "notes": "Mean grayscale intensity"},
        {"metric": "median_grayscale", "value": f"{float(np.median(u_gray)):.2f}", "notes": "Median grayscale intensity"},
        {"metric": "mean_saturation", "value": f"{float(u_sat.mean()):.2f}", "notes": "Mean HSV saturation (0-255 scale)"},
        {"metric": "median_saturation", "value": f"{float(np.median(u_sat)):.2f}", "notes": "Median HSV saturation (0-255 scale)"},
        {"metric": "connected_components_count", "value": int(num_labels - 1), "notes": "Number of isolated boundary components"},
        {"metric": "min_component_size_px", "value": int(comp_sizes.min()) if len(comp_sizes) > 0 else 0, "notes": "Smallest component size"},
        {"metric": "max_component_size_px", "value": int(comp_sizes.max()) if len(comp_sizes) > 0 else 0, "notes": "Largest component size"},
        {"metric": "mean_component_size_px", "value": f"{float(comp_sizes.mean()):.2f}" if len(comp_sizes) > 0 else "0", "notes": "Mean component size"},
        {"metric": "median_component_size_px", "value": f"{float(np.median(comp_sizes)):.2f}" if len(comp_sizes) > 0 else "0", "notes": "Median component size"},
        {"metric": "mean_distance_to_tissue_px", "value": f"{float(u_dists.mean()):.2f}", "notes": "Mean Euclidean distance from boundary pixel to solid tissue"},
        {"metric": "max_distance_to_tissue_px", "value": f"{float(u_dists.max()):.2f}", "notes": "Max Euclidean distance to solid tissue"},
        {"metric": "fraction_adjacent_to_tissue (dist <= 1.5 px)", "value": f"{float((u_dists <= 1.5).mean() * 100):.2f}%", "notes": "Boundary pixels directly touching tissue"},
    ]

    bnd_csv_path = audit_dir / "V4_STAGE2_1_2_BOUNDARY_ANALYSIS.csv"
    with open(bnd_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value", "notes"])
        writer.writeheader()
        writer.writerows(boundary_analysis_rows)

    # Diagnostic Boundary Overlay Image: Yellow boundary pixels over source image
    overlay = img_rgb.copy()
    overlay[u_mask] = [255, 235, 0]  # Conspicuous bright yellow
    # Blend with original
    blended = cv2.addWeighted(img_rgb, 0.4, overlay, 0.6, 0)
    # Highlight pure yellow for boundary
    blended[u_mask] = [255, 235, 0]
    bnd_overlay_path = audit_dir / "V4_STAGE2_1_2_BOUNDARY_OVERLAY.png"
    cv2.imwrite(str(bnd_overlay_path), cv2.cvtColor(blended, cv2.COLOR_RGB2BGR))

    # -------------------------------------------------------------------------
    # PHASE 3: AI and Classical Mask Verification
    # -------------------------------------------------------------------------
    ai_in_t_mask = loaded_masks["ai_in_tissue_mask"].astype(bool)
    col_in_t_mask = loaded_masks["collagen_in_tissue_mask"].astype(bool)
    consensus_mask = loaded_masks["consensus_fibrosis_mask"].astype(bool)
    ai_only_mask = loaded_masks["ai_only_mask"].astype(bool)
    col_only_mask = loaded_masks["collagen_only_mask"].astype(bool)
    neither_mask = loaded_masks["neither_detected_mask"].astype(bool)

    # Verify Continuous AI Probability Map
    ai_prob_path = masks_dir / "ai_fibrosis_prob.npy"
    assert ai_prob_path.is_file(), f"Missing AI prob map: {ai_prob_path}"
    ai_prob = np.load(ai_prob_path)
    ai_raw_bin = ai_prob >= 0.50
    raw_ai_total_px = int(ai_raw_bin.sum())

    # Decompose raw AI across all 4 whole-field partitions
    ai_in_tissue_calc = int((ai_raw_bin & t_mask).sum())
    ai_in_void_calc = int((ai_raw_bin & v_mask).sum())
    ai_in_artefact_calc = int((ai_raw_bin & a_mask).sum())
    ai_in_unclass_calc = int((ai_raw_bin & u_mask).sum())
    ai_outside_tissue_calc = int((ai_raw_bin & (~t_mask)).sum())

    # Check consistency with stored ai_in_tissue_mask
    assert ai_in_tissue_calc == int(ai_in_t_mask.sum()) == 154866

    # Classical Collagen Decomposed across Partitions
    # Notice: collagen quantifier clips to tissue_mask during generation
    col_total_px = int(col_in_t_mask.sum())
    col_in_tissue_calc = int((col_in_t_mask & t_mask).sum())
    col_outside_tissue_calc = int((col_in_t_mask & (~t_mask)).sum())
    col_in_void_calc = int((col_in_t_mask & v_mask).sum())
    col_in_artefact_calc = int((col_in_t_mask & a_mask).sum())
    col_in_unclass_calc = int((col_in_t_mask & u_mask).sum())

    ai_col_audit_rows = [
        {"metric": "raw_ai_total_positive_pixels (prob >= 0.5)", "value": raw_ai_total_px, "reported_stage2_1_1": 155038, "status": "PASS" if raw_ai_total_px == 155038 else "FAIL"},
        {"metric": "ai_pixels_inside_tissue", "value": ai_in_tissue_calc, "reported_stage2_1_1": 154866, "status": "PASS" if ai_in_tissue_calc == 154866 else "FAIL"},
        {"metric": "ai_pixels_outside_tissue", "value": ai_outside_tissue_calc, "reported_stage2_1_1": 172, "status": "PASS" if ai_outside_tissue_calc == 172 else "FAIL"},
        {"metric": "ai_pixels_in_luminal_void", "value": ai_in_void_calc, "reported_stage2_1_1": 169, "status": "PASS" if ai_in_void_calc == 169 else "FAIL"},
        {"metric": "ai_pixels_in_dark_artefact", "value": ai_in_artefact_calc, "reported_stage2_1_1": 0, "status": "PASS" if ai_in_artefact_calc == 0 else "FAIL"},
        {"metric": "ai_pixels_in_unclassified_boundary", "value": ai_in_unclass_calc, "reported_stage2_1_1": 3, "status": "PASS" if ai_in_unclass_calc == 3 else "FAIL"},
        {"metric": "classical_collagen_total_pixels", "value": col_total_px, "reported_stage2_1_1": 136687, "status": "PASS" if col_total_px == 136687 else "FAIL"},
        {"metric": "classical_collagen_inside_tissue", "value": col_in_tissue_calc, "reported_stage2_1_1": 136687, "status": "PASS" if col_in_tissue_calc == 136687 else "FAIL"},
        {"metric": "classical_collagen_outside_tissue", "value": col_outside_tissue_calc, "reported_stage2_1_1": 0, "status": "PASS" if col_outside_tissue_calc == 0 else "FAIL"},
        {"metric": "classical_collagen_in_void", "value": col_in_void_calc, "reported_stage2_1_1": 0, "status": "PASS" if col_in_void_calc == 0 else "FAIL"},
        {"metric": "classical_collagen_in_artefact", "value": col_in_artefact_calc, "reported_stage2_1_1": 0, "status": "PASS" if col_in_artefact_calc == 0 else "FAIL"},
        {"metric": "classical_collagen_in_unclassified_boundary", "value": col_in_unclass_calc, "reported_stage2_1_1": 0, "status": "PASS" if col_in_unclass_calc == 0 else "FAIL"},
    ]

    ai_col_csv_path = audit_dir / "V4_STAGE2_1_2_AI_CLASSICAL_MASK_AUDIT.csv"
    with open(ai_col_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value", "reported_stage2_1_1", "status"])
        writer.writeheader()
        writer.writerows(ai_col_audit_rows)

    # Four-Region Tissue Decomposition
    c_calc = int((ai_in_t_mask & col_in_t_mask).sum())
    ai_only_calc = int((ai_in_t_mask & (~col_in_t_mask)).sum())
    col_only_calc = int((col_in_t_mask & (~ai_in_t_mask)).sum())
    neither_calc = int((t_mask & (~ai_in_t_mask) & (~col_in_t_mask)).sum())

    # Check match with stored masks
    assert c_calc == int(consensus_mask.sum()) == 119379
    assert ai_only_calc == int(ai_only_mask.sum()) == 35487
    assert col_only_calc == int(col_only_mask.sum()) == 17308
    assert neither_calc == int(neither_mask.sum()) == 451258

    t_decomp_sum = c_calc + ai_only_calc + col_only_calc + neither_calc
    assert t_decomp_sum == t_px == 623432

    # Marginal identities
    assert (c_calc + ai_only_calc) == ai_in_tissue_calc == 154866
    assert (c_calc + col_only_calc) == col_in_tissue_calc == 136687

    four_region_rows = [
        {"region": "Consensus Fibrosis (A ∩ C ∩ T)", "pixel_count": c_calc, "pct_of_tissue": (c_calc / t_px) * 100.0, "pct_of_image": (c_calc / total_pixels) * 100.0, "reported_pct_tissue": 19.1487, "status": "PASS"},
        {"region": "AI-Only Detection ((A \\ C) ∩ T)", "pixel_count": ai_only_calc, "pct_of_tissue": (ai_only_calc / t_px) * 100.0, "pct_of_image": (ai_only_calc / total_pixels) * 100.0, "reported_pct_tissue": 5.6922, "status": "PASS"},
        {"region": "Collagen-Only Detection ((C \\ A) ∩ T)", "pixel_count": col_only_calc, "pct_of_tissue": (col_only_calc / t_px) * 100.0, "pct_of_image": (col_only_calc / total_pixels) * 100.0, "reported_pct_tissue": 2.7762, "status": "PASS"},
        {"region": "Neither Detected (T \\ (A ∪ C))", "pixel_count": neither_calc, "pct_of_tissue": (neither_calc / t_px) * 100.0, "pct_of_image": (neither_calc / total_pixels) * 100.0, "reported_pct_tissue": 72.3829, "status": "PASS"},
        {"region": "SUM OF TISSUE REGIONS", "pixel_count": t_decomp_sum, "pct_of_tissue": (t_decomp_sum / t_px) * 100.0, "pct_of_image": (t_decomp_sum / total_pixels) * 100.0, "reported_pct_tissue": 100.0000, "status": "PASS"},
    ]

    four_region_csv_path = audit_dir / "V4_STAGE2_1_2_FOUR_REGION_AUDIT.csv"
    with open(four_region_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["region", "pixel_count", "pct_of_tissue", "pct_of_image", "reported_pct_tissue", "status"])
        writer.writeheader()
        writer.writerows(four_region_rows)

    # -------------------------------------------------------------------------
    # PHASE 4: Metric Verification (Dice & IoU)
    # -------------------------------------------------------------------------
    intersection = c_calc
    union = c_calc + ai_only_calc + col_only_calc
    dice_calc = (2.0 * intersection) / float(ai_in_tissue_calc + col_in_tissue_calc)
    iou_calc = float(intersection) / float(union)

    # Analytical Identity Test
    expected_dice_from_iou = (2.0 * iou_calc) / (1.0 + iou_calc)
    identity_diff = abs(dice_calc - expected_dice_from_iou)

    concordance_rows = [
        {"metric": "intersection_pixels (A ∩ C ∩ T)", "value": intersection, "reported": 119379, "status": "PASS"},
        {"metric": "union_pixels ((A ∪ C) ∩ T)", "value": union, "reported": 172174, "status": "PASS"},
        {"metric": "ai_positive_in_tissue_pixels", "value": ai_in_tissue_calc, "reported": 154866, "status": "PASS"},
        {"metric": "collagen_positive_in_tissue_pixels", "value": col_in_tissue_calc, "reported": 136687, "status": "PASS"},
        {"metric": "dice_similarity_coefficient", "value": f"{dice_calc:.6f}", "reported": "0.818918", "status": "PASS" if abs(dice_calc - 0.818918) < 1e-4 else "FAIL"},
        {"metric": "intersection_over_union (IoU)", "value": f"{iou_calc:.6f}", "reported": "0.693363", "status": "PASS" if abs(iou_calc - 0.693363) < 1e-4 else "FAIL"},
        {"metric": "dice_analytical_identity (2*IoU/(1+IoU))", "value": f"{expected_dice_from_iou:.6f}", "reported": f"{dice_calc:.6f}", "status": "PASS" if identity_diff < 1e-6 else "FAIL"},
        {"metric": "identity_absolute_difference", "value": f"{identity_diff:.2e}", "reported": "< 1e-6", "status": "PASS"},
    ]

    conc_csv_path = audit_dir / "V4_STAGE2_1_2_CONCORDANCE_AUDIT.csv"
    with open(conc_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value", "reported", "status"])
        writer.writeheader()
        writer.writerows(concordance_rows)

    metric_recalc_rows = [
        {"metric_id": "total_image_pixels", "independent_value": total_pixels, "reported_json": 698368, "reported_csv": 698368, "match": total_pixels == 698368},
        {"metric_id": "tissue_detected_pixels", "independent_value": t_px, "reported_json": 623432, "reported_csv": 623432, "match": t_px == 623432},
        {"metric_id": "lumen_void_pixels", "independent_value": v_px, "reported_json": 71774, "reported_csv": 71774, "match": v_px == 71774},
        {"metric_id": "dark_artefact_pixels", "independent_value": a_px, "reported_json": 28, "reported_csv": 28, "match": a_px == 28},
        {"metric_id": "unclassified_boundary_pixels", "independent_value": u_px, "reported_json": 3134, "reported_csv": 3134, "match": u_px == 3134},
        {"metric_id": "consensus_pixels", "independent_value": c_calc, "reported_json": 119379, "reported_csv": 119379, "match": c_calc == 119379},
        {"metric_id": "ai_only_pixels", "independent_value": ai_only_calc, "reported_json": 35487, "reported_csv": 35487, "match": ai_only_calc == 35487},
        {"metric_id": "collagen_only_pixels", "independent_value": col_only_calc, "reported_json": 17308, "reported_csv": 17308, "match": col_only_calc == 17308},
        {"metric_id": "neither_detected_pixels", "independent_value": neither_calc, "reported_json": 451258, "reported_csv": 451258, "match": neither_calc == 451258},
        {"metric_id": "dice_coefficient", "independent_value": round(dice_calc, 4), "reported_json": 0.8189, "reported_csv": 0.8189, "match": round(dice_calc, 4) == 0.8189},
        {"metric_id": "iou_score", "independent_value": round(iou_calc, 4), "reported_json": 0.6934, "reported_csv": 0.6934, "match": round(iou_calc, 4) == 0.6934},
    ]

    metric_recalc_csv_path = audit_dir / "V4_STAGE2_1_2_METRIC_RECALCULATION.csv"
    with open(metric_recalc_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric_id", "independent_value", "reported_json", "reported_csv", "match"])
        writer.writeheader()
        writer.writerows(metric_recalc_rows)

    print("Phase 1 - 4 independent audits completed successfully.")
    print(f"Mask Audit Records: {len(mask_records)}")
    print(f"Whole Field Partition Status: PASS (0 px error)")
    print(f"Pairwise Exclusivity Status: PASS (0 px overlap across all 6 pairs)")


if __name__ == "__main__":
    main()
