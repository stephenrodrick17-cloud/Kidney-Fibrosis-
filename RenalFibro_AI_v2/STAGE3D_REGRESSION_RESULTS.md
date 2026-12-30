# STAGE 3D — REGRESSION TEST RESULTS AND BENCHMARK REPORT
## RenalFibro-AI (v2) Integration Verification

**Execution Date:** 2026-11-19  
**Runtime Environment:** Python 3.13.1 (win32)  
**Test Harness:** pytest-9.0.2 / pluggy-1.6.0  
**Overall Status:** PASSED (48/48 tests active & passing, 0 failures, 0 regressions)  

---

## 1. Test Suite Summary Table

| Test Module | Domain | Items | Status | Duration |
| :--- | :--- | :---: | :---: | :---: |
| `tests/integration/test_pipeline_and_exports.py` | Pipeline & End-to-End Analysis | 3 | PASSED | ~18.5 s |
| `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | Synthetic Multi-Resolution WSI Benchmark | 1 | PASSED | ~1.6 s |
| `tests/regression/test_legacy_parity_and_baseline_immutability.py` | Legacy Checkpoint Immutability | 1 | PASSED | ~1.3 s |
| `tests/regression/test_wsi_calibration.py` | WSI Calibration & MPP Ingestion | 6 | PASSED | ~2.1 s |
| `tests/unit/test_collagen_od_consistency.py` | Collagen OD Dynamic Range | 1 | PASSED | ~0.3 s |
| `tests/unit/test_compartments_collagen_measurements.py` | Multi-Denominator Measurements | 7 | PASSED | ~13.4 s |
| `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | Registry, Uncertainty & Exporters | 4 | PASSED | ~3.8 s |
| `tests/unit/test_expert_validation_metrics.py` | Validation Overlap & Agreement Metrics | 5 | PASSED | ~0.4 s |
| `tests/unit/test_ingestion_qc_and_tiling.py` | Tiling, QC & Ingestion | 10 | PASSED | ~6.2 s |
| `tests/unit/test_pathologist_annotation_io.py` | Annotation Models & RFC 7946 I/O | 3 | PASSED | ~0.8 s |
| `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | Stage 3D Edge Cases & Anisotropic Coords | 7 | PASSED | ~0.3 s |
| **TOTAL ACTIVE SUITE** | **Complete RenalFibro-AI v2 Suite** | **48** | **PASSED** | **48.68 s** |

---

## 2. Benchmark Verification Evidence

### 2.1 Anisotropic Transformation Verification
- Coordinates $[(400.0, 500.0), (800.0, 1000.0)]$ at anisotropic $\text{MPP} = (0.25, 0.30)\ \mu\text{m/px}$ convert to $[(100.0, 150.0), (200.0, 300.0)]\ \mu\text{m}$ and back with zero loss of precision.
- Anisotropic tile downsampling ($S_x = 2.0, S_y = 2.5$) and pyramid downsampling ($S_x = 2.0, S_y = 4.0$) were verified for bidirectional mathematical reversibility.

### 2.2 Tile Boundary Crossing & Hole Rasterization
- Tested on a synthetic $1024 \times 1024$ WSI with a 75,000-pixel fibrosis lesion crossing the tile boundary at $X = 512$, with an internal 10,000-pixel tubular island hole.
- Stitched top-half tiled raster matched the full-slide raster identically (`np.array_equal` was `True`).
- Net area (65,000 pixels) and physical area ($0.004875\ \text{mm}^2$) were verified.

### 2.3 Metric Edge-Case Verification
- **Mutual Absence:** Predicted and reference empty masks in tissue return $\text{Dice} = 1.0, \text{IoU} = 1.0, \text{Bias} = 0.0$.
- **AI Empty, Ref Nonempty:** Returns $\text{Dice} = 0.0, \text{Recall} = 0.0, \text{Bias} = -\text{Area}_{\text{ref}}$.
- **Ref Empty, AI Nonempty:** Returns $\text{Dice} = 0.0, \text{Precision} = 0.0, \text{Bias} = +\text{Area}_{\text{pred}}$.
- **Missing Patient IDs:** Treated as separate independent samples; does not collapse into a single distorted cluster.
- **Multi-Resolution:** Safely handles resolution differences with nearest-neighbor resampling when enabled, and refuses cleanly when disabled.

---

## 3. Legacy Prototype and Baseline Immutability

1. **`PROTO_TESTS.py`:** 14/14 tests passing.
2. **`SCRATCH_TESTS.py`:** 2/2 tests passing.
3. **SHA-256 Checksums:**
   - `checkpoint_best.pt`: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
   - `PHASEC_UNET_seed_20261122_checkpoint.pt`: `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`
   - `PHASEC_UNET_seed_20261123_checkpoint.pt`: `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38`
   - `frozen_model_state.pt`: `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53`
   - `PROTO_VALIDATE.py`: `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73`
4. **Frozen Model Threshold:** Invariable at `0.5`.

---

## 4. Final Scientific Summary & Limitations

> [!CAUTION]
> - All tests in this benchmark were conducted on **controlled synthetic software fixtures**.
> - Synthetic pass results confirm **software and mathematical consistency**, NOT clinical or biological efficacy.
> - Prospective clinical evaluation remains strictly contingent upon acquiring legally authorized renal biopsy cohorts and board-certified pathologist ground-truth annotations under institutional review board (IRB) and Data Use Agreement (DUA) governance.
