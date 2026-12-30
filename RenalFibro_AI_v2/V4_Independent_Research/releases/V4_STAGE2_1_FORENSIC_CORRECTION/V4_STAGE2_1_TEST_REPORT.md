# RenalFibro-AI V4 — Stage 2.1 Automated Test Execution Report

**Date**: 2026-11-21  
**Test Framework**: Pytest 9.0.2 / Python 3.13.1  
**Project Root**: `D:\patent\RenalFibro_AI_v2\`  
**Target Suite**: `V4_Independent_Research\tests\`

---

## 1. Executive Summary

```
========================================================================================
                                TEST EXECUTION SUMMARY
========================================================================================
Total Tests Collected        : 26
Total Tests Passed           : 26
Total Tests Failed           : 0
Total Tests Skipped          : 0
Pass Rate                    : 100.0%
Execution Duration           : 12.79 seconds
Frozen Asset Integrity Match : 100.0% (Bit-identical SHA-256 verification)
V3 Release Preservation      : 100.0% (Verified via test_v4_regression_preserves_v3.py)
========================================================================================
```

---

## 2. Test Suite Breakdown

### 2.1 `test_stage2_1_forensic_reconciliation.py` (New in Stage 2.1)

| Test Identifier | Category | Status | Duration | Verification Objective |
|---|---|---|---|---|
| `test_tissue_segmentation_white_background_rejection` | Tissue QC | **PASSED** | 0.04s | Pure white canvas produces 0 tissue pixels; 100% void |
| `test_tissue_segmentation_pink_and_blue_tissue_retention` | Tissue QC | **PASSED** | 0.05s | Retains red/pink cytoplasm and blue collagen; excludes background |
| `test_tissue_segmentation_invariants_and_complements` | Invariants | **PASSED** | 0.04s | Tissue + background == total pixels; fraction in [0, 1] |
| `test_tissue_segmentation_edge_cases_all_black_and_all_white` | Robustness | **PASSED** | 0.04s | All-black classified as artefact; all-white classified as void |
| `test_collagen_quantification_blue_channel_direction` | Collagen | **PASSED** | 0.12s | Aniline blue chromophore detected; red cytoplasm suppressed |
| `test_collagen_quantification_tissue_exclusion_boundary` | Collagen | **PASSED** | 0.08s | Pixels outside tissue mask are strictly zeroed out |
| `test_frozen_unet_checkpoint_hash_and_bounds` | U-Net | **PASSED** | 0.85s | Checkpoint SHA-256 bit-identical; probabilities in [0, 1] |
| `test_concordance_analytical_identities` | Concordance | **PASSED** | 0.15s | Identical -> 1.0; Disjoint -> 0.0; $Dice = 2 \times IoU / (1 + IoU)$ |
| `test_four_region_decomposition_invariants` | Invariants | **PASSED** | 0.18s | Mutual exclusivity of 4 regions; sum matches T; dual denominators |
| `test_cross_format_report_parity` | Parity | **PASSED** | 0.06s | CSV, JSON, and PDF report values match to exact precision |

### 2.2 Baseline V4 Test Suites

| Test Suite File | Tests Collected | Passed | Failed | Status |
|---|---|---|---|---|
| `test_anatomy_consistency_and_interstitium.py` | 3 | 3 | 0 | **PASSED** |
| `test_anatomy_contracts_and_modules.py` | 4 | 4 | 0 | **PASSED** |
| `test_anatomy_geometry_and_calibration.py` | 4 | 4 | 0 | **PASSED** |
| `test_anatomy_model_registry.py` | 3 | 3 | 0 | **PASSED** |
| `test_v4_regression_preserves_v3.py` | 2 | 2 | 0 | **PASSED** |

---

## 3. Numerical Parity Verification

Cross-format parity between JSON, CSV, and PDF was verified:
- `img_total_pixels`: $698,368$ across all formats.
- `tissue_detected_pixels`: $623,432$ ($89.27\%$) across all formats.
- `lumen_void_pixels`: $71,774$ ($10.28\%$) across all formats.
- `consensus_pct_tissue`: $19.15\%$ across all formats.
- `ai_only_pct_tissue`: $5.69\%$ across all formats.
- `collagen_only_pct_tissue`: $2.78\%$ across all formats.
- `neither_pct_tissue`: $72.38\%$ across all formats.
- `dice_coefficient`: $0.8189$ across all formats.
- `iou_score`: $0.6934$ across all formats.
