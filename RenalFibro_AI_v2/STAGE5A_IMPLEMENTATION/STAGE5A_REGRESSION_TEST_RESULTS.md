# Stage 5A — Regression & Full Verification Test Results

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Execution Date (UTC):** `2026-11-19`  
**Python Environment:** `C:\Users\asus\python.exe` (Python `3.13.1`, pytest `9.0.2`, PyTorch `2.7.1+cu118`)

---

## 1. Summary Table Across All Required Test Suites

| Test Suite | Exact Command Executed | Collected | Passed | Failed | Runtime | Overlap Note |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| **New Stage 5A Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_stage5a_stabilisation_and_calibration.py -v` | 26 | **26** | 0 | 12.21 s | Included inside full `tests/` run below |
| **Full `RenalFibro_AI_v2/tests/` Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\ -q` | 96 | **96** | 0 | 46.84 s | Includes all 70 pre-existing tests (incl. 6 WSI calibration tests) + 26 new Stage 5A tests |
| **Root WSI Calibration Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\WSI_CALIBRATION_TESTS.py -v` | 6 | **6** | 0 | 25.95 s | Re-exported by `tests/regression/test_wsi_calibration.py` (6 overlap) |
| **Legacy Prototype Suite** | `C:\Users\asus\python.exe D:\patent\prototype\PROTO_TESTS.py` | 14 | **14** | 0 | 7.15 s | Independent (`D:\patent\prototype\`) |
| **Scratch Visualization Suite** | `C:\Users\asus\python.exe D:\patent\scratch\SCRATCH_TESTS.py` | 2 | **2** | 0 | 1.76 s | Independent (`D:\patent\scratch\`) |

### Exact Deduplicated Test Accounting

- **Unique tests in `RenalFibro_AI_v2/tests/`:** `96` (`70` pre-Stage-5A + `26` new Stage 5A tests)
- **Unique tests in `D:\patent\prototype\PROTO_TESTS.py`:** `14`
- **Unique tests in `D:\patent\scratch\SCRATCH_TESTS.py`:** `2`
- **Overlapping test re-executions:** `32` (`26` Stage 5A tests run standalone + inside `tests/`; `6` WSI calibration tests run standalone + via `tests/regression/test_wsi_calibration.py`)
- **Total Unique Tests Verified:** **`112` passed / `0` failed / `0` skipped** (up from `86` unique tests prior to Stage 5A).

---

## 2. Detailed Stage 5A Test Outcomes (`26 / 26 PASSED`)

1. `test_bug01_export_outputs_when_measurements_none` — **PASSED**
2. `test_bug02_tiled_scratch_mode_retains_pixel_fractions_and_blocks_mm2` — **PASSED**
3. `test_bug03_and_bug04_streaming_tiled_large_wsi_without_full_canvas_not_falsely_refused` — **PASSED**
4. `test_bug05_no_duplicate_evaluate_quality_control_and_streaming_qc_parity` — **PASSED**
5. `test_bug06_scn_and_bif_formats_registered` — **PASSED**
6. `test_bug07_medullary_tubules_excluded_from_eligible_cortex` — **PASSED**
7. `test_bug08_wsi_image_format_multipolygon_import` — **PASSED**
8. `test_bug09_rasterize_tile_and_selected_level_coordinates` — **PASSED**
9. `test_bug10_coordinates_get_type_hints_succeeds` — **PASSED**
10. `test_bug11_tie_aware_spearman_and_aligned_lin_ccc` — **PASSED**
11. `test_cal01_known_isotropic_pixel_spacing_independent_of_ai` — **PASSED**
12. `test_cal02_known_anisotropic_pixel_spacing` — **PASSED**
13. `test_cal03_missing_mpp_blocks_physical_area_without_default_substitution` — **PASSED**
14–19. `test_cal04_invalid_zero_negative_nan_mpp_rejected[0.0 / -0.5 / nan / inf / 1e-06 / 2000.0]` — **PASSED (6/6)**
20. `test_cal05_ome_xml_physical_size_extraction_and_unit_conversion` — **PASSED**
21. `test_cal06_stage_micrometer_external_calibration_and_uncertainty` — **PASSED**
22. `test_cal07_cross_pyramid_level_physical_area_invariance` — **PASSED**
23. `test_cal08_tile_boundaries_and_partial_edge_tiles` — **PASSED**
24. `test_cal09_preview_vs_streaming_tiled_measurement_agreement` — **PASSED**
25. `test_cal10_exact_unit_conversion_pixels_um2_mm2` — **PASSED**
26. `test_section6_full_provenance_in_json_csv_pdf` — **PASSED**

---

## 3. Legacy Baseline Parity Verification (`PROTO_TESTS.py`)

- All 5 frozen RENFAST Phase A verification masks matched bit-for-bit (`mask_bit_identical_to_phase_a_function = true`), preserving exact reference Dice scores (`0.9479`, `0.9320`, `0.9168`, `0.7403`, `0.9312`).
- All 3 Stage FA participant spatial-transcriptomics parity checks matched to `0.0` absolute difference (`27-10157`, `27-10201`, `27-10206`).
- `SCRATCH_TESTS.py` confirmed strict validation files and model weights remain unmodified (`2/2 OK`).
