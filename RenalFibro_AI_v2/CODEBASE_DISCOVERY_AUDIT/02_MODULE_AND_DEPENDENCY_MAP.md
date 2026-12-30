# 02 — Existing Architecture, End-to-End Data Flow & Dependency Map

This document reconstructs the **actual implemented runtime architecture** of RenalFibro-AI v2 directly from source code, distinguishing active pipeline stages from standalone/disconnected modules and cataloging architectural risks.

---

## 1. End-to-End Runtime Architecture Diagram (Actual Code)

```mermaid
flowchart TD
    UI["Streamlit 6-Page Workbench\n(src/application/streamlit_app.py)"] --> ORCH
    API["Direct Python Call / Scripts\n(scripts/run_smoke_demo.py)"] --> ORCH

    ORCH["Pipeline Orchestrator\n(src/application/pipeline.py::run_analysis_pipeline)"]

    ORCH -->|"wsi_processing_mode='preview'\nor standard image"| ING1["Ingestion\n(src/ingestion/loader.py::ingest_image)"]
    ORCH -->|"wsi_processing_mode='tiled'"| ING2["WSI Header + Tile Stream\n(loader.py::ingest_image(load_preview=False)\n+ iter_wsi_tile_records)"]

    ING1 --> GUARD1["Double-Rescale Guard\n(preprocessing/tiling.py::verify_no_double_rescaling)"]
    GUARD1 --> QC1["Module A: 15-Check QC & OOD\n(quality_control/qc_engine.py::evaluate_quality_control)"]
    ING2 --> QC2["Module A: Tiled QC\n(qc_engine.py::evaluate_tiled_quality_control)"]

    QC1 --> MASK1["Tissue & Artefact Masking\n(preprocessing/stain_deconv.py)"]
    QC1 --> COMP1["Module B: Compartments\n(tissue_segmentation/compartments.py)\n[UNAVAILABLE unless ref mask]"]
    QC1 --> FIB1["Module C: Frozen RENFAST U-Net\n(fibrosis_segmentation/baseline_loader.py)"]
    QC1 --> COL1["Module D: Classical Collagen OD\n(collagen_quantification/quantifier.py)"]

    FIB1 -->|"Optional TTA / 3-Seed Ensemble"| UNC1["Module F: Uncertainty & Reliability\n(uncertainty/reliability.py)"]
    MASK1 --> MEAS1["Module E: 4-Denominator Engine\n(measurement/engine.py::compute_quantitative_measurements)"]
    COMP1 --> MEAS1
    FIB1 --> MEAS1
    COL1 --> MEAS1
    MEAS1 --> UNC1

    QC2 --> TILELOOP["Per-Tile Loop (ALL tiles materialized in RAM)\nTissue Mask + Frozen U-Net + Collagen OD"]
    TILELOOP --> MEAS2["Module E: Tiled Aggregation\n(engine.py::aggregate_tiled_measurements)\n[BUG: skipped in SCRATCH mode L296]"]
    MEAS2 --> UNC2["Module F: Reliability\n[BUG: canvas=None -> REFUSED]"]

    MEAS1 --> REP["Module G: Biopsy Report Parser & Reconciler\n(report_extraction/parser.py) [Optional]"]
    ORCH --> MOL["Module I: Paired Molecular Matcher\n(molecular_integration/matcher.py) [Optional DF]"]

    UNC1 --> EXP["Module H: Exporter & Visuals\n(reporting/exporter.py + visuals.py)"]
    UNC2 --> EXP
    REP --> EXP
    MOL --> EXP

    EXP --> OUT1["summary_panel.png"]
    EXP --> OUT2["analysis_report.json"]
    EXP --> OUT3["measurements_summary.csv\n[BUG: NameError if measurements=None]"]
    EXP --> OUT4["analysis_report.pdf\n[Omits molecular section]"]
    EXP --> OUT5["SQLite ProvenanceLedger\n(No cryptographic hash chain)"]

    subgraph DISCONNECTED["Standalone / Disconnected Subsystems (Zero Incoming Calls from pipeline.py)"]
        ANN["src/annotation/*\n(models, coordinates, io, wsi_format, manifest, workflow)"]
        VAL["src/validation/*\n(comparison, inter_rater, execution_record, provenance_tracker)"]
        DASH["src/reporting/pilot_dashboard.py"]
        TRN["src/fibrosis_segmentation/trainer.py\n+ dataset_registry.py"]
    end
```

