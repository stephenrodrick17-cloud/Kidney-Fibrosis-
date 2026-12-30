# 01 — Complete Repository Inventory

**Audit scope:** `D:\patent` at the `renalfibro-reliability-dev` branch snapshot reviewed for this audit.  
**Mode:** Read-only source/document inspection. No source, dataset, checkpoint, or configuration files were changed.  
**Evidence labels:** *Implemented and wired* means present in the current V3 UI-to-pipeline path; it does not mean scientifically validated.

## Executive inventory

The repository is a multi-generation research workspace, not a single small application. A recursive source-path inventory found **250 Python files outside `.venv`, `.git`, bytecode and pytest-cache directories**. Counts by top-level Python area were: `RenalFibro_AI_v2` 144; `NRM2_KidneyFibro_AI` 52; `stage2A_audit` 12; `scratch` 8; `prototype` 5; `stage_FA` 5; `qc_collagen` 2; `stage_DEMO` 2; `stage_PCT` 2; `stage_PLAUS` 2; `stage_PXY` 2; `stage_SHOWCASE` 2; `stage1_expression` 1; `stage1b_expression` 1; `stage0_audit` 1; `stage_G2` 1; `stage_DISC` 1; `stage1d_confirm` 2; `stage1d_freeze` 1; `stage1d_freeze_baselines` 1; and root-level scripts 3. Counts describe filenames, not whether each file is live or connected.

The current application is under `RenalFibro_AI_v2`. Its `src` tree contains 59 Python files, the test tree 20, and `scripts` 3. Several root folders contain large data, exports, archives, prior experiments, or patent-preparation material. In particular, `plan_a_plan_b` is a very large data/results area. The audit inventoried its presence but did **not** recursively decode image, mask, WSI, or archive contents. That limitation is deliberate given the unresolved data-use provenance recorded in the repository.

## Active application and execution boundary

The active workbench entry point is `RenalFibro_AI_v2/src/application/streamlit_app.py:72` (`main`; direct module guard at line 399). `README.md` documents launch as `python -m streamlit run src/application/streamlit_app.py`; `pyproject.toml` does not register a console-script entry point. The UI imports and calls `run_v3_integrated_analysis` (`v3_orchestrator.py:159`); the V3 orchestrator calls `run_analysis_pipeline` (`pipeline.py:528`) for histology. This is the current supported execution path observed in source, not a claim that the UI was launched during this audit.

The V3 workbench has ten pages: case/image upload; quality/calibration; fibrosis/collagen; compartments; molecular upload/QC; spatial transcriptomics; histology–molecular association; report export; annotation dashboard; and model/provenance management. Pages 1, 5, 7 and 8 invoke V3 functions. Page 9 currently calls `build_pilot_dashboard([])` with an empty collection; it is not a populated annotation/validation application. Page 10 constructs the local database and displays its tables/hash-chain status.

## Current V2/V3 source packages and responsibilities

