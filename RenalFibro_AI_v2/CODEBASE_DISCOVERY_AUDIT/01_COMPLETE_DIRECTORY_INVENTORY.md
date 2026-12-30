# 01 — Complete Project Directory & File Inventory

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Scan Date:** 2026-11-19  
**Total Files Inventoried:** `132` (excluding `__pycache__`, `.pytest_cache`, and `CODEBASE_DISCOVERY_AUDIT/`)  
**Git Metadata:** `D:\patent\RenalFibro_AI_v2\` has no standalone `.git` directory; it resides inside parent Git repository `D:\patent\.git` (branch `main`, latest commits `d8300e9` and `4c96949`).

---

## 1. File Count Breakdown by Category

| Category | Path Pattern | Count | Notes |
| :--- | :--- | :---: | :--- |
| **Source Implementation Modules** | `src/**/*.py` (non-`__init__`) | 32 | 12 functional subpackages + 2 root modules |
| **Package Init Files** | `src/**/__init__.py` | 15 | Clean package exports |
| **Utility / Demo Scripts** | `scripts/run_smoke_demo.py` | 1 | Offline synthetic smoke demo |
| **Test Suites** | `tests/**/*.py` + `WSI_CALIBRATION_TESTS.py` | 16 | `conftest.py` + 14 `tests/**/test_*.py` + root `WSI_CALIBRATION_TESTS.py` |
| **Configuration & Packaging** | `pyproject.toml`, `requirements.txt`, `config/*.yaml`, `data/dataset_registry/registry.json` | 6 | Model, QC, stain, and dataset governance configs |
| **Root Documentation & Stage Audits** | `*.md`, `STAGE*.txt`, `STAGE*.csv` | 37 | 33 `.md` + 2 `.txt` + 2 `.csv` |
| **Documentation Subfolder** | `documentation/*.md` | 15 | Model card, prior art, patentability, audit docs |
| **Generated Smoke Outputs** | `outputs/**/*` | 10 | SQLite ledger + 2 synthetic smoke run folders |
| **TOTAL** | | **132** | Exact verified count (`64` `.py` files total) |

---

## 2. Recursive Directory Tree (`D:\patent\RenalFibro_AI_v2\`)

```text
D:\patent\RenalFibro_AI_v2\
├── pyproject.toml
├── requirements.txt
├── README.md
├── WSI_CALIBRATION_TESTS.py
├── [32 Stage 3A–4A & Spec Markdown Documents]
├── STAGE3B_DATASET_DECISION_MATRIX.csv
├── STAGE3B_RENFAST_COUNT_RECONCILIATION.csv
├── STAGE4A_CHECKPOINT_HASH_VERIFICATION.txt
├── STAGE4A_FINAL_TEST_LOG.txt
├── config/
│   ├── model_config.yaml
│   ├── quality_control.yaml
│   └── stain_config.yaml
├── data/
│   └── dataset_registry/
│       └── registry.json
├── documentation/
│   ├── DATASET_INVENTORY.md
│   ├── DATA_QUALITY_AND_PERMISSION_REPORT.md
│   ├── DEVELOPMENT_GAP_ANALYSIS.md
│   ├── EXISTING_MODEL_ASSESSMENT.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── INITIAL_PROJECT_AUDIT.md
│   ├── INVENTION_DISCLOSURE.md
│   ├── LIMITATIONS.md
│   ├── MODEL_CARD.md
│   ├── PATENTABILITY_RISK_REGISTER.md
│   ├── POTENTIAL_CLAIM_CONCEPTS.md
│   ├── PRIOR_ART_SEARCH.md
│   ├── RESEARCH_AND_PATENT_DIFFERENTIATION.md
│   ├── TECHNICAL_DIFFERENTIATION.md
│   └── VALIDATION_PROTOCOL.md
├── outputs/
│   ├── renal_fibro_ledger.db
│   ├── smoke_calibrated_trichrome/
│   │   ├── analysis_report.json
│   │   ├── analysis_report.pdf
│   │   ├── measurements_summary.csv
│   │   ├── summary_panel.png
│   │   └── synthetic_trichrome_4_1um.tif
│   └── smoke_scratch_uncalibrated/
│       ├── analysis_report.json
│       ├── analysis_report.pdf
│       ├── measurements_summary.csv
│       └── summary_panel.png
├── scripts/
│   └── run_smoke_demo.py
├── src/
│   ├── __init__.py
│   ├── dataset_registry.py
│   ├── provenance.py
│   ├── annotation/
│   │   ├── __init__.py
│   │   ├── coordinates.py
│   │   ├── io.py
│   │   ├── manifest.py
│   │   ├── models.py
│   │   ├── workflow.py
│   │   └── wsi_format.py
│   ├── application/
│   │   ├── __init__.py
│   │   ├── pipeline.py
│   │   └── streamlit_app.py
│   ├── collagen_quantification/
│   │   ├── __init__.py
│   │   └── quantifier.py
│   ├── fibrosis_segmentation/
│   │   ├── __init__.py
│   │   ├── architectures.py
│   │   ├── baseline_loader.py
│   │   ├── losses.py
│   │   ├── metrics.py
│   │   └── trainer.py
│   ├── ingestion/
│   │   ├── __init__.py
│   │   └── loader.py
│   ├── measurement/
│   │   ├── __init__.py
│   │   └── engine.py
│   ├── molecular_integration/
│   │   ├── __init__.py
│   │   └── matcher.py
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── stain_deconv.py
│   │   └── tiling.py
│   ├── quality_control/
│   │   ├── __init__.py
│   │   └── qc_engine.py
│   ├── report_extraction/
│   │   ├── __init__.py
│   │   └── parser.py
│   ├── reporting/
│   │   ├── __init__.py
│   │   ├── exporter.py
│   │   ├── pilot_dashboard.py
│   │   └── visuals.py
│   ├── tissue_segmentation/
│   │   ├── __init__.py
│   │   └── compartments.py
│   ├── uncertainty/
│   │   ├── __init__.py
│   │   └── reliability.py
│   └── validation/
│       ├── __init__.py
│       ├── comparison.py
│       ├── execution_record.py
│       ├── inter_rater.py
│       └── provenance_tracker.py
└── tests/
    ├── conftest.py
    ├── integration/
    │   ├── test_pipeline_and_exports.py
    │   └── test_synthetic_wsi_annotation_benchmark.py
    ├── regression/
    │   ├── test_legacy_parity_and_baseline_immutability.py
    │   └── test_wsi_calibration.py
    └── unit/
        ├── test_collagen_od_consistency.py
        ├── test_compartments_collagen_measurements.py
        ├── test_dataset_registry_reports_uncertainty_molecular.py
        ├── test_expert_validation_metrics.py
        ├── test_ingestion_qc_and_tiling.py
        ├── test_pathologist_annotation_io.py
        ├── test_stage3d_edge_cases_and_coordinates.py
        ├── test_stage3e_pilot_workflow_and_reliability.py
        ├── test_stage3f_adversarial_security.py
        └── test_stage4a_output_consistency.py
