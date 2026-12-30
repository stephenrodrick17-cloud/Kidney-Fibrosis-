# 00 — Executive Summary: RenalFibro-AI v2 Codebase Discovery & Three-Feature Readiness Audit

**Project Audited:** `D:\patent\RenalFibro_AI_v2\`  
**Audit Date:** 2026-11-19  
**Audit Mode:** Strictly Read-Only Static Inspection & Readiness Assessment  
**Baseline Immutability:** Confirmed — zero existing source files, databases, datasets, or model checkpoints were modified; zero packages or datasets were downloaded or installed.

---

## 1. Purpose & Key Verdict

This audit establishes an evidence-based technical baseline of the **RenalFibro-AI v2** repository directly from source code, configuration YAML/JSON files, PyTorch checkpoint headers, SQLite schemas, local dataset archives, and automated test suites — independent of prior stage summaries.

### Bottom-Line Assessment

| Domain | Engineering Readiness | Biological / Clinical Validation | Primary Bottleneck |
| :--- | :---: | :---: | :--- |
| **Core v2 Platform (Ingestion → Export)** | **High (~85%)** | **Not Validated** | 6 concrete code defects discovered in `pipeline.py`, `exporter.py`, `qc_engine.py`, `annotation/` |
| **Feature A: Physical Fibrosis Area ($\text{mm}^2$)** | **Partially Ready (~85% software / ~30% multi-scanner)** | **Not Validated** | Tiled-scratch bug, missing stage-micrometer & OME-XML calibration, untested NDPI/MRXS/SCN/BIF real slides |
| **Feature B: Renal Cortex, Interstitium & Multi-Class Segmentation** | **Scaffold Only (~25% infra / 0% trained weights)** | **Unavailable (0%)** | Zero trained compartment weights; flat 7-class taxonomy conflates medullary vs. cortical tubules; missing `medulla` in `AnnotationClass`; binary-only `trainer.py` |
| **Feature C: Molecular & Gene-Expression Integration** | **Minimal Prototype (~15% infra / 0% multimodal)** | **Unavailable / Prior Stage 1d Failed** | `matcher.py` only computes basic Pearson/Spearman on pre-built DataFrames (no H5/AnnData/MTX/GTF loader, no normalization, no DE/FDR, missing `TIMP1`); prior Stage 1d MLP failed cross-participant Spearman (`0.1154`) |

---

## 2. Quantitative Audit Snapshot

- **Files in `D:\patent\RenalFibro_AI_v2\`:** `132` total files (excluding `__pycache__`, `.pytest_cache`, and this audit directory):
  - `47` Python source files in `src/` (`32` implementation modules + `15` `__init__.py` files)
  - `1` script (`scripts/run_smoke_demo.py`)
  - `16` test Python files (`15` in `tests/` + root `WSI_CALIBRATION_TESTS.py`)
  - `52` documentation and stage audit files (`33` root `.md`, `15` `documentation/*.md`, `2` `.txt` logs, `2` `.csv` matrices)
  - `6` configuration/packaging/registry files (`pyproject.toml`, `requirements.txt`, `3` `config/*.yaml`, `data/dataset_registry/registry.json`)
  - `10` smoke-demo output artifacts in `outputs/`
- **Model Checkpoints Identified Locally Across `D:\patent\`:** `5` PyTorch model files:
  1. `checkpoint_best.pt` (`7,760,097` params — frozen RENFAST binary U-Net; internal test Dice `0.9153`, unresolved licence)
  2. `PHASEC_UNET_seed_20261122_checkpoint.pt` (`7,760,097` params — frozen Phase C seed U-Net)
  3. `PHASEC_UNET_seed_20261123_checkpoint.pt` (`7,760,097` params — frozen Phase C seed U-Net)
  4. `frozen_model_state.pt` (`263,820` params — legacy Stage 1d `2048 -> 128 -> 12` MLP gene probe; **FAILED** biological confirmation)
  5. `resnet50-11ad3fa6.pth` (`25,610,205` params — cached Torchvision ImageNet ResNet-50 weights)
- **Local Datasets Identified (`12` dataset groups across `D:\patent\`):** Zero legally cleared, pathologist-annotated Masson's Trichrome datasets exist locally for commercial/patent training or external clinical validation.
- **Unique Automated Tests:** `86` unique tests (`70` in `RenalFibro_AI_v2/tests/` + `14` in `prototype/PROTO_TESTS.py` + `2` in `scratch/SCRATCH_TESTS.py`); note `tests/regression/test_wsi_calibration.py` re-exports `WSI_CALIBRATION_TESTS.py` (6 overlapping tests if both paths are run).
- **Compute Environment:** Windows 11, Python `3.13.1`, PyTorch `2.7.1+cu118`, **NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM)**, 16 CPUs, `15.82 GB` RAM. Crucially, `scanpy 1.12.4`, `anndata 0.13.4`, `BioPython 1.86`, `h5py 3.16.0`, `monai 1.5.2`, `openslide 1.4.7`, and `shapely 2.1.2` are already installed, whereas `timm`, `segmentation_models_pytorch`, `python-docx`, `pypdf`, and `geojson` are NOT installed.

---

## 3. Critical Code Defects Discovered by Direct Inspection

Direct code reading uncovered **9 concrete defects/discrepancies** that were missed or inaccurately described in earlier stage reports:

1. **CRITICAL (`src/reporting/exporter.py:355`):** `export_analysis_outputs()` references `ValueProvenance.UNAVAILABLE.value` when `measurements is None` (e.g., `REFUSED` mode or tiled `SCRATCH_VISUALIZATION`), **but `ValueProvenance` is not imported** (`NameError` crash).
2. **HIGH (`src/application/pipeline.py:296`):** Contrary to the Stage 4A summary claiming both branches were updated, `_run_wsi_tiled_branch()` still gates `aggregate_tiled_measurements()` behind `if mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}:` — dropping measurements in tiled `SCRATCH_VISUALIZATION` mode.
3. **HIGH (`src/application/pipeline.py:139, 189, 319`):** `_run_wsi_tiled_branch()` materializes all WSI tiles into a Python `list()` in RAM (defeating streaming on large WSIs) and sets `fib_prob_canvas = None` when `lw * lh > max_canvas_pixels`, which causes `assess_prediction_reliability(probability_map=None)` to wrongly report `ReliabilityTier.REFUSED`.
4. **MEDIUM (`src/quality_control/qc_engine.py:84-96`):** Dead duplicate stub `def evaluate_quality_control(...)` with no `return`, shadowed by the real definition at line 273.
5. **MEDIUM (`src/annotation/wsi_format.py:128-131`):** `import_from_wsi_image_format()` assumes 3-level polygon coordinates and fails with `TypeError` on 4-level `MULTIPOLYGON` annotations.
6. **MEDIUM (`src/annotation/io.py:250`):** `rasterize_annotations_to_mask()` treats all polygon coordinates as `LEVEL_0` without checking `ann.coordinate_space` (`TILE` or `SELECTED_LEVEL`).
7. **MEDIUM (`src/annotation/coordinates.py:44,77,109,173`):** Uses `Optional[...]` in annotations without importing `Optional` from `typing` (breaks `typing.get_type_hints()`).
8. **MEDIUM (`src/tissue_segmentation/compartments.py:128-129`):** Flat 7-class schema derives `eligible_cortex = isin([1,3,4,5])`, which would erroneously classify medullary tubules/vessels as cortical if medulla contains tubules/vessels.
9. **LOW/DOC DRIFT (`src/reporting/exporter.py:153-281`):** `generate_pdf_report()` does not actually render a red alert banner (despite Stage 4A claims) and omits `payload["molecular"]` entirely; `measurement/engine.py` uses `ddof=0` for Lin's CCC whereas `validation/comparison.py` uses `ddof=1` and tie-unaware double-`argsort` Spearman.

---

## 4. Recommended Path Forward (Summary)

Do **not** download datasets or start training until this audit is reviewed and specific legal/data approvals are granted. The recommended staged sequence for RenalFibro-AI v3 (keeping the v2 baseline frozen) is:

1. **Stage 5A (Engineering Hardening & Feature A Completion — Zero Training Required):** Fix the 9 discovered v2 bugs, refactor tiled WSI streaming, add stage-micrometer & OME-XML calibration, add explicit $\mu\text{m}^2$ + uncertainty propagation, unify provenance enums and hash-chained ledgers.
2. **Stage 5B (Compartment Annotation Schema & Multi-Class Infrastructure — Zero Training Required):** Add `medulla` to `AnnotationClass`, refactor Module B to hierarchical macro-zone (`cortex`/`medulla`/`capsule`) + micro-structure (`glomeruli`/`tubules`/`vessels`/`interstitium`), build a 4 GB VRAM-safe multi-class tiled trainer (`AMP` + `grad_accum` + `UNetPlusPlus` / `AttentionUNet` / `MONAI`).
3. **Stage 5C (Molecular Data Ingestion & Statistical Association Engine — Zero ML Training Required):** Build 10x Visium `.h5`/`.mtx`, `.h5ad` (AnnData), bulk RNA-seq loaders, Ensembl-to-HGNC mapping, CPM/log1p normalization, BH-FDR differential expression, 8-gene fibrosis panel (`COL1A1..TIMP1`), and spatial-block bootstrap association testing.
4. **Stage 5D (Data Governance & Blinded Pathologist Pilot):** Secure institutional DUA/IRB and Masson's Trichrome WSI cohort, run blinded 2-rater + adjudication annotation workflow via `src/annotation/workflow.py`.
5. **Stage 5E (Supervised Multi-Class Training & External Validation):** Train and validate Feature B compartment and v3 fibrosis models on cleared, multi-center consensus data.
6. **Stage 5F (Multimodal Modeling — Conditional Only on Large Paired Cohort):** Attempt multimodal prediction only after securing an adequately powered multi-center matched histology + RNA-seq cohort with strict patient-level external hold-out.

---

## 5. Audit Package Contents

All deliverables reside strictly inside `D:\patent\RenalFibro_AI_v2\CODEBASE_DISCOVERY_AUDIT\`:
- Markdown Reports: `00_EXECUTIVE_SUMMARY.md` through `12_FINAL_CODEBASE_DISCOVERY_REPORT.md` (`13` files)
- Machine-Readable CSV Tables: `file_inventory.csv`, `module_dependency_map.csv`, `model_checkpoint_inventory.csv`, `dataset_inventory.csv`, `feature_readiness_matrix.csv` (`5` files)