| Package / file family | Principal contents and functions | Runtime status |
|---|---|---|
| `src/application` | `streamlit_app.py`; `v3_orchestrator.py:159`; `pipeline.py:113` tiled branch and `:528` image pipeline | V3 UI -> V3 orchestration -> V2 histology pipeline is active. |
| `src/ingestion` | `loader.py:197` standard-image/WSI ingestion, `:443` level selection, `:494` WSI tile iterator; `calibration.py:129`, `:307`, `:390` stage calibration, resolution and area conversion | Active for UI histology inputs. |
| `src/quality_control` | `qc_engine.py:262` image/stain/scale/OOD gate and `:326` streaming QC accumulator | Active; rules are heuristics, not validated acceptance criteria. |
| `src/preprocessing` | `stain_deconv.py:33`, `:74`, `:133` tissue masks, OD and optional Reinhard normalization; `tiling.py:28`, `:59`, `:74`, `:104`, `:155` MPP checks, resampling, padding, tiling and stitching | Tissue masks/resampling/tiling are active. Reinhard normalization is present but is not called by active inference. |
| `src/fibrosis_segmentation` | `architectures.py:11`, `:31`, `:94`, `:149`, `:191`; `baseline_loader.py:46`, `:104`; `trainer.py`; `losses.py`; `metrics.py` | Frozen U-Net inference is active. Alternative architectures, training and metrics are research interfaces, not an active UI training flow. |
| `src/tissue_segmentation` | Seven-class compartment U-Net scaffold and `segment_compartments` | Caller-supplied reference labels can produce denominators. No validated checkpoint is in the current asset inventory; ordinary run is `UNAVAILABLE`. |
| `src/collagen_quantification` | `quantifier.py:77` stain-specific classical stain-area estimator | Active for supported stains, independently of U-Net mask; not collagen mass. |
| `src/measurement` | `engine.py:143`, `:282`, `:336`, `:553`, `:704` denominator, agreement, physical area and cohort-agreement calculations | Active for whole-image/eligible-tissue calculations; anatomy-dependent denominators require labels/weights. |
| `src/uncertainty` | `reliability.py:103`, `:160`, `:196` TTA, ensemble and selective reliability decision | Active decision and entropy path; optional TTA/ensemble are not enabled by default in UI. |
| `src/report_extraction` | `parser.py:114`, `:128`, `:174`, `:240`, `:382` text extraction, parsing and report/image reconciliation | Active only when report text/path is supplied through API; not required for normal UI analysis. |
| `src/molecular_integration` | `ingestion.py:120`, `:197`, `:241`, `:285`; `preprocessing.py:49`, `:114`, `:163`, `:201`, `:257`; `spatial.py`; `association.py:126`; disabled predictor in `multimodal_disabled.py:44` | Measured-input ingestion/QC/associations are active; image-to-gene inference is blocked/disabled. |
| `src/data_model` | `schema.py:61`, `:81`; `database.py:38`, `:385`, `:475`, `:720`, `:750` | V3 15-table local SQLite and hash-chain code are active when persistence is requested. |
| `src/reporting` | `exporter.py:26`, `:164`, `:399`; `v3_integrated_report.py:121`, `:520`; `visuals.py`; `pilot_dashboard.py` | V2 and V3 report bundle exporters are present; V3 export is wired to the UI. |
| `src/annotation` | Annotation data models, coordinate transforms, GeoJSON/WSI-format import/export, rasterization, manifest and workflow | Functional supporting modules and synthetic tests; no populated pathologist cohort is wired into the current workbench. |
| `src/validation` | Expert-mask comparison, cohort summary, inter-rater statistics, execution records and provenance tags | Calculators/workflow scaffolds; not evidence of an actual independent expert cohort. |
| `src/provenance.py` | Value provenance tags, readiness/mode enums and SHA-256 helpers | Shared infrastructure. |

## Configuration, dependencies and tests

Configuration files: `config/model_config.yaml` (absolute checkpoint/OOD paths, expected hashes, inference target, threshold, training defaults); `config/quality_control.yaml` (heuristic image/QC limits); `config/stain_config.yaml` (stain support and matrices); and `config/molecular_panel.yaml` (candidate genes). `pyproject.toml` declares Python `>=3.11` and runtime libraries; `requirements.txt` adds pytest. No packaging console entry point is declared.

The current test tree has 20 Python files including `conftest.py`, and 19 collected test modules; they are grouped under `tests/unit`, `tests/integration` and `tests/regression`. They cover ingestion/QC/calibration, tiling, model/data registry, annotation I/O, metric edge cases, compartments, collagen, molecular code, V3 integration, exports, checkpoint immutability and synthetic WSI geometry. The synthetic WSI integration test explicitly labels its data synthetic. The main integration test constructs synthetic inputs and substitutes/patches QC assumptions; passing those tests is software evidence only.

### Complete current source-file inventory

The following is the complete `RenalFibro_AI_v2/src` Python inventory at the reviewed snapshot. Package `__init__.py` files provide package setup/re-exports; all other roles are identified by their module names and the source mapping above.

