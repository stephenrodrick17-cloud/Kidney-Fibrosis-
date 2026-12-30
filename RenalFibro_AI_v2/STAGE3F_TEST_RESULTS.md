# STAGE 3F TEST EXECUTION RESULTS
**RenalFibro-AI v2 — Verification and Hardening Test Summary**  
**Execution Date:** 2026-11-19  
**Platform:** Windows (Python 3.13.1, pytest-9.0.2)  
**Overall Status:** 100% PASSED (80 / 80 Tests Operational)  

---

## 1. Executive Summary

This document records the official verification run outputs for Stage 3F of the RenalFibro-AI project. All newly implemented security controls, role-based access gates, de-identification validators, cryptographic hash-chained ledgers, and hierarchical statistical functions were executed alongside historical regression suites.

---

## 2. Test Execution Breakdown

### 2.1 Stage 3F Adversarial Security Suite
- **Path:** `tests/unit/test_stage3f_adversarial_security.py`
- **Execution Command:** `pytest tests/unit/test_stage3f_adversarial_security.py -v`
- **Result:** **8 / 8 PASSED** in 0.43s
- **Coverage Details:**
  1. `test_cross_rater_data_leakage_and_role_access`: PASSED
  2. `test_manifest_unallowlisted_metadata_rejection`: PASSED
  3. `test_manifest_pii_in_metadata_values_rejection`: PASSED
  4. `test_ledger_tamper_detection_on_modified_row`: PASSED
  5. `test_ledger_tamper_detection_on_deleted_row`: PASSED
  6. `test_ledger_tamper_detection_on_reordered_rows`: PASSED
  7. `test_ledger_rejects_duplicate_run_id_and_checkpoint_mismatch`: PASSED
  8. `test_patient_macro_prevents_multi_slide_patient_bias`: PASSED

### 2.2 Comprehensive RenalFibro-AI v2 Suite
- **Path:** `tests/`
- **Execution Command:** `pytest tests/ -v` (Task `task-1441`)
- **Result:** **64 / 64 PASSED** in 2013.36s (33 min 33 sec)
- **Module Breakdown:**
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

### 2.3 Legacy Prototype Regression Suite
- **Path:** `D:\patent\prototype\PROTO_TESTS.py`
- **Execution Command:** `python D:\patent\prototype\PROTO_TESTS.py` (Task `task-1449`)
- **Result:** **14 / 14 PASSED** in 10.53s
- **Coverage Details:**
  - `test_five_phase_a_masks_and_saved_dice_match`: PASSED
  - `test_three_stage_fa_participant_effects_match`: PASSED
  - `test_blank_and_low_tissue_images_are_refused_cleanly`: PASSED
  - `test_compact_count_csv_is_read`: PASSED
  - `test_grayscale_is_refused`: PASSED
  - `test_hash_matches_and_wrong_hash_is_refused`: PASSED
  - `test_missing_scale_is_refused`: PASSED
  - `test_png_outputs_carry_all_five_warnings`: PASSED
  - `test_required_warning_scan_allows_only_required_phrases`: PASSED
  - `test_scale_outside_registered_range_is_refused`: PASSED
  - `test_shuffled_spot_locations_reduce_synthetic_effect`: PASSED
  - `test_spatial_block_interval_uses_fixed_resample_count`: PASSED
  - `test_streamlit_interface_shows_warnings_and_acknowledgement`: PASSED
  - `test_too_few_spots_and_mismatched_barcodes_are_refused`: PASSED

### 2.4 Scratch Regression Suite
- **Path:** `D:\patent\scratch\SCRATCH_TESTS.py`
- **Execution Command:** `python D:\patent\scratch\SCRATCH_TESTS.py`
- **Result:** **2 / 2 PASSED** in 2.14s
- **Coverage Details:**
  - `test_1494x1215_rgba_mode_and_warnings`: PASSED
  - `test_strict_validation_files_and_weights_unmodified`: PASSED

---

## 3. Cryptographic Baseline Immutability Audit

All frozen checkpoints and baseline validation scripts were re-hashed to verify zero bit-level corruption or unauthorized fine-tuning:

| Target File | Expected SHA-256 Digest | Computed SHA-256 Digest | Status |
|---|---|---|---|
| `checkpoint_best.pt` | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | **MATCH (FROZEN)** |
| `PHASEC_UNET_seed_20261122_checkpoint.pt` | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | **MATCH (FROZEN)** |
| `PHASEC_UNET_seed_20261123_checkpoint.pt` | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | **MATCH (FROZEN)** |
| `frozen_model_state.pt` | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | **MATCH (FROZEN)** |
| `PROTO_VALIDATE.py` | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | **MATCH (FROZEN)** |
| `PROTO_TESTS.py` | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | **MATCH (FROZEN)** |

---

## 4. Software Verification vs. Clinical Validation Boundary

> [!IMPORTANT]
> **Essential Regulatory Boundaries:**
> 1. **Software Verification Only:** Passing 80 unit, regression, integration, and security tests establishes that the Python code executes its defined software contracts accurately and without regressions.
> 2. **Not Clinical Validation:** Passing software tests does not prove diagnostic efficacy, prognostic utility, or equivalence to human renal pathologists. Formal clinical validation requires a prospectively powered multi-center study using human biopsy specimens collected under approved institutional IRBs.
> 3. **Not Statutory Legal Compliance:** Passing regex de-identification checks does not automatically satisfy HIPAA Safe Harbor, GDPR anonymization, or regional privacy regulations.
> 4. **Not Evidence of Patentability:** Successful test execution demonstrates engineering reduction to practice within an experimental environment, but does not constitute legal determination of patent eligibility, novelty, or non-obviousness.
