# 11 — Staged Implementation Roadmap (RenalFibro-AI v3)

> [!CAUTION]
> **Planning Roadmap Only — Do NOT Begin Implementation or Download Datasets Yet.**  
> Each stage below requires explicit approval before execution. Dataset acquisition must only occur after legal/ethics review and explicit approval of the specific dataset requirement for that stage.

---

## Stage Summary & Dependency Sequence

```mermaid
flowchart LR
    S1["Stage 5A\nPhysical Calibration,\nBug Fixes & Streaming WSI\n(Zero Training)"] --> S2["Stage 5B\nCompartment Schema,\nAnnotation Fixes & Multi-Class Trainer\n(Zero Training)"]
    S2 --> S3["Stage 5C\nMolecular Loaders, Normalization,\n8-Gene Panel & Spatial Association\n(Zero ML Training)"]
    S2 --> S4["Stage 5D\nCleared Cohort Acquisition &\nBlinded Pathologist Pilot\n(Requires IRB/DUA Approval)"]
    S4 --> S5["Stage 5E\nMulti-Class Compartment &\nv3 Fibrosis Training\n(4 GB VRAM AMP)"]
    S3 --> S6["Stage 5F\nIntegrated Cohort Image-Gene\nAssociation & Optional Multimodal\n(Requires Cleared Paired Cohort)"]
    S5 --> S6
    S6 --> S7["Stage 5G\nExternal Multi-Center Validation\n& Integrated v3 Reporting"]
```

---

## Stage 5A — Physical Calibration, v2 Bug Fixes & Streaming WSI (Priority 1 — Zero Training)
- **Objective:** Bring **Feature A** to 100% engineering readiness and eliminate all 9 code defects discovered in Stage 5 without touching frozen checkpoints.
- **Existing Code to Reuse:** `ingestion/loader.py`, `preprocessing/tiling.py`, `measurement/engine.py`, `quality_control/qc_engine.py`, `reporting/exporter.py`, `validation/execution_record.py`, `WSI_CALIBRATION_TESTS.py`.
- **New / Modified Modules:**
  - Fix `exporter.py:355` missing `ValueProvenance` import; add real PDF red caution banner; add molecular PDF section stub.
  - Fix `pipeline.py:296` tiled-scratch measurement drop; refactor `_run_wsi_tiled_branch` to true O(1)-tile streaming; fix `fib_prob_canvas=None` reliability verdict on >16M px WSI levels.
  - Remove dead duplicate `evaluate_quality_control` in `qc_engine.py:84–96`; align `.scn`/`.bif` allowlists across `loader.py`, `quality_control.yaml`, `streamlit_app.py`.
  - Add `src/ingestion/micrometer.py` (stage-micrometer calibration + uncertainty propagation) and OME-XML `PhysicalSizeX/Y` parser in `loader.py`.
  - Add explicit `*_area_um2` and `*_area_uncertainty_mm2` fields to `DenominatorMeasurement`.
  - Unify `ValueProvenance` + `ValidationTag` and wire SHA-256 hash chaining into the SQLite provenance ledger.
- **Dataset / Annotation Requirements:** Synthetic pyramidal TIFFs + synthetic micrometer calibration images (plus optional user-supplied real NDPI/MRXS/SCN/BIF test slides if approved). Zero pathologist annotations required.
- **Dependencies:** Already installed (`openslide`, `tifffile`, `numpy`, `reportlab`, `sqlite3`).
- **Deliverables & Tests:** Bug-fix PR + unit/regression tests covering tiled scratch mode, `measurements=None` CSV export, streaming RAM bound, OME-XML MPP, micrometer calibration uncertainty, and hash-chained SQLite ledger.
- **Scientific Limitation:** Establishes metrology/engineering accuracy of pixel-to-$\text{mm}^2$ conversion only; does NOT validate biological mask accuracy.
- **Completion Criteria:** 100% unit/regression tests pass, frozen checkpoint hashes unchanged, streaming tiled WSI test runs within bounded RAM.

---

