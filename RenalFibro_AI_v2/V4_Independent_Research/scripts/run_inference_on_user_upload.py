"""
RenalFibro-AI V4 - Inference & Forensic Analysis on User-Uploaded Image (media_1795252174916_1b188c35.jpg)
Executes:
1. Forensic decomposition of the uploaded 4-panel image.
2. Inference on the full uploaded image (1024 x 959 px).
3. Inference on the primary histology biopsy input (top-left cropped & original pristine 583 x 546 px).
4. Exact pixel-by-pixel 4-partition closure and 4-region tissue decomposition.
5. High-resolution visual QA panels.
"""

import os
import sys
import json
import csv
import hashlib
from pathlib import Path
import numpy as np
import cv2
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

BASE_DIR = Path(r"D:\patent\RenalFibro_AI_v2\V4_Independent_Research")
PROJECT_ROOT = Path(r"D:\patent\RenalFibro_AI_v2")
sys.path.insert(0, str(BASE_DIR / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from fibrosis_segmentation.baseline_loader import load_verified_baseline_unet, predict_probability_map
from anatomy.tissue import TissueSegmentationModule
from collagen_quantification.quantifier import quantify_collagen_staining

OUT_DIR = BASE_DIR / "outputs" / "USER_UPLOAD_1b188c35_ANALYSIS"
OUT_DIR.mkdir(parents=True, exist_ok=True)
BRAIN_DIR = Path(r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729")


def compute_sha256(filepath: str | Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def run_pipeline_on_image(rgb_image: np.ndarray, unet_model: torch.nn.Module, ckpt_sha: str, ckpt_path: str, label: str) -> dict:
    """Run full tissue segmentation, collagen quantification, and frozen AI U-Net on RGB image."""
    h, w, _ = rgb_image.shape
    total_pixels = h * w

    # Step 1: Tissue Segmentation
    tissue_module = TissueSegmentationModule()
    tissue_res = tissue_module.segment(rgb_image)
    tissue_mask = tissue_res.binary_mask

    # Whole-field optical categories
    gray = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2HSV)
    sat = hsv[:, :, 1].astype(np.float32)
    r, g, b = rgb_image[:, :, 0], rgb_image[:, :, 1], rgb_image[:, :, 2]

    dark_artefact_mask = (gray < 25)
    is_lumen_glass = (gray >= 220) & (sat <= 25)
    is_lumen_rgb = (r >= 215) & (g >= 215) & (b >= 215)
    lumen_void_mask = (~dark_artefact_mask) & (is_lumen_glass | is_lumen_rgb)
    unclassified_mask = (~tissue_mask) & (~lumen_void_mask) & (~dark_artefact_mask)

    t_px = int(tissue_mask.sum())
    void_px = int(lumen_void_mask.sum())
    art_px = int(dark_artefact_mask.sum())
    unclass_px = int(unclassified_mask.sum())
    partition_sum = t_px + void_px + art_px + unclass_px

    # Step 2: Classical Collagen Quantification
    collagen_res = quantify_collagen_staining(
        rgb_image,
        stain_type="MassonTrichrome",
        eligible_tissue_mask=tissue_mask,
        allow_exploratory_proxy=True,
        od_measurement_policy="standard_4_0",
    )
    col_mask_raw = collagen_res.collagen_mask if collagen_res.collagen_mask is not None else np.zeros((h, w), dtype=bool)
    collagen_mask = col_mask_raw & tissue_mask
    collagen_px = int(collagen_mask.sum())

    # Step 3: AI Fibrosis Prediction with Frozen U-Net
    unet_res = predict_probability_map(
        rgb_image,
        model=unet_model,
        checkpoint_path=str(ckpt_path),
        checkpoint_sha256_override=ckpt_sha,
        threshold=0.50
    )
    ai_prob = unet_res.probability_map_preview
    ai_threshold = 0.50
    ai_mask = (ai_prob >= ai_threshold) & tissue_mask
    ai_px = int(ai_mask.sum())

    # Step 4: Mutually Exclusive 4-Region Spatial Decomposition within T
    consensus_mask = ai_mask & collagen_mask
    ai_only_mask = ai_mask & (~collagen_mask)
    collagen_only_mask = collagen_mask & (~ai_mask)
    remaining_mask = tissue_mask & (~ai_mask) & (~collagen_mask)

    cons_px = int(consensus_mask.sum())
    ai_only_px = int(ai_only_mask.sum())
    col_only_px = int(collagen_only_mask.sum())
    rem_px = int(remaining_mask.sum())
    decomp_sum = cons_px + ai_only_px + col_only_px + rem_px

    # Dice Concordance within T
    dice = (2.0 * cons_px) / (ai_px + collagen_px) if (ai_px + collagen_px) > 0 else 0.0

    # Save visual comparison panel
    fig = plt.figure(figsize=(18, 12), dpi=150)
    gs = gridspec.GridSpec(2, 3, figure=fig, wspace=0.15, hspace=0.25)

    # 1. Input RGB
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.imshow(rgb_image)
    ax1.set_title(f"1. Input Field ({w}x{h} px)\n{label}", fontsize=11, fontweight="bold")
    ax1.axis("off")

    # 2. Whole-Field Partition
    part_vis = np.zeros((h, w, 3), dtype=np.uint8)
    part_vis[tissue_mask] = [200, 200, 220]        # Tissue: light blue/gray
    part_vis[lumen_void_mask] = [255, 255, 255]    # Void: white
    part_vis[dark_artefact_mask] = [30, 30, 30]     # Artefact: black
    part_vis[unclassified_mask] = [255, 165, 0]    # Unclass: orange
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.imshow(part_vis)
    ax2.set_title(f"2. Tissue Partition (T: {t_px/total_pixels*100:.1f}%)\nVoid: {void_px/total_pixels*100:.1f}%, Unclass: {unclass_px/total_pixels*100:.2f}%", fontsize=11, fontweight="bold")
    ax2.axis("off")

    # 3. AI Fibrosis Probability Heatmap
    ax3 = fig.add_subplot(gs[0, 2])
    im3 = ax3.imshow(ai_prob, cmap="magma", vmin=0, vmax=1)
    ax3.set_title(f"3. AI Fibrosis U-Net Probability\nMean inside T: {ai_prob[tissue_mask].mean():.3f}" if t_px > 0 else "3. AI Fibrosis Probability", fontsize=11, fontweight="bold")
    ax3.axis("off")
    plt.colorbar(im3, ax=ax3, fraction=0.046, pad=0.04)

    # 4. Classical Collagen Mask
    col_vis = rgb_image.copy()
    col_vis[collagen_mask] = [0, 180, 255]  # Cyan overlay
    ax4 = fig.add_subplot(gs[1, 0])
    ax4.imshow(col_vis)
    ax4.set_title(f"4. Classical Collagen Staining\nArea / T: {collagen_px/t_px*100:.1f}% ({collagen_px:,} px)" if t_px > 0 else "4. Collagen Staining", fontsize=11, fontweight="bold")
    ax4.axis("off")

    # 5. AI Fibrosis Mask
    ai_vis = rgb_image.copy()
    ai_vis[ai_mask] = [255, 50, 100]  # Magenta/red overlay
    ax5 = fig.add_subplot(gs[1, 1])
    ax5.imshow(ai_vis)
    ax5.set_title(f"5. AI Fibrosis Mask (tau=0.50)\nArea / T: {ai_px/t_px*100:.1f}% ({ai_px:,} px)" if t_px > 0 else "5. AI Fibrosis Mask", fontsize=11, fontweight="bold")
    ax5.axis("off")

    # 6. Consensus 4-Region Decomposition
    decomp_vis = np.zeros((h, w, 3), dtype=np.uint8)
    decomp_vis[remaining_mask] = [180, 180, 190]   # Non-fibrotic tissue: light gray
    decomp_vis[consensus_mask] = [0, 220, 0]       # Consensus: Bright green
    decomp_vis[ai_only_mask] = [230, 40, 40]       # AI only: Red
    decomp_vis[collagen_only_mask] = [40, 100, 240] # Collagen only: Blue
    decomp_vis[~tissue_mask] = [245, 245, 245]     # Background: Off-white
    ax6 = fig.add_subplot(gs[1, 2])
    ax6.imshow(decomp_vis)
    ax6.set_title(f"6. Consensus Decomposition (Dice={dice:.3f})\nCons: {cons_px/t_px*100:.1f}%, AI-only: {ai_only_px/t_px*100:.1f}%, Col-only: {col_only_px/t_px*100:.1f}%" if t_px > 0 else "6. Decomposition", fontsize=11, fontweight="bold")
    ax6.axis("off")

    panel_path = OUT_DIR / f"PANEL_{label}.png"
    plt.savefig(panel_path, bbox_inches="tight", dpi=150)
    plt.close()

    return {
        "label": label,
        "width_px": w,
        "height_px": h,
        "total_pixels": total_pixels,
        "tissue_pixels": t_px,
        "tissue_fraction_pct": round(t_px / total_pixels * 100, 2),
        "luminal_void_pixels": void_px,
        "luminal_void_pct": round(void_px / total_pixels * 100, 2),
        "dark_artefact_pixels": art_px,
        "dark_artefact_pct": round(art_px / total_pixels * 100, 4),
        "unclassified_pixels": unclass_px,
        "unclassified_pct": round(unclass_px / total_pixels * 100, 4),
        "partition_reconciled": partition_sum == total_pixels,
        "collagen_pixels_in_t": collagen_px,
        "collagen_fraction_of_t_pct": round(collagen_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "ai_fibrosis_pixels_in_t": ai_px,
        "ai_fibrosis_fraction_of_t_pct": round(ai_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "consensus_pixels": cons_px,
        "consensus_fraction_of_t_pct": round(cons_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "ai_only_pixels": ai_only_px,
        "ai_only_fraction_of_t_pct": round(ai_only_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "collagen_only_pixels": col_only_px,
        "collagen_only_fraction_of_t_pct": round(col_only_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "remaining_tissue_pixels": rem_px,
        "remaining_tissue_pct": round(rem_px / t_px * 100, 2) if t_px > 0 else 0.0,
        "decomposition_reconciled": decomp_sum == t_px,
        "dice_concordance": round(dice, 4),
        "panel_path": str(panel_path)
    }


def main():
    uploaded_img_path = Path(r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795252174916_1b188c35.jpg")
    orig_pristine_path = Path(r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795087389635_7e638a91.jpg")

    print("Loading Frozen Baseline U-Net Model (checkpoint_best.pt)...")
    unet_model, ckpt_sha, ckpt_thresh, ckpt_path = load_verified_baseline_unet(device="cpu")

    # Ingest uploaded image
    print(f"Reading user uploaded image: {uploaded_img_path}")
    bgr_uploaded = cv2.imread(str(uploaded_img_path))
    rgb_uploaded = cv2.cvtColor(bgr_uploaded, cv2.COLOR_BGR2RGB)
    h_up, w_up, _ = rgb_uploaded.shape
    print(f"Uploaded Image Size: {w_up} x {h_up}")

    # Case 1: Ingest pristine original histology sample (583 x 546)
    bgr_orig = cv2.imread(str(orig_pristine_path))
    rgb_orig = cv2.cvtColor(bgr_orig, cv2.COLOR_BGR2RGB)
    print(f"Original Pristine Histology Sample Size: {rgb_orig.shape[1]} x {rgb_orig.shape[0]}")
    res_pristine = run_pipeline_on_image(rgb_orig, unet_model, ckpt_sha, str(ckpt_path), label="PRISTINE_HISTOLOGY_SAMPLE_7e638a91")

    # Case 2: Crop the top-left quadrant of the uploaded image (under the banner)
    rgb_crop_tl = rgb_uploaded[23:475, 0:508]
    print(f"Cropped Top-Left Histology Region Size: {rgb_crop_tl.shape[1]} x {rgb_crop_tl.shape[0]}")
    res_crop_tl = run_pipeline_on_image(rgb_crop_tl, unet_model, ckpt_sha, str(ckpt_path), label="CROPPED_INPUT_PREVIEW_FROM_UPLOAD")

    # Case 3: Ingest the full uploaded 4-panel image directly (1024 x 959)
    res_full_uploaded = run_pipeline_on_image(rgb_uploaded, unet_model, ckpt_sha, str(ckpt_path), label="FULL_UPLOADED_IMAGE_1024x959")

    # Compile comprehensive report
    all_results = {
        "pristine_sample_evaluation": res_pristine,
        "cropped_upload_preview_evaluation": res_crop_tl,
        "full_uploaded_image_evaluation": res_full_uploaded
    }

    out_json = OUT_DIR / "EVALUATION_RESULTS.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    # Copy panels to brain directory
    for k in ["PRISTINE_HISTOLOGY_SAMPLE_7e638a91", "CROPPED_INPUT_PREVIEW_FROM_UPLOAD", "FULL_UPLOADED_IMAGE_1024x959"]:
        p = OUT_DIR / f"PANEL_{k}.png"
        if p.exists():
            import shutil
            shutil.copy2(p, BRAIN_DIR / f"PANEL_{k}.png")

    print("Pipeline evaluation completed successfully!")
    print(json.dumps(all_results, indent=2))


if __name__ == "__main__":
    main()
