# 04 — Feature A Readiness Audit: Physical Fibrosis Area ($\text{mm}^2$)

**Feature Scope:** Accurate, calibration-verified physical fibrosis area ($\mu\text{m}^2$ and $\text{mm}^2$) and physical collagen-associated stained area across standard images, pyramidal TIFFs, and whole-slide images (WSIs).  
**Overall Readiness:** **PARTIALLY READY (~85% software math & core pipeline; ~30% multi-scanner & external metrology validation).**

---

## 1. Capability Checklist (Verified Directly from Source Code)

| # | Requirement | Status in Current Code | Exact Source Verification | Gaps / Risks |
| :-: | :--- | :---: | :--- | :--- |
| 1 | **Native MPP extraction from SVS** | **Implemented & Verified on Real Files** | `src/ingestion/loader.py:225–235` reads `openslide.mpp-x` / `openslide.mpp-y` via OpenSlide `1.4.7`. Verified on 58 local Aperio `.svs` slides (`0.2527–0.2630 µm/px`). | Relies on OpenSlide header trust; no cross-check against scanner metadata anomalies. |
| 2 | **Native MPP extraction from NDPI** | **Code-Wired Only (Untested Locally)** | `.ndpi` in `WSI_EXTS` (`loader.py:19`); OpenSlide reads `openslide.mpp-x/y` for Hamamatsu NDPI. | **0 real `.ndpi` files exist locally**; Hamamatsu vendor-specific offset/z-stack quirks untested. |
| 3 | **Native MPP extraction from MRXS** | **Code-Wired Only (Untested Locally)** | `.mrxs` in `WSI_EXTS` (`loader.py:19`); OpenSlide supports 3DHISTECH MRXS. | **0 real `.mrxs` files locally**; MRXS requires accompanying data folder alongside `.mrxs` header (single-file Streamlit upload `streamlit_app.py:86` **will break** on MRXS!). |
| 4 | **Native MPP extraction from SCN** | **Partially Wired (Inconsistent)** | `.scn` in `loader.py:19` (`WSI_EXTS`), **omitted** from `config/quality_control.yaml:2-10` and `streamlit_app.py:53`. | **0 real `.scn` files locally**; Leica SCN multi-region ROI bounding-box offsets untested. |
| 5 | **Native MPP extraction from BIF** | **Partially Wired (Inconsistent)** | `.bif` in `loader.py:19` (`WSI_EXTS`), **omitted** from `config/quality_control.yaml:2-10` and `streamlit_app.py:53`. | **0 real `.bif` files locally**; Ventana BIF tile-overlap stitching behavior untested. |
| 6 | **TIFF calibration metadata** | **Implemented (Standard Tags Only)** | `loader.py:141–168` (`_extract_tiff_mpp`) parses `XResolution`, `YResolution`, `ResolutionUnit` (`2=inch -> 25400 µm`, `3=cm -> 10000 µm`). Pyramidal TIFFs also route through OpenSlide (`_is_multilevel_wsi`). | **Missing OME-TIFF `PhysicalSizeX` / `PhysicalSizeY` XML parser** and ImageJ/Keyence TIFF calibration tags; fails silently to `UNAVAILABLE` if `ResolutionUnit` is absent or `1` (`None`). |
| 7 | **External calibration using a stage micrometer** | **NOT IMPLEMENTED** | Only raw manual floats `user_mpp_x` / `user_mpp_y` exist in `SampleMetadata` (`loader.py:30–31`). | **No stage-micrometer calibration module**, no known-distance pixel-span calculator (`known_um / measured_px`), no calibration image SHA-256 linkage, no calibration expiry/instrument record, no repeat-measurement uncertainty estimate. |
| 8 | **Anisotropic MPP values** | **Implemented & Tested** | `loader.py:246–249` computes exact `ds_x = w/lw`, `ds_y = h/lh`, `preview_mpp_x = native_x * ds_x`, `preview_mpp_y = native_y * ds_y`; `tiling.py:74–101` scales X/Y independently; `engine.py:313` computes `pixel_area_um2 = mpp_x * mpp_y`. Verified by `WSI_CALIBRATION_TESTS.py`. | Clean and mathematically exact. |
| 9 | **Physical fibrosis area in $\mu\text{m}^2$** | **Partial (Per-Pixel Only)** | `QuantitativeMeasurementReport.pixel_area_um2` exists (`engine.py:71`), but `DenominatorMeasurement` (`engine.py:15–26`) stores **only `*_area_mm2`**, NOT explicit `fibrosis_area_um2`, `collagen_area_um2`, or `denominator_area_um2`. | Small biopsy ROIs (e.g., `<0.01 mm²`) lose precision at 4 decimal places in PDF (`:.4f` in `exporter.py:233`). Explicit $\mu\text{m}^2$ fields should be added. |
| 10 | **Physical fibrosis area in $\text{mm}^2$** | **Implemented & Verified** | `engine.py:98–101` (`_px_to_mm2`: `pixels * pixel_area_um2 / 1_000_000.0`). Strictly `None` / `UNAVAILABLE` when `calibration_verified=False` or MPP missing. | Correct unit conversion ($1\text{ mm}^2 = 10^6\text{ }\mu\text{m}^2$). |
| 11 | **Physical collagen-associated stained area** | **Implemented** | `DenominatorMeasurement.collagen_area_mm2` (`engine.py:24, 230, 421`) uses the same verified `pixel_area_um2`. | Correct mathematically; biological validity remains unverified against pathologist collagen masks. |
| 12 | **Calibration uncertainty & rejection** | **Partial (Binary Gate Only)** | `qc_engine.py:153–179` checks missing MPP (`UNAVAILABLE`) and scale-factor range `[0.5, 1.5]` relative to `4.1 µm/px` (`OUT_OF_SCALE_RANGE`); `reliability.py:194–222` recommends rejection if calibration unverified. | **No calibration uncertainty propagation** ($\pm \delta\text{Area}$ from MPP tolerance, micrometer reading error, or LANCZOS integer-rounding drift); does not distinguish nominal objective magnification from measured optical calibration (correctly never derives MPP from `openslide.objective-power` alone — good!). |

