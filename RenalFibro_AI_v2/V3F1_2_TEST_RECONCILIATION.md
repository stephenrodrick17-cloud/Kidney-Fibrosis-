# RENALFIBRO-AI V3-F1.2 — TEST COLLECTION & COUNT FORENSIC RECONCILIATION

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_2_TEST_RECONCILIATION.md`  
**Audit Date (UTC):** `2026-11-20T05:43:00Z`  
**Audit Rule:** Strictly Read-Only — Zero Tests Modified, Restored, Renamed, or Deleted to Force Count Agreement  

---

## 1. EXECUTIVE SUMMARY OF THE TEST-COUNT DISCREPANCY

Three distinct test totals appeared across Stage V3-F1 (`115` pytest / `131` total), an intermediate V3-F1.1 session summary (`136` total), and the live V3-F1.2 verification run (`114` pytest / `130` total).

Direct filesystem, backup-archive, and `pytest --collect-only` forensics resolved the discrepancy completely:

1. **Why Live Pytest Collects `114` Instead of `120` (and Why V3-F1 Collected `115`):**
   - In Stage V3-F1 (`2026-11-19T15:08Z`), `RenalFibro_AI_v2/tests/` contained `18` test files totaling **`115` collected pytest items** (`109` pre-V3-F1 tests, including **`6` tests** in `tests/unit/test_stage4a_output_consistency.py`, plus **`6` new tests** in `tests/unit/test_v3f1_evaluation_workflow.py`).
   - In Stage V3-F1.1 (`2026-11-19T15:16Z`), a 19th test file, `tests/unit/test_v3f1_1_forensic_reconciliation.py`, was added containing **`5` new tests** (which brought the full 19-file count to $115 + 5 = 120$ pytest tests, or $120 + 14 + 2 = 136$ total tests).
   - At **`2026-11-20T03:57:26.031025Z` (`09:27:26+05:30`)**, the file `D:\patent\RenalFibro_AI_v2\tests\unit\test_stage4a_output_consistency.py` (which is currently open in the editor workspace) was truncated on disk from **`10,465` bytes** to **`0` bytes**.
   - Consequently, `pytest` currently collects **$0$ tests** from `test_stage4a_output_consistency.py`, shifting the live pytest total by $-6 + 5 = -1$ net test relative to V3-F1:
     $$115\text{ (V3-F1)} - 6\text{ (truncated Stage 4A file)} + 5\text{ (added V3-F1.1 file)} = \mathbf{114\text{ live pytest tests}}$$
2. **Secondary Documentation Error in `V3F1_TEST_RESULTS.md` Lines 29–46:**
   - Although the raw `pytest` terminal log in `V3F1_TEST_RESULTS.md` line 96 (`collected 115 items`) was genuine at that timestamp, the narrative bullet list in lines 29–46 manually misallocated per-file counts across 11 pre-existing test files while summing to `115`.
3. **Preservation in Backup Archive:**
   - The intact `10,465`-byte `tests/unit/test_stage4a_output_consistency.py` (SHA-256 `fce3cde63334c0a1011b9277623d8876a4b60fa12604fce652462d29b55d4122`, containing all 6 missing test functions) is preserved unmodified inside `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\scratch\RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip`. Per V3-F1.2 rules (*"Do not modify tests to make counts match"*), the `0`-byte file on disk was **not** modified during this close-out.

---

## 2. EXACT COMMANDS & LIVE EXECUTION MATRIX (V3-F1 vs. V3-F1.1 vs. CURRENT FULL SUITE)

| Suite Scope | Exact Command Executed | Collected | Passed | Failed | Skipped | Deselected |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **V3-F1 Dedicated Suite** | `python -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_v3f1_evaluation_workflow.py -v` | **6** | **6** | 0 | 0 | 0 |
| **V3-F1.1 Dedicated Suite** | `python -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_v3f1_1_forensic_reconciliation.py -v` | **5** | **5** | 0 | 0 | 0 |
| **Current Full `tests/` Suite (Live Disk State)** | `pytest D:\patent\RenalFibro_AI_v2\tests -q` | **114** | **114** | 0 | 0 | 0 |
| **Historical V3-F1 Full `tests/` Suite (`2026-11-19T15:08Z`)** | `pytest D:\patent\RenalFibro_AI_v2\tests -q` *(before `test_v3f1_1` added & before `test_stage4a` truncated)* | **115** | **115** | 0 | 0 | 0 |
| **Root WSI Calibration Shim Target** | `python -m pytest D:\patent\RenalFibro_AI_v2\WSI_CALIBRATION_TESTS.py -v` *(re-exported by `tests/regression/test_wsi_calibration.py`; 6 overlapping items)* | **6** *(overlap)* | **6** | 0 | 0 | 0 |
| **Legacy Prototype Suite (Separate)** | `python D:\patent\prototype\PROTO_TESTS.py` | **14** | **14** | 0 | 0 | 0 |
| **Scratch Diagnostic Suite (Separate)** | `python D:\patent\scratch\SCRATCH_TESTS.py` | **2** | **2** | 0 | 0 | 0 |
| **CURRENT LIVE UNIQUE TOTAL** | `tests/` (`114`) + `PROTO_TESTS.py` (`14`) + `SCRATCH_TESTS.py` (`2`) | **130** | **130** | **0** | **0** | **0** |
| **FULL 19-FILE UNIQUE TOTAL (If `test_stage4a` Restored)** | `tests/` (`114 + 6 = 120`) + `PROTO_TESTS.py` (`14`) + `SCRATCH_TESTS.py` (`2`) | **136** | — | — | — | — |

---

## 3. MODULE-BY-MODULE PYTEST COLLECTION RECONCILIATION (ALL 19 FILES IN `tests/`)

| # | Test File (`RenalFibro_AI_v2/tests/...`) | Authoritative Stage 4A / 5A / V3-F0 Count | V3-F1 Actual Collection (`2026-11-19`) | `V3F1_TEST_RESULTS.md` Narrative Bullet Claim | **Current Live Collection (`2026-11-20`)** | Forensic Explanation of Any Difference |
| :-: | :--- | :-: | :-: | :-: | :-: | :--- |
| 1 | `integration/test_pipeline_and_exports.py` | 3 | 3 | *1 (narrative typo)* | **3** | 3 functions (`full_calibrated`, `scratch_mode`, `synthetic_gated_trainer`); narrative bullet in `V3F1_TEST_RESULTS.md:45` miswrote `1/1`. |
| 2 | `integration/test_synthetic_wsi_annotation_benchmark.py` | 1 | 1 | 1 | **1** | Exact match across all runs. |
| 3 | `regression/test_legacy_parity_and_baseline_immutability.py` | 1 | 1 | *2 (narrative typo)* | **1** | 1 function (`test_frozen_baseline_checksum_and_architecture_parity`); narrative bullet in `V3F1_TEST_RESULTS.md:44` miswrote `2/2`. |
| 4 | `regression/test_wsi_calibration.py` | 6 | 6 | *4 (narrative typo)* | **6** | Re-exports 6 tests from `WSI_CALIBRATION_TESTS.py`; narrative bullet in `V3F1_TEST_RESULTS.md:43` miswrote `4/4`. |
| 5 | `unit/test_collagen_od_consistency.py` | 1 | 1 | *5 (narrative typo)* | **1** | 1 function (`test_collagen_od_standard_dynamic_range`); narrative bullet in `V3F1_TEST_RESULTS.md:35` miswrote `5/5`. |
| 6 | `unit/test_compartments_collagen_measurements.py` | 7 | 7 | *8 (narrative typo)* | **7** | 4 functions (1 parametrized ×4 = 7 items; `STAGE4A_TEST_RESULTS.md:39` & `V3F1_TEST_RESULTS.md:36` miswrote `8`, corrected in `08_TEST_AND_VALIDATION_AUDIT.md:33`). |
| 7 | `unit/test_dataset_registry_reports_uncertainty_molecular.py` | 3 | 3 | *10 (narrative typo)* | **3** | 3 functions; narrative bullet in `V3F1_TEST_RESULTS.md:39` miswrote `10/10`. |
| 8 | `unit/test_expert_validation_metrics.py` | 5 | 5 | *6 (narrative typo)* | **5** | 5 functions; narrative bullet in `V3F1_TEST_RESULTS.md:34` miswrote `6/6`. |
| 9 | `unit/test_ingestion_qc_and_tiling.py` | 11 | 11 | *9 (narrative typo)* | **11** | 5 functions (1 parametrized ×7 stains = 11 items); narrative bullet in `V3F1_TEST_RESULTS.md:38` miswrote `9/9`. |
| 10 | `unit/test_pathologist_annotation_io.py` | 3 | 3 | *7 (narrative typo)* | **3** | 3 functions; narrative bullet in `V3F1_TEST_RESULTS.md:37` miswrote `7/7`. |
| 11 | `unit/test_stage3d_edge_cases_and_coordinates.py` | 7 | 7 | *6 (narrative typo)* | **7** | 7 functions; narrative bullet in `V3F1_TEST_RESULTS.md:40` miswrote `6/6`. |
| 12 | `unit/test_stage3e_pilot_workflow_and_reliability.py` | 8 | 8 | *5 (narrative typo)* | **8** | 8 functions (`08_TEST_AND_VALIDATION_AUDIT.md:39`); narrative bullet in `V3F1_TEST_RESULTS.md:41` miswrote `5/5`. |
| 13 | `unit/test_stage3f_adversarial_security.py` | 8 | 8 | *4 (narrative typo)* | **8** | 8 functions; narrative bullet in `V3F1_TEST_RESULTS.md:42` miswrote `4/4`. |
| 14 | **`unit/test_stage4a_output_consistency.py`** | **6** | **6** | **6** | **0** | **Truncated to `0` bytes on disk at `2026-11-20T03:57:26Z`** (original `10,465` B file with 6 tests preserved in Stage 5A backup zip). |
| 15 | `unit/test_stage5a_stabilisation_and_calibration.py` | 26 | 26 | 26 | **26** | 21 functions (1 parametrized ×6 = 26 items). Exact match. |
| 16 | `unit/test_stage_v3f0_audit_corrections.py` | 3 | 3 | 3 | **3** | 3 functions. Exact match. |
| 17 | `unit/test_v3_integrated_platform.py` | 10 | 10 | 10 | **10** | 10 functions. Exact match. |
| 18 | `unit/test_v3f1_evaluation_workflow.py` | — *(added V3-F1)* | 6 | 6 | **6** | 6 functions added in Stage V3-F1. Exact match. |
| 19 | **`unit/test_v3f1_1_forensic_reconciliation.py`** | — *(added V3-F1.1)* | **0** *(not yet created)* | — | **5** | **5 functions added in Stage V3-F1.1** (`2026-11-19T15:16Z`). |
| — | **TOTAL PYTEST ITEMS IN `tests/`** | **109** *(at V3-F0)* | **115** | **115** | **114** | **$115 - 6\text{ (file #14)} + 5\text{ (file #19)} = 114$** |

---

## 4. EXACT TEST IDENTIFIERS PRESENT IN ONE RUN BUT ABSENT IN THE OTHER

### 4.1 Present in V3-F1 (`115`-item run), Absent in Current V3-F1.2 Live Run (`114`-item run) — **6 Test Identifiers**
All 6 belong to `tests/unit/test_stage4a_output_consistency.py` (currently `0` bytes on disk, `mtime = 2026-11-20T03:57:26.031025Z`; verified from `RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip`):
1. `tests/unit/test_stage4a_output_consistency.py::test_json_pdf_csv_measurement_availability_consistency`
2. `tests/unit/test_stage4a_output_consistency.py::test_missing_mpp_blocks_physical_area_but_preserves_pixel_fractions`
3. `tests/unit/test_stage4a_output_consistency.py::test_rejection_status_propagation`
4. `tests/unit/test_stage4a_output_consistency.py::test_empty_or_missing_compartment_output`
5. `tests/unit/test_stage4a_output_consistency.py::test_frozen_checkpoint_hashes_unmodified`
6. `tests/unit/test_stage4a_output_consistency.py::test_no_gene_expression_inference_from_images`

### 4.2 Present in Current V3-F1.2 Live Run (`114`-item run), Absent in V3-F1 (`115`-item run) — **5 Test Identifiers**
All 5 belong to `tests/unit/test_v3f1_1_forensic_reconciliation.py` (created during Stage V3-F1.1 after `V3F1_TEST_RESULTS.md` was recorded):
1. `tests/unit/test_v3f1_1_forensic_reconciliation.py::test_v3f1_1_deliverables_exist`
2. `tests/unit/test_v3f1_1_forensic_reconciliation.py::test_v3f1_1_rejection_decomposition_table_integrity`
3. `tests/unit/test_v3f1_1_forensic_reconciliation.py::test_v3f1_1_ood_mathematical_reconciliation`
4. `tests/unit/test_v3f1_1_forensic_reconciliation.py::test_v3f1_1_cohort_identity_categorization`
5. `tests/unit/test_v3f1_1_forensic_reconciliation.py::test_v3f1_1_frozen_checkpoints_immutability`

### 4.3 Separate Prototype and Scratch Test Identifiers (Unchanged Across All Runs: `14 + 2 = 16`)
- **`D:\patent\prototype\PROTO_TESTS.py` (`14` `unittest` cases — `14/14 PASSED`):**
  1. `PrototypeRegressionTests.test_five_phase_a_masks_and_saved_dice_match`
  2. `PrototypeRegressionTests.test_three_stage_fa_participant_effects_match`
  3. `PrototypeValidationTests.test_blank_and_low_tissue_images_are_refused_cleanly`
  4. `PrototypeValidationTests.test_compact_count_csv_is_read`
  5. `PrototypeValidationTests.test_grayscale_is_refused`
  6. `PrototypeValidationTests.test_hash_matches_and_wrong_hash_is_refused`
  7. `PrototypeValidationTests.test_missing_scale_is_refused`
  8. `PrototypeValidationTests.test_png_outputs_carry_all_five_warnings`
  9. `PrototypeValidationTests.test_required_warning_scan_allows_only_required_phrases`
  10. `PrototypeValidationTests.test_scale_outside_registered_range_is_refused`
  11. `PrototypeValidationTests.test_shuffled_spot_locations_reduce_synthetic_effect`
  12. `PrototypeValidationTests.test_spatial_block_interval_uses_fixed_resample_count`
  13. `PrototypeValidationTests.test_streamlit_interface_shows_warnings_and_acknowledgement`
  14. `PrototypeValidationTests.test_too_few_spots_and_mismatched_barcodes_are_refused`
- **`D:\patent\scratch\SCRATCH_TESTS.py` (`2` `unittest` cases — `2/2 PASSED`):**
  1. `ScratchVisualizationTests.test_1494x1215_rgba_mode_and_warnings`
  2. `ScratchVisualizationTests.test_strict_validation_files_and_weights_unmodified`
