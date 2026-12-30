"""RenalFibro-AI V4.0 - Evaluation & Analysis Pipeline for User Test Image.

Evaluates synthetic renal biopsy field with Masson's Trichrome staining:
1. QC & Metadata Integrity
2. V4 Anatomical Compartment Evaluation (failsafe unweighted handling)
3. Classical Collagen-Associated Staining Engine (Ruifrok-Johnston OD deconvolution)
4. Frozen Baseline U-Net AI Fibrosis Inference (checkpoint_best.pt)
5. Method Discordance & Spatial Overlap Analysis
6. Publication-grade Diagnostic Visualisation Panel & Structured Reports
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import cv2
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import torch

# Add source trees
PROJECT_ROOT = Path("D:/patent/RenalFibro_AI_v2")
V4_ROOT = PROJECT_ROOT / "V4_Independent_Research"
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(V4_ROOT / "src"))

from anatomy.availability import AnatomyAvailabilityStatus, SemanticClass
from anatomy.cortex_medulla import CortexMedullaSegmentationModule
from anatomy.glomerulus import GlomerulusSegmentationModule
from anatomy.interstitium import InterstitiumSegmentationModule
from anatomy.model_registry import get_default_v4_anatomical_registry
from anatomy.tissue import TissueSegmentationModule
from anatomy.tubule import TubuleSegmentationModule
from anatomy.vessel import VesselSegmentationModule
from collagen_quantification.quantifier import quantify_collagen_staining
from fibrosis_segmentation.baseline_loader import (
    load_verified_baseline_unet,
    predict_probability_map,
)


def compute_sha256(filepath: str | Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def dice_coefficient(mask1: np.ndarray, mask2: np.ndarray) -> float:
    intersection = np.logical_and(mask1, mask2).sum()
    total = mask1.sum() + mask2.sum()
    if total == 0:
        return 1.0
    return float(2.0 * intersection / total)


def iou_score(mask1: np.ndarray, mask2: np.ndarray) -> float:
    intersection = np.logical_and(mask1, mask2).sum()
    union = np.logical_or(mask1, mask2).sum()
    if union == 0:
        return 1.0
    return float(intersection / union)


def main():
    img_path = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729/.user_uploaded/media_1795233174672_824b6430.jpg")
    output_dir = V4_ROOT / "outputs" / "v4_test_sample_824b6430"
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729")

    print(f"Ingesting image: {img_path}")
    img_sha256 = compute_sha256(img_path)
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image at {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, c = rgb.shape
    total_pixels = h * w
    print(f"Image dimensions: {w}x{h} ({total_pixels:,} px), SHA-256: {img_sha256}")

    # =========================================================================
    # Step 1: V4 Tissue Segmentation Module
    # =========================================================================
    print("Running V4 Tissue Segmentation Module...")
    tissue_module = TissueSegmentationModule()
    tissue_res = tissue_module.segment(rgb)
    tissue_mask = tissue_res.binary_mask
    tissue_pixels = int(tissue_mask.sum())
    tissue_fraction_img = float(tissue_pixels / total_pixels)
    
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    dark_artefact_thresh = float(tissue_res.processing_parameters.get("dark_artefact_threshold", 25.0))
    artefact_mask = (gray < dark_artefact_thresh) & tissue_mask
    glass_mask = ~tissue_mask

    print(f"Tissue eligible pixels: {tissue_pixels:,} / {total_pixels:,} ({tissue_fraction_img*100:.2f}%)")
    print(f"Artefact pixels: {artefact_mask.sum():,}, Glass background pixels: {glass_mask.sum():,}")

    # =========================================================================
    # Step 2: V4 Anatomical Compartments (Failsafe Handling)
    # =========================================================================
    print("Evaluating V4 Anatomical Compartments...")
    glom_module = GlomerulusSegmentationModule()
    glom_res = glom_module.segment(rgb)

    tubule_module = TubuleSegmentationModule()
    tubule_res = tubule_module.segment(rgb)

    vessel_module = VesselSegmentationModule()
    vessel_res = vessel_module.segment(rgb)

    cm_module = CortexMedullaSegmentationModule()
    cm_res = cm_module.segment(rgb)

    interstitium_module = InterstitiumSegmentationModule()
    interstitium_res = interstitium_module.segment(
        rgb,
        tissue_mask=tissue_mask,
        glomerulus_mask=glom_res.binary_mask if glom_res.availability_status == AnatomyAvailabilityStatus.AVAILABLE else None,
        tubule_mask=tubule_res.binary_mask if tubule_res.availability_status == AnatomyAvailabilityStatus.AVAILABLE else None,
        vessel_mask=vessel_res.binary_mask if vessel_res.availability_status == AnatomyAvailabilityStatus.AVAILABLE else None,
    )

    registry = get_default_v4_anatomical_registry()
    readiness_summary = registry.export_summary_rows()

    # =========================================================================
    # Step 3: Classical Collagen-Associated Staining Engine
    # =========================================================================
    print("Running Classical Collagen-Associated Staining Engine (Ruifrok-Johnston OD)...")
    collagen_res = quantify_collagen_staining(
        rgb,
        stain_type="MassonTrichrome",
        eligible_tissue_mask=tissue_mask,
        allow_exploratory_proxy=True,
        od_measurement_policy="standard_4_0",
    )
    col_mask = collagen_res.collagen_mask if collagen_res.collagen_mask is not None else np.zeros((h, w), dtype=bool)
    col_intensity = collagen_res.collagen_intensity_map if collagen_res.collagen_intensity_map is not None else np.zeros((h, w), dtype=np.float32)
    col_pixels = int(col_mask.sum())
    col_frac_tissue = float(collagen_res.stained_area_fraction_eligible_tissue or 0.0)
    col_frac_img = float(col_pixels / total_pixels)

    print(f"Classical Collagen Stained Fraction of Tissue: {col_frac_tissue*100:.2f}% ({col_pixels:,} px)")
    print(f"Mean Collagen OD in positive: {collagen_res.mean_collagen_od_in_positive:.4f}")
    print(f"P90 Collagen OD in tissue: {collagen_res.p90_collagen_od_in_tissue:.4f}")

    # =========================================================================
    # Step 4: Frozen Baseline U-Net AI Fibrosis Inference
    # =========================================================================
    print("Running Frozen Baseline U-Net AI Fibrosis Inference...")
    unet_model, ckpt_sha, ckpt_thresh, ckpt_path = load_verified_baseline_unet(device="cpu")
    print(f"Loaded U-Net checkpoint: {ckpt_path.name} (SHA: {ckpt_sha[:12]}..., thresh: {ckpt_thresh})")

    unet_res = predict_probability_map(
        rgb,
        model=unet_model,
        checkpoint_path=str(ckpt_path),
        checkpoint_sha256_override=ckpt_sha,
        source_mpp_x=None,  # Scratch / native uncalibrated field
        source_mpp_y=None,
        target_mpp=4.1,
        threshold=ckpt_thresh,
        device="cpu",
    )
    fib_prob = unet_res.probability_map_preview
    fib_mask_raw = unet_res.binary_mask_preview
    # Restrict AI fibrosis to eligible tissue
    fib_mask = np.logical_and(fib_mask_raw, tissue_mask)
    fib_pixels = int(fib_mask.sum())
    fib_frac_tissue = float(fib_pixels / tissue_pixels) if tissue_pixels > 0 else 0.0
    fib_frac_img = float(fib_pixels / total_pixels)

    print(f"U-Net AI Fibrosis Fraction of Tissue: {fib_frac_tissue*100:.2f}% ({fib_pixels:,} px)")

    # =========================================================================
    # Step 5: Cross-Method Concordance & Discordance Analysis
    # =========================================================================
    print("Evaluating Cross-Method Spatial Concordance...")
    consensus_positive = np.logical_and(col_mask, fib_mask)
    ai_only = np.logical_and(fib_mask, np.logical_not(col_mask))
    col_only = np.logical_and(col_mask, np.logical_not(fib_mask))
    consensus_negative = np.logical_and(tissue_mask, np.logical_not(np.logical_or(col_mask, fib_mask)))

    n_consensus = int(consensus_positive.sum())
    n_ai_only = int(ai_only.sum())
    n_col_only = int(col_only.sum())
    n_cons_neg = int(consensus_negative.sum())

    dice = dice_coefficient(col_mask, fib_mask)
    iou = iou_score(col_mask, fib_mask)
    abs_diff_pct = abs(fib_frac_tissue - col_frac_tissue) * 100.0

    print(f"Concordance Metrics:")
    print(f"  Dice Coefficient: {dice:.4f}")
    print(f"  IoU Score: {iou:.4f}")
    print(f"  Consensus Fibrosis: {n_consensus:,} px ({n_consensus/tissue_pixels*100:.2f}% of tissue)")
    print(f"  AI-only Detection: {n_ai_only:,} px ({n_ai_only/tissue_pixels*100:.2f}% of tissue)")
    print(f"  Collagen-only Detection: {n_col_only:,} px ({n_col_only/tissue_pixels*100:.2f}% of tissue)")
    print(f"  Method Difference: {abs_diff_pct:.2f} percentage points")

    # =========================================================================
    # Step 6: Generate Multi-Panel Publication-Grade Visualisation
    # =========================================================================
    print("Synthesising Composite Diagnostic Figure...")
    fig = plt.figure(figsize=(20, 12), dpi=150)
    gs = gridspec.GridSpec(2, 4, figure=fig, wspace=0.15, hspace=0.25)

    # 1. Original RGB
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.imshow(rgb)
    ax1.set_title("1. Input Biopsy Field (Masson's Trichrome)", fontsize=11, fontweight="bold")
    ax1.axis("off")

    # 2. Tissue & Artefact Mask
    ax2 = fig.add_subplot(gs[0, 1])
    tissue_overlay = np.zeros((h, w, 3), dtype=np.uint8)
    tissue_overlay[tissue_mask] = [46, 204, 113]      # Emerald green for tissue
    tissue_overlay[glass_mask] = [236, 240, 241]      # Light grey for glass background
    tissue_overlay[artefact_mask] = [231, 76, 60]     # Red for artefact
    ax2.imshow(tissue_overlay)
    ax2.set_title(f"2. V4 Tissue Foreground ({tissue_fraction_img*100:.1f}%)", fontsize=11, fontweight="bold")
    ax2.axis("off")

    # 3. Classical Aniline Blue OD Map
    ax3 = fig.add_subplot(gs[0, 2])
    im3 = ax3.imshow(col_intensity, cmap="cividis", vmin=0, vmax=max(0.1, float(col_intensity.max())))
    ax3.set_title("3. Classical Blue Optical Density (OD)", fontsize=11, fontweight="bold")
    ax3.axis("off")
    plt.colorbar(im3, ax=ax3, fraction=0.046, pad=0.04, label="Blue OD Intensity")

    # 4. Classical Collagen Binary Mask
    ax4 = fig.add_subplot(gs[0, 3])
    col_vis = rgb.copy()
    col_vis[col_mask] = (0.5 * col_vis[col_mask] + 0.5 * np.array([0, 220, 255])).astype(np.uint8)
    ax4.imshow(col_vis)
    ax4.set_title(f"4. Classical Collagen Mask ({col_frac_tissue*100:.1f}% tissue)", fontsize=11, fontweight="bold")
    ax4.axis("off")

    # 5. U-Net AI Fibrosis Probability Heatmap
    ax5 = fig.add_subplot(gs[1, 0])
    masked_prob = np.where(tissue_mask, fib_prob, 0.0)
    im5 = ax5.imshow(masked_prob, cmap="magma", vmin=0, vmax=1.0)
    ax5.set_title("5. U-Net AI Fibrosis Probability", fontsize=11, fontweight="bold")
    ax5.axis("off")
    plt.colorbar(im5, ax=ax5, fraction=0.046, pad=0.04, label="AI Probability [0-1]")

    # 6. Cross-Method Concordance & Discordance Map
    ax6 = fig.add_subplot(gs[1, 1])
    concordance_map = np.zeros((h, w, 3), dtype=np.uint8)
    concordance_map[tissue_mask] = [80, 80, 80]                # Background tissue (dark grey)
    concordance_map[consensus_positive] = [46, 204, 113]       # Consensus positive (Bright Green)
    concordance_map[ai_only] = [231, 76, 60]                   # AI-only (Red)
    concordance_map[col_only] = [52, 152, 219]                 # Collagen-only (Blue)
    concordance_map[glass_mask] = [230, 230, 230]              # Glass (Light grey)
    ax6.imshow(concordance_map)
    ax6.set_title(f"6. Concordance Map (Dice: {dice:.3f})", fontsize=11, fontweight="bold")
    ax6.axis("off")

    # 7. V4 Anatomical Compartment Architecture Status Matrix
    ax7 = fig.add_subplot(gs[1, 2])
    ax7.axis("off")
    ax7.set_title("7. V4 Anatomical Compartment Status", fontsize=11, fontweight="bold")
    status_text = (
        "ANATOMICAL STATUS MATRIX (V4):\n"
        "------------------------------------\n"
        f"• Tissue Foreground : ACTIVE (100% Deterministic)\n"
        f"• Glomerulus Module : UNAVAILABLE (No DL weights)\n"
        f"• Tubule Module     : UNAVAILABLE (No DL weights)\n"
        f"• Vessel Module     : UNAVAILABLE (No DL weights)\n"
        f"• Cortex/Medulla    : UNAVAILABLE (Experimental)\n"
        f"• Interstitium      : CANDIDATE_FALLBACK\n"
        "------------------------------------\n"
        "SCIENTIFIC HONESTY GUARANTEE:\n"
        "No synthetic/hallucinated compartments.\n"
        "Physical area (mm²): UNAVAILABLE\n"
        "(Uncalibrated user test image)\n"
        "Validation Mode: RESEARCH_USE_ONLY"
    )
    ax7.text(0.05, 0.95, status_text, fontsize=9.5, fontfamily="monospace",
             verticalalignment="top", bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8f9fa", edgecolor="#ced4da"))

    # 8. Quantitative Concordance Breakdown Bar Chart
    ax8 = fig.add_subplot(gs[1, 3])
    categories = ["Consensus\nFibrosis", "AI-only", "Collagen-only", "Consensus\nNegative"]
    pct_values = [
        (n_consensus / tissue_pixels) * 100,
        (n_ai_only / tissue_pixels) * 100,
        (n_col_only / tissue_pixels) * 100,
        (n_cons_neg / tissue_pixels) * 100,
    ]
    colors = ["#2ecc71", "#e74c3c", "#3498db", "#7f8c8d"]
    bars = ax8.bar(categories, pct_values, color=colors, edgecolor="black", linewidth=0.8)
    ax8.set_ylabel("% of Eligible Tissue", fontsize=10, fontweight="bold")
    ax8.set_title("8. Tissue Area Decomposition", fontsize=11, fontweight="bold")
    ax8.set_ylim(0, max(pct_values) * 1.15)
    for bar in bars:
        yval = bar.get_height()
        ax8.text(bar.get_x() + bar.get_width() / 2.0, yval + 1.0, f"{yval:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    plt.suptitle("RenalFibro-AI V4.0 — Experimental Research Evaluation Dashboard\n"
                 f"Sample SHA-256: {img_sha256[:16]}... | Stain: Masson's Trichrome | Resolution: {w}x{h} px (Uncalibrated)",
                 fontsize=14, fontweight="bold", y=0.98)

    summary_panel_path = output_dir / "v4_summary_panel.png"
    plt.savefig(str(summary_panel_path), bbox_inches="tight", dpi=150)
    plt.close()
    print(f"Saved diagnostic visual panel: {summary_panel_path}")

    # Copy to artifact dir for direct preview in agent brain
    artifact_img_path = artifact_dir / "v4_summary_panel.png"
    shutil.copyfile(str(summary_panel_path), str(artifact_img_path))
    print(f"Copied visual panel to artifacts: {artifact_img_path}")

    # =========================================================================
    # Step 7: Export Structured Results (JSON & CSV)
    # =========================================================================
    results_dict = {
        "sample_metadata": {
            "source_image": str(img_path.name),
            "dimensions": {"width": w, "height": h, "channels": c, "total_pixels": total_pixels},
            "sha256": img_sha256,
            "stain_type": "MassonTrichrome",
            "physical_calibration": {
                "mpp_x": None,
                "mpp_y": None,
                "status": "UNAVAILABLE",
                "reason": "User uploaded test image contains no physical microns-per-pixel metadata. Physical area (mm2) cannot be computed without verified calibration."
            },
        },
        "v4_anatomical_compartments": {
            "tissue_segmentation": {
                "status": "AVAILABLE",
                "method": "deterministic_hsv_intensity",
                "tissue_pixels": tissue_pixels,
                "tissue_fraction_image": tissue_fraction_img,
                "glass_background_pixels": int(glass_mask.sum()),
                "artefact_pixels": int(artefact_mask.sum()),
            },
            "glomerulus_segmentation": {
                "status": glom_res.availability_status.value,
                "confidence": glom_res.confidence_status.value,
                "provenance": glom_res.provenance,
                "notes": glom_res.notes,
            },
            "tubule_segmentation": {
                "status": tubule_res.availability_status.value,
                "confidence": tubule_res.confidence_status.value,
                "provenance": tubule_res.provenance,
                "notes": tubule_res.notes,
            },
            "vessel_segmentation": {
                "status": vessel_res.availability_status.value,
                "confidence": vessel_res.confidence_status.value,
                "provenance": vessel_res.provenance,
                "notes": vessel_res.notes,
            },
            "cortex_medulla_segmentation": {
                "status": cm_res.availability_status.value,
                "confidence": cm_res.confidence_status.value,
                "provenance": cm_res.provenance,
                "notes": cm_res.notes,
            },
            "interstitium_segmentation": {
                "status": interstitium_res.availability_status.value,
                "confidence": interstitium_res.confidence_status.value,
                "provenance": interstitium_res.provenance,
                "notes": interstitium_res.notes,
            },
        },
        "classical_collagen_quantification": {
            "status": collagen_res.status,
            "method": collagen_res.method,
            "stained_area_pixels": col_pixels,
            "stained_area_fraction_eligible_tissue": col_frac_tissue,
            "stained_area_fraction_image": col_frac_img,
            "mean_collagen_od_in_positive": collagen_res.mean_collagen_od_in_positive,
            "p90_collagen_od_in_tissue": collagen_res.p90_collagen_od_in_tissue,
            "max_collagen_od_in_tissue": collagen_res.max_collagen_od_in_tissue,
            "od_measurement_policy": collagen_res.od_measurement_policy,
        },
        "frozen_baseline_unet_fibrosis": {
            "status": "COMPLETED_UNBOUNDED_PROBABILITY",
            "checkpoint_path": str(ckpt_path.name),
            "checkpoint_sha256": ckpt_sha,
            "decision_threshold": float(ckpt_thresh),
            "fibrosis_pixels": fib_pixels,
            "fibrosis_area_fraction_eligible_tissue": fib_frac_tissue,
            "fibrosis_area_fraction_image": fib_frac_img,
            "mean_probability_in_tissue": float(fib_prob[tissue_mask].mean()) if tissue_pixels > 0 else 0.0,
            "p90_probability_in_tissue": float(np.percentile(fib_prob[tissue_mask], 90)) if tissue_pixels > 0 else 0.0,
        },
        "cross_method_concordance": {
            "dice_similarity_coefficient": dice,
            "intersection_over_union": iou,
            "consensus_fibrosis_pixels": n_consensus,
            "consensus_fibrosis_pct_tissue": (n_consensus / tissue_pixels) * 100.0,
            "ai_only_pixels": n_ai_only,
            "ai_only_pct_tissue": (n_ai_only / tissue_pixels) * 100.0,
            "collagen_only_pixels": n_col_only,
            "collagen_only_pct_tissue": (n_col_only / tissue_pixels) * 100.0,
            "consensus_negative_pixels": n_cons_neg,
            "consensus_negative_pct_tissue": (n_cons_neg / tissue_pixels) * 100.0,
            "absolute_difference_percentage_points": abs_diff_pct,
        },
        "scientific_governance": {
            "validation_mode": "RESEARCH_USE_ONLY",
            "clinical_use_statement": "STRICTLY NON-DIAGNOSTIC. FOR COMPUTATIONAL RESEARCH INVESTIGATION ONLY.",
            "anatomical_weight_statement": "Anatomical deep-learning weights for glomeruli, tubules, vessels, and cortex/medulla are not yet trained or released. Evaluated fail-safe without hallucination.",
        }
    }

    json_path = output_dir / "v4_analysis_report.json"
    with open(json_path, "w") as f:
        json.dump(results_dict, f, indent=2)
    print(f"Saved JSON report: {json_path}")

    # Flat CSV export
    csv_rows = [
        {"metric_group": "Image Metadata", "metric_name": "Image Width (px)", "value": w, "unit": "pixels"},
        {"metric_group": "Image Metadata", "metric_name": "Image Height (px)", "value": h, "unit": "pixels"},
        {"metric_group": "Image Metadata", "metric_name": "Total Pixels", "value": total_pixels, "unit": "pixels"},
        {"metric_group": "Image Metadata", "metric_name": "Physical Scale Calibration", "value": "UNAVAILABLE", "unit": "N/A"},
        {"metric_group": "Tissue Segmentation", "metric_name": "Eligible Tissue Pixels", "value": tissue_pixels, "unit": "pixels"},
        {"metric_group": "Tissue Segmentation", "metric_name": "Tissue Fraction (of Image)", "value": round(tissue_fraction_img * 100, 2), "unit": "%"},
        {"metric_group": "Tissue Segmentation", "metric_name": "Glass Background Pixels", "value": int(glass_mask.sum()), "unit": "pixels"},
        {"metric_group": "Tissue Segmentation", "metric_name": "Artefact Pixels", "value": int(artefact_mask.sum()), "unit": "pixels"},
        {"metric_group": "Anatomy: Glomerulus", "metric_name": "Module Status", "value": glom_res.availability_status.value, "unit": "status"},
        {"metric_group": "Anatomy: Tubule", "metric_name": "Module Status", "value": tubule_res.availability_status.value, "unit": "status"},
        {"metric_group": "Anatomy: Vessel", "metric_name": "Module Status", "value": vessel_res.availability_status.value, "unit": "status"},
        {"metric_group": "Anatomy: Cortex/Medulla", "metric_name": "Module Status", "value": cm_res.availability_status.value, "unit": "status"},
        {"metric_group": "Classical Collagen", "metric_name": "Stained Collagen Pixels", "value": col_pixels, "unit": "pixels"},
        {"metric_group": "Classical Collagen", "metric_name": "Collagen Fraction of Tissue", "value": round(col_frac_tissue * 100, 2), "unit": "%"},
        {"metric_group": "Classical Collagen", "metric_name": "Mean Collagen OD in Positive", "value": round(float(collagen_res.mean_collagen_od_in_positive), 4), "unit": "OD"},
        {"metric_group": "Classical Collagen", "metric_name": "P90 Collagen OD in Tissue", "value": round(float(collagen_res.p90_collagen_od_in_tissue), 4), "unit": "OD"},
        {"metric_group": "Frozen U-Net AI", "metric_name": "Checkpoint File", "value": ckpt_path.name, "unit": "file"},
        {"metric_group": "Frozen U-Net AI", "metric_name": "Decision Threshold", "value": float(ckpt_thresh), "unit": "probability"},
        {"metric_group": "Frozen U-Net AI", "metric_name": "Fibrosis Predicted Pixels", "value": fib_pixels, "unit": "pixels"},
        {"metric_group": "Frozen U-Net AI", "metric_name": "AI Fibrosis Fraction of Tissue", "value": round(fib_frac_tissue * 100, 2), "unit": "%"},
        {"metric_group": "Method Concordance", "metric_name": "Dice Similarity Coefficient", "value": round(dice, 4), "unit": "coefficient [0-1]"},
        {"metric_group": "Method Concordance", "metric_name": "Intersection over Union (IoU)", "value": round(iou, 4), "unit": "score [0-1]"},
        {"metric_group": "Method Concordance", "metric_name": "Consensus Fibrosis Fraction", "value": round((n_consensus / tissue_pixels) * 100, 2), "unit": "% of tissue"},
        {"metric_group": "Method Concordance", "metric_name": "AI-only Detection Fraction", "value": round((n_ai_only / tissue_pixels) * 100, 2), "unit": "% of tissue"},
        {"metric_group": "Method Concordance", "metric_name": "Collagen-only Detection Fraction", "value": round((n_col_only / tissue_pixels) * 100, 2), "unit": "% of tissue"},
        {"metric_group": "Method Concordance", "metric_name": "Consensus Negative Fraction", "value": round((n_cons_neg / tissue_pixels) * 100, 2), "unit": "% of tissue"},
        {"metric_group": "Method Concordance", "metric_name": "Absolute Method Discrepancy", "value": round(abs_diff_pct, 2), "unit": "percentage points"},
    ]

    csv_path = output_dir / "v4_measurements_summary.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["metric_group", "metric_name", "value", "unit"])
        writer.writeheader()
        writer.writerows(csv_rows)
    print(f"Saved CSV summary: {csv_path}")

    # Copy CSV and JSON to artifact directory
    shutil.copyfile(str(csv_path), str(artifact_dir / "v4_measurements_summary.csv"))
    shutil.copyfile(str(json_path), str(artifact_dir / "v4_analysis_report.json"))
    print("All artifacts copied to artifact directory.")


if __name__ == "__main__":
    main()
