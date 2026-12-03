"""RenalFibro-AI V3-F1 — Independent Multi-Image Evaluation Workflow.

Executes frozen baseline RENFAST U-Net and classical collagen quantification engine
across a 20-image independent evaluation cohort without modifying frozen weights.
Generates V3F1_SAMPLE_MANIFEST.csv and summary metrics.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image
import torch

# Ensure src is on sys.path
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from collagen_quantification.quantifier import quantify_collagen_staining
from fibrosis_segmentation.baseline_loader import load_verified_baseline_unet, predict_probability_map
from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics
from preprocessing.stain_deconv import compute_tissue_and_artefact_masks
from provenance import sha256_file
from quality_control.qc_engine import evaluate_quality_control, normalize_stain_key

# Working directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"


@dataclass(frozen=True)
class EvaluationSampleSpec:
    image_id: str
    source_dataset: str
    source_file_path: str
    licence: str
    patient_id: str
    slide_id: str
    stain_reported: str
    scanner_magnification: str
    known_mpp: float | None
    calibration_status: str
    reference_mask_path: str | None
    notes: str


COHORT_SPEC: list[EvaluationSampleSpec] = [
    # --- Category 1: User-Uploaded Real Biopsy Images (4 samples) ---
    EvaluationSampleSpec(
        image_id="V3F1_USER_001",
        source_dataset="USER_UPLOAD_SCRATCH",
        source_file_path=r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795087389635_7e638a91.jpg",
        licence="User Provided Ad-Hoc / Research Evaluation Only",
        patient_id="UNKNOWN_EXTERNAL_PATIENT_01",
        slide_id="USER_SLIDE_7E638A91",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (High Magnification Glomerulus Field, est. 20x-40x)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=None,
        notes="High-power biopsy field featuring central sclerotic glomerulus, tubules and interstitial space; audit run v3rep_791507eff4e740.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_USER_002",
        source_dataset="USER_UPLOAD_SCRATCH",
        source_file_path=r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795077227011_3dedb409.jpg",
        licence="User Provided Ad-Hoc / Research Evaluation Only",
        patient_id="UNKNOWN_EXTERNAL_PATIENT_02",
        slide_id="USER_SLIDE_3DEDB409",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Wide Cortical Field)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=None,
        notes="Wide cortical field with glomerulus and extensive tubules; Stage 5 scratch evaluation sample.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_USER_003",
        source_dataset="USER_UPLOAD_SCRATCH",
        source_file_path=r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795069107831_a39fd53a.jpg",
        licence="User Provided Ad-Hoc / Research Evaluation Only",
        patient_id="UNKNOWN_EXTERNAL_PATIENT_03",
        slide_id="USER_SLIDE_A39FD53A",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Intermediate Magnification Field)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=None,
        notes="Biopsy field audited in Stage 4A; exhibited classical collagen OD vs U-Net divergence.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_USER_004",
        source_dataset="USER_UPLOAD_SCRATCH",
        source_file_path=r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795010161765_654f179b.jpg",
        licence="User Provided Ad-Hoc / Research Evaluation Only",
        patient_id="UNKNOWN_EXTERNAL_PATIENT_04",
        slide_id="USER_SLIDE_654F179B",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Cortical Biopsy Overview)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=None,
        notes="External clinical biopsy overview.",
    ),

    # --- Category 2: KPMP Whole-Slide Biopsy Regions (8 independent participants) ---
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_001",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_001_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_34-10730",
        slide_id="S-2209-009414",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043976,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 34-10730 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_002",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_002_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_27-10157",
        slide_id="S-2105-008148",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043614,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 27-10157 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_003",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_003_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_33-10005",
        slide_id="S-1908-009834",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043818,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 33-10005 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_004",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_004_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_27-10262",
        slide_id="S-2212-003370",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043544,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 27-10262 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_005",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_005_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_29-10422",
        slide_id="S-2010-008321",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043614,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 29-10422 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_006",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_006_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_28-12557",
        slide_id="S-2109-005112",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043614,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 28-12557 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_007",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_007_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_31-10340",
        slide_id="S-2104-001290",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043614,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 31-10340 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_KPMP_008",
        source_dataset="KPMP_LOCAL_TRI_WSI",
        source_file_path=r"D:\patent\stage2A_audit\PHASEB_region_images\PHASEB_region_008_input.png",
        licence="KPMP Atlas Open Access (commercial/patent terms unstated)",
        patient_id="KPMP_PARTICIPANT_31-10078",
        slide_id="S-2011-006734",
        stain_reported="TRI stain (Masson's Trichrome protocol unconfirmed)",
        scanner_magnification="Aperio ScanScope 40x (Native MPP ~0.2527 um, rescaled to 4.04 um)",
        known_mpp=4.043614,
        calibration_status="VERIFIED",
        reference_mask_path=None,
        notes="Participant 31-10078 cortical region; Aperio scanner metadata extracted from SVS header.",
    ),

    # --- Category 3: RENFAST Benchmark Images with Ground Truth (8 independent family clusters) ---
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_001",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004762.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004762",
        slide_id="RENFAST_SLIDE_1004762",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004762.tif",
        notes="Official test set family 1004762; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_002",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004764_2.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004764",
        slide_id="RENFAST_SLIDE_1004764",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004764_2.tif",
        notes="Official test set family 1004764; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_003",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004766.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004766",
        slide_id="RENFAST_SLIDE_1004766",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004766.tif",
        notes="Official test set family 1004766; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_004",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004768_10.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004768",
        slide_id="RENFAST_SLIDE_1004768",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004768_10.tif",
        notes="Official test set family 1004768; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_005",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004774.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004774",
        slide_id="RENFAST_SLIDE_1004774",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004774.tif",
        notes="Official test set family 1004774; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_006",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004780.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004780",
        slide_id="RENFAST_SLIDE_1004780",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004780.tif",
        notes="Official test set family 1004780; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_007",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004784_2.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004784",
        slide_id="RENFAST_SLIDE_1004784",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004784_2.tif",
        notes="Official test set family 1004784; expert manual fibrosis mask provided.",
    ),
    EvaluationSampleSpec(
        image_id="V3F1_RENFAST_008",
        source_dataset="RENFAST_FIBROSIS_V1",
        source_file_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004790_2.png",
        licence="Mendeley Data Open (unresolved commercial terms)",
        patient_id="UNVERIFIED_CLUSTER_FAMILY_1004790",
        slide_id="RENFAST_SLIDE_1004790",
        stain_reported="Masson's Trichrome",
        scanner_magnification="Unspecified (Nominal 4.1 um/px assumed)",
        known_mpp=None,
        calibration_status="UNAVAILABLE",
        reference_mask_path=r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004790_2.tif",
        notes="Official test set family 1004790; expert manual fibrosis mask provided.",
    ),
]


def run_evaluation() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Execute evaluation across the 20-image cohort."""
    print("=" * 78)
    print("RenalFibro-AI V3-F1 — Independent Multi-Image Evaluation Workflow")
    print("=" * 78)

    # 1. Load frozen baseline model with strict SHA-256 verification
    device = "cpu"
    model, ckpt_sha, threshold, ckpt_path = load_verified_baseline_unet(device=device)
    print(f"[PREFLIGHT] Baseline model loaded from {ckpt_path.name}")
    print(f"[PREFLIGHT] Verified SHA-256: {ckpt_sha}")

    # 2. Load OOD stats
    ood_stats_path = DATA_DIR / "renfast_ood_stats.json"
    if not ood_stats_path.is_file():
        ood_stats_path = PROJECT_ROOT.parent / "stage2A_audit" / "PHASEC_ood_feature_stats.json"
    ood_stats = json.loads(ood_stats_path.read_text(encoding="utf-8"))
    ood_means = np.asarray(ood_stats["mean"], dtype=np.float64)
    ood_sds = np.asarray(ood_stats["sd"], dtype=np.float64)
    ood_feat_names = ood_stats["feature_names"]

    records: list[dict[str, Any]] = []

    for idx, spec in enumerate(COHORT_SPEC, 1):
        print(f"\n[{idx:02d}/20] Processing {spec.image_id} ({spec.source_dataset})...")
        src_path = Path(spec.source_file_path)
        if not src_path.is_file():
            raise FileNotFoundError(f"Missing evaluation file: {src_path}")

        img = Image.open(src_path).convert("RGB")
        rgb = np.asarray(img, dtype=np.uint8)
        h, w = rgb.shape[:2]
        total_pixels = h * w
        file_sha256 = sha256_file(src_path)

        # Tissue masks & QC
        masks = compute_tissue_and_artefact_masks(rgb)
        fg_mask = masks["foreground_mask"]
        art_mask = masks["artefact_mask"]
        el_mask = masks["tissue_eligible_mask"]

        fg_pixels = int(fg_mask.sum())
        art_pixels = int(art_mask.sum())
        el_pixels = int(el_mask.sum())
        fg_fraction = round(fg_pixels / total_pixels, 6)
        el_fraction = round(el_pixels / total_pixels, 6)

        # RGB OOD screening
        if fg_pixels > 0:
            fg_rgb = rgb[fg_mask].astype(np.float64)
            r_m, g_m, b_m = fg_rgb.mean(axis=0)
            r_s, g_s, b_s = fg_rgb.std(axis=0)
            obs_feats = np.array([r_m, g_m, b_m, r_s, g_s, b_s], dtype=np.float64)
            z_scores = (obs_feats - ood_means) / ood_sds
            ood_z_dict = {k: round(float(v), 4) for k, v in zip(ood_feat_names, z_scores)}
            max_abs_z = round(float(np.max(np.abs(z_scores))), 4)
            ood_status = "UNUSUAL" if max_abs_z > 3.0 else "IN_RANGE"
        else:
            ood_z_dict = {}
            max_abs_z = 0.0
            ood_status = "UNAVAILABLE"

        # AI Fibrosis inference
        inf_res = predict_probability_map(rgb, model=model, device=device, threshold=threshold)
        ai_mask = inf_res.binary_mask_preview
        ai_prob = inf_res.probability_map_preview

        ai_pos_whole = int(ai_mask.sum())
        ai_pos_eligible = int(np.logical_and(ai_mask, el_mask).sum())
        ai_pct_whole = round((ai_pos_whole / total_pixels) * 100.0, 4)
        ai_pct_eligible = round((ai_pos_eligible / max(1, el_pixels)) * 100.0, 4)

        # Classical Collagen quantification
        col_res = quantify_collagen_staining(
            rgb,
            spec.stain_reported,
            eligible_tissue_mask=el_mask,
            allow_exploratory_proxy=True,
        )
        col_mask = col_res.collagen_mask if col_res.collagen_mask is not None else np.zeros((h, w), dtype=bool)
        col_pos_whole = int(col_mask.sum())
        col_pos_eligible = int(np.logical_and(col_mask, el_mask).sum())
        col_pct_whole = round((col_pos_whole / total_pixels) * 100.0, 4)
        col_pct_eligible = round((col_pos_eligible / max(1, el_pixels)) * 100.0, 4)

        # Algorithm-to-Algorithm Overlap & Disagreement
        f_el = np.logical_and(ai_mask, el_mask)
        c_el = np.logical_and(col_mask, el_mask)
        inter = int(np.logical_and(f_el, c_el).sum())
        union = int(np.logical_or(f_el, c_el).sum())
        dice_algo = round((2.0 * inter) / max(1, (ai_pos_eligible + col_pos_eligible)), 4) if (ai_pos_eligible + col_pos_eligible) > 0 else 1.0
        iou_algo = round(inter / max(1, union), 4) if union > 0 else 1.0

        ai_only_px = int(np.logical_and(f_el, ~c_el).sum())
        col_only_px = int(np.logical_and(c_el, ~f_el).sum())
        ai_only_fraction = round(ai_only_px / max(1, el_pixels), 6)
        col_only_fraction = round(col_only_px / max(1, el_pixels), 6)
        disagreement_pp = round(abs(ai_pct_eligible - col_pct_eligible), 4)
        disagreement_flagged = bool(disagreement_pp > 15.0)

        # Pathologist Reference Comparison (if available)
        ref_available = spec.reference_mask_path is not None and os.path.isfile(spec.reference_mask_path)
        if ref_available:
            ref_raw = cv2.imread(spec.reference_mask_path, cv2.IMREAD_UNCHANGED)
            if ref_raw is None:
                raise ValueError(f"Could not load reference mask: {spec.reference_mask_path}")
            ref_mask = (ref_raw > 0)
            if ref_mask.shape != (h, w):
                ref_mask = cv2.resize(ref_mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0

            ref_seg = compute_binary_segmentation_metrics(ai_mask, ref_mask)
            dice_ref = round(ref_seg.dice, 4)
            iou_ref = round(ref_seg.iou, 4)
            prec_ref = round(ref_seg.precision, 4)
            rec_ref = round(ref_seg.recall_sensitivity, 4)
            ref_gt_pct = round(ref_seg.gt_positive_fraction * 100.0, 4)
        else:
            dice_ref = None
            iou_ref = None
            prec_ref = None
            rec_ref = None
            ref_gt_pct = None

        # Rejection & Reliability Gate
        rejection_reasons: list[str] = []
        if spec.calibration_status not in {"VERIFIED", "ANISOTROPIC_VERIFIED"}:
            rejection_reasons.append(f"Unverified physical calibration ({spec.calibration_status}).")
        if ood_status == "UNUSUAL":
            rejection_reasons.append(f"RGB colour distribution OOD (|z| max={max_abs_z} > 3.0).")
        if disagreement_flagged:
            rejection_reasons.append(f"High algorithmic disagreement ({disagreement_pp:.2f} pp > 15.0 pp).")
        if el_fraction < 0.20:
            rejection_reasons.append(f"Low eligible tissue fraction ({el_fraction:.4f} < 0.20).")

        rejection_recommended = len(rejection_reasons) > 0
        rejection_status = "REJECTED" if rejection_recommended else "ACCEPTED_EXPLORATORY"

        # Physical mm² calculation (strict gate: ONLY when verified calibration is present)
        if spec.calibration_status in {"VERIFIED", "ANISOTROPIC_VERIFIED"} and spec.known_mpp is not None:
            px_area_mm2 = (spec.known_mpp * 1e-3) ** 2
            fib_area_mm2 = round(ai_pos_eligible * px_area_mm2, 6)
            col_area_mm2 = round(col_pos_eligible * px_area_mm2, 6)
            el_area_mm2 = round(el_pixels * px_area_mm2, 6)
        else:
            fib_area_mm2 = None
            col_area_mm2 = None
            el_area_mm2 = None

        rec = {
            "image_id": spec.image_id,
            "source_dataset": spec.source_dataset,
            "patient_id": spec.patient_id,
            "slide_id": spec.slide_id,
            "licence": spec.licence,
            "stain_reported": spec.stain_reported,
            "image_dimensions_hw": f"{h}x{w}",
            "total_pixels": total_pixels,
            "eligible_tissue_pixels": el_pixels,
            "eligible_tissue_fraction": el_fraction,
            "scanner_magnification": spec.scanner_magnification,
            "known_mpp": spec.known_mpp,
            "calibration_status": spec.calibration_status,
            "ood_status": ood_status,
            "ood_max_abs_z": max_abs_z,
            "ai_fibrosis_pct_eligible": ai_pct_eligible,
            "ai_fibrosis_pct_whole": ai_pct_whole,
            "collagen_pct_eligible": col_pct_eligible,
            "collagen_pct_whole": col_pct_whole,
            "algo_dice": dice_algo,
            "algo_iou": iou_algo,
            "algo_disagreement_pp": disagreement_pp,
            "ai_only_fraction_tissue": ai_only_fraction,
            "collagen_only_fraction_tissue": col_only_fraction,
            "disagreement_flagged": disagreement_flagged,
            "reference_annotation_available": ref_available,
            "pathologist_ref_dice": dice_ref,
            "pathologist_ref_iou": iou_ref,
            "pathologist_ref_precision": prec_ref,
            "pathologist_ref_recall": rec_ref,
            "pathologist_ref_fibrosis_pct": ref_gt_pct,
            "rejection_status": rejection_status,
            "rejection_recommended": rejection_recommended,
            "rejection_reasons": "; ".join(rejection_reasons) if rejection_reasons else "NONE",
            "fibrosis_area_mm2": fib_area_mm2,
            "collagen_area_mm2": col_area_mm2,
            "eligible_tissue_area_mm2": el_area_mm2,
            "source_sha256": file_sha256,
            "notes": spec.notes,
        }
        records.append(rec)
        print(f"    AI Fibrosis: {ai_pct_eligible}% | Classical Collagen: {col_pct_eligible}% | Algo Dice: {dice_algo} | OOD: {ood_status} (max |z|={max_abs_z}) | Status: {rejection_status}")

    # Summary Statistics
    total_count = len(records)
    rejected_count = sum(1 for r in records if r["rejection_recommended"])
    rejection_rate = round((rejected_count / total_count) * 100.0, 2)
    ood_count = sum(1 for r in records if r["ood_status"] == "UNUSUAL")
    ood_rate = round((ood_count / total_count) * 100.0, 2)
    disagree_count = sum(1 for r in records if r["disagreement_flagged"])
    disagree_rate = round((disagree_count / total_count) * 100.0, 2)

    # Reference evaluation summary (RENFAST test subset)
    ref_records = [r for r in records if r["reference_annotation_available"]]
    if ref_records:
        mean_ref_dice = round(float(np.mean([r["pathologist_ref_dice"] for r in ref_records])), 4)
        mean_ref_iou = round(float(np.mean([r["pathologist_ref_iou"] for r in ref_records])), 4)
        mean_ref_prec = round(float(np.mean([r["pathologist_ref_precision"] for r in ref_records])), 4)
        mean_ref_rec = round(float(np.mean([r["pathologist_ref_recall"] for r in ref_records])), 4)
    else:
        mean_ref_dice = mean_ref_iou = mean_ref_prec = mean_ref_rec = None

    # Patient-level aggregation for KPMP cohort (8 distinct verified patients)
    kpmp_records = [r for r in records if r["source_dataset"] == "KPMP_LOCAL_TRI_WSI"]
    kpmp_pts = {r["patient_id"]: r for r in kpmp_records}
    kpmp_ai_vals = [r["ai_fibrosis_pct_eligible"] for r in kpmp_records]
    kpmp_col_vals = [r["collagen_pct_eligible"] for r in kpmp_records]
    kpmp_dice_vals = [r["algo_dice"] for r in kpmp_records]

    patient_summary = {
        "kpmp_patient_count": len(kpmp_pts),
        "kpmp_mean_ai_fibrosis_pct": round(float(np.mean(kpmp_ai_vals)), 2),
        "kpmp_median_ai_fibrosis_pct": round(float(np.median(kpmp_ai_vals)), 2),
        "kpmp_sd_ai_fibrosis_pct": round(float(np.std(kpmp_ai_vals)), 2),
        "kpmp_mean_collagen_pct": round(float(np.mean(kpmp_col_vals)), 2),
        "kpmp_median_collagen_pct": round(float(np.median(kpmp_col_vals)), 2),
        "kpmp_mean_algo_dice": round(float(np.mean(kpmp_dice_vals)), 4),
        "kpmp_rejection_rate": round(sum(1 for r in kpmp_records if r["rejection_recommended"]) / len(kpmp_records) * 100.0, 2),
    }

    summary = {
        "total_images": total_count,
        "cohort_breakdown": {
            "user_uploads": sum(1 for r in records if r["source_dataset"] == "USER_UPLOAD_SCRATCH"),
            "kpmp_wsi_regions": sum(1 for r in records if r["source_dataset"] == "KPMP_LOCAL_TRI_WSI"),
            "renfast_reference_test": sum(1 for r in records if r["source_dataset"] == "RENFAST_FIBROSIS_V1"),
        },
        "rejection_statistics": {
            "total_rejected": rejected_count,
            "rejection_rate_pct": rejection_rate,
            "ood_unusual_count": ood_count,
            "ood_unusual_rate_pct": ood_rate,
            "disagreement_flagged_count": disagree_count,
            "disagreement_flagged_rate_pct": disagree_rate,
        },
        "expert_reference_validation": {
            "sample_count": len(ref_records),
            "mean_pathologist_dice": mean_ref_dice,
            "mean_pathologist_iou": mean_ref_iou,
            "mean_pathologist_precision": mean_ref_prec,
            "mean_pathologist_recall": mean_ref_rec,
        },
        "patient_level_aggregation_kpmp": patient_summary,
    }

    return records, summary


def export_manifest_csv(records: list[dict[str, Any]], output_path: Path) -> None:
    """Write standardized CSV manifest."""
    if not records:
        return
    fields = list(records[0].keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(f"\n[EXPORT] Manifest written to {output_path} ({len(records)} rows)")


if __name__ == "__main__":
    records, summary = run_evaluation()
    manifest_path = PROJECT_ROOT / "V3F1_SAMPLE_MANIFEST.csv"
    export_manifest_csv(records, manifest_path)
    summary_path = PROJECT_ROOT / "outputs" / "v3f1_evaluation_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[EXPORT] Summary written to {summary_path}")
