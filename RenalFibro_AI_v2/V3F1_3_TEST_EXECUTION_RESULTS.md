# RENALFIBRO-AI V3-F1.3 — FULL REGRESSION TEST EXECUTION RESULTS

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Document ID:** `V3F1_3_TEST_EXECUTION_RESULTS.md`  
**Execution Timestamp:** `2026-11-20T05:56:19Z` (`11:26:19+05:30`)  
**Overall Result:** **`136 / 136 PASSED` (100% Pass Rate, 0 Failures, 0 Errors, 0 Regressions)**  
**Integrity Status:** `VERIFIED_ENGINEERING`

---

## 1. EXECUTIVE TEST SUITE SUMMARY

Following the controlled restoration of `tests/unit/test_stage4a_output_consistency.py`, the entire test harness was executed across all three test tiers:

| Test Tier / Target | Command Executed | Collected | Passed | Failed | Errors | Wall Time |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Full `tests/` Pytest Suite** | `python -m pytest tests -v` | **120** | **120** | 0 | 0 | 111.01 s |
| **Legacy Prototype Suite** | `python D:\patent\prototype\PROTO_TESTS.py` | **14** | **14** | 0 | 0 | 11.64 s |
| **Scratch Diagnostic Suite** | `python D:\patent\scratch\SCRATCH_TESTS.py` | **2** | **2** | 0 | 0 | 2.42 s |
| **TOTAL UNIFIED TEST HARNESS** | — | **136** | **136** | **0** | **0** | **125.07 s** |

---

## 2. DETAILED PYTEST BREAKDOWN (ALL 19 MODULES IN `tests/`)

Every test module in `tests/` collected and passed without errors:

| # | Test Module Path | Category | Collected | Passed | Status |
| :-: | :--- | :--- | ---: | ---: | :---: |
| 1 | `tests/integration/test_pipeline_and_exports.py` | Integration | 3 | 3 | PASSED |
| 2 | `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | Integration | 1 | 1 | PASSED |
| 3 | `tests/regression/test_legacy_parity_and_baseline_immutability.py` | Regression | 1 | 1 | PASSED |
| 4 | `tests/regression/test_wsi_calibration.py` | Regression | 6 | 6 | PASSED |
| 5 | `tests/unit/test_collagen_od_consistency.py` | Unit | 1 | 1 | PASSED |
| 6 | `tests/unit/test_compartments_collagen_measurements.py` | Unit | 7 | 7 | PASSED |
| 7 | `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | Unit | 3 | 3 | PASSED |
| 8 | `tests/unit/test_expert_validation_metrics.py` | Unit | 5 | 5 | PASSED |
| 9 | `tests/unit/test_ingestion_qc_and_tiling.py` | Unit | 11 | 11 | PASSED |
| 10 | `tests/unit/test_pathologist_annotation_io.py` | Unit | 3 | 3 | PASSED |
| 11 | `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | Unit | 7 | 7 | PASSED |
| 12 | `tests/unit/test_stage3e_pilot_workflow_and_reliability.py` | Unit | 8 | 8 | PASSED |
| 13 | `tests/unit/test_stage3f_adversarial_security.py` | Unit | 8 | 8 | PASSED |
| 14 | **`tests/unit/test_stage4a_output_consistency.py` (Restored)** | **Unit** | **6** | **6** | **PASSED** |
| 15 | `tests/unit/test_stage5a_stabilisation_and_calibration.py` | Unit | 26 | 26 | PASSED |
| 16 | `tests/unit/test_stage_v3f0_audit_corrections.py` | Unit | 3 | 3 | PASSED |
| 17 | `tests/unit/test_v3_integrated_platform.py` | Unit | 10 | 10 | PASSED |
| 18 | `tests/unit/test_v3f1_evaluation_workflow.py` | Unit | 6 | 6 | PASSED |
| 19 | `tests/unit/test_v3f1_1_forensic_reconciliation.py` | Unit | 5 | 5 | PASSED |
| — | **TOTAL IN `tests/`** | — | **120** | **120** | **PASSED** |

---

## 3. SEPARATE PROTOTYPE SUITE BREAKDOWN (`PROTO_TESTS.py`)

Execution of `D:\patent\prototype\PROTO_TESTS.py` passed all 14 `unittest` test cases in 11.643s:
1. `test_five_phase_a_masks_and_saved_dice_match`: PASSED
2. `test_three_stage_fa_participant_effects_match`: PASSED (parity verified: participant differences = 0.0)
3. `test_blank_and_low_tissue_images_are_refused_cleanly`: PASSED
4. `test_compact_count_csv_is_read`: PASSED
5. `test_grayscale_is_refused`: PASSED
6. `test_hash_matches_and_wrong_hash_is_refused`: PASSED
7. `test_missing_scale_is_refused`: PASSED
8. `test_png_outputs_carry_all_five_warnings`: PASSED (all mandatory clinical non-claim warnings present)
9. `test_required_warning_scan_allows_only_required_phrases`: PASSED
10. `test_scale_outside_registered_range_is_refused`: PASSED
11. `test_shuffled_spot_locations_reduce_synthetic_effect`: PASSED
12. `test_spatial_block_interval_uses_fixed_resample_count`: PASSED
13. `test_streamlit_interface_shows_warnings_and_acknowledgement`: PASSED
14. `test_too_few_spots_and_mismatched_barcodes_are_refused`: PASSED

---

## 4. SCRATCH DIAGNOSTIC SUITE BREAKDOWN (`SCRATCH_TESTS.py`)

Execution of `D:\patent\scratch\SCRATCH_TESTS.py` passed both tests in 2.416s:
1. `test_1494x1215_rgba_mode_and_warnings`: PASSED
2. `test_strict_validation_files_and_weights_unmodified`: PASSED

---

## 5. HISTORICAL VS. CURRENT TEST RECONCILIATION

The test count trajectory across development stages is now fully reconciled:

$$\begin{aligned}
\text{Stage V3-F1 Collection:} &\quad 115\ \text{pytest} + 14\ \text{proto} + 2\ \text{scratch} = 131\ \text{total} \\
\text{Stage V3-F1.1 Added:} &\quad +5\ \text{tests in}\ \texttt{test\_v3f1\_1\_forensic\_reconciliation.py} \\
\text{Truncation Incident:} &\quad -6\ \text{tests in}\ \texttt{test\_stage4a\_output\_consistency.py}\ (0\ \text{bytes}) \implies 114\ \text{pytest} \\
\text{V3-F1.3 Controlled Restoration:} &\quad +6\ \text{tests recovered} \implies \mathbf{120\ \text{pytest} + 14\ \text{proto} + 2\ \text{scratch} = 136\ \text{total}}
\end{aligned}$$

Every single test in the repository is green and verified.
