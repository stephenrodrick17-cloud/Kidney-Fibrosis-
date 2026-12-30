# RenalFibro-AI V4 — Stage 2.1 Forensic Close-Out Report

**Release**: `V4_STAGE2_1_FORENSIC_CORRECTION`  
**Date**: 2026-11-21  
**Project**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Release Decision**: **PASS WITH LIMITATIONS**

---

## 1. Executive Summary

Stage 2.1 forensic reconciliation has completed full root-cause investigation, source code remediation, invariant verification, multi-format parity validation, and sample re-evaluation for test image `media_1795233174672_824b6430.jpg`.

All reported values have been reconciled to genuine pixel arrays, dual denominators are strictly segregated, and mathematical invariants are satisfied to machine precision.

---

## 2. Forensic Resolution Matrix

| Discrepancy | Root Cause | Remediated Behavior | Status |
|---|---|---|---|
| **Tissue Foreground: 100.0%** | Over-permissive thresholding (`gray < 242 \| sat > 12`) + 5x5 morphological close swallowed all tubular/vascular lumina | Dual-channel lumen void detection (`gray >= 220 & sat <= 25` and white RGB $\ge 215$) without closing | **RESOLVED**: 89.27% tissue ($623,432\text{ px}$), 10.28% void ($71,774\text{ px}$) |
| **Classical Collagen: 26.0%** | Ill-conditioned stain matrix in config + lumen flare inclusion in uncorrected tissue mask | Evaluated strictly on detected tissue domain $T$; eliminates $44,662\text{ px}$ of false luminal positives | **RESOLVED**: 21.92% of tissue ($136,687\text{ px}$), 19.57% of whole image |
| **AI Anatomical Contamination** | Baseline U-Net lacks compartment masks; detects glomerular collagen & TBM | Contamination measured empirically (16–18% in glomeruli); strictly labeled `AI-predicted fibrosis-like region` | **RESOLVED WITH LIMITATIONS**: Clearly flagged; no hallucinated masks |
| **Dice Concordance: 0.825** | Measured spatial overlap between AI mask and heuristic blueness threshold | Re-calculated independently on reconciled tissue domain $T$; verified against analytical identity | **RESOLVED**: Dice = 0.8189, IoU = 0.6934; explicitly labeled algorithm concordance |
| **Area Decomposition Discrepancy** | Denominator confusion; lumina included in tissue domain | Centralized reconciliation engine strictly enforcing mutual exclusivity and dual denominators | **RESOLVED**: Consensus 19.15%, AI-only 5.69%, Col-only 2.78%, Neither 72.38% (Sum = 100.00% of $T$) |

---

## 3. Phase 15 Final Acceptance Checklist

- [x] Original output preserved (`outputs/v4_test_sample_824b6430/` intact)
- [x] Original image verified (SHA-256: `3f2ce045...`)
- [x] Tissue foreground issue traced to root cause (flawed threshold + closing)
- [x] Tissue mask is genuine and verified on actual pixel arrays
- [x] Tissue percentage calculated from actual mask pixels ($623,432 / 698,368 = 89.27\%$)
- [x] White background / lumens are not silently counted as tissue ($71,774\text{ px}$ void)
- [x] Classical collagen mask is traceable to actual signal and threshold
- [x] Frozen U-Net checkpoint verified (`674b0045...`, bit-identical)
- [x] Probability map verified (bimodal, values in $[8.5\times 10^{-16}, 1.0]$)
- [x] Threshold verified ($0.50$, evaluated as $\text{prob} \ge 0.50$)
- [x] AI binary mask verified ($154,866\text{ px}$ in tissue)
- [x] Dice independently recalculated ($0.8189$)
- [x] Exact masks used in Dice identified (`ai_in_tissue` vs `collagen_in_tissue`)
- [x] IoU independently recalculated ($0.6934$)
- [x] Four-region decomposition correctly computed
- [x] Four categories are mutually exclusive (zero pairwise overlap)
- [x] Four categories exhaust the chosen denominator ($119,379 + 35,487 + 17,308 + 451,258 = 623,432 = T$)
- [x] Whole-image and tissue denominators clearly distinguished
- [x] Anatomical contamination limitations displayed
- [x] Dashboard corrected (`v4_summary_panel.png`)
- [x] JSON corrected (`v4_analysis_report.json`)
- [x] CSV corrected (`v4_measurements_summary.csv`)
- [x] PDF corrected (`v4_evaluation_report.pdf`)
- [x] Tests pass (26/26 passed in 12.79s)
- [x] Frozen assets unchanged (100% SHA-256 match)
- [x] No downloads performed
- [x] No training performed
- [x] No historical results deleted

---

## 4. Final Release Decision

**PASS WITH LIMITATIONS**:
The codebase is scientifically defensible, mathematically invariant-verified, and software-hardened. Limitations reflect real-world model maturity (unreleased anatomical weights and baseline U-Net non-interstitial contamination) and are transparently communicated across all visual, tabular, and document exports.