## Stage 5B — Anatomical Compartment Annotation & Multi-Class Infrastructure (Priority 2 — Zero Training)
- **Objective:** Close every software/schema gap in **Feature B** so the platform is operationally ready to ingest blinded pathologist annotations and train 4 GB VRAM-safe multi-class models as soon as cleared data arrives.
- **Existing Code to Reuse:** `src/annotation/*`, `src/validation/*`, `src/tissue_segmentation/compartments.py`, `src/fibrosis_segmentation/architectures.py`, `src/reporting/pilot_dashboard.py`.
- **New / Modified Modules:**
  - Fix `annotation/wsi_format.py` `MULTIPOLYGON` import, `annotation/io.py` `coordinate_space` handling, `annotation/coordinates.py` `Optional` import, `annotation/workflow.py` adjudicator view (expose both raters), and `validation/comparison.py` tie-aware Spearman & `ddof` alignment.
  - Extend `AnnotationClass` with `MEDULLA` and `CAPSULE_OR_PERIRENAL`; add multi-class hierarchical rasterizer (`macro_zone` + `micro_structure`).
  - Refactor `compartments.py` to hierarchical macro/micro taxonomy + tiled inference (`SlidingWindowInferer` or tile grid) and expose `compartment_checkpoint_path` in `pipeline.py`.
  - Build `src/training/multiclass_trainer.py`: on-disk patch `Dataset`, stain/color/flip augmentations, multi-class `DiceCELoss` (`monai`), FP16 `torch.amp`, gradient accumulation (safe on `4.0 GB` RTX 3050), strict `DatasetRegistry` & patient-leakage gates.
- **Dataset / Annotation Requirements:** Synthetic multi-class polygons & synthetic multi-rater consensus fixtures for QA only.
- **Dependencies:** Already installed (`torch`, `monai`, `shapely`, `cv2`).
- **Deliverables & Tests:** Multi-class round-trip tests (GeoJSON + `WSI_CARTESIAN_IMAGE_V1` with multipolygons & holes), hierarchical denominator non-conflation test (proving medullary tubules are excluded from `eligible_cortex`), and 2-epoch synthetic FP16 GPU smoke test verifying `<3.0 GB` peak VRAM.
- **Scientific Limitation:** Untrained infrastructure only; `CompartmentAvailabilityStatus` remains strictly `UNAVAILABLE` at runtime until trained weights exist.
- **Completion Criteria:** All annotation bugs fixed, hierarchical cortical/medullary separation proven by tests, multi-class trainer smoke-tested on RTX 3050 within VRAM budget.

---

