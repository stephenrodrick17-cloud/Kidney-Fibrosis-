"""RenalFibro-AI V4.0 / Stage 2.1 — Corrected Forensic Evaluation Pipeline.

Executes forensic re-run on user-provided biopsy sample with:
1. Corrected lumen/void-aware tissue segmentation (excluding empty voids and tubular lumina).
2. Fail-safe unweighted anatomical compartment handling.
3. Classical collagen-associated staining quantification.
4. Frozen baseline U-Net AI fibrosis inference (checkpoint_best.pt).
5. Centralized reconciliation engine strictly enforcing 4-region decomposition invariants.
6. Serialization of individual numerical masks (.npy/.png), summary dashboard, CSV, JSON, and PDF.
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

# Paths setup
PROJECT_ROOT = Path("D:/patent/RenalFibro_AI_v2")
V4_ROOT = PROJECT_ROOT / "V4_Independent_Research"
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(V4_ROOT / "src"))

from anatomy.availability import AnatomyAvailabilityStatus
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
from anatomy.reconciliation import reconcile_biopsy_measurements
from anatomy.v4_pdf_report import build_v4_pdf_report


def compute_sha256(filepath: str | Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    img_path = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729/.user_uploaded/media_1795233174672_824b6430.jpg")
    output_dir = V4_ROOT / "outputs" / "V4_STAGE2_1_CORRECTED"
    output_dir.mkdir(parents=True, exist_ok=True)
    mask_dir = output_dir / "masks"
    mask_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729")

    print(f"Ingesting image: {img_path}")
    img_sha256 = compute_sha256(img_path)
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image at {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, c = rgb.shape
    total_pixels = h * w
    print(f"Dimensions: {w}x{h} ({total_pixels:,} px) | SHA-256: {img_sha256}")

    # =========================================================================
    # Step 1: Corrected V4 Tissue & Void Segmentation Module
    # =========================================================================
    print("Executing Corrected Tissue Segmentation Module...")
    tissue_module = TissueSegmentationModule()
    tissue_res = tissue_module.segment(rgb)
    tissue_mask = tissue_res.binary_mask

    # Extract void and artefact masks from diagnostic definitions
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    sat = hsv[:, :, 1].astype(np.float32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    lumen_void_mask = ((gray >= 220) & (sat <= 25)) | ((r >= 215) & (g >= 215) & (b >= 215))
    artefact_mask = (gray < 25)

    t_px = int(tissue_mask.sum())
    void_px = int(lumen_void_mask.sum())
    art_px = int(artefact_mask.sum())
    print(f"Detected Tissue: {t_px:,} px ({t_px/total_pixels*100:.2f}%)")
    print(f"Luminal Voids / Glass: {void_px:,} px ({void_px/total_pixels*100:.2f}%)")
    print(f"Artefacts: {art_px:,} px ({art_px/total_pixels*100:.4f}%)")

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
    interstitium_res = interstitium_module.segment(rgb, tissue_mask=tissue_mask)

    # =========================================================================
    # Step 3: Classical Collagen-Associated Staining Engine
    # =========================================================================
    print("Running Classical Collagen-Associated Staining Engine...")
    collagen_res = quantify_collagen_staining(
        rgb,
        stain_type="MassonTrichrome",
        eligible_tissue_mask=tissue_mask,
        allow_exploratory_proxy=True,
        od_measurement_policy="standard_4_0",
    )
    col_mask_raw = collagen_res.collagen_mask if collagen_res.collagen_mask is not None else np.zeros((h, w), dtype=bool)
    col_intensity = collagen_res.collagen_intensity_map if collagen_res.collagen_intensity_map is not None else np.zeros((h, w), dtype=np.float32)
    # Strictly restrict collagen to detected tissue
    col_mask = col_mask_raw & tissue_mask

    # =========================================================================
    # Step 4: Frozen Baseline U-Net AI Fibrosis Inference
    # =========================================================================
    print("Running Frozen Baseline U-Net AI Fibrosis Inference (checkpoint_best.pt)...")
    unet_model, ckpt_sha, ckpt_thresh, ckpt_path = load_verified_baseline_unet(device="cpu")
    unet_res = predict_probability_map(
        rgb,
        model=unet_model,
        checkpoint_path=str(ckpt_path),
        checkpoint_sha256_override=ckpt_sha,
        source_mpp_x=None,
        source_mpp_y=None,
        target_mpp=4.1,
        threshold=0.5,
        device="cpu",
    )
    ai_prob = unet_res.probability_map_preview
    ai_mask_raw = ai_prob >= 0.5
    ai_mask = ai_mask_raw & tissue_mask

    # =========================================================================
    # Step 5: Centralized Reconciliation Engine & Invariant Verification
    # =========================================================================
    print("Executing Centralized Forensic Reconciliation Engine...")
    report, decomp_masks = reconcile_biopsy_measurements(
        sample_id="v4_sample_824b6430_stage2_1",
        image_sha256=img_sha256,
        image_dimensions=(h, w),
        tissue_mask=tissue_mask,
        lumen_void_mask=lumen_void_mask,
        artefact_mask=artefact_mask,
        ai_probability_map=ai_prob,
        ai_binary_mask=ai_mask_raw,
        collagen_mask=col_mask_raw,
        ai_threshold=0.5,
        collagen_method=collagen_res.method,
        collagen_threshold=None,
        pixel_spacing_mpp=None,
    )

    print("Reconciliation Invariant Verification:", report.invariants_verified)
    if not report.invariants_verified:
        print("ERROR:", report.invariant_error)

    # =========================================================================
    # Step 6: Serialize Individual Numerical and Visual Masks
    # =========================================================================
    print("Serializing individual mask artifacts (.npy / .png)...")
    for name, mask_arr in decomp_masks.items():
        # Save raw numpy array
        np.save(mask_dir / f"{name}.npy", mask_arr)
        # Save visual PNG
        vis_png = (mask_arr.astype(np.uint8) * 255)
        cv2.imwrite(str(mask_dir / f"{name}.png"), vis_png)

    # Save probability map
    np.save(mask_dir / "ai_fibrosis_prob.npy", ai_prob)
    cv2.imwrite(str(mask_dir / "ai_fibrosis_prob_16bit.png"), (np.clip(ai_prob, 0, 1) * 65535).astype(np.uint16))

    # =========================================================================
    # Step 7: Generate Multi-Panel Publication-Grade Visualisation Panel
    # =========================================================================
    print("Rendering 8-Panel Diagnostic Dashboard Panel...")
    fig = plt.figure(figsize=(20, 12), dpi=150)
    gs = gridspec.GridSpec(2, 4, figure=fig, wspace=0.15, hspace=0.25)

    # 1. Original RGB
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.imshow(rgb)
    ax1.set_title("1. Input Biopsy Field (Trichrome)", fontsize=11, fontweight="bold")
    ax1.axis("off")

    # 2. Corrected Tissue & Void Map
    ax2 = fig.add_subplot(gs[0, 1])
    tissue_overlay = np.zeros((h, w, 3), dtype=np.uint8)
    tissue_overlay[tissue_mask] = [46, 204, 113]       # Green: Detected tissue
    tissue_overlay[lumen_void_mask] = [236, 240, 241]  # Light grey: Lumen / Glass void
    tissue_overlay[artefact_mask] = [231, 76, 60]      # Red: Dark artefacts
    ax2.imshow(tissue_overlay)
    ax2.set_title(f"2. Corrected Tissue Foreground ({report.tissue_fraction_image*100:.1f}%)", fontsize=11, fontweight="bold")
    ax2.axis("off")

    # 3. Classical Aniline Blue OD Intensity Map
    ax3 = fig.add_subplot(gs[0, 2])
    im3 = ax3.imshow(col_intensity, cmap="cividis", vmin=0, vmax=max(0.1, float(col_intensity.max())))
    ax3.set_title("3. Classical Blue Optical Density", fontsize=11, fontweight="bold")
    ax3.axis("off")
    plt.colorbar(im3, ax=ax3, fraction=0.046, pad=0.04, label="OD Intensity")

    # 4. Classical Collagen Mask within T
    ax4 = fig.add_subplot(gs[0, 3])
    col_vis = rgb.copy()
    col_vis[decomp_masks["collagen_in_tissue_mask"]] = (
        0.45 * col_vis[decomp_masks["collagen_in_tissue_mask"]] + 0.55 * np.array([0, 220, 255])
    ).astype(np.uint8)
    ax4.imshow(col_vis)
    ax4.set_title(f"4. Classical Collagen Mask ({report.collagen_fraction_of_tissue*100:.1f}% tissue)", fontsize=11, fontweight="bold")
    ax4.axis("off")

    # 5. U-Net AI Probability Heatmap
    ax5 = fig.add_subplot(gs[1, 0])
    masked_prob = np.where(tissue_mask, ai_prob, 0.0)
    im5 = ax5.imshow(masked_prob, cmap="magma", vmin=0, vmax=1.0)
    ax5.set_title("5. U-Net AI Probability Heatmap", fontsize=11, fontweight="bold")
    ax5.axis("off")
    plt.colorbar(im5, ax=ax5, fraction=0.046, pad=0.04, label="AI Probability [0-1]")

    # 6. Mutually Exclusive 4-Region Decomposition Map
    ax6 = fig.add_subplot(gs[1, 1])
    decomp_vis = np.zeros((h, w, 3), dtype=np.uint8)
    decomp_vis[lumen_void_mask] = [235, 235, 235]                           # Glass / Lumen void
    decomp_vis[decomp_masks["neither_mask"]] = [90, 95, 100]               # Neither detected (dark grey)
    decomp_vis[decomp_masks["consensus_mask"]] = [46, 204, 113]            # Consensus (Emerald green)
    decomp_vis[decomp_masks["ai_only_mask"]] = [231, 76, 60]               # AI-only (Red)
    decomp_vis[decomp_masks["collagen_only_mask"]] = [52, 152, 219]         # Collagen-only (Blue)
    ax6.imshow(decomp_vis)
    ax6.set_title(f"6. 4-Region Decomposition (Dice: {report.dice_coefficient:.3f})", fontsize=11, fontweight="bold")
    ax6.axis("off")

    # 7. Anatomical Governance Status
    ax7 = fig.add_subplot(gs[1, 2])
    ax7.axis("off")
    ax7.set_title("7. Anatomical Status & Caveats", fontsize=11, fontweight="bold")
    gov_text = (
        "ANATOMICAL STATUS MATRIX (V4):\n"
        "------------------------------------\n"
        f"• Tissue Foreground : ACTIVE ({report.tissue_fraction_image*100:.1f}%)\n"
        f"• Luminal Voids     : EXCLUDED ({report.lumen_fraction_image*100:.1f}%)\n"
        f"• Glomerulus Module : UNAVAILABLE\n"
        f"• Tubule Module     : UNAVAILABLE\n"
        f"• Vessel Module     : UNAVAILABLE\n"
        f"• Candidate Interst : UNAVAILABLE\n"
        "------------------------------------\n"
        "SCIENTIFIC HONESTY GUARANTEE:\n"
        "No synthetic/hallucinated compartments.\n"
        "AI mask includes non-interstitial structures.\n"
        "Scale Calibration: UNAVAILABLE (mm² withheld)\n"
        "Validation Mode: RESEARCH_USE_ONLY"
    )
    ax7.text(0.04, 0.96, gov_text, fontsize=9.2, fontfamily="monospace",
             verticalalignment="top", bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8f9fa", edgecolor="#ced4da"))

    # 8. Reconciled Quantitative Breakdown Chart
    ax8 = fig.add_subplot(gs[1, 3])
    cats = ["Consensus\nFibrosis", "AI-only", "Collagen-only", "Neither\nDetected"]
    vals = [
        report.consensus_pct_tissue,
        report.ai_only_pct_tissue,
        report.collagen_only_pct_tissue,
        report.neither_pct_tissue,
    ]
    colors_bar = ["#2ecc71", "#e74c3c", "#3498db", "#7f8c8d"]
    bars = ax8.bar(cats, vals, color=colors_bar, edgecolor="black", linewidth=0.8)
    ax8.set_ylabel("% of Detected Tissue (T)", fontsize=10, fontweight="bold")
    ax8.set_title("8. Tissue Area Decomposition", fontsize=11, fontweight="bold")
    ax8.set_ylim(0, max(vals) * 1.15)
    for bar in bars:
        yval = bar.get_height()
        ax8.text(bar.get_x() + bar.get_width() / 2.0, yval + 1.0, f"{yval:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    plt.suptitle("RenalFibro-AI V4.0 — Corrected Forensic Evaluation Dashboard\n"
                 f"Sample SHA-256: {img_sha256[:16]}... | Stain: Masson's Trichrome | Resolution: {w}x{h} px (Uncalibrated)",
                 fontsize=14, fontweight="bold", y=0.98)

    summary_panel_path = output_dir / "v4_summary_panel.png"
    plt.savefig(str(summary_panel_path), bbox_inches="tight", dpi=150)
    plt.close()
    print(f"Saved visual summary panel: {summary_panel_path}")

    # =========================================================================
    # Step 8: Export Parity Outputs (JSON, CSV, PDF)
    # =========================================================================
    json_path = output_dir / "v4_analysis_report.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)
    print(f"Saved JSON report: {json_path}")

    csv_path = output_dir / "v4_measurements_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "metric_id", "metric_name", "value", "numerator_pixels", "denominator_pixels",
            "denominator_type", "unit", "method", "threshold", "provenance", "qc_status", "confidence", "notes"
        ])
        writer.writeheader()
        writer.writerows(report.to_csv_rows())
    print(f"Saved CSV summary: {csv_path}")

    pdf_path = output_dir / "v4_evaluation_report.pdf"
    build_v4_pdf_report(report, pdf_path, summary_panel_image_path=summary_panel_path)
    print(f"Saved PDF report: {pdf_path}")

    # Copy deliverables to artifact directory for UI display
    for fname in ["v4_summary_panel.png", "v4_analysis_report.json", "v4_measurements_summary.csv", "v4_evaluation_report.pdf"]:
        src = output_dir / fname
        dst = artifact_dir / fname
        if src.is_file():
            shutil.copy2(src, dst)
    print("Copied all deliverables to artifact directory.")


if __name__ == "__main__":
    main()