| Package | Files and purpose |
|---|---|
| Root | `src/__init__.py` (package); `src/dataset_registry.py` (dataset registration/split governance); `src/provenance.py` (value provenance, readiness enums and hashing). |
| Annotation | `src/annotation/__init__.py`; `coordinates.py` (coordinate transforms); `io.py` (annotation import/export); `manifest.py` (annotation manifest); `models.py` (annotation data structures); `workflow.py` (annotation workflow); `wsi_format.py` (WSI-format annotation handling). |
| Application | `src/application/__init__.py`; `pipeline.py` (image/WSI analysis); `streamlit_app.py` (active UI); `v3_orchestrator.py` (integrated report and modalities). |
| Collagen | `src/collagen_quantification/__init__.py`; `quantifier.py` (OD/colour/Otsu stain-area estimator). |
| Data model | `src/data_model/__init__.py`; `database.py` (SQLite persistence/hash chain); `schema.py` (relational schema/data types). |
| Fibrosis segmentation | `src/fibrosis_segmentation/__init__.py`; `architectures.py` (U-Net and alternatives); `baseline_loader.py` (verified checkpoint/inference); `losses.py` (training losses); `metrics.py` (pixel/boundary metrics); `trainer.py` (training scaffold). |
| Ingestion | `src/ingestion/__init__.py`; `calibration.py` (MPP/stage calibration); `loader.py` (image and WSI ingestion, pyramid and tiles). |
| Measurement | `src/measurement/__init__.py`; `engine.py` (denominators, area, aggregation and agreement). |
| Molecular | `src/molecular_integration/__init__.py`; `association.py` (paired image-expression analysis); `ingestion.py` (RNA/AnnData/Visium inputs); `matcher.py` (sample/patient matching); `multimodal_disabled.py` (explicitly disabled image-to-gene predictor); `preprocessing.py` (expression QC/normalization/DE); `spatial.py` (spatial transcriptomic coordinates/analysis). |
| Preprocessing | `src/preprocessing/__init__.py`; `stain_deconv.py` (tissue masks, OD, optional Reinhard); `tiling.py` (MPP-aware resize, tile/pad/stitch). |
| QC | `src/quality_control/__init__.py`; `qc_engine.py` (stain/image/scale/OOD checks and QC reports). |
| Report extraction | `src/report_extraction/__init__.py`; `parser.py` (PDF/DOCX/text extraction, biopsy report parsing/reconciliation). |
| Reporting | `src/reporting/__init__.py`; `exporter.py` (V2 formats); `pilot_dashboard.py` (pilot summary view); `v3_integrated_report.py` (V3 report/export); `visuals.py` (summary panels). |
| Tissue segmentation | `src/tissue_segmentation/__init__.py`; `compartments.py` (compartment model/inference); `trainer.py` (compartment training scaffold). |
| Uncertainty | `src/uncertainty/__init__.py`; `reliability.py` (entropy/TTA/ensemble and selective decisions). |
| Validation | `src/validation/__init__.py`; `comparison.py` (reference-mask comparison); `execution_record.py` (run provenance); `inter_rater.py` (inter-rater statistics); `provenance_tracker.py` (validation/value provenance). |

### Current tests and utility scripts

