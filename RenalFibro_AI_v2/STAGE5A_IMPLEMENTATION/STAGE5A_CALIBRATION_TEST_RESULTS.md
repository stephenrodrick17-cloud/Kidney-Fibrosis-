# Stage 5A — Controlled Physical Calibration Test Results

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Test File:** [`tests/unit/test_stage5a_stabilisation_and_calibration.py`](file:///D:/patent/RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py)  
**Companion WSI Calibration Suite:** [`WSI_CALIBRATION_TESTS.py`](file:///D:/patent/RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py)  
**Execution Command:**
```powershell
C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_stage5a_stabilisation_and_calibration.py -v
```

---

## 1. Controlled Calibration Verification Matrix (All 10 Required Cases)

| Test # | Controlled Calibration Requirement | Pytest Case Name | Verified Input / Expected Result | Outcome |
| :---: | :--- | :--- | :--- | :---: |
| **1** | Known isotropic pixel spacing (independent of AI model) | `test_cal01_known_isotropic_pixel_spacing_independent_of_ai` | `200×200` image, deterministic `100×100` (`10,000 px`) mask at `0.5 × 0.5 µm/px` → `fibrosis_area_um2 = 2,500.0`, `fibrosis_area_mm2 = 0.0025`, `whole = 0.01 mm²` | **PASSED** |
| **2** | Known anisotropic pixel spacing | `test_cal02_known_anisotropic_pixel_spacing` | `mpp_x=0.50`, `mpp_y=1.25` (`pixel_area_um2=0.625`), `8,000 px` → `5,000.0 µm²` / `0.005 mm²` | **PASSED** |
| **3** | Missing MPP metadata | `test_cal03_missing_mpp_blocks_physical_area_without_default_substitution` | Uncalibrated PNG (`allow_scratch_mode=True`) → `mpp_x=None`, `mpp_y=None`, `calibration_status='UNAVAILABLE'`, all `*_mm2` & `*_um2 = None`; pixel `%` preserved as `SCRATCH_UNCALIBRATED` | **PASSED** |
| **4** | Invalid / zero / negative / NaN / Inf / out-of-bounds MPP (6 parametrized cases) | `test_cal04_invalid_zero_negative_nan_mpp_rejected[...]` | `(0.0, 0.5)`, `(-0.5, 0.5)`, `(NaN, 0.5)`, `(Inf, 0.5)`, `(1e-6, 0.5)`, `(2000.0, 0.5)` → all rejected (`mpp_source='UNAVAILABLE'`, `mpp_x=None`, `calibration_invalid_reason` populated; zero default substitution) | **PASSED (6/6)** |
| **5** | OME-XML `PhysicalSizeX` / `PhysicalSizeY` extraction & unit conversion | `test_cal05_ome_xml_physical_size_extraction_and_unit_conversion` | `nm` (`500×1000 nm → 0.5×1.0 µm/px`), `mm` (`0.00025 mm → 0.25 µm/px`), synthetic OME-TIFF (`0.45×0.90 µm/px`, `mpp_source='header_ome_xml'`) | **PASSED** |
| **6** | Stage-micrometer external calibration & uncertainty propagation | `test_cal06_stage_micrometer_external_calibration_and_uncertainty` | Anisotropic micrometer (`0.50×0.80 µm/px`, `rel_u = hypot(0.01, 0.016)`) exact `± unc_mm2` match + full end-to-end uncalibrated PNG pipeline calibrated via 4× stage micrometer (`calibration_source='stage_micrometer'`, `calibration_id='MICROMETER-2026-01'`) | **PASSED** |
| **7** | Cross-pyramid-level physical area invariance | `test_cal07_cross_pyramid_level_physical_area_invariance` | Synthetic 2-level pyramidal TIFF: Level 0 (`512×512 @ 0.5 µm/px`) vs Level 1 (`256×256 @ 1.0 µm/px`) both yield exact `0.065536 mm²` whole area and consistent `fibrosis_area_mm2` | **PASSED** |
| **8** | Tile boundaries and partial edge tiles | `test_cal08_tile_boundaries_and_partial_edge_tiles` | Non-multiple `600×530` WSI with `tile_size=256` (`9` tiles including `88 px` right edge & `18 px` bottom edge) → exact `318,000` pixels and exact `0.0795 mm²` (zero overlap / zero dropped pixels) | **PASSED** |
| **9** | Preview vs streaming tiled measurement agreement | `test_cal09_preview_vs_streaming_tiled_measurement_agreement` | `512×512` calibrated 2-level WSI: identical `whole_image` pixels & `area_mm2` (`abs=1e-9`) and consistent `eligible_tissue` `area_mm2` (`rel < 5%`) | **PASSED** |
| **10** | Unit conversion precision (`pixels → µm² → mm²`) | `test_cal10_exact_unit_conversion_pixels_um2_mm2` | Verified across 4 isotropic/anisotropic combinations to `1e-12 µm²` / `1e-15 mm²` | **PASSED** |

---

## 2. Provenance Export Completeness Verification

- **`test_section6_full_provenance_in_json_csv_pdf` — PASSED:** Verified that JSON payload, CSV summary, and ReportLab PDF all record `software_version`, `git_commit`, `preprocessing_config`, `input_sha256`, `calibration_source`, `calibration_id`, `mpp_x`, `mpp_y`, `fibrosis_area_um2`, `fibrosis_area_mm2`, `ValueProvenance`, and `ReliabilityTier`.

---

## 3. Explicitly Unverified Scanner Formats

The following commercial scanner formats have extension registration and OpenSlide header extraction paths in code, **but have NOT been tested on real scanner slide files** because no authorized `.ndpi`, `.mrxs`, `.scn`, or `.bif` slides exist in this workspace:
- Hamamatsu `.ndpi`
- 3DHISTECH `.mrxs` (including multi-file `.dat` companion directory handling)
- Leica `.scn`
- Ventana `.bif`
- Commercial Aperio `.svs` *(synthetic multi-IFD OpenSlide-readable pyramidal TIFFs were tested, not a real Aperio SVS capture)*
