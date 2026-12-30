# 12 — Final Codebase Discovery Report: RenalFibro-AI v2

**Project Audited:** `D:\patent\RenalFibro_AI_v2\`  
**Audit Folder:** `D:\patent\RenalFibro_AI_v2\CODEBASE_DISCOVERY_AUDIT\`  
**Date:** 2026-11-19  
**Audit Type:** Complete Read-Only Codebase Discovery, Architecture Mapping & Three-Feature Readiness Audit  

---

## 1. Verification of Strict Read-Only Compliance

- **Zero existing project files modified, renamed, deleted, or reformatted.**
- **Zero frozen checkpoints modified:** All 4 primary checkpoints (`checkpoint_best.pt`, `PHASEC_UNET_seed_20261122_checkpoint.pt`, `PHASEC_UNET_seed_20261123_checkpoint.pt`, `frozen_model_state.pt`) plus cached `resnet50-11ad3fa6.pth` were verified bit-for-bit via SHA-256.
- **Zero datasets downloaded, zero packages installed, zero models trained, zero external network calls made.**
- **All audit artifacts written exclusively into `D:\patent\RenalFibro_AI_v2\CODEBASE_DISCOVERY_AUDIT\`.**

---

## 2. High-Level Technical Baseline Summary

### 2.1 Repository Scale & Quality
- **Total files in `RenalFibro_AI_v2`:** `132` files (`64` Python files: `47` in `src/`, `1` script, `16` test files; `52` docs/audit artifacts; `6` configs/manifests; `10` synthetic smoke outputs).
- **Architecture Quality:** Clean modular DAG (`0` circular imports across `src/`), strong epistemic discipline (`ValueProvenance`, `ValidationMode`, strict `UNAVAILABLE` compartment gate, PII-screened pilot manifests, SHA-256 hash-chained validation ledger).
- **Disconnection & Drift:** Four well-engineered subsystems (`src/annotation/`, `src/validation/`, `src/reporting/pilot_dashboard.py`, `src/fibrosis_segmentation/trainer.py`) are completely disconnected from `src/application/pipeline.py` and `src/application/streamlit_app.py`.

### 2.2 Critical Bugs & Architectural Risks Discovered in Actual Code
1. **`src/reporting/exporter.py:355, 357` (CRITICAL):** References `ValueProvenance.UNAVAILABLE.value` in the `measurements is None` CSV fallback branch without importing `ValueProvenance` (`NameError` crash in `REFUSED` or tiled-`SCRATCH` modes).
2. **`src/application/pipeline.py:296` (HIGH):** `_run_wsi_tiled_branch()` still gates `aggregate_tiled_measurements()` on `mode in {STRICT, EXPLORATORY}`, dropping measurements in tiled `SCRATCH_VISUALIZATION` mode (contradicting Stage 4A claims).
3. **`src/application/pipeline.py:139, 189, 319` (HIGH):** `_run_wsi_tiled_branch()` materializes all WSI tiles into RAM via `list()` (OOM risk on `15.82 GB` RAM for 40× WSIs) and sets `fib_prob_canvas = None` when `lw * lh > 16M px`, causing `assess_prediction_reliability()` to falsely emit `ReliabilityTier.REFUSED`.
4. **`src/quality_control/qc_engine.py:84–96` (MEDIUM):** Dead duplicate stub `evaluate_quality_control` shadowed by line 273; `quality_control.yaml` omits `.scn`/`.bif` and `max_file_bytes` is unenforced.
5. **`src/tissue_segmentation/compartments.py:128–129` (MEDIUM — Design Flaw):** Flat 7-class mutually exclusive schema defines `eligible_cortex = isin([1,3,4,5])`, which conflates medullary tubules/vessels with cortex on corticomedullary biopsies.
6. **`src/annotation/wsi_format.py:128–131` (MEDIUM):** `import_from_wsi_image_format()` crashes with `TypeError` on 4D `MULTIPOLYGON` coordinates.
7. **`src/annotation/io.py:250` (MEDIUM):** `rasterize_annotations_to_mask()` ignores `ann.coordinate_space` (assumes `LEVEL_0` always).
8. **`src/annotation/coordinates.py:44, 77, 109, 173` (MEDIUM):** Uses `Optional` without importing `Optional` from `typing`.
9. **`src/reporting/exporter.py` & `src/validation/` (LOW–MEDIUM):** `generate_pdf_report()` omits `payload["molecular"]` and lacks a visual red caution banner; `ProvenanceLedger` (SQLite) lacks hash chaining and uses `INSERT OR REPLACE`; Lin's CCC uses `ddof=0` in `engine.py` vs `ddof=1` in `comparison.py`; Spearman in `comparison.py` ignores ties; `ValueProvenance` and `ValidationTag` are duplicated; `DeepLabV3Wrapper` is misaliased as `deeplabv3_plus`.

---

## 3. Three-Feature Readiness Verdict

| Feature | Engineering Readiness | Biological / Data Readiness | What Can Be Built Right Now (Zero Data / Zero Training) | Hard Blocker Requiring Approval & Data |
| :--- | :---: | :---: | :--- | :--- |
| **Feature A: Physical Fibrosis Area ($\text{mm}^2$ / $\mu\text{m}^2$)** | **~85% Ready** | **Not Externally Validated** | Fix tiled-scratch/RAM/exporter bugs; add OME-XML MPP, stage-micrometer calibration + uncertainty, explicit $\mu\text{m}^2$ outputs | Real multi-scanner WSIs (NDPI/MRXS/SCN/BIF) & pathologist truth for biological accuracy |
| **Feature B: Renal Cortex, Interstitium & Multi-Class Segmentation** | **~25% Scaffold** | **0% (0 Trained Weights)** | Fix annotation bugs, add `medulla`, build hierarchical macro/micro schema, build 4 GB VRAM FP16 multi-class tiled trainer | IRB/DUA-cleared calibrated Masson's Trichrome WSIs + blinded multi-pathologist consensus annotations |
| **Feature C: Molecular & Gene-Expression Integration** | **~15% Prototype** *(bioinformatics packages already installed)* | **0% Validated** *(prior Stage 1d MLP FAILED Spearman `0.1154`)* | Build 10x Visium H5/MTX + `.h5ad` + bulk RNA loaders, Ensembl mapper, normalization, BH-FDR DE, 8-gene panel (`+TIMP1`), spatial-block bootstrap & PDF/CSV reporting | Legally cleared paired histology + measured RNA-seq/Visium cohorts (`30–50+` patients for association; `150–300+` multi-center for any multimodal model) |

---

## 4. Complete Index of Stage 5 Audit Deliverables

All `18` files reside strictly inside `D:\patent\RenalFibro_AI_v2\CODEBASE_DISCOVERY_AUDIT\`:

### Markdown Audit Reports (`13`)
1. [`00_EXECUTIVE_SUMMARY.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/00_EXECUTIVE_SUMMARY.md)
2. [`01_COMPLETE_DIRECTORY_INVENTORY.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/01_COMPLETE_DIRECTORY_INVENTORY.md)
3. [`02_MODULE_AND_DEPENDENCY_MAP.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/02_MODULE_AND_DEPENDENCY_MAP.md)
4. [`03_EXISTING_MODEL_CHECKPOINT_AUDIT.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/03_EXISTING_MODEL_CHECKPOINT_AUDIT.md)
5. [`04_PHYSICAL_CALIBRATION_READINESS.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/04_PHYSICAL_CALIBRATION_READINESS.md)
6. [`05_RENAL_COMPARTMENT_READINESS.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/05_RENAL_COMPARTMENT_READINESS.md)
7. [`06_MOLECULAR_INTEGRATION_READINESS.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/06_MOLECULAR_INTEGRATION_READINESS.md)
8. [`07_DATASET_AND_ENVIRONMENT_INVENTORY.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/07_DATASET_AND_ENVIRONMENT_INVENTORY.md)
9. [`08_TEST_AND_VALIDATION_AUDIT.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/08_TEST_AND_VALIDATION_AUDIT.md)
10. [`09_THREE_FEATURE_GAP_ANALYSIS.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/09_THREE_FEATURE_GAP_ANALYSIS.md)
11. [`10_PROPOSED_RENALFIBRO_V3_ARCHITECTURE.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/10_PROPOSED_RENALFIBRO_V3_ARCHITECTURE.md)
12. [`11_STAGED_IMPLEMENTATION_ROADMAP.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/11_STAGED_IMPLEMENTATION_ROADMAP.md)
13. [`12_FINAL_CODEBASE_DISCOVERY_REPORT.md`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/12_FINAL_CODEBASE_DISCOVERY_REPORT.md)

### Machine-Readable CSV Tables (`5`)
1. [`file_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/file_inventory.csv)
2. [`module_dependency_map.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/module_dependency_map.csv)
3. [`model_checkpoint_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/model_checkpoint_inventory.csv)
4. [`dataset_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/dataset_inventory.csv)
5. [`feature_readiness_matrix.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/feature_readiness_matrix.csv)

---

## 5. Gate Status — Awaiting Explicit Approval

Per Stage 5 rules, **execution is paused here**. No v3 code has been written, no datasets have been downloaded, no packages have been installed, and no training has been initiated. Please review this discovery audit and advise which stage (recommended: **Stage 5A** engineering hardening & Feature A completion) you approve next.
