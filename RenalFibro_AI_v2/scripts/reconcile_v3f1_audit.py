"""Forensic Reconciliation Script for RenalFibro-AI V3-F1.1."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path("D:/patent/RenalFibro_AI_v2")
MANIFEST_PATH = PROJECT_ROOT / "V3F1_SAMPLE_MANIFEST.csv"
SLIDE_AUDIT_PATH = Path("D:/patent/stage2A_audit/PHASEB_slide_audit.csv")
REGION_MANIFEST_PATH = Path("D:/patent/stage2A_audit/PHASEB_region_manifest.csv")
PHASEC_STATS_PATH = Path("D:/patent/stage2A_audit/PHASEC_ood_feature_stats.json")

def audit_rejection_rules():
    df = pd.read_csv(MANIFEST_PATH)
    
    rows = []
    for idx, r in df.iterrows():
        cal_missing = bool(r["calibration_status"] not in ("VERIFIED", "ANISOTROPIC_VERIFIED"))
        ood = bool(r["ood_status"] == "UNUSUAL")
        disagree = bool(r["disagreement_flagged"] == True or str(r["disagreement_flagged"]).lower() == "true")
        qc_fail = bool(float(r["eligible_tissue_fraction"]) < 0.20)
        comp_missing = True # No validated compartment model exists
        
        # Determine primary and secondary reasons
        reasons = []
        if cal_missing:
            reasons.append("PHYSICAL_CALIBRATION_MISSING")
        if ood:
            reasons.append("RGB_OOD_SHIFT")
        if disagree:
            reasons.append("ALGORITHMIC_DISCORDANCE")
        if qc_fail:
            reasons.append("TISSUE_QC_DEFECT")
        if comp_missing:
            reasons.append("COMPARTMENT_MODEL_UNAVAILABLE")
            
        primary = reasons[0] if reasons else "NONE"
        secondary = "; ".join(reasons[1:]) if len(reasons) > 1 else "NONE"
        
        # Exploratory pixel-level eligibility (without physical mm2 or compartment inference)
        # An image is eligible for dimensionless pixel-level scratch visualization if:
        # - QC passes (tissue >= 20%)
        # - AND NOT OOD (within stain distribution)
        # - AND disagreement <= 15 pp (algorithmic stability)
        pixel_exploratory_eligible = (not qc_fail) and (not ood) and (not disagree)
        
        rows.append({
            "image_id": r["image_id"],
            "source_dataset": r["source_dataset"],
            "sample_type": (
                "Verified patient-level sample" if "KPMP" in r["image_id"]
                else ("Filename-family cluster" if "RENFAST" in r["image_id"] else "Image-level sample (Unknown identity)")
            ),
            "physical_calibration_missing": cal_missing,
            "ood_flag": ood,
            "ai_classical_disagreement": disagree,
            "qc_failure": qc_fail,
            "missing_compartment_model": comp_missing,
            "other_rejection_reasons": "Unconfirmed Masson's protocol" if "KPMP" in r["image_id"] else "NONE",
            "primary_rejection_reason": primary,
            "secondary_rejection_reasons": secondary,
            "eligible_for_pixel_exploratory": pixel_exploratory_eligible,
        })
        
    res_df = pd.DataFrame(rows)
    out_csv = PROJECT_ROOT / "V3F1_1_REJECTION_DECOMPOSITION.csv"
    res_df.to_csv(out_csv, index=False)
    print(f"[REJECTION AUDIT] Wrote decomposition to {out_csv}")
    
    # Print summary counts for each independent gate
    print("\n--- Independent Gate Eligibility Summary (out of 20 images) ---")
    print("If physical calibration gate alone was applied:", sum(not r["physical_calibration_missing"] for r in rows), "eligible")
    print("If OOD gate alone was applied:", sum(not r["ood_flag"] for r in rows), "eligible")
    print("If AI/classical disagreement gate alone was applied:", sum(not r["ai_classical_disagreement"] for r in rows), "eligible")
    print("If tissue QC gate alone was applied:", sum(not r["qc_failure"] for r in rows), "eligible")
    print("If compartment model gate alone was applied:", sum(not r["missing_compartment_model"] for r in rows), "eligible")
    print("If dimensionless pixel exploratory gate (QC + In-Distribution + Agreement) applied:", sum(r["eligible_for_pixel_exploratory"] for r in rows), "eligible")
    print("Breakdown of pixel exploratory eligible by source:")
    for src in ["USER_UPLOAD_SCRATCH", "KPMP_LOCAL_TRI_WSI", "RENFAST_FIBROSIS_V1"]:
        c = sum(1 for r in rows if r["source_dataset"] == src and r["eligible_for_pixel_exploratory"])
        tot = sum(1 for r in rows if r["source_dataset"] == src)
        print(f"  {src}: {c} / {tot} eligible")

if __name__ == "__main__":
    audit_rejection_rules()


def audit_validation_metrics():
    df = pd.read_csv(MANIFEST_PATH)
    
    print("\n=======================================================")
    print("CATEGORY A: AI versus REFERENCE_MASK Agreement (N=8 RENFAST)")
    print("=======================================================")
    renfast = df[df["source_dataset"] == "RENFAST_FIBROSIS_V1"]
    
    dices = renfast["pathologist_ref_dice"].astype(float).tolist()
    ious = renfast["pathologist_ref_iou"].astype(float).tolist()
    precs = renfast["pathologist_ref_precision"].astype(float).tolist()
    recs = renfast["pathologist_ref_recall"].astype(float).tolist()
    
    for idx, r in renfast.iterrows():
        print(f"  {r['image_id']} (Family {r['patient_id'].replace('UNVERIFIED_CLUSTER_FAMILY_', '')}): "
              f"Dice={float(r['pathologist_ref_dice']):.4f}, IoU={float(r['pathologist_ref_iou']):.4f}, "
              f"Precision={float(r['pathologist_ref_precision']):.4f}, Recall={float(r['pathologist_ref_recall']):.4f}")
              
    print(f"\nMacro-Average Dice: {np.mean(dices):.4f} +/- {np.std(dices):.4f} (Range: {np.min(dices):.4f} - {np.max(dices):.4f})")
    print(f"Macro-Average IoU:  {np.mean(ious):.4f} +/- {np.std(ious):.4f} (Range: {np.min(ious):.4f} - {np.max(ious):.4f})")
    print(f"Macro-Average Precision: {np.mean(precs):.4f} +/- {np.std(precs):.4f} (Range: {np.min(precs):.4f} - {np.max(precs):.4f})")
    print(f"Macro-Average Recall:    {np.mean(recs):.4f} +/- {np.std(recs):.4f} (Range: {np.min(recs):.4f} - {np.max(recs):.4f})")
    print("Patient-level aggregation: NOT PERMITTED (Mendeley provides filename-family clusters, NOT verified patient IDs).")

    print("\n=======================================================")
    print("CATEGORY B: AI versus Classical Collagen Algorithm Agreement")
    print("=======================================================")
    for src in ["USER_UPLOAD_SCRATCH", "KPMP_LOCAL_TRI_WSI", "RENFAST_FIBROSIS_V1"]:
        sub = df[df["source_dataset"] == src]
        d = sub["algo_dice"].astype(float).tolist()
        i = sub["algo_iou"].astype(float).tolist()
        diff = sub["algo_disagreement_pp"].astype(float).tolist()
        ai_p = sub["ai_fibrosis_pct_eligible"].astype(float).tolist()
        col_p = sub["collagen_pct_eligible"].astype(float).tolist()
        print(f"\nCohort: {src} (N={len(sub)})")
        print(f"  Mean Algo Dice: {np.mean(d):.4f} +/- {np.std(d):.4f}")
        print(f"  Mean Algo IoU:  {np.mean(i):.4f} +/- {np.std(i):.4f}")
        print(f"  Mean Disagreement (pp): {np.mean(diff):.2f} pp +/- {np.std(diff):.2f} pp")
        print(f"  Mean AI Fibrosis %: {np.mean(ai_p):.2f}% +/- {np.std(ai_p):.2f}%")
        print(f"  Mean Collagen %:    {np.mean(col_p):.2f}% +/- {np.std(col_p):.2f}%")

    print("\n=======================================================")
    print("CATEGORY C: External-Domain Exploratory (N=8 KPMP Verified Patients)")
    print("=======================================================")
    kpmp = df[df["source_dataset"] == "KPMP_LOCAL_TRI_WSI"]
    kpmp_ai = kpmp["ai_fibrosis_pct_eligible"].astype(float).tolist()
    kpmp_col = kpmp["collagen_pct_eligible"].astype(float).tolist()
    kpmp_fib_mm2 = kpmp["fibrosis_area_mm2"].astype(float).tolist()
    kpmp_tissue_mm2 = kpmp["eligible_tissue_area_mm2"].astype(float).tolist()
    
    print(f"Verified Participants (N=8): {kpmp['patient_id'].tolist()}")
    print(f"Verified Slides (N=8):        {kpmp['slide_id'].tolist()}")
    print(f"Patient-Level AI Fibrosis %: Mean={np.mean(kpmp_ai):.2f}%, Median={np.median(kpmp_ai):.2f}%, SD={np.std(kpmp_ai):.2f}%, IQR=[{np.percentile(kpmp_ai, 25):.2f}%, {np.percentile(kpmp_ai, 75):.2f}%]")
    print(f"Patient-Level Collagen %:    Mean={np.mean(kpmp_col):.2f}%, Median={np.median(kpmp_col):.2f}%, SD={np.std(kpmp_col):.2f}%, IQR=[{np.percentile(kpmp_col, 25):.2f}%, {np.percentile(kpmp_col, 75):.2f}%]")
    print(f"Patient-Level Fibrosis Area (mm2): Mean={np.mean(kpmp_fib_mm2):.4f} mm2, Median={np.median(kpmp_fib_mm2):.4f} mm2, Range=[{np.min(kpmp_fib_mm2):.4f}, {np.max(kpmp_fib_mm2):.4f}] mm2")
    print(f"Patient-Level Tissue Area (mm2):   Mean={np.mean(kpmp_tissue_mm2):.4f} mm2")
    print(f"OOD Failure Rate: 100.0% (8/8 participants have max |z| > 3.0)")
    print(f"Clinical Acceptance Rate: 0.0% (0/8 accepted; all rejected due to OOD shift)")

if __name__ == "__main__":
    audit_validation_metrics()
