# Stage 5A — Confirmed Defect Fix Report

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Companion Defect Register:** [`STAGE5A_DEFECT_REGISTER.csv`](file:///D:/patent/RenalFibro_AI_v2/STAGE5A_IMPLEMENTATION/STAGE5A_DEFECT_REGISTER.csv)

All **11 confirmed, pre-fix reproduced defects** (`BUG-01` through `BUG-11`) were corrected with minimal, backward-compatible modifications and locked by dedicated unit/integration regression tests in [`tests/unit/test_stage5a_stabilisation_and_calibration.py`](file:///D:/patent/RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py).

---

## Summary of Fixes

### BUG-01 (High) — Missing `ValueProvenance` import in `src/reporting/exporter.py`
- **Root Cause:** Line 355 of `src/reporting/exporter.py` referenced `ValueProvenance.UNAVAILABLE.value` when exporting a refused run (`measurements=None`), but `ValueProvenance` was not imported from `provenance`.
- **Fix:** Imported `ValueProvenance` in `src/reporting/exporter.py`, verified fallback row writes the complete column schema cleanly, and preserved all 12 legacy CSV column names while appending Stage 5A calibration/area/provenance columns. Also added an explicit red caution/rejection banner in `generate_pdf_report()`.
- **Regression Test:** `test_bug01_export_outputs_when_measurements_none` — **PASSED**.

### BUG-02 (High) — Tiled WSI `SCRATCH_VISUALIZATION` dropped all measurements
- **Root Cause:** `_run_wsi_tiled_branch()` in `src/application/pipeline.py` previously gated `aggregate_tiled_measurements()` behind `mode in {STRICT, EXPLORATORY}`, causing tiled scratch runs to return `measurements=None` even though preview mode retained dimensionless pixel fractions with `SCRATCH_UNCALIBRATED` provenance.
- **Fix:** Updated `_run_wsi_tiled_branch()` to compute `aggregate_tiled_measurements()` whenever `mode != ValidationMode.REFUSED`, setting `calibration_verified=False` and `SCRATCH_UNCALIBRATED` provenance in `SCRATCH_VISUALIZATION` so physical $\text{mm}^2/\mu\text{m}^2$ areas remain strictly `None` while dimensionless pixel fractions are consistently reported.
- **Regression Test:** `test_bug02_tiled_scratch_mode_retains_pixel_fractions_and_blocks_mm2` — **PASSED**.

### BUG-03 (High) — Tiled WSI pipeline materialized all tiles into RAM via `list(...)`
- **Root Cause:** `_run_wsi_tiled_branch()` executed `tiles = list(iter_wsi_tile_records(...))`, holding every decoded RGB tile in memory simultaneously ($O(N_{\text{tiles}})$ RAM).
- **Fix:** Replaced eager list materialization with a two-pass $O(1)$-tile generator streaming pipeline (`_tile_stream()`), backed by streaming `TiledQcAccumulator` in Pass 1 and per-tile inference, collagen OD, entropy, and pixel-count accumulation in Pass 2.
- **Regression Test:** `test_bug03_and_bug04_streaming_tiled_large_wsi_without_full_canvas_not_falsely_refused` + `STAGE5A_MEMORY_BENCHMARK.md` — **PASSED**.

### BUG-04 (High) — Large tiled WSI without full probability canvas triggered false `REFUSED`
- **Root Cause:** When `lw * lh > max_canvas_pixels`, `_run_wsi_tiled_branch()` omitted `fib_prob_canvas` (`None`), and `assess_prediction_reliability()` treated `probability_map is None` as `"No fibrosis probability map was produced."`, returning `ReliabilityTier.REFUSED` even when U-Net inference succeeded on every tile.
- **Fix:** Added `mean_entropy_override: float | None = None` and `probability_produced: bool | None = None` to `assess_prediction_reliability()` in `src/uncertainty/reliability.py`. In streaming mode, `_run_wsi_tiled_branch()` accumulates exact per-pixel binary Shannon entropy across all tiles and passes `mean_entropy_override` and `probability_produced=run_unet`.
- **Regression Test:** `test_bug03_and_bug04_streaming_tiled_large_wsi_without_full_canvas_not_falsely_refused` — **PASSED**.

### BUG-05 (Medium) — Duplicate shadowed `evaluate_quality_control` definition
- **Root Cause:** `src/quality_control/qc_engine.py` defined `def evaluate_quality_control` twice (line 84 shadowed by line 273).
- **Fix:** Removed the dead duplicate stub, added streaming `TiledQcAccumulator`, and refactored `evaluate_tiled_quality_control()` to wrap `TiledQcAccumulator` so list-based and streaming QC produce identical scores.
- **Regression Test:** `test_bug05_no_duplicate_evaluate_quality_control_and_streaming_qc_parity` — **PASSED**.

### BUG-06 (Medium) — `.scn` and `.bif` WSI formats missing from config & Streamlit UI
- **Root Cause:** `src/ingestion/loader.py` declared `.scn` and `.bif` in `WSI_EXTS`, but `config/quality_control.yaml` (`allowed_extensions`) and `src/application/streamlit_app.py` (`file_uploader`) omitted them.
- **Fix:** Added `.scn` and `.bif` to `config/quality_control.yaml` and `"scn"`, `"bif"` to `src/application/streamlit_app.py`. *(Note: real Leica SCN and Ventana BIF scanner slides are not yet present in this workspace and remain unverified on real scanner hardware.)*
- **Regression Test:** `test_bug06_scn_and_bif_formats_registered` — **PASSED**.

### BUG-07 (High) — Medullary tubules and vessels conflated into `eligible_cortex`
- **Root Cause:** `_derive_eligibility_from_class_map()` in `src/tissue_segmentation/compartments.py` previously defined `eligible_cortex = (class_map == 1) | (class_map == 3) | (class_map == 4) | (class_map == 5)`, unconditionally absorbing medullary tubules (`4`) and medullary vessels (`5`) into the cortical denominator.
- **Fix:** Added optional explicit `macro_zone_map` / `reference_macro_zone_mask` support plus connected-component cortex/medulla adjacency gating (`cv2.connectedComponents` + 1-pixel morphological dilation) so tubules/vessels residing inside medulla are excluded from `eligible_cortex`.
- **Regression Test:** `test_bug07_medullary_tubules_excluded_from_eligible_cortex` — **PASSED**.

### BUG-08 (High) — `wsi_format.py` `MULTIPOLYGON` import raised `TypeError`
- **Root Cause:** `import_from_wsi_image_format()` in `src/annotation/wsi_format.py` assumed 3D polygon nesting `[[(x, y), ...]]` for all geometries, crashing with `TypeError: float() argument must be a string or a real number, not 'list'` on 4D `MULTIPOLYGON` payloads.
- **Fix:** Branched coordinate deserialization by `AnnotationGeometryType` (`MULTIPOLYGON` parses 4D `[[[(x, y), ...]]]`; `POLYGON` parses 3D `[[(x, y), ...]]`).
- **Regression Test:** `test_bug08_wsi_image_format_multipolygon_import` — **PASSED**.

### BUG-09 (High) — `rasterize_annotations_to_mask` ignored `CoordinateSpace`
- **Root Cause:** `src/annotation/io.py` directly scaled raw polygon coordinates as if they were always in `CoordinateSpace.LEVEL_0`, causing `CoordinateSpace.TILE` and `CoordinateSpace.SELECTED_LEVEL` annotations to be rendered at wrong coordinates.
- **Fix:** Added explicit `_to_level0(px, py)` translation using `ann.tile_origin_xy` and `selected_level_mpp / native_mpp` downsample ratios before projecting Level-0 coordinates into target raster space.
- **Regression Test:** `test_bug09_rasterize_tile_and_selected_level_coordinates` — **PASSED**.

### BUG-10 (Low) — Missing `Optional` import in `src/annotation/coordinates.py`
- **Root Cause:** `tile_to_slide_level0` annotated `Optional[float]` under `from __future__ import annotations`, which hid the missing `Optional` import until `typing.get_type_hints()` was invoked.
- **Fix:** Added `Optional` to `from typing import List, Optional, Sequence, Tuple` in `src/annotation/coordinates.py`.
- **Regression Test:** `test_bug10_coordinates_get_type_hints_succeeds` — **PASSED**.

### BUG-11 (Medium) — Tie-unaware Spearman and `ddof` Lin's CCC mismatch
- **Root Cause:** `src/validation/comparison.py` computed Spearman ranks via double `np.argsort` (assigning arbitrary distinct ranks to ties, inflating `0.9487` to `1.0`) and computed Lin's CCC with `ddof=1` while `src/measurement/engine.py` used population variance `ddof=0`.
- **Fix:** Implemented tie-aware `_average_ranks()` for Spearman correlation and standardized `compute_lin_ccc()` to `ddof=0` matching `src/measurement/engine.py`.
- **Regression Test:** `test_bug11_tie_aware_spearman_and_aligned_lin_ccc` — **PASSED**.