| Path | Test/utility purpose |
|---|---|
| `tests/conftest.py` | Shared fixtures. |
| `tests/integration/test_pipeline_and_exports.py` | Synthetic pipeline/report/export integration. |
| `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | Synthetic WSI and annotation geometry/memory behavior. |
| `tests/regression/test_legacy_parity_and_baseline_immutability.py` | Legacy parity and checkpoint immutability. |
| `tests/regression/test_wsi_calibration.py` | Pyramid/MPP calibration regressions. |
| `tests/unit/test_collagen_od_consistency.py` | Collagen OD consistency. |
| `tests/unit/test_compartments_collagen_measurements.py` | Compartment and measurement edge behavior. |
| `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | Registry, reports, reliability, molecular contracts. |
| `tests/unit/test_expert_validation_metrics.py` | Validation metric calculations. |
| `tests/unit/test_ingestion_qc_and_tiling.py` | Ingestion/QC/tiling behavior. |
| `tests/unit/test_pathologist_annotation_io.py` | Annotation file I/O. |
| `tests/unit/test_stage_v3f0_audit_corrections.py` | V3-F0 audit regression fixes. |
| `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | Coordinate/edge cases. |
| `tests/unit/test_stage3e_pilot_workflow_and_reliability.py` | Pilot workflow and reliability. |
| `tests/unit/test_stage3f_adversarial_security.py` | Adversarial-input regression tests. |
| `tests/unit/test_stage4a_output_consistency.py` | Cross-output consistency. |
| `tests/unit/test_stage5a_stabilisation_and_calibration.py` | WSI streaming/calibration regressions. |
| `tests/unit/test_v3_integrated_platform.py` | V3 integrated platform. |
| `tests/unit/test_v3f1_evaluation_workflow.py` | Evaluation workflow. |
| `tests/unit/test_v3f1_1_forensic_reconciliation.py` | Forensic metric/metadata reconciliation. |
| `scripts/reconcile_v3f1_audit.py` | V3F1 reconciliation utility. |
| `scripts/run_smoke_demo.py` | Synthetic smoke demonstration. |
| `scripts/run_v3f1_evaluation.py` | Historical multi-image evaluation runner; contains the separately documented historical OOD/MPP/slide-ID defects. |

### Separate legacy `NRM2_KidneyFibro_AI` inventory

This is a distinct, non-imported prototype (52 Python files), not the active application. Its files are:

* `app/streamlit_app.py`; `analysis/pipeline.py`.
* `preprocessing/image_loader.py`, `image_quality.py`, `mpp_manager.py`, `stain_metadata.py`, `tiling.py`, `tissue_detection.py`, `wsi_loader.py`.
* `models/anatomical/segmentation_interface.py`; `models/fibrosis/fibrosis_interface.py`; `models/renfast/checkpoint_verification.py`, `inference.py`, `model_loader.py`; package `__init__.py` files.
* `quantification/area_calculator.py`, `compartment_quantification.py`, `fibrosis_percentage.py`, `uncertainty.py`; `aggregation/tile_aggregation.py`, `slide_aggregation.py`.
* `reference/cohort_comparison.py`, `reference_manager.py`, `reference_statistics.py`, `reference_validation.py`; `audittrail/reproducibility.py`.
* `reporting/html_report.py`, `json_report.py`; `visualization/heatmap.py`, `mask_overlay.py`, `slide_visualization.py`.
* `tests/test_checkpoint.py`, `test_model.py`, `test_pipeline.py`, `test_preprocessing.py`, `test_quantification.py`, `test_reference.py`, `test_reporting.py`, `test_tiling.py`.

These legacy file families respectively implement UI/orchestration, image preprocessing/MPP/WSI support, model interfaces and checkpoint verification, area/compartment/uncertainty measurements, tile/slide aggregation, reference comparisons, audit records, reports/visualizations and prototype tests. Remaining files in those package directories are `__init__.py`.

## Checkpoints and model assets

The current recursive extension-filtered inventory found five `.pt`/`.pth` checkpoint/model files:

1. Active configured frozen RENFAST baseline: `stage2A_audit/renfast_baseline_run/checkpoint_best.pt`, SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.
2. Two optional Phase-C U-Net seeds in `stage2A_audit/`, configured as ensemble members.
3. A frozen expression-model state in `stage1d_freeze/`.
4. An ImageNet ResNet-50 weight file in the expression experiment cache.

The currently active U-Net checkpoint hash was recomputed read-only during this audit and matches the configured value. The checkpoint loader verifies the configured hash before loading. No model was loaded or trained for this audit.

## Historical, prototype and disconnected areas

| Area | Role and boundary |
|---|---|
| `NRM2_KidneyFibro_AI` | Earlier, separate Streamlit prototype with its own preprocessing, model, quantification, aggregation, reporting and tests. It is not imported by the current V3 workbench. |
| `stage2A_audit` | RENFAST training/evaluation source, benchmark records, frozen baseline, Phase-C seeds and OOD reference statistics. Historical evaluation artifacts are not equivalent to current application validation. |
| `stage1_expression`, `stage1b_expression`, `stage1c_confirm`, `stage1d_*` | Separate image-feature/spatial-expression experiments. Stage-1 Gate A failed; an image-to-gene probe was subsequently disabled. These are not the current fibrosis measurement model. |
| `prototype`, `scratch`, `qc_collagen`, `stage_*`, `working` | Legacy demonstrations, research scripts, sample data or stage-specific experiments; no active V3 imports were established for their core scripts. |
| `PATENT_CLAIM_TO_CODE_AUDIT.md`, `RENALFIBRO_AI_PATENTABILITY_AND_NOVELTY_AUDIT.md`, project/stage reports and `CODEBASE_DISCOVERY_AUDIT/` | Existing secondary documentation. This audit cross-checks claims against current code and does not treat prior reports as source proof. |

## Inventory limits and preservation note

Data archives, large image/result collections and binary models were not decoded, opened as slide images, or exhaustively byte-validated. The only binary check performed here was the active baseline file hash. The existing worktree was already dirty before this audit; no pre-existing modifications were reverted or changed. The 14 deliverables in this folder are the only intended additions for the current request.