## Stage 5C — Molecular Data Integration & Image–Gene Association Engine (Priority 3 — Zero ML Training)
- **Objective:** Build production-grade bioinformatics ingestion, normalization, differential expression, and statistically rigorous spatial/patient association for **Feature C** without making any image-to-gene prediction claims.
- **Existing Code to Reuse:** `src/molecular_integration/matcher.py` (sample-ID & provenance guards), installed `scanpy`, `anndata`, `h5py`, `BioPython`, `statsmodels`, `scipy`, and legacy spatial-block bootstrap mathematics from `D:\patent\prototype\`.
- **New / Modified Modules:**
  - `src/molecular_integration/io_loaders.py`: Read-only 10x Visium `.h5` & MTX loaders, `.h5ad` (AnnData) loader, bulk RNA-seq CSV/TSV loader, GTF/Ensembl-to-HGNC symbol mapper.
  - `src/molecular_integration/preprocessing.py`: Library-size QC, gene detection filtering, mitochondrial %, CPM/TPM + `log1p` normalization, batch diagnostics.
  - `src/molecular_integration/differential_expression.py`: High-vs-low fibrosis Mann-Whitney/Wilcoxon test, log2FC, BH-FDR q-values (`statsmodels`), and 8-gene fibrosis panel score (`COL1A1`, `COL1A2`, `COL3A1`, `ACTA2`, `TGFB1`, `FN1`, `POSTN`, **`TIMP1`**).
  - `src/molecular_integration/association.py`: Visium spot-to-mask coordinate alignment (`tissue_positions.csv` + `scalefactors`), spatial-block bootstrap CIs, spatial-shuffle negative controls, patient-level correlation & compartment-adjusted regression.
  - Wire molecular summary tables into `exporter.py` (PDF + `molecular_summary.csv`) and `streamlit_app.py`.
- **Dataset / Annotation Requirements:** Synthetic paired fixtures + read-only format-compatibility QA on already-local `GSE333529` MTX and local KPMP `.h5` schema (no new downloads; no clinical claims from local exploratory files).
- **Dependencies:** All already installed (`scanpy`, `anndata`, `h5py`, `Bio`, `statsmodels`, `scipy`, `pandas`).
- **Deliverables & Tests:** Unit tests for `.h5`/MTX/`.h5ad`/CSV ingestion, Ensembl mapping of all 8 fibrosis genes, normalization determinism, BH-FDR accuracy, spatial-shuffle null collapse, and strict provenance tagging (`MEASURED_RNA_NORMALIZED`, `STATISTICAL_ASSOCIATION_EXPLORATORY`).
- **Scientific Limitation:** Statistical association only — proves neither causality nor predictive power from histology alone.
- **Completion Criteria:** End-to-end measured RNA-seq/Visium ingestion → normalization → 8-gene DE/association → PDF/CSV export passes all tests with zero image-only gene inference.

---

## Stage 5D — Approved Cohort Acquisition & Blinded Pathologist Pilot (Priority 4 — Governance Gate)
- **Objective:** Secure legally cleared, calibrated Masson's Trichrome renal biopsy WSIs (and matched RNA-seq where applicable) and execute the blinded multi-pathologist annotation pilot.
- **Existing Code to Reuse:** `dataset_registry.py`, `annotation/manifest.py`, `annotation/workflow.py`, `validation/inter_rater.py`, `reporting/pilot_dashboard.py`.
- **Dataset & Annotation Requirements:**
  - Formal written DUA / IRB approval (commercial & patent scope explicitly resolved before download/ingestion).
  - Pilot target: `20–30` independent patients across normal/minimal/mild/moderate/severe IFTA, calibrated multi-scanner Masson's Trichrome WSIs.
  - Blinded 2-rater annotations + expert adjudication across macro-zones (`cortex`, `medulla`, `capsule`, `artefact`), micro-structures (`glomeruli`, `tubules`, `vessels`, `interstitium`), and `fibrosis_positive`.
- **Completion Criteria:** Inter-rater reliability (`Dice`, `Cohen's kappa`, `Lin's CCC`, Bland-Altman) computed and documented; consensus masks registered in `DatasetRegistry` as `AnnotationTier = 2` (`EXPERT_ADJUDICATED`) with zero PII violations.

---

## Stage 5E — Supervised Multi-Class Compartment & v3 Fibrosis Model Training (Priority 5)
- **Objective:** Train and internally validate hierarchical Feature B compartment models (`MacroZone` + `MicroStructure`) and a cleanly licensed v3 fibrosis segmentation model on `RTX 3050 4 GB VRAM` (or approved GPU workstation), keeping v2 RENFAST frozen as an external benchmark.
- **Existing Code to Reuse:** Stage 5B `multiclass_trainer.py`, `AttentionUNet` / `UNetPlusPlus` / `MONAI`, `validation/comparison.py`, `validation/execution_record.py`.
- **Dataset Requirements:** Expanded cleared patient-separated cohort (`80–150+` independent patients across $\ge 2$ scanners/sites; `70/15/15` patient-level split + locked external center hold-out).
- **Completion Criteria:** All training runs logged to hash-chained `ValidationRecordLedger`; zero patient/slide leakage verified; per-class Dice/IoU/HD95 and cortical `IF%` Lin's CCC / Bland-Altman LoA reported vs. pathologist consensus; uncertainty thresholds empirically calibrated against real segmentation errors.

---

## Stage 5F — Cohort Image–Molecular Association & Conditional Multimodal Modeling (Priority 6)
- **Objective:** Run compartment-stratified physical-fibrosis vs. measured-RNA association on a legally cleared paired cohort (`>=30–50` patients), and — **only if adequately powered (`150–300+` paired patients across sites)** — evaluate a quarantined multimodal model.
- **New Modules (Conditional):** `src/multimodal/embeddings.py` (tile feature extraction / MIL pooling), `src/multimodal/fusion.py` (nested patient-level CV with strict external site hold-out), provenance tag `AI_PREDICTED_MOLECULAR_EXPERIMENTAL`.
- **Scientific Limitation:** Prior Stage 1d image-to-gene model failed cross-participant validation (`Spearman = 0.1154`); multimodal prediction must remain disabled unless external multi-center performance significantly beats spatial-shuffle and clinical baselines.

---

## Stage 5G — Integrated Validation, Regulatory Audit & v3 Release Readiness (Priority 7)
- **Objective:** Execute locked external multi-center validation across Features A, B, and C, generate integrated PDF/JSON/CSV/SQLite audit reports, and conduct legal SBOM review (including OpenSlide `LGPL-2.1` / bundled `GPL-2.0` packaging compliance).
- **Completion Criteria:** Frozen locked-test results logged immutably; explicit documentation separating software QA, biological validation, and clinical/regulatory boundaries.
