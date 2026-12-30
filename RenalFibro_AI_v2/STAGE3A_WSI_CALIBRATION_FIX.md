# RenalFibro-AI v2 — Stage 3A: WSI Calibration and Engineering Correction Report

**Project Directory:** `D:\patent\RenalFibro_AI_v2\`  
**Date:** 2026-11-19  
**Defect Addressed:** Critical WSI preview vs. native level-0 MPP mismatch identified in [STAGE2_SCIENTIFIC_READINESS_AUDIT.md](file:///D:/patent/STAGE2_SCIENTIFIC_READINESS_AUDIT.md).  
**Resolution Status:** **ENGINEERING DEFECT RESOLVED & VERIFIED ON SYNTHETIC MULTI-LEVEL WSI PYRAMIDS** (`31/31` `tests/` + `6/6` `WSI_CALIBRATION_TESTS.py` + `14/14` legacy `PROTO_TESTS.py` passing). *(Clinical & biological validation on real biopsies remains gated by external data permissions & pathologist ground truth.)*

---

## 1. Root Cause Analysis of the Original WSI Defect

Prior to Stage 3A, inspecting the original data flow revealed three compounding flaws when handling multi-resolution whole-slide images (`.svs`, `.ndpi`, `.mrxs`, pyramidal `.tif`):

1. **Level-0 vs. Preview MPP Conflation (`src/ingestion/loader.py`):**
   - `_select_wsi_level()` extracted a downsampled pyramid preview array (`rgb_preview`, typically at `~4.04 µm/px`, `~16×` downsample for 40× slides).
   - However, `IngestedImage` assigned native level-0 `header_x, header_y` (`0.2527 µm/px`) directly to `ingested.mpp_x, ingested.mpp_y`, without recording `native_mpp`, `selected_level`, `level_downsample`, or `preview_mpp`.
2. **Unsafe WSI Calibration Exemption (`src/quality_control/qc_engine.py` L154):**
   - The original check `if not (min_sf <= sfx <= max_sf and min_sf <= sfy <= max_sf) and not ingested.is_wsi:` suppressed `OUT_OF_SCALE_RANGE` errors for WSIs, masking the fact that `0.2527 / 4.1 = 0.0616×` was level-0 spacing applied to a level-2 array.
3. **Double Downsampling & Area Distortion (`pipeline.py` -> `baseline_loader.py` & `measurement/engine.py`):**
   - `pipeline.py` forwarded `qc.mpp_x` (level-0 `0.2527`) into both `predict_probability_map` (which rescaled an already `~4.04 µm/px` preview a **second time** by `~0.0616×` to `~66 µm/px`) and `compute_quantitative_measurements` (which multiplied preview pixel counts by `0.2527²` instead of `4.04²`, underestimating `mm²` area by `downsample² ≈ 256×`).
   - Additionally, `iter_wsi_tiles` ignored anisotropic `openslide.mpp-y`, lacked level-0 coordinate provenance, and was never connected to `pipeline.py`.

---

## 2. Traced End-to-End Resolution & Coordinate Architecture

Every stage from file ingestion through area quantification now tracks and preserves exact image-array spacing explicitly:

| Stage | Input Array / Source | Explicit Resolution Fields Recorded | Transformation / Guard Applied |
|---|---|---|---|
| **1. Ingestion (`loader.py`)** | `.svs` / `.ndpi` / `.mrxs` / pyramidal `.tif` / standard RGB | `width, height` (native L0); `preview_width, preview_height`; `native_mpp_x, native_mpp_y` (L0); `selected_level`; `level_downsample`, `level_downsample_x = w0 / lw`, `level_downsample_y = h0 / lh`; **`preview_mpp_x/y = mpp_x/y = native_mpp * ds_x/y`**. | Detects pyramidal TIFFs (`level_count > 1`) via OpenSlide; supports explicit `wsi_level` selection; prevents OOM preview loads exceeding `max_preview_pixels`. |
| **2. Tiled Extraction (`loader.py` & `tiling.py`)** | `iter_wsi_tile_records()` yielding `WsiTile` objects | `tile_index`, `selected_level`, `level_downsample`, `level_downsample_x/y`, `level_x, level_y, tile_w, tile_h`, `level0_x, level0_y, level0_w, level0_h`, `native_mpp_x/y`, **`tile_mpp_x/y = native_mpp * ds_x/y`**. | Anisotropic Y-axis OpenSlide MPP honoured; `verify_no_double_rescaling` enforces `abs(array_mpp - native_mpp * ds) <= 2%`. |
| **3. Quality Control (`qc_engine.py`)** | `evaluate_quality_control` (preview) & `evaluate_tiled_quality_control` (WSI tiles) | `mpp_x, mpp_y` (= actual analysed array MPP), `native_mpp_x/y`, `analysed_level`, `level_downsample_x/y`, `mpp_scope` (`native_single_level` \| `preview_array` \| `tiled_pyramid_level`). | Removed silent `and not ingested.is_wsi` exemption; `[0.5, 1.5]` scale bounds evaluated honestly on analysed array MPP unless `allow_wsi_level_rescaling=True`. |
| **4. Inference (`baseline_loader.py`)** | Preview array or each `WsiTile.rgb_tile` | `source_array_mpp_x/y`, `target_mpp` (`4.1`), `rescaled_mpp_x/y` (`compute_rescaled_effective_mpp`), `did_rescale`. | Skips rescaling (`did_rescale=False`) when `array_mpp` already matches `4.1 µm/px` (`<= 1e-4`); otherwise executes single-pass anisotropic `LANCZOS` rescale to `4.1 µm/px`, tiles at `512 × 512` (`pad_value=255`), and bilinearly maps probabilities back to the analysed array grid (`threshold = 0.5`). |
| **5. Measurement (`measurement/engine.py`)** | Analysed preview grid OR streamed `WsiTile` sums (`aggregate_tiled_measurements`) | `mpp_x, mpp_y` (= actual array/tile MPP), `pixel_area_um2 = mpp_x * mpp_y`, `native_mpp_x/y`, `selected_level`, `level_downsample_x/y`, `mpp_scope`. | Multiplies pixel counts strictly by the pixel area (`µm² / 1e6 -> mm²`) of the exact array/tile grid from which masks were counted; keeps `eligible_cortex` & `eligible_interstitium` strictly `UNAVAILABLE` without Module B weights. |
| **6. Provenance Output (`pipeline.py` & `exporter.py`)** | `payload["resolution_metadata"]` & PDF Section B/C | Native vs. preview dimensions & MPPs, processing mode (`standard_image` / `preview` / `tiled`), plus `tile_manifest` in tiled mode. | Permanently records resolution trace alongside disclaimer banners and local SQLite ledger records. |

---

## 3. Files Modified & Created in Stage 3A

- Modified (isolated inside `D:\patent\RenalFibro_AI_v2\`):
  - [src/ingestion/__init__.py](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/__init__.py)
  - [src/ingestion/loader.py](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py)
  - [src/preprocessing/__init__.py](file:///D:/patent/RenalFibro_AI_v2/src/preprocessing/__init__.py)
  - [src/preprocessing/tiling.py](file:///D:/patent/RenalFibro_AI_v2/src/preprocessing/tiling.py)
  - [src/quality_control/__init__.py](file:///D:/patent/RenalFibro_AI_v2/src/quality_control/__init__.py)
  - [src/quality_control/qc_engine.py](file:///D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py)
  - [src/fibrosis_segmentation/baseline_loader.py](file:///D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py)
  - [src/measurement/__init__.py](file:///D:/patent/RenalFibro_AI_v2/src/measurement/__init__.py)
  - [src/measurement/engine.py](file:///D:/patent/RenalFibro_AI_v2/src/measurement/engine.py)
  - [src/application/pipeline.py](file:///D:/patent/RenalFibro_AI_v2/src/application/pipeline.py)
  - [src/reporting/exporter.py](file:///D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py)
  - [src/application/streamlit_app.py](file:///D:/patent/RenalFibro_AI_v2/src/application/streamlit_app.py)
- Created:
  - [WSI_CALIBRATION_TESTS.py](file:///D:/patent/RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py)
  - [tests/regression/test_wsi_calibration.py](file:///D:/patent/RenalFibro_AI_v2/tests/regression/test_wsi_calibration.py)
  - [STAGE3A_WSI_CALIBRATION_FIX.md](file:///D:/patent/RenalFibro_AI_v2/STAGE3A_WSI_CALIBRATION_FIX.md)
  - [WSI_CALIBRATION_REGRESSION_RESULTS.md](file:///D:/patent/RenalFibro_AI_v2/WSI_CALIBRATION_REGRESSION_RESULTS.md)

---

## 4. Preservation of Frozen Safety Boundaries
- No models were retrained.
- Frozen `checkpoint_best.pt` (SHA-256 `674b0045...`), `PHASEC_UNET_seed_20261122/23`, and `threshold = 0.5` remain bit-for-bit unchanged.
- Established strict `[0.5, 1.5]` calibration bounds, `0.20` minimum tissue bounds, `UNAVAILABLE` compartment gating, and `D:\patent\prototype\` legacy scripts remain intact.
- Zero real KPMP/RENFAST files with unresolved commercial/research permissions were processed in Stage 3A tests.