---

## 2. Stage-by-Stage Technical Trace

| Stage | Source File | Entry-Point Function | Input Data Structure | Output Data Structure | Key Dependencies | Failure Handling | Status | Covering Tests |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Ingestion & Metadata** | `src/ingestion/loader.py` | `ingest_image()`, `iter_wsi_tile_records()` | `str \| Path \| bytes`, `SampleMetadata` | `IngestedImage` (level-0 vs preview MPP), `Iterator[WsiTile]` | `openslide`, `tifffile`, `PIL`, `provenance` | Raises `FileNotFoundError` / `ValueError` on bad ext, corrupt bytes, or preview > `16M` px | Implemented | `test_ingestion_qc_and_tiling.py`, `WSI_CALIBRATION_TESTS.py` |
| **2. Quality Control & Stain Gate** | `src/quality_control/qc_engine.py` | `evaluate_quality_control()`, `evaluate_tiled_quality_control()` | `IngestedImage` (+ tile list), `SampleMetadata`, 3 YAML configs, `PHASEC_ood_feature_stats.json` | `QualityControlReport` (`ValidationMode`, score, OOD z-scores, refusals) | `cv2`, `numpy`, `yaml`, `tiling.verify_no_double_rescaling` | Populates `refusal_reasons` → sets `ValidationMode.REFUSED` (or `SCRATCH_VISUALIZATION` if allowed & tissue suitable) | Implemented *(has dead stub L84-96)* | `test_ingestion_qc_and_tiling.py`, `WSI_CALIBRATION_TESTS.py` |
| **3. Preprocessing & Tissue Masking** | `src/preprocessing/stain_deconv.py`, `tiling.py` | `compute_tissue_and_artefact_masks()`, `rescale_to_target_mpp()`, `generate_tile_grid()` | RGB `uint8 (H,W,3)`, `mpp_x/y`, `target_mpp=4.1` | Mask dict, rescaled RGB, `(TileSpec, 512×512)` tiles | `cv2`, `numpy`, `PIL` | Raises `ValueError` on bad shape, non-positive MPP, or double-rescale mismatch (>2% tol) | Implemented (`normalize_reinhard` unused) | `test_ingestion_qc_and_tiling.py`, `WSI_CALIBRATION_TESTS.py` |
| **4. Anatomical Compartments** | `src/tissue_segmentation/compartments.py` | `segment_compartments()` | RGB `(H,W,3)`, optional `reference_compartment_mask` or `compartment_checkpoint_path` | `CompartmentSegmentationResult` | `torch`, `numpy`, `provenance` | Returns `UNAVAILABLE` with `None` masks if neither ref mask nor verified checkpoint supplied | **Scaffold Only** (0 weights; not wired for checkpoint in `pipeline.py`) | `test_compartments_collagen_measurements.py`, `test_stage4a_output_consistency.py` |
| **5. Fibrosis Inference** | `src/fibrosis_segmentation/baseline_loader.py` | `load_verified_baseline_unet()`, `predict_probability_map()` | RGB `(H,W,3)`, `source_mpp_x/y`, `threshold=0.5` | `BaselineInferenceResult` (target-MPP & preview prob/binary maps) | `torch`, `architectures.UNetBaseline`, `tiling`, `yaml` | Raises `FileNotFoundError` / `ValueError` on checkpoint SHA-256 mismatch | Implemented (binary RENFAST U-Net only) | `test_legacy_parity_and_baseline_immutability.py`, `test_pipeline_and_exports.py` |
| **6. Classical Collagen OD** | `src/collagen_quantification/quantifier.py` | `quantify_collagen_staining()` | RGB, `stain_type`, `eligible_tissue_mask`, `od_measurement_policy` | `CollagenQuantificationResult` | `stain_deconv`, `qc_engine`, `cv2`, `numpy` | Returns `REFUSED_UNSUPPORTED_STAIN` or `REFUSED_EMPTY_TISSUE`; exploratory `B-R` proxy only if flag set | Implemented | `test_compartments_collagen_measurements.py`, `test_collagen_od_consistency.py`, `test_stage3d_*.py` |
| **7. Quantitative Measurement** | `src/measurement/engine.py` | `compute_quantitative_measurements()`, `aggregate_tiled_measurements()` | Image shape or tile counts, masks, `mpp_x/y`, `calibration_verified` | `QuantitativeMeasurementReport` (4 denominators + mask agreement) | `numpy`, `provenance`, `compartments` | Suppresses `mm²` to `None` if uncalibrated; marks missing denominators `available=False` | Implemented *(tiled branch skipped in SCRATCH)* | `test_compartments_collagen_measurements.py`, `test_stage4a_output_consistency.py` |
| **8. Reliability & Uncertainty** | `src/uncertainty/reliability.py` | `assess_prediction_reliability()`, `compute_tta_uncertainty()`, `compute_ensemble_uncertainty()` | `QualityControlReport`, `probability_map`, `MaskAgreementResult`, TTA/ensemble dicts | `ReliabilityAssessment` (`ReliabilityTier`, `rejection_recommended`, heatmap) | `baseline_loader`, `engine`, `qc_engine`, `torch`, `numpy` | Forces `REFUSED` + `rejection_recommended=True` when `probability_map is None` | Experimental *(uncalibrated thresholds; tiled bug)* | `test_dataset_registry_reports_uncertainty_molecular.py`, `test_stage4a_output_consistency.py` |
| **9. Biopsy Report Parsing** | `src/report_extraction/parser.py` | `extract_text_from_file()`, `parse_biopsy_report_text()`, `reconcile_report_with_image()` | `.txt`/`.md`/`.docx`/`.pdf`/image path or inline text + `QuantitativeMeasurementReport` | `ExtractedReportFindings`, `ReportComparisonResult` | `re`, `zipfile`, `xml`, `zlib`, `base64` | Returns `OCR_UNAVAILABLE` if scanned PDF/image and no Tesseract; flags `DENOMINATOR_MISMATCH_EXPLORATORY` | Implemented | `test_dataset_registry_reports_uncertainty_molecular.py` |
| **10. Molecular Companion** | `src/molecular_integration/matcher.py` | `analyze_matched_molecular_data()` | `image_sample_id`, pre-built `pd.DataFrame`, `molecular_sample_id` | `MolecularIntegrationResult` (`EXPERIMENTAL`) | `numpy`, `pandas`, `provenance` | Refuses `None`/empty DF (`REFUSED_NO_MATCHED_DATA`) or ID mismatch (`REFUSED_UNPAIRED_SAMPLE`) | Experimental *(minimal)* | `test_dataset_registry_reports_uncertainty_molecular.py`, `test_stage4a_output_consistency.py` |
| **11. Provenance, Export & Ledger** | `src/reporting/exporter.py`, `visuals.py` | `export_analysis_outputs()`, `generate_pdf_report()`, `ProvenanceLedger.record_run()` | `payload` dict, RGB & mask arrays, `output_dir`, `ledger_db_path` | PNG, JSON, CSV, PDF, SQLite rows | `reportlab`, `sqlite3`, `PIL`, `csv`, `json` | **BUG:** `NameError` on `ValueProvenance` if `measurements is None` | Implemented *(with bug & PDF gaps)* | `test_pipeline_and_exports.py`, `test_stage4a_output_consistency.py` |