```

---

## 3. Complete Source Module Inventory (32 Implementation Modules + 2 Scripts)

Full machine-readable inventory (including `__init__.py` files) is stored in [`file_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/file_inventory.csv).

| File Path | Module | Main Classes | Main Functions | Internal / External Deps | Inputs | Outputs | Status | Reuse | Concerns |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| `src/provenance.py` | Provenance | `ValueProvenance`, `ValidationMode`, `TrackedValue` | `sha256_bytes`, `sha256_file` | stdlib | Bytes, paths, values | SHA-256, `TrackedValue` | Implemented | High | Duplicated by `validation/provenance_tracker.py::ValidationTag` |
| `src/dataset_registry.py` | Governance | `AnnotationTier`, `DatasetRecord`, `DatasetRegistry` | `verify_split_leakage`, `make_group_splits` | `numpy`, `json` | `registry.json`, splits | Eligibility verdicts, leakage dict | Implemented | High | All 4 local datasets currently blocked for commercial/patent training |
| `src/ingestion/loader.py` | Ingestion | `SampleMetadata`, `WsiTile`, `IngestedImage` | `ingest_image`, `select_wsi_level_for_target_mpp`, `iter_wsi_tile_records`, `iter_wsi_tiles` | `provenance`; `openslide`, `tifffile`, `PIL`, `numpy` | Image path/bytes, `SampleMetadata` | `IngestedImage` (hierarchical MPP), `WsiTile` stream | Implemented | High | No stage-micrometer tool; no OME-XML fallback; NDPI/MRXS/SCN/BIF untested on real files |
| `src/quality_control/qc_engine.py` | Quality Control | `QualityControlReport` | `normalize_stain_key`, `evaluate_quality_control`, `evaluate_tiled_quality_control` | `ingestion`, `preprocessing.tiling`, `provenance`; `cv2`, `numpy`, `yaml` | `IngestedImage` or tiles, `SampleMetadata`, YAML configs | 15-check `QualityControlReport` | Implemented | High | **BUG:** Dead duplicate `evaluate_quality_control` at L84–96; YAML omits `.scn`/`.bif` & `max_file_bytes` unenforced |
| `src/preprocessing/stain_deconv.py` | Preprocessing | `StainDeconvolutionResult` | `compute_tissue_and_artefact_masks`, `deconvolve_stain_od`, `normalize_reinhard` | `cv2`, `numpy`, `yaml` | RGB `(H,W,3)`, stain key | Tissue/artefact masks, Ruifrok OD maps | Implemented | High | `normalize_reinhard` unused in pipeline; fixed stain matrices |
| `src/preprocessing/tiling.py` | Preprocessing | `TileSpec` | `verify_no_double_rescaling`, `compute_rescaled_effective_mpp`, `rescale_to_target_mpp`, `generate_tile_grid`, `stitch_tile_probabilities` | `numpy`, `PIL` | RGB array, MPP, tile preds | Rescaled RGB, 512×512 tiles, stitched prob map | Implemented | High | Single-level `generate_tile_grid` sets `level0_x=x0` |
| `src/tissue_segmentation/compartments.py` | Compartments | `CompartmentAvailabilityStatus`, `CompartmentUNet`, `CompartmentSegmentationResult` | `segment_compartments` | `provenance`; `torch`, `numpy` | RGB, optional ref mask or checkpoint | `CompartmentSegmentationResult` (`UNAVAILABLE` default) | Partial | Medium | **0 trained weights**; flat 7-class taxonomy conflates medullary vs cortical tubules; no tiled inference |
| `src/fibrosis_segmentation/architectures.py` | Models | `UNetBaseline`, `AttentionUNet`, `UNetPlusPlus`, `DeepLabV3Wrapper` | `count_parameters`, `build_fibrosis_model` | `torch`, `torchvision` | `(B,3,H,W)` tensors | `(B,C,H,W)` logits | Partial | High | Only `UNetBaseline` trained; `deeplabv3_plus` wraps DeepLabV3-ResNet50 (not V3+) |
| `src/fibrosis_segmentation/baseline_loader.py` | Inference | `BaselineInferenceResult` | `load_verified_baseline_unet`, `load_ensemble_unets`, `predict_probability_map` | `architectures`, `tiling`, `provenance`; `torch`, `yaml`, `PIL` | RGB array, MPP, checkpoint | Verified model, prob map & binary mask | Implemented | High | Binary 1-channel sigmoid only; defaults to CPU |
| `src/fibrosis_segmentation/losses.py` | Losses | — | `soft_dice_loss`, `bce_dice_loss`, `focal_dice_loss`, `tversky_loss`, `get_loss_fn` | `torch` | Binary logits & targets | Scalar loss | Partial | Medium | Binary only; lacks multi-class CE + macro-Dice/Focal |
| `src/fibrosis_segmentation/metrics.py` | Metrics | `SegmentationMetrics` | `compute_binary_segmentation_metrics` | `cv2`, `numpy` | Binary pred & GT masks | Dice, IoU, BF1, HD95 | Implemented | High | Binary only |
| `src/fibrosis_segmentation/trainer.py` | Training | `TrainingConfig`, `FibrosisTrainer` | `train` | `dataset_registry`, `fibrosis_segmentation.*`, `provenance`; `torch` | In-memory numpy arrays, split metadata | `checkpoint_best.pt`, `training_summary.json` | Experimental | Low | Binary-only; loads full dataset into RAM; no AMP, no augmentation, no grad accum; disconnected |
| `src/collagen_quantification/quantifier.py` | Collagen | `CollagenQuantificationResult` | `quantify_collagen_staining` | `stain_deconv`, `provenance`, `qc_engine`; `cv2`, `numpy` | RGB, stain, eligible mask, OD policy | Collagen mask, intensity map, OD histogram | Implemented | High | Classical heuristic unvalidated against pathologist collagen masks |
| `src/measurement/engine.py` | Measurement | `DenominatorMeasurement`, `MaskAgreementResult`, `QuantificationAgreementStats`, `QuantitativeMeasurementReport` | `compute_mask_spatial_agreement`, `compute_quantitative_measurements`, `aggregate_tiled_measurements`, `compute_quantification_agreement` | `provenance`, `compartments`; `numpy` | Masks or tile counts, MPP X/Y | 4-denominator $\text{mm}^2$ & % report | Implemented | High | No explicit $\mu\text{m}^2$ area fields; no calibration uncertainty; Lin's CCC `ddof=0` vs `ddof=1` in `validation` |
| `src/uncertainty/reliability.py` | Uncertainty | `ReliabilityTier`, `ReliabilityAssessment` | `compute_tta_uncertainty`, `compute_ensemble_uncertainty`, `assess_prediction_reliability` | `baseline_loader`, `engine`, `qc_engine`; `torch`, `numpy` | QC, prob map, TTA/ensemble stats | `ReliabilityTier`, rejection flag, heatmap | Experimental | Medium | Thresholds uncalibrated vs real errors; `prob_map=None` in large tiled WSI triggers false `REFUSED` |
| `src/report_extraction/parser.py` | Report NLP | `ComparisonStatus`, `EvidenceSpan`, `ExtractedReportFindings`, `ComparisonRow`, `ReportComparisonResult` | `extract_text_from_file`, `parse_biopsy_report_text`, `reconcile_report_with_image` | `engine`, `provenance`, `qc_engine`, `compartments`; stdlib (`zipfile`, `xml`, `zlib`) | TXT/MD/DOCX/PDF/img report + measurements | Verbatim spans & reconciliation rows | Implemented | High | `pypdf`/`tesseract` absent locally; relies on regex & pure-Python PDF stream parsing |
| `src/molecular_integration/matcher.py` | Molecular | `MolecularGeneCorrelation`, `MolecularIntegrationResult` | `analyze_matched_molecular_data` | `provenance`; `numpy`, `pandas` | Pre-built paired DataFrame | Per-gene Pearson `r` & Spearman `rho` (`EXPERIMENTAL`) | Experimental | Medium | No H5/AnnData/MTX/GTF loader, no normalization/DE/FDR, missing `TIMP1`, no p-values |
| `src/reporting/exporter.py` | Reporting | `ProvenanceLedger` | `generate_pdf_report`, `export_analysis_outputs` | `provenance`, `visuals`; `reportlab`, `sqlite3`, `PIL` | Payload dict, masks, output dir | PNG, JSON, CSV, PDF, SQLite rows | Implemented | High | **BUG:** Missing `ValueProvenance` import (L355/357 crash when `measurements=None`); omits molecular PDF section & red banner; SQLite has no hash chain |
| `src/reporting/visuals.py` | Visuals | — | `render_mask_overlay`, `render_uncertainty_overlay`, `render_summary_panel` | `provenance`; `numpy`, `PIL` | RGB, masks, heatmap, mode | Banner-stamped overlays & 2×2 panel | Implemented | High | No multi-class compartment overlay or scale bar |
| `src/reporting/pilot_dashboard.py` | Pilot Ops | `PilotDashboardSummary` | `build_pilot_dashboard` | stdlib | Case dicts | Throughput Markdown/dict | Implemented | High | Disconnected from UI/pipeline |
| `src/annotation/models.py` | Annotation | `AnnotationClass`, `ReviewStatus`, `AnnotationGeometryType`, `CoordinateSpace`, `PathologistAnnotation`, `SlideAnnotationPackage` | — | `numpy`, stdlib | Annotation metadata & coords | Validated annotation dataclasses | Implemented | High | Missing `medulla` class; disconnected from `compartments.py` |
| `src/annotation/coordinates.py` | Annotation | — | `pixels_to_physical_um`, `physical_um_to_pixels`, `tile_to_slide_level0`, `slide_level0_to_tile`, `scale_coordinates_by_downsample`, `level0_to_level_k`, `level_k_to_level0`, `validate_polygon_geometry` | `numpy`, `shapely` | Coords, downsamples, rings | Transformed coords, validity tuple | Implemented | High | **BUG:** Missing `Optional` import in type hints |
| `src/annotation/io.py` | Annotation | — | `export_to_geojson`, `import_from_geojson`, `rasterize_annotations_to_mask`, `export_to_raster_mask`, `import_from_raster_mask` | `annotation.coordinates`, `annotation.models`; `cv2`, `numpy` | `SlideAnnotationPackage`, GeoJSON, PNG/TIF/NPY | GeoJSON, 2D boolean masks | Implemented | High | **BUG:** `rasterize_annotations_to_mask` ignores `ann.coordinate_space`; binary mask only |
| `src/annotation/wsi_format.py` | Annotation | — | `export_to_wsi_image_format`, `import_from_wsi_image_format` | `annotation.models`; `json`, `numpy` | `SlideAnnotationPackage`, JSON | `WSI_CARTESIAN_IMAGE_V1` JSON | Implemented | High | **BUG:** `import_from_wsi_image_format` crashes on 4D `MULTIPOLYGON` |
| `src/annotation/manifest.py` | Pilot Gov | `InclusionStatus`, `PilotCaseManifest`, `PilotCohortManifest` | — | stdlib | Case metadata, JSON/CSV | PII-screened allowlisted manifests | Implemented | High | Standalone/disconnected from UI |
| `src/annotation/workflow.py` | Pilot Gov | `BlindingMode`, `WorkflowState`, `AdjudicationRecord`, `CaseAnnotationSession` | — | `annotation.models`; `numpy` | Rater packages, roles | Blinded views, consensus package | Implemented | High | Adjudicator `get_package_for_user` only returns `rater_1_package`; in-memory only |
| `src/validation/comparison.py` | Validation | `ClassValidationResult`, `CohortValidationSummary` | `compare_expert_vs_ai`, `compute_lin_ccc`, `summarize_cohort_validation`, `align_and_compare_expert_vs_ai` | `numpy`, `cv2`, `math` | Pred & ref binary masks | Dice/IoU/CCC/Bland-Altman cohort summary | Implemented | High | Tie-unaware Spearman; `ddof=1` CCC differs from `engine.py`; disconnected |
| `src/validation/inter_rater.py` | Validation | `InterRaterComparisonResult`, `CohortInterRaterSummary` | `compute_pixel_cohens_kappa`, `compare_inter_rater_annotations`, `summarize_cohort_inter_rater_agreement` | `validation.comparison`; `numpy`, `math` | Two rater binary masks | Kappa, Dice, CCC, Bland-Altman w/ 95% CI | Implemented | High | Binary class-by-class only; standalone |
| `src/validation/execution_record.py` | Audit Ledger | `ValidationExecutionRecord`, `ValidationRecordLedger` | — | stdlib (`hashlib`, `json`) | Validation metrics & checkpoint SHA | Hash-chained `validation_runs.jsonl` | Implemented | High | Strong tamper detection, but disconnected from `pipeline.py` & SQLite ledger |
| `src/validation/provenance_tracker.py` | Provenance | `ValidationTag` | `tag_value` | stdlib | Values & tag | Tagged dict | Implemented | Low | Duplicates `src/provenance.py` |
| `src/application/pipeline.py` | Orchestrator | `AnalysisPipelineResult` | `run_analysis_pipeline` | 11 internal packages; `torch`, `numpy`, `pandas` | Image, `SampleMetadata`, optional report/molecular/ref_mask | `AnalysisPipelineResult` & JSON payload | Implemented | High | **BUGS:** Tiled scratch drops measurements (L296); full tile list in RAM (L139); large tiled canvas=`None` triggers false `REFUSED` (L319); no `compartment_checkpoint_path` |
| `src/application/streamlit_app.py` | Web UI | — | `main` | `pipeline`, `dataset_registry`, `loader`, `provenance`, `exporter`, `visuals`; `streamlit`, `plotly`, `pandas` | Interactive uploads | 6-page local workbench | Implemented | Medium | Omits `.scn`/`.bif`, tiled WSI options, compartment/annotation/validation tabs |
| `scripts/run_smoke_demo.py` | Demo | — | `main` | `pipeline`, `loader`, `exporter`; `numpy`, `PIL` | Synthetic fixtures | `outputs/smoke_*` | Implemented | Medium | Synthetic only; `smoke_scratch_uncalibrated/measurements_summary.csv` predates Stage 4A |
| `WSI_CALIBRATION_TESTS.py` | Tests | — | 6 WSI tests | `pipeline`, `baseline_loader`, `loader`, `tiling`, `provenance`, `qc_engine`; `pytest`, `tifffile` | Synthetic pyramidal TIFFs | Test verdicts | Implemented | High | Re-exported in `tests/regression/test_wsi_calibration.py` |