---

## 2. Unit Conversion, Double-Rescaling & Preview-Dimension Audit

1. **Double-Rescaling Guard (`src/preprocessing/tiling.py:28–56`):**
   - `verify_no_double_rescaling()` enforces `|array_mpp - native_mpp * level_downsample| <= 2%` in both `qc_engine.py:125` and `pipeline.py:154, 500`.
   - `IngestedImage` cleanly separates `native_mpp_x/y`, `selected_level`, `level_downsample_x/y`, `preview_mpp_x/y`, `width/height` (level-0), and `preview_width/height` (selected level).
   - `predict_probability_map()` (`baseline_loader.py:135–156`) rescales from the **actual array MPP** (not level-0 native MPP) in a single LANCZOS pass, computes post-rounding `rescaled_mpp_x/y`, and maps predictions back to the preview grid before `engine.py` multiplies by `preview_mpp_x * preview_mpp_y`. **Zero double-rescaling defect found.**
2. **Unit Conversion Check (`src/measurement/engine.py:98–101`):**
   - `pixel_area_um2 = float(mpp_x) * float(mpp_y)`
   - `area_mm2 = float(pixels) * float(pixel_area_um2) / 1_000_000.0`
   - Confirmed exact: $1\text{ mm} = 1{,}000\text{ }\mu\text{m} \implies 1\text{ mm}^2 = 1{,}000{,}000\text{ }\mu\text{m}^2$.
3. **Nominal Magnification Safety:**
   - `loader.py:233` reads `openslide.objective-power` purely as informational metadata (`magnification_detected`) and **never** uses nominal magnification to fabricate MPP. Verified safe.

---

## 3. Defects Blocking Full Feature A Readiness

1. **Tiled WSI Scratch-Mode Drop (`src/application/pipeline.py:296`):** `_run_wsi_tiled_branch()` still has `if mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}:` instead of `if mode != ValidationMode.REFUSED:`, causing uncalibrated tiled WSIs in `SCRATCH_VISUALIZATION` to return `measurements=None` (and subsequently crash `exporter.py:355` with `NameError: ValueProvenance`).
2. **Tiled WSI RAM Materialization (`src/application/pipeline.py:139`):** `tiles = list(iter_wsi_tile_records(...))` loads every tile's RGB array into RAM simultaneously before running QC and inference. On a 40× Aperio kidney biopsy (`195,312 × 65,821` px at level 0, or large level 1), this will exhaust the host's `15.82 GB` RAM.
3. **Large Tiled WSI False `REFUSED` (`src/application/pipeline.py:189, 319`):** When `lw * lh > max_canvas_pixels` (`16M` px), `fib_prob_canvas` is `None`, causing `assess_prediction_reliability()` to falsely return `ReliabilityTier.REFUSED` even after successful tiled quantification.
4. **No Stage-Micrometer Calibration Workflow:** Essential for microscope camera exports (PNG/JPEG/TIFF without calibrated headers) where users must establish traceable `µm/px` from a calibrated stage micrometer image rather than typing unverified floats.
5. **No OME-TIFF `PhysicalSizeX/Y` Extraction:** Local KPMP segmentation packages (`*.ome.tiff`) store physical spacing in OME-XML rather than classic TIFF `XResolution` tags.

---

## 4. Feature A Verdict

**Feature A requires NO model training to reach 100% engineering readiness.** All mathematical area conversions, anisotropic spacing formulas, and double-rescale guards are already solid. Completing Feature A requires fixing the 3 tiled-WSI/exporter bugs above, refactoring `_run_wsi_tiled_branch` to true streaming, adding OME-XML & stage-micrometer calibration support with propagated $\pm$ calibration uncertainty and explicit $\mu\text{m}^2$ outputs, and verifying real NDPI/MRXS/SCN/BIF slides once available. *(Note: engineering calibration accuracy of $\text{mm}^2$ is distinct from biological accuracy of the fibrosis mask itself.)*