---

## 3. Dependency Graph Analysis & Structural Findings

Static AST import analysis across all `47` files in `src/` confirmed:
- **Circular Dependencies:** **`0` cycles detected** at package level. The runtime dependency graph is a clean DAG rooted at `src/application/pipeline.py` and `src/application/streamlit_app.py`.
- **Full machine-readable edge table:** [`module_dependency_map.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/module_dependency_map.csv).

### Disconnected Modules (Zero Incoming Calls from `src/application/`)
1. `src/annotation/` (all 6 modules) — Pathologist annotation schemas, coordinate transforms, GeoJSON & `WSI_CARTESIAN_IMAGE_V1` I/O, PII-screened pilot manifests, and blinded multi-rater workflow are built and unit-tested, but never imported by `pipeline.py` or `streamlit_app.py`.
2. `src/validation/` (all 4 modules) — Expert-vs-AI metrics, inter-rater reliability, and the SHA-256 hash-chained `ValidationRecordLedger` are never imported by `pipeline.py`, `exporter.py`, or `streamlit_app.py`.
3. `src/reporting/pilot_dashboard.py` — Standalone operational summary module.
4. `src/fibrosis_segmentation/trainer.py` — Standalone binary training script library.
5. `src/preprocessing/stain_deconv.py::normalize_reinhard()` — Implemented but never called anywhere in `src/`.

### Duplicated Logic & Inconsistent Data Structures
1. **Two Provenance Taxonomies:** `src/provenance.py::ValueProvenance` (`MEASURED`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `REFERENCE_ANNOTATION`, `USER_CLINICAL_REPORT`, `UNAVAILABLE`, `EXPERIMENTAL`, `SCRATCH_UNCALIBRATED`) vs. `src/validation/provenance_tracker.py::ValidationTag` (`EXPERT_REFERENCE`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `MEASURED_METADATA`, `EXPERIMENTAL_OUTPUT`, `UNAVAILABLE_OUTPUT`).
2. **Two Ledgers with Incompatible Guarantees:** `src/reporting/exporter.py::ProvenanceLedger` (SQLite, uses `INSERT OR REPLACE`, no tamper-evident hash chain, no duplicate-row protection on `denominator_measurements`) vs. `src/validation/execution_record.py::ValidationRecordLedger` (JSONL, full SHA-256 cryptographic chain, rejects duplicate IDs and checkpoint mismatches).
3. **Three Separate Spearman/CCC Implementations:**
   - `measurement/engine.py::compute_quantification_agreement`: tie-aware `_rankdata_simple()`, Lin's CCC with **`ddof=0`**.
   - `validation/comparison.py::summarize_cohort_validation` & `compute_lin_ccc`: tie-UNAWARE `np.argsort(np.argsort(...))`, Lin's CCC with **`ddof=1`**.
   - `molecular_integration/matcher.py::_spearman_simple`: tie-aware `pd.Series.rank(method="average")`.
4. **Duplicate Function Definition:** `src/quality_control/qc_engine.py` defines `evaluate_quality_control` twice (lines 84–96 dead stub; line 273 live function).
5. **Inconsistent Extension Allowlists:** `loader.py` supports `{.svs, .ndpi, .mrxs, .scn, .bif}`, whereas `config/quality_control.yaml` and `streamlit_app.py` omit `.scn` and `.bif`.
6. **Inconsistent Anatomical Taxonomies:** `compartments.py::COMPARTMENT_CLASSES` has `{background, cortex, medulla, glomeruli, tubules, blood_vessels, capsule_or_artefact}`, whereas `annotation/models.py::AnnotationClass` has `{renal_tissue, fibrosis_positive, collagen_positive, cortex, interstitium, glomeruli, tubules, vessels, excluded_or_artefactual}` (missing `medulla`, different naming for `vessels` vs `blood_vessels`).
