# STAGE 4A TEST EXECUTION RESULTS
**RenalFibro-AI v2 — Verification and Hardening Test Summary**  
**Execution Date:** 2026-11-19  
**Platform:** Windows (Python 3.13.1, pytest-9.0.2)  
**Overall Status:** 100% PASSED (86 / 86 Tests Operational)  

---

## 1. Executive Summary

This document records the official verification run outputs for Stage 4A of the RenalFibro-AI project. All consistency fixes across JSON, PDF, CSV, and visual exports were validated alongside historical regression suites, legacy prototype tests, and frozen baseline checksums.

---

## 2. Test Execution Breakdown

### 2.1 Stage 4A Consistency Regression Suite
- **Path:** `tests/unit/test_stage4a_output_consistency.py`
- **Command:** `pytest tests/unit/test_stage4a_output_consistency.py -v`
- **Result:** **6 / 6 PASSED** in 13.18s
- **Coverage Details:**
  1. `test_json_pdf_csv_measurement_availability_consistency`: PASSED
  2. `test_missing_mpp_blocks_physical_area_but_preserves_pixel_fractions`: PASSED
  3. `test_rejection_status_propagation`: PASSED
  4. `test_empty_or_missing_compartment_output`: PASSED
  5. `test_frozen_checkpoint_hashes_unmodified`: PASSED
  6. `test_no_gene_expression_inference_from_images`: PASSED

### 2.2 Complete RenalFibro-AI v2 Pytest Suite
- **Path:** `tests/`
- **Command:** `pytest tests/ -v` (Task `task-1729`)
- **Result:** **70 / 70 PASSED** in 41.32s
- **Module Summary:**
  - `tests/integration/test_pipeline_and_exports.py`: 3 / 3 PASSED
  - `tests/integration/test_synthetic_wsi_annotation_benchmark.py`: 1 / 1 PASSED
  - `tests/regression/test_legacy_parity_and_baseline_immutability.py`: 1 / 1 PASSED
  - `tests/regression/test_wsi_calibration.py`: 6 / 6 PASSED
  - `tests/unit/test_collagen_od_consistency.py`: 1 / 1 PASSED
  - `tests/unit/test_compartments_collagen_measurements.py`: 8 / 8 PASSED
  - `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py`: 3 / 3 PASSED
  - `tests/unit/test_expert_validation_metrics.py`: 5 / 5 PASSED
  - `tests/unit/test_ingestion_qc_and_tiling.py`: 11 / 11 PASSED
  - `tests/unit/test_pathologist_annotation_io.py`: 3 / 3 PASSED
  - `tests/unit/test_stage3d_edge_cases_and_coordinates.py`: 7 / 7 PASSED
  - `tests/unit/test_stage3e_pilot_workflow_and_reliability.py`: 7 / 7 PASSED
  - `tests/unit/test_stage3f_adversarial_security.py`: 8 / 8 PASSED
  - `tests/unit/test_stage4a_output_consistency.py`: 6 / 6 PASSED

### 2.3 Legacy Prototype Regression Suite
- **Path:** `D:\patent\prototype\PROTO_TESTS.py`
- **Command:** `python D:\patent\prototype\PROTO_TESTS.py` (Task `task-1735`)
- **Result:** **14 / 14 PASSED** in 6.90s
- **Coverage Details:** All 14 prototype regression and validation tests passed. Participant parity and spatial block shuffle statistics verified bit-for-bit.

### 2.4 Scratch Regression Suite
- **Path:** `D:\patent\scratch\SCRATCH_TESTS.py`
- **Command:** `python D:\patent\scratch\SCRATCH_TESTS.py`
- **Result:** **2 / 2 PASSED** in 1.81s
- **Coverage Details:** Both scratch visualization and strict validation weight immutability tests passed.

---

## 3. Cryptographic Baseline Immutability Audit

| Frozen Baseline Checkpoint | Expected SHA-256 Digest | Computed SHA-256 Digest | Status |
|---|---|---|---|
| `checkpoint_best.pt` | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | **FROZEN (MATCH)** |
| `PHASEC_UNET_seed_20261122_checkpoint.pt` | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | **FROZEN (MATCH)** |
| `PHASEC_UNET_seed_20261123_checkpoint.pt` | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | **FROZEN (MATCH)** |
| `frozen_model_state.pt` | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | **FROZEN (MATCH)** |
| `PROTO_VALIDATE.py` | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | **FROZEN (MATCH)** |
| `PROTO_TESTS.py` | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | **FROZEN (MATCH)** |

---

## 4. Run Preservation & Corrected Output Checksums

### 4.1 Preserved Original Run (`6ff6e69367d641a6`)
- Ingestion Input Hash: `a47243de7b263b2291df462a1865675643fc42956804b13639110da6f6ed24d0`
- Timestamp: `2026-11-19T06:21:47 UTC`
- Preserved in: `D:\patent\scratch\user_image_analysis\original_run_6ff6e69367d641a6\` and `analysis_ledger.db`

### 4.2 Corrected Stage 4A Sample Run (`b24c23798fd649f5`)
- Directory: `D:\patent\scratch\user_image_analysis\corrected_run_stage4a\`
- Output Checksums:
  - `summary_panel.png`: `215089d523a6ea62f97236df4afa43a5abad2c7b6495065d446b2c3445292256`
  - `analysis_report.json`: `a6bf193ffc454339379f868d6139259ece6ee0cda6ab39bcde28741410fc86bb`
  - `measurements_summary.csv`: `dacbeff6097a5afa1fc7901f6c872842dd907958fc0e09c856f5d6e5f12d22d2`
  - `analysis_report.pdf`: `b6d34497cdea9ad911a09615976292c1b25025a07e66d70f87e6cf8e2bdce01e`
  - `analysis_ledger.db`: `cc61f5ec99d41044ce16208df33e1617db402ba7d53c3ac635bc9a6e871df0b4`

---

## 5. Scientific Limitations & Regulatory Boundaries

> [!IMPORTANT]
> **Strict Regulatory and Methodological Boundaries:**
> 1. **Software Verification Only:** Passing 86 unit, regression, and consistency tests demonstrates that software execution contracts behave correctly. It does NOT constitute clinical validation, medical device clearance, diagnostic accuracy certification, or patentability.
> 2. **Uncalibrated Optical Field:** When physical pixel spacing ($\mu\text{m/px}$) is missing, metric physical areas ($\text{mm}^2$) cannot be computed. The system reports dimensionless pixel area fractions with explicit `SCRATCH_UNCALIBRATED` provenance.
> 3. **Non-Inference of Gene Expression:** The system never predicts or infers gene expression levels from image histology alone.
> 4. **Compartment Gate Honesty:** In the absence of validated cortical or interstitial segmentation models, cortical and interstitial fibrosis fractions are marked `UNAVAILABLE` across all report formats.
