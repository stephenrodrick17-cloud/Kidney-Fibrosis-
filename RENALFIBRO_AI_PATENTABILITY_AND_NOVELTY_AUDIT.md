# RenalFibro-AI — Technical Implementation, Novelty and Indian Patentability Audit

**Purpose:** Read-only technical and patent-technology assessment for research and discussion with an Indian patent professional.  
**Scope:** Repository source, tests, configuration, model/evaluation artifacts, existing technical reports, and a bounded public-source prior-art/legal search.  
**Status:** Preliminary engineering assessment, not legal advice, a freedom-to-operate opinion, or a filing-ready specification.

## 1. Executive summary

RenalFibro-AI is a research software project for processing stained kidney-biopsy images. Its operational core is a frozen U-Net fibrosis-probability model surrounded by image ingestion, stain/tissue/quality checks, calibrated or explicitly uncalibrated measurement, classical collagen-associated colour/optical-density analysis, reliability statuses, and JSON/CSV/PDF reporting. A separate V4 research branch adds deterministic tissue partitioning and a synthetic-tested WSI tiling/stitching framework. The molecular module analyzes supplied matched expression measurements; it does not infer gene expression from an image.

The strongest evidence is for **software operation**, not for a new invention or clinical performance:

- The frozen baseline is real, hash-addressed, and has a training script and recorded test results. On the specified RENFAST test split, image-macro Dice was 0.9153 versus 0.8417 for the fixed colour baseline. The split consists of filename families, not verified independent patients/slides; the project explicitly reports no external clinical validation.
- The main v2 pipeline implements stain and image-quality gating, MPP-aware rescaling, WSI tile processing, several separately named denominators, separate AI and classical collagen outputs, uncertainty/rejection labels, and provenance-aware exports. Most software tests use synthetic fixtures or analytical invariants.
- The V4 anatomy interfaces are not equivalent to trained segmenters. The registered glomerulus, tubule and vessel candidates lack weights; cortex/medulla is experimental/unavailable. The tissue foreground module is deterministic colour/intensity thresholding. Candidate interstitium is subtraction of supplied masks, not a learned interstitial detector.
- V4 WSI tile extraction and blending are implemented and tested synthetically, but full-slide reconstruction allocates full-size float arrays in RAM. The standalone memmap helper is not wired into the reconstructor. The WSI baseline adapter does not perform target-MPP selection/rescaling or verify the checkpoint hash.
- A scale-definition issue remains: active v2 configuration and pipeline call the model target **4.1 µm/px**, while a V4 forensic note claims the baseline training target was **0.50 µm/px**. The baseline training script trains on 512-pixel crops and does not record physical MPP. The repository therefore does not establish that the trained model has a known, validated physical scale. This must be resolved from source dataset metadata and actual training inputs before making physical-scale claims.
- The scientific combination is not established as novel. Deep-DUET, DLRS, renal fibrosis quantification publications, compartment segmentation, and two Chinese patent publications overlap materially with proposed concepts. Most importantly, CN122089696A describes several elements close to RenalFibro-AI's contemplated combination (stain normalization, multi-component segmentation, cortex/fibrosis area ratio, heatmap and longitudinal analysis). Its present legal status and any family rights in India require patent-agent verification.
- Indian patentability cannot be concluded. A software claim faces Section 3(k); a claim framed as a diagnostic method raises Section 3(i); novelty/inventive step and sufficiency require counsel's claim-specific analysis under Sections 2, 10 and the applicable rules/guidelines. Technical wording or adding generic hardware does not cure these issues.

**Recommendation: NO-GO for a filing-ready application or broad claim on the current disclosure.** There is enough concrete implementation to consult a registered Indian patent agent now, urgently and confidentially, for disclosure/publication triage and a focused search. Do not assume a provisional filing is strategically safe: first establish prior public disclosure dates, title/ownership, dataset and model rights, and the precise claim distinction over the prior art. Continue technical development before asserting an inventive mechanism or clinical benefit.

### Requested final verdict

| Question | Evidence-based answer |
|---|---|
| A. What is implemented? | Frozen binary fibrosis U-Net inference; QC and stain gates; MPP/WSI ingestion and v2 streaming; separate collagen-associated stain estimates; multi-denominator reporting; uncertainty and rejection states; SHA-256/provenance and JSON/CSV/PDF outputs; experimental matched-data correlations. V4 adds deterministic tissue masks and synthetic-tested WSI infrastructure. |
| B. What may be worth investigating? | A **specific, empirically validated measurement-acceptance mechanism** that combines stain/tissue eligibility, scale verification, denominator integrity and calibrated uncertainty to decide whether to accept, qualify or refuse a quantitative output. The code has pieces of this, but neither a unique mechanism nor measurable benefit is established. |
| C. What is conventional or not shown novel? | U-Net segmentation, thresholding, optical-density/color separation, entropy/TTA/ensembles, OOD scoring, tiled WSI inference, overlap blending, pixel-area percentages, generic provenance hashes and PDF/CSV reports are known techniques. Renal fibrosis quantification, compartment segmentation and automated whole-slide assessment are also established areas. |
| D. What exact development should be prioritized? | Resolve scale provenance; define a reproducible state machine with prespecified thresholds; validate selective output against patient/slide-level annotations on independent stain/scanner/site cohorts; measure error-versus-coverage and physical-area invariance; make full-WSI reconstruction genuinely out-of-core; clear all data/model rights. |
| E. Consult agent or file now? | **Consult an Indian patent agent now** for confidential disclosure, ownership, prior-art and filing-date triage. **Do not file based on this report alone.** The current evidence does not support a defensible, filing-ready claim set or an affirmative patentability opinion. |

## 2. Inspection scope and repository inventory

### 2.1 What was inspected

The repository was recursively inventoried for Python, notebooks, configuration, tests, project documentation, model/checkpoint artifacts and generated evidence. The source and test modules were inspected for the active v2 pipeline, training/evaluation workflow, V4 anatomy/WSI implementation, and related reporting/data paths. Existing audit/release reports were treated as **claims to cross-check**, not as proof that described functionality exists.

The recursive inventory found approximately **30,476 files** after excluding `.git`, `.venv`, `__pycache__`, test caches, installed package source, and common dependency directories. It includes a large number of image/data assets (for example 27,235 `.png` files and hundreds of TIFF files); individual specimen/image filenames are deliberately not reproduced here. No `.ipynb` notebooks were found. There are 250 in-scope Python files: 197 non-empty and 53 empty, including 44 empty modules and eight empty test stubs in the separate `NRM2_KidneyFibro_AI` scaffold and one empty V4 measurement initializer. “Empty” here means zero-byte source, not a working implementation.

The active v2 project subtree contains 144 Python files, 157 Markdown files, 61 CSV files, 18 JSON files, five TXT files, four YAML files and one TOML file (counts from the recursive project inventory, including tests and project records). Other files include model weights, slide/image datasets, tables, run logs, reports and third-party executable/binary assets. Binary data were inventory-counted but not exhaustively decoded or clinically interpreted.

### 2.2 Major code and evidence areas

| Area | Purpose and audit treatment |
|---|---|
| [`RenalFibro_AI_v2/src/`](./RenalFibro_AI_v2/src/) | Main application: application orchestration, ingestion, QC, segmentation, measurement, uncertainty, molecular companion, validation and reporting. |
| [`RenalFibro_AI_v2/config/`](./RenalFibro_AI_v2/config/) | Model/checkpoint paths and hashes, target MPP, stain and QC configuration. |
| [`RenalFibro_AI_v2/tests/`](./RenalFibro_AI_v2/tests/) | Unit, integration and regression tests; most feature tests are synthetic or analytical, not patient-level clinical validation. |
| [`stage2A_audit/`](./stage2A_audit/) | RENFAST training/evaluation scripts, model checkpoint, Phase A and Phase C test evidence, uncertainty/OOD and robustness reports. |
| [`RenalFibro_AI_v2/V4_Independent_Research/src/`](./RenalFibro_AI_v2/V4_Independent_Research/src/) | Separate V4 anatomy, coordinate, WSI extraction/reconstruction and reporting research implementation; not the ordinary v2 application path. |
| [`RenalFibro_AI_v2/V4_Independent_Research/tests/`](./RenalFibro_AI_v2/V4_Independent_Research/tests/) | V4 synthetic geometry, mask, registry and WSI tests. |
| [`RenalFibro_AI_v2/V4_Independent_Research/releases/`](./RenalFibro_AI_v2/V4_Independent_Research/releases/) | Test matrices and audit reports. Findings were checked against current code where possible; e.g., the V4 memory and MPP reports are consistent with relevant source. |
| [`RenalFibro_AI_v2/documentation/`](./RenalFibro_AI_v2/documentation/) and [`patent_prep/`](./patent_prep/) | Internal project status, prior-art leads, patent preparation, limitations and permissions records; not legal authority. |
| `stage*`, `prototype/`, `scratch/`, and root-level scripts | Separate experiments, prototypes, evaluation scripts or scratch utilities; not assumed to be wired into the active v2 application. |
| `NRM2_KidneyFibro_AI/` | Largely empty scaffold; must not be presented as functioning pipeline code. |
| `plan_a_plan_b/`, `data/`, `data_confirm/`, `external_datasets/`, stage data folders | Dataset/image/slide assets. Names and patient-level content are omitted for privacy. Permissions and provenance are unresolved in project records. |

### 2.3 Inventory limitations

The inventory is comprehensive for source/config/test paths, but this was **not** a byte-by-byte forensic review of every image, external dataset, executable, binary library, environment package, or all generated result files. Nor was every narrative document independently read end-to-end; relevant technical and patent documents were examined. Counts and file extensions do not establish provenance, licensing, or biological validity. No claim is made that every binary asset was opened. Existing detailed inventories include [`file_inventory.csv`](./RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/file_inventory.csv) and V4 release inventory CSVs; check them against a clean version-controlled release before any technical deposit.

### 2.4 Python source and test inventory

The following is the recursive Python inventory (paths relative to repository root), grouped by purpose. Directory/group labels indicate type and purpose; `EMPTY` means a zero-byte scaffold/stub, not third-party source. These are project scripts/modules/tests unless noted. Third-party dependencies are imported from declared packages rather than included as Python source; separate external binaries are listed in project inventory records.

**Main v2 implementation and QC utilities — operational application, research analysis, ingestion, segmentation, measurements, validation and reporting:**

```text
qc_collagen/run_qc_collagen.py
qc_collagen/review/review_qc_collagen.py
RenalFibro_AI_v2/scripts/reconcile_v3f1_audit.py
RenalFibro_AI_v2/scripts/run_smoke_demo.py
RenalFibro_AI_v2/scripts/run_v3f1_evaluation.py
RenalFibro_AI_v2/src/__init__.py
RenalFibro_AI_v2/src/dataset_registry.py
RenalFibro_AI_v2/src/provenance.py
RenalFibro_AI_v2/src/annotation/__init__.py
RenalFibro_AI_v2/src/annotation/coordinates.py
RenalFibro_AI_v2/src/annotation/io.py
RenalFibro_AI_v2/src/annotation/manifest.py
RenalFibro_AI_v2/src/annotation/models.py
RenalFibro_AI_v2/src/annotation/workflow.py
RenalFibro_AI_v2/src/annotation/wsi_format.py
RenalFibro_AI_v2/src/application/__init__.py
RenalFibro_AI_v2/src/application/pipeline.py
RenalFibro_AI_v2/src/application/streamlit_app.py
RenalFibro_AI_v2/src/application/v3_orchestrator.py
RenalFibro_AI_v2/src/collagen_quantification/__init__.py
RenalFibro_AI_v2/src/collagen_quantification/quantifier.py
RenalFibro_AI_v2/src/data_model/__init__.py
RenalFibro_AI_v2/src/data_model/database.py
RenalFibro_AI_v2/src/data_model/schema.py
RenalFibro_AI_v2/src/fibrosis_segmentation/__init__.py
RenalFibro_AI_v2/src/fibrosis_segmentation/architectures.py
RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py
RenalFibro_AI_v2/src/fibrosis_segmentation/losses.py
RenalFibro_AI_v2/src/fibrosis_segmentation/metrics.py
RenalFibro_AI_v2/src/fibrosis_segmentation/trainer.py
RenalFibro_AI_v2/src/ingestion/__init__.py
RenalFibro_AI_v2/src/ingestion/calibration.py
RenalFibro_AI_v2/src/ingestion/loader.py
RenalFibro_AI_v2/src/measurement/__init__.py
RenalFibro_AI_v2/src/measurement/engine.py
RenalFibro_AI_v2/src/molecular_integration/__init__.py
RenalFibro_AI_v2/src/molecular_integration/association.py
RenalFibro_AI_v2/src/molecular_integration/ingestion.py
RenalFibro_AI_v2/src/molecular_integration/matcher.py
RenalFibro_AI_v2/src/molecular_integration/multimodal_disabled.py
RenalFibro_AI_v2/src/molecular_integration/preprocessing.py
RenalFibro_AI_v2/src/molecular_integration/spatial.py
RenalFibro_AI_v2/src/preprocessing/__init__.py
RenalFibro_AI_v2/src/preprocessing/stain_deconv.py
RenalFibro_AI_v2/src/preprocessing/tiling.py
RenalFibro_AI_v2/src/quality_control/__init__.py
RenalFibro_AI_v2/src/quality_control/qc_engine.py
RenalFibro_AI_v2/src/report_extraction/__init__.py
RenalFibro_AI_v2/src/report_extraction/parser.py
RenalFibro_AI_v2/src/reporting/__init__.py
RenalFibro_AI_v2/src/reporting/exporter.py
RenalFibro_AI_v2/src/reporting/pilot_dashboard.py
RenalFibro_AI_v2/src/reporting/v3_integrated_report.py
RenalFibro_AI_v2/src/reporting/visuals.py
RenalFibro_AI_v2/src/tissue_segmentation/__init__.py
RenalFibro_AI_v2/src/tissue_segmentation/compartments.py
RenalFibro_AI_v2/src/tissue_segmentation/trainer.py
RenalFibro_AI_v2/src/uncertainty/__init__.py
RenalFibro_AI_v2/src/uncertainty/reliability.py
RenalFibro_AI_v2/src/validation/__init__.py
RenalFibro_AI_v2/src/validation/comparison.py
RenalFibro_AI_v2/src/validation/execution_record.py
RenalFibro_AI_v2/src/validation/inter_rater.py
RenalFibro_AI_v2/src/validation/provenance_tracker.py
```

**Empty NRM2 scaffold — module/interface names only; not operational implementation:**

```text
NRM2_KidneyFibro_AI/aggregation/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/aggregation/slide_aggregation.py [EMPTY]
NRM2_KidneyFibro_AI/aggregation/tile_aggregation.py [EMPTY]
NRM2_KidneyFibro_AI/analysis/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/analysis/pipeline.py [EMPTY]
NRM2_KidneyFibro_AI/app/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/app/streamlit_app.py [EMPTY]
NRM2_KidneyFibro_AI/audittrail/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/audittrail/reproducibility.py [EMPTY]
NRM2_KidneyFibro_AI/kidneyfibro/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/models/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/models/anatomical/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/models/anatomical/segmentation_interface.py [EMPTY]
NRM2_KidneyFibro_AI/models/fibrosis/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/models/fibrosis/fibrosis_interface.py [EMPTY]
NRM2_KidneyFibro_AI/models/renfast/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/models/renfast/checkpoint_verification.py [EMPTY]
NRM2_KidneyFibro_AI/models/renfast/inference.py [EMPTY]
NRM2_KidneyFibro_AI/models/renfast/model_loader.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/image_loader.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/image_quality.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/mpp_manager.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/stain_metadata.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/tiling.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/tissue_detection.py [EMPTY]
NRM2_KidneyFibro_AI/preprocessing/wsi_loader.py [EMPTY]
NRM2_KidneyFibro_AI/quantification/area_calculator.py [EMPTY]
NRM2_KidneyFibro_AI/quantification/compartment_quantification.py [EMPTY]
NRM2_KidneyFibro_AI/quantification/fibrosis_percentage.py [EMPTY]
NRM2_KidneyFibro_AI/quantification/uncertainty.py [EMPTY]
NRM2_KidneyFibro_AI/quantification/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/reference/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/reference/cohort_comparison.py [EMPTY]
NRM2_KidneyFibro_AI/reference/reference_manager.py [EMPTY]
NRM2_KidneyFibro_AI/reference/reference_statistics.py [EMPTY]
NRM2_KidneyFibro_AI/reference/reference_validation.py [EMPTY]
NRM2_KidneyFibro_AI/reporting/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/reporting/html_report.py [EMPTY]
NRM2_KidneyFibro_AI/reporting/json_report.py [EMPTY]
NRM2_KidneyFibro_AI/visualization/__init__.py [EMPTY]
NRM2_KidneyFibro_AI/visualization/heatmap.py [EMPTY]
NRM2_KidneyFibro_AI/visualization/mask_overlay.py [EMPTY]
NRM2_KidneyFibro_AI/visualization/slide_visualization.py [EMPTY]
```

**Legacy/prototype/stage scripts — experiments, one-off analyses, audits, data workflows and demos; not assumed to be active app code:**

```text
acquire_plan_a_b_open_data.py
analyze_cohort_plan_a_b.py
analyze_plan_a_b.py
prototype/PROTO_APP.py
prototype/PROTO_ASSOCIATE.py
prototype/PROTO_QUANTIFY.py
prototype/PROTO_VALIDATE.py
stage0_audit/scripts/audit_stage0.py
stage1b_expression/scripts/run_stage1b.py
stage1d_confirm/download_confirmation_inputs.py
stage1d_confirm/run_frozen_confirmation.py
stage1d_freeze/train_frozen_confirmation.py
stage1d_freeze_baselines/freeze_comparison_baselines.py
stage1_expression/scripts/run_stage1.py
stage2A_audit/evaluate_renfast_boundary_metrics.py
stage2A_audit/PHASEA_run_audit.py
stage2A_audit/PHASEB2_analyze_annotations.py
stage2A_audit/PHASEB2_prepare_package.py
stage2A_audit/PHASEB2_verify_package.py
stage2A_audit/PHASEB_run_external_check.py
stage2A_audit/PHASEB_select_regions.py
stage2A_audit/PHASEB_verify_outputs.py
stage2A_audit/PHASEC_run.py
stage2A_audit/PHASEC_verify.py
stage2A_audit/process_gse333529_spatial.py
stage2A_audit/run_renfast_baseline.py
stage_DEMO/DEMO_RUN.py
stage_DEMO/DEMO_VERIFY.py
stage_DISC/DISC_run_examples.py
stage_FA/FA_ANALYZE.py
stage_FA/FA_CORRECT_SLIDE_HUE.py
stage_FA/FA_EXTRACT_COLOUR.py
stage_FA/FA_RUN_IMAGES.py
stage_FA/FA_VERIFY.py
stage_G2/GENE2_RUNNER.py
stage_PCT/PCT_RUN_AUDIT.py
stage_PCT/PCT_VERIFY_INDEPENDENT.py
stage_PLAUS/PLAUS_RUN_CHECKS.py
stage_PLAUS/PLAUS_VERIFY_INDEPENDENT.py
stage_PXY/PXY_PAIRED_COMPARISON.py
stage_PXY/PXY_VERIFY_INDEPENDENT.py
stage_SHOWCASE/SHOW_GENERATE.py
stage_SHOWCASE/SHOW_VERIFY.py
```

**Tests — software behavior and research pipeline checks; the test directory/name does not imply clinical validation:**

```text
NRM2_KidneyFibro_AI/tests/test_checkpoint.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_model.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_pipeline.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_preprocessing.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_quantification.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_reference.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_reporting.py [EMPTY]
NRM2_KidneyFibro_AI/tests/test_tiling.py [EMPTY]
prototype/PROTO_TESTS.py
RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py
RenalFibro_AI_v2/tests/conftest.py
RenalFibro_AI_v2/tests/integration/test_pipeline_and_exports.py
RenalFibro_AI_v2/tests/integration/test_synthetic_wsi_annotation_benchmark.py
RenalFibro_AI_v2/tests/regression/test_legacy_parity_and_baseline_immutability.py
RenalFibro_AI_v2/tests/regression/test_wsi_calibration.py
RenalFibro_AI_v2/tests/unit/test_collagen_od_consistency.py
RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py
RenalFibro_AI_v2/tests/unit/test_dataset_registry_reports_uncertainty_molecular.py
RenalFibro_AI_v2/tests/unit/test_expert_validation_metrics.py
RenalFibro_AI_v2/tests/unit/test_ingestion_qc_and_tiling.py
RenalFibro_AI_v2/tests/unit/test_pathologist_annotation_io.py
RenalFibro_AI_v2/tests/unit/test_stage3d_edge_cases_and_coordinates.py
RenalFibro_AI_v2/tests/unit/test_stage3e_pilot_workflow_and_reliability.py
RenalFibro_AI_v2/tests/unit/test_stage3f_adversarial_security.py
RenalFibro_AI_v2/tests/unit/test_stage4a_output_consistency.py
RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py
RenalFibro_AI_v2/tests/unit/test_stage_v3f0_audit_corrections.py
RenalFibro_AI_v2/tests/unit/test_v3f1_1_forensic_reconciliation.py
RenalFibro_AI_v2/tests/unit/test_v3f1_evaluation_workflow.py
RenalFibro_AI_v2/tests/unit/test_v3_integrated_platform.py
```

**V4 independent research — anatomy/measurement/WSI implementation, independent audits and synthetic tests; one empty initializer is marked:**

```text
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/scripts/run_v4_evaluation.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/__init__.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/anatomical_consistency.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/availability.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/base.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/contracts.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/cortex_medulla.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/glomerulus.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/interstitium.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/mask_validation.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/model_registry.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/tissue.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/tubule.py
RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_1_FORENSIC_CORRECTION/prechange_snapshot/src/anatomy/vessel.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_run_all_test_suites.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_stage2_1_2_masks_independently.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_stage2_1_2_phase0.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_stage2_1_2_phase5_to_10.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_stage2_1_2_regression_tests.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/audit_stage2_2b_wsi_engine.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/generate_stage2_2a_csvs.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/run_inference_on_user_upload.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/run_stage2_2b_qa_and_benchmarks.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/run_v4_evaluation.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/run_v4_evaluation_corrected.py
RenalFibro_AI_v2/V4_Independent_Research/scripts/run_v4_stage2_1_1_reconciliation.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/__init__.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/anatomical_consistency.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/availability.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/base.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/contracts.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/cortex_medulla.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/glomerulus.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/interstitium.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/mask_validation.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/model_registry.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/reconciliation.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/tissue.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/tubule.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/v4_pdf_report.py
RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/vessel.py
RenalFibro_AI_v2/V4_Independent_Research/src/measurement/__init__.py [EMPTY]
RenalFibro_AI_v2/V4_Independent_Research/src/measurement/reconciliation.py
RenalFibro_AI_v2/V4_Independent_Research/src/reporting/v4_pdf_report.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/__init__.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/coordinates.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/extractor.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/manifest.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/metadata.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/reconstruction.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/storage.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/streaming.py
RenalFibro_AI_v2/V4_Independent_Research/src/wsi/synthetic.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_anatomy_consistency_and_interstitium.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_anatomy_contracts_and_modules.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_anatomy_geometry_and_calibration.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_anatomy_model_registry.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_stage2_1_2_independent_audit.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_stage2_1_forensic_reconciliation.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_stage2_2b_wsi_engine.py
RenalFibro_AI_v2/V4_Independent_Research/tests/test_v4_regression_preserves_v3.py
```

**Scratch/temporary research helpers — not active application modules:**

```text
scratch/check_sqlite_tables.py
scratch/execute_stage4a_reproduction.py
scratch/run_analysis_3dedb409.py
scratch/run_image_test.py
scratch/SCRATCH_TESTS.py
scratch/SCRATCH_VISUALIZE.py
scratch/test_pdf_decompress.py
scratch/verify_stage4a_final.py
```

The Python groups above total 250 paths. Non-Python docs, configs, outputs and binary/data files are inventoried by directory/extension and in the linked existing CSV manifests; data filenames are intentionally withheld here to avoid disclosing sample-level identifiers.

## 3. Reconstructed system architecture

### 3.1 Operational v2 application path

The main route is a Streamlit interface into the v3 orchestrator and then the v2 analysis pipeline:

1. [`streamlit_app.py`](./RenalFibro_AI_v2/src/application/streamlit_app.py) accepts an image/slide and user metadata. The orchestration path invokes `run_v3_integrated_analysis` in [`v3_orchestrator.py`](./RenalFibro_AI_v2/src/application/v3_orchestrator.py), which calls `run_analysis_pipeline` at [`pipeline.py:514`](./RenalFibro_AI_v2/src/application/pipeline.py#L514).
2. [`ingest_image`](./RenalFibro_AI_v2/src/ingestion/loader.py#L197) accepts supported image/slide input, converts imagery to RGB, extracts or accepts physical metadata, and creates a preview or a WSI representation. WSI level selection and streamed tiles are in `select_wsi_level_for_target_mpp` and `iter_wsi_tile_records` (`loader.py:443,494`).
3. [`evaluate_quality_control`](./RenalFibro_AI_v2/src/quality_control/qc_engine.py#L260) assesses recognized stain, tissue/artefact, image quality, calibration/resolution and RGB feature OOD gates. `TiledQcAccumulator`/`evaluate_tiled_quality_control` provide tile-aggregated QC (`qc_engine.py:324-419`). Unsupported stain, empty tissue, failed QC, missing/invalid scale or OOD can produce refused, scratch, exploratory or downgraded states depending on the selected options and QC result.
4. The verified baseline loader [`load_verified_baseline_unet`](./RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py#L46) hashes and strictly loads the frozen checkpoint; [`predict_probability_map`](./RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py#L104) optionally rescales to a supplied target MPP, makes tiled sigmoid probabilities, stitches, and thresholds at the configured threshold. The active baseline is a 3-channel U-Net, not a newly invented segmentation architecture.
5. [`quantify_collagen_staining`](./RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L70) creates a separate classical chromophore-associated mask/intensity estimate using stain optical density, colour dominance and an Otsu threshold for Masson's Trichrome or Sirius Red. It labels the output a staining-area index and expressly says it is not biochemical collagen mass. An unsupported stain is refused unless an exploratory proxy is explicitly enabled.
6. [`compute_quantitative_measurements`](./RenalFibro_AI_v2/src/measurement/engine.py#L336) calculates separate percentages/counts for available denominators; helpers `_measure_one_denominator`, `_px_to_mm2` and `aggregate_tiled_measurements` are at lines 143, 126 and 553. It preserves pixel fractions when physical calibration is unavailable and calculates physical areas when MPP exists.
7. [`compute_tta_uncertainty`](./RenalFibro_AI_v2/src/uncertainty/reliability.py#L51), `compute_ensemble_uncertainty` (line 108) and `assess_prediction_reliability` (line 144) derive predictive-variation/entropy summaries and reliability states. These are engineering reliability indicators, not demonstrated calibrated probabilities of error.
8. The optional report parser extracts text from biopsy reports, parses fields and calls `reconcile_report_with_image` at [`parser.py:174,240,382`](./RenalFibro_AI_v2/src/report_extraction/parser.py). This compares report fields to image-derived quantities; it does not establish medical diagnosis.
9. The exporter [`export_analysis_outputs`](./RenalFibro_AI_v2/src/reporting/exporter.py#L345) emits analysis formats, with PDF generation at line 153. [`ProvenanceLedger`](./RenalFibro_AI_v2/src/reporting/exporter.py#L25) records runs and associated hashes/metadata. The report/pilot UI is not a clinical validation system.
10. The optional molecular companion [`analyze_matched_molecular_data`](./RenalFibro_AI_v2/src/molecular_integration/matcher.py#L77) calculates association statistics on supplied matched measurements. The explicit `predict_genes_from_histology` stub raises an error and image-to-gene prediction is disabled in [`multimodal_disabled.py:44`](./RenalFibro_AI_v2/src/molecular_integration/multimodal_disabled.py#L44).

### 3.2 V4 research branch, not the same as the v2 path

V4 is a separate, staged research area, not evidence that every v2 output has been replaced by a unified V4 product:

- `WSIMetadataInspector`/`read_wsi_metadata` inspect pyramid, vendor, MPP and checksum metadata in [`metadata.py:89,206`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/metadata.py#L89).
- `CoordinateTransformEngine` handles level, tile and physical transforms in [`coordinates.py:54`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/coordinates.py#L54).
- `TileExtractor` plans/extracts padded overlapping tiles in [`extractor.py:89,115,185`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/extractor.py#L89).
- `WSIPredictionReconstructor` performs cosine/Hann/uniform weighted accumulation in [`reconstruction.py:57,92,143`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/reconstruction.py#L57).
- `WSIStreamingPipeline` runs lazy tile prediction in [`streaming.py:97,123`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/streaming.py#L97); its default reconstructor nevertheless allocates slide-sized arrays.
- V4 tissue foreground is a deterministic colour/intensity module in [`tissue.py:16,31`](./RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/tissue.py#L16). Candidate interstitium is a mask subtraction helper at [`interstitium.py:52`](./RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/interstitium.py#L52).
- V4 `AnatomicalModelRegistry` records candidate models and their hashes/licenses at [`model_registry.py:17,96,140`](./RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/model_registry.py#L17). Default glomerulus/tubule/vessel candidates are marked `BLOCKED_NO_WEIGHTS`, not validated models.

### 3.3 Known WSI scale and memory defects

**Scale/MPP defect:** v2 `baseline_loader.py` defaults to 4.1 µm/px and the pipeline passes that target (e.g. `pipeline.py:81,148`); `model_config.yaml` also states `target_mpp: 4.1`. But `stage2A_audit/run_renfast_baseline.py` trains 512×512 crops and does not use or save MPP metadata in its training loop. A V4 forensic report instead asserts 0.50 µm/px training scale. These statements conflict. The V4 adapter at `streaming.py:34-65` loads a checkpoint without SHA-256 comparison, and `predict_tile` uses the image as supplied; `TileExtractorConfig` defaults to level 0. Thus the V4 route does not enforce the v2 target-MPP preprocessing or independently verify the checkpoint. The scale may be declared by a later configuration, but the training artifact does not establish that physical field of view. **Do not claim physically calibrated inference until this conflict is resolved.**

**Memory defect:** V4 reconstruction allocates `prob_accumulator` and `weight_accumulator` with `np.zeros((height,width), float32)` in `reconstruction.py:79-90`; the streaming runner therefore has O(slide-pixel-count) memory, despite lazily reading one tile at a time. The standalone `MemmapCanvasManager` in `storage.py:13` is not connected to the reconstructor. The project's V4 memory audit estimates 21.38 GB for a cited full slide. The 3,000×2,000 synthetic memory test does not establish bounded RAM on clinical WSI dimensions.

The v2 stream path has its own canvas-pixel budget and thumbnail/fallback handling; that does not repair the separate V4 reconstructor. Keep results and claims attributed to the actual implementation branch.

## 4. Feature-by-feature implementation and evidence matrix

“Operational” means code path can execute under stated prerequisites; it does not mean biologically accurate, clinically validated or novel. “Validated” below is reserved for evidence that tests the relevant scientific claim, not merely software invariants.

| Feature | Source and implementation | Tests/evidence | Operational? / scientific validation | Disclosure and key limitation |
|---|---|---|---|---|
| Stain compatibility and validation | `quality_control/qc_engine.py`: `normalize_stain_key`, `_finalize_qc_report`, `evaluate_quality_control` (65, 84, 260); `config/stain_config.yaml`; collagen refusal in `collagen_quantification/quantifier.py:70` | `tests/unit/test_ingestion_qc_and_tiling.py::test_stain_compatibility_matrix`; collagen refusal cases in `test_compartments_collagen_measurements.py` | **Yes** as a configured decision gate. **No** external multi-lab stain validation. | Can disclose supported-stain normalization, configured thresholding and refusal states. Cannot claim cross-stain/cross-site robustness. |
| Tissue eligibility and denominator construction | `preprocessing/stain_deconv.py:33` creates tissue/artefact masks; `measurement/engine.py:143,336` computes named denominators; V4 tissue rules in `anatomy/tissue.py:31` | `test_compartments_collagen_measurements.py::test_four_denominators...`; V4 partition and independent accounting tests | **Yes** for code-defined masks/denominator arithmetic. Biological eligibility is not independently established. | Explain exact eligible-mask and denominator rules; do not call optical tissue mask a pathologist-confirmed cortex. |
| RGB OOD screening | `quality_control/qc_engine.py:84,260` uses configured image summaries/thresholds. Separate Phase C OOD stats are in `stage2A_audit/PHASEC_ood_feature_stats.json`. | `test_dataset_registry_reports_uncertainty_molecular.py`; `PHASEC_REPORT.md` reports 0/50 flagged and no comparison cohort | **Yes** as a simple screening rule; **not validated** as a detector. | The reported 0/50 flag rate gives no sensitivity/specificity evidence. Do not claim validated OOD rejection. |
| Physical resolution and MPP | `ingestion/loader.py:164,392,443`; `preprocessing/tiling.py:74`; `baseline_loader.py:104`; QC includes MPP checks. | `test_ingestion_qc_and_tiling.py::test_anisotropic_tiff_calibration_and_rescaling`; stage 5A calibration tests; V4 anisotropic/missing-MPP tests | **Partly operational.** Numeric conversions and refusal can be tested; the baseline's trained physical scale is unresolved. | The current 4.1 versus 0.50 µm/px discrepancy is a filing blocker for any claim of model-scale calibration. |
| WSI pyramid-level processing | v2 `select_wsi_level_for_target_mpp`, `iter_wsi_tile_records` in `loader.py:443,494`; V4 `metadata.py`, `coordinates.py`, `extractor.py` | v2 WSI calibration regression tests; V4 coordinate round-trip, synthetic coverage and extraction tests | **Yes** for implemented metadata paths and synthetic geometries; real vendor coverage is limited. | Identify supported formats/vendors and how missing metadata is handled; avoid unqualified “all WSI” language. |
| Tiling, padding and mask reconstruction | v2 `preprocessing/tiling.py`; V4 `TileExtractor` and `WSIPredictionReconstructor` | `test_ingestion_qc_and_tiling.py::test_tiling_and_overlapping_stitch_exact_reconstruction`; V4 edge padding, coverage, reconstruction fidelity tests | **Yes**, principally on synthetic tiles. V4 full-slide resource bound is false as implemented. | Standard overlapping tiles, padding and weighted reconstruction are conventional; quantify seam/edge behavior and memory limits. |
| Fibrosis segmentation | `fibrosis_segmentation/architectures.py`; `baseline_loader.py:46,104`; `pipeline.py:514` | Phase A 50-image test metrics and frozen checkpoint hash. `PHASEA_RESULTS.md` records image-macro Dice 0.91533, family-macro 0.91192; primary family bootstrap interval and comparator reported there. | **Yes** for inference. Evidence is mask-overlap on one dataset, not clinical or patient-level validation. | U-Net and fixed threshold are conventional. The benchmark cannot support clinical accuracy or independent-patient generalization. |
| Collagen-associated quantification | `collagen_quantification/quantifier.py:70`; OD primitives in `preprocessing/stain_deconv.py:74` | `test_collagen_od_consistency.py`; synthetic/classical comparisons in V4 forensic reconciliation tests | **Yes** for pixel-level stain-area proxy. **Not scientifically validated** as biochemical collagen or a clinical fibrosis reference. | Correctly describe chromophore-associated area/OD; no collagen mass assertion. Thresholds, stain protocol and reference pathology need validation. |
| Cortex and interstitium segmentation | v2 `tissue_segmentation/compartments.py:181,281` fails safely without registered trained weights. V4 modules in `anatomy/glomerulus.py`, `tubule.py`, `vessel.py`, `cortex_medulla.py`, `interstitium.py:52,150` | v2 availability/reference-mask tests; V4 no-weight failure, reference-mask and candidate-subtraction tests | **No trained operational model** established for these classes. Candidate interstitium runs only when suitable masks/reference annotations are supplied. | May disclose unavailable interfaces and arithmetic construction. Do not claim trained cortical/glomerular/tubular/interstitial segmenters. |
| Multiple denominators | `measurement/engine.py:143,336,494`; V4 `anatomy/reconciliation.py:142` | four-denominator unit test; analytical reconciliation and cross-format tests | **Yes** where masks/metadata exist. Denominator correctness is not pathologist-validated. | Separately labeled denominator reporting is implementable; a new denominator concept or clinical meaning is not established. |
| Physical-area calculation | `measurement/engine.py:120,126,132`; V4 tissue/interstitium physical area | anisotropic, missing MPP, unit-conversion and cross-pyramid tests in `test_stage5a_stabilisation_and_calibration.py`; V4 geometry tests | **Yes** mathematically when valid MPP supplied; no physical area is returned when missing in tested paths. Model calibration provenance remains unresolved. | Disclose unit formulas, anisotropy and null behavior; separate pixel accuracy from physical scale accuracy. |
| TTA/ensemble uncertainty | `uncertainty/reliability.py:51,108,144`; ensemble loader in `baseline_loader.py:86` | `test_dataset_registry_reports_uncertainty_molecular.py`; Phase C uncertainty evaluation | **Yes** to compute variation/entropy. Phase C says entropy/low-Dice association not established; adding ensemble did not show performance improvement. | TTA/ensemble entropy are known methods. No calibrated risk or improved outcome demonstrated. |
| Entropy/reliability scoring | `reliability.py:45,51,144` | Phase C ECE/Brier and correlation summary; reliability unit tests | **Yes** as scores/statuses. **Not validated** to predict measurement error; observed family-level association CI includes zero. | May disclose calculations and status logic, but not “reliable measurement” as a validated guarantee. |
| Acceptance, downgrade, rejection | `qc_engine.py:84,260`; `reliability.py:144`; pipeline result/state propagation in `pipeline.py`; `provenance.py` | integration tests for scratch/rejection, stage 4A output consistency and stage 5A QC | **Yes** as software routing. Utility/optimal thresholds are not prospectively or independently validated. | Potentially the best research direction only if the coupling and error reduction are shown to be specific and non-obvious. |
| Provenance and SHA-256 | `provenance.py`; `reporting/exporter.py:25,76`; v2 checkpoint verification in `baseline_loader.py:46`; V4 metadata and registry | tamper/immutability tests in `test_stage3f_adversarial_security.py`, output and regression tests | **Yes** for tested hash/provenance paths. V4 adapter itself omits checkpoint hash verification. | Hashes and audit ledgers are conventional integrity mechanisms; do not claim cryptographic novelty without a specific new mechanism. |
| JSON, CSV and PDF | `reporting/exporter.py:153,345`; `v3_integrated_report.py:121,485`; V4 PDF report modules | integration/export parity and stage 4A format-consistency tests | **Yes** for tested report paths. | Output formats and report generation are conventional; synchronized status/provenance is a useful implementation detail, not independently shown novel. |
| Molecular integration | `molecular_integration/matcher.py:77`; loaders/preprocessing/spatial modules; explicit disabled image-to-gene stub | `test_dataset_registry_reports_uncertainty_molecular.py`; V3 integration tests; disabled prediction guard | **Only matched-data correlation is operational** when real paired columns/sample identifiers are supplied. Image-to-gene prediction is disabled. | Do not describe this as molecular prediction. No claim of spatial biological association without correctly paired data and independent validation. |

### 4.1 Scientific evidence: what the existing results do and do not show

**RENFAST baseline:** The Phase A report records 105 training pairs, 18 validation pairs and 50 test pairs across 6/1/10 filename families. Families are not verified patient or slide IDs. The frozen U-Net image-macro Dice is 0.9153306 and family-macro Dice 0.91192; it exceeds the fixed colour baseline on that split. The result supports reproducible pixel-mask overlap on this dataset only. It does not show patient-level independence, external-center generalization, diagnostic accuracy, clinical utility, calibrated uncertainty, or physical measurement accuracy. No test cases were in the 0–15% fibrosis band per earlier technical evidence.

**Phase C:** the robustness evaluation reports failure under the registered extreme-brightness condition; uncertainty association with `1 - Dice` is not established (family-bootstrap confidence interval includes zero); the OOD rule flags 0/50 test images; the ensemble did not demonstrate a Dice improvement; and the stronger DeepLab comparison was blocked, not run. These outcomes argue against broad robustness or selective-reliability claims.

**V4:** tests exercise software contracts, pixel partitions, analytic formulas, synthetic images/WSIs, geometry, metadata and fail-safe behavior. A recorded one-slide/one-tile real-WSI smoke test is not a representative independent WSI evaluation and project records flag unresolved permission. The anatomy tests use synthetic/reference masks; they do not prove biological segmentation accuracy.

**Reproducibility:** the checkpoint has a SHA-256 and the training code contains seed, optimizer, loss, early stopping and split logic. Reproduction remains incomplete because the training dataset permission is unresolved, family identifiers are not patient/slide IDs, environment/dependency provenance and source archive pairing need clean versioned manifests, and the physical scale of the training input is not recorded. A checkpoint hash proves byte identity, not training provenance or scientific validity.

## 5. Claim-to-code traceability and unsupported claims

| Proposed technical feature | Source file / function | Actual implementation | Supporting evidence | Limitation / claim status |
|---|---|---|---|---|
| Quality-controlled stained-image intake | `src/quality_control/qc_engine.py` — `evaluate_quality_control`; `src/application/pipeline.py` — `run_analysis_pipeline` | Rules for stain naming, image/tissue checks, physical-scale status, OOD and processing eligibility. | Ingestion/QC tests; integration status tests. | Operational rule-based QC; not an independently validated quality standard. |
| Scale-aware fibrosis measurement | `src/ingestion/loader.py` — MPP extraction/level selection; `src/fibrosis_segmentation/baseline_loader.py` — `predict_probability_map`; `src/measurement/engine.py` | Rescale to configured target when MPP exists; retain pixel metrics and withhold mm² when not calibrated. | MPP and area tests. | Target MPP is not grounded by training metadata; V4 adapter bypasses rescaling. Not supportable as a validated model-scale claim. |
| Fibrosis segmentation output | `src/fibrosis_segmentation/baseline_loader.py`; `src/fibrosis_segmentation/architectures.py` | Frozen U-Net, tiled probability map, fixed binary threshold. | RENFAST Phase A report/metrics and checkpoint hash. | Conventional network and threshold. No external patient-level validation. |
| AI plus collagen-associated stain comparison | `src/collagen_quantification/quantifier.py`; `src/measurement/engine.py` | Separate U-Net and color/OD outputs; agreement/disagreement metrics. | OD, collagen and measurement tests; V4 forensic tables. | Combination is implemented but no evidence the comparison improves accuracy or decision quality. |
| Multiple denominators | `src/measurement/engine.py` — `_measure_one_denominator`, `compute_quantitative_measurements` | Generates distinct denominator-specific fractions and associated counts/areas. | Unit and export consistency tests. | Arithmetic and naming are supported; biological denominator definitions need expert validation. |
| Uncertainty-gated accept/reject | `src/uncertainty/reliability.py`; `src/quality_control/qc_engine.py`; `src/application/pipeline.py` | Computes uncertainty/reliability and routes output status. | Synthetic tests and Phase C report. | Error prediction and net benefit not established; threshold policy not shown novel. |
| WSI scale/tiling/reconstruction | v2 `src/ingestion/loader.py`, `src/preprocessing/tiling.py`; V4 `src/wsi/*.py` | Metadata, coordinate conversion, tiles, padding, overlap blend and manifest. | Synthetic WSI tests; one limited smoke record. | Separate V4 path has full-slide RAM issue and scale mismatch; no full-size external WSI demonstration. |
| Cortex/interstitium compartment claims | v2 `src/tissue_segmentation/compartments.py`; V4 `src/anatomy/*.py` | Fail-closed interfaces; deterministic tissue mask; subtraction-based candidate interstitium. | Explicit unavailable/reference-mask tests. | No trained compartment model or validated compartment measurement. Claims of operational cortex/interstitium AI are unsupported. |
| Provenance-linked reports | `src/reporting/exporter.py`; `src/provenance.py`; `src/data_model/` | Run/checkpoint/input provenance and synchronized exports. | Hash/ledger and export parity tests. | Conventional integrity/reporting elements; V4 adapter misses checkpoint verification. |
| Image-to-molecular inference | `src/molecular_integration/multimodal_disabled.py` | Explicitly disabled; raises `MultimodalPredictionDisabledError`. | Guard tests and V3 status documentation. | Unsupported claim; do not claim it exists. |

### Claims that should not be made from current evidence

1. “Validated diagnostic,” “clinical-grade,” “clinical accuracy,” or claims of improved patient diagnosis/prognosis.
2. “Novel U-Net,” “novel AI architecture,” or patentable segmentation by virtue of the model name.
3. Validated human kidney cortex/interstitium/glomerulus/tubule/vessel segmentation from V4.
4. Reliable physical-scale model inference at a proven MPP; target scale in the training record is unresolved.
5. Validated OOD detection, uncertainty calibration, or automatic safe acceptance/rejection.
6. Out-of-core or bounded-memory V4 full-slide reconstruction.
7. Biochemical collagen mass measurement; the code measures a stain-associated optical/area proxy.
8. Image-derived gene expression or molecular diagnosis; image-to-gene prediction is disabled.
9. Broad stain-, scanner-, species-, or site-generalization.
10. Technical novelty or freedom to operate based on internal project reports alone.

## 6. Conventional methods versus potential technical contribution

| Candidate mechanism | What exists | Conventional content | Potentially distinctive question | Current evidence |
|---|---|---|---|---|
| A. Image eligibility/QC | Rule-based stain and tissue checks, OOD summaries, QC status and scratch/refusal routes. | Colour thresholds, image quality checks and input gating are established computational pathology practices. | Does a defined joint gate reduce false quantitative outputs under stain/scale/artefact perturbation, at a useful accepted coverage? | No held-out clinical/OOD challenge set; 0/50 OOD flags and no selective-risk curve. Not established. |
| B. Physical-scale-aware quantification | v2 uses MPP metadata, target rescaling and physical area conversion. | MPP-based pixel-to-area conversion and pyramid selection are ordinary digital pathology operations. | Is there a precise scale-verification and calibrated measurement method that improves cross-resolution error and handles missing/anisotropic metadata demonstrably better? | Mathematical tests pass; model training MPP is not established and V4 adapter differs. |
| C. Reliability-controlled measurement acceptance | Reliability tiers, QC status, threshold and rejection/downgrade outputs. | Entropy, TTA, ensembles, OOD scores and abstention are generic known mechanisms. | Is there a specific, prespecified multi-signal rule calibrated to quantitative area error with a reproducible risk/coverage improvement? | No uncertainty/error relationship established; existing evidence includes failure conditions. |
| D. AI plus classical collagen-associated measurement | Frozen U-Net and separate optical-density/colour threshold estimates are compared. | Hybrid deep learning and morphometry are already present in prior research, including Deep-DUET and TRI_IF claims/records requiring verification. | Does a specific divergence-based acceptance mechanism materially improve measurement reliability, and is that coupling absent from relevant prior art? | Implemented comparison; no ablation, error-reduction experiment or verified novelty. |
| E. Physical WSI processing | v2 streamed tiles; V4 pyramid reader, manifest, padding and weighted stitching. | WSI tiling, overlap, cosine/Hann blend and pyramid coordinate transforms are standard. | Can it provide guaranteed resource bounds and scale-invariant mask/area outputs over real WSI vendors while preserving model scale? | V4 synthetic tests only; full-slide accumulator is RAM-bound; target-MPP mismatch. |
| F. Provenance-aware reporting | SHA-256 checks, run identifiers, ledger, reports and status fields. | Cryptographic hashing, audit records, JSON/CSV/PDF exports are routine. | Is there a new tamper-evident linkage that produces a measurable integrity/security effect beyond standard provenance? | Hash and ledger tests exist; technical novelty not shown. |
| G. Compartment-aware measurements | Denominator-aware results and candidate subtraction infrastructure. | Kidney compartment segmentation and denominator-specific morphometry have published precedent. | Can a trained, validated, non-overlapping compartment model and area gate yield improved fibrosis measurement versus standard cortex masks? | Needed anatomical weights and independent annotations are absent. |
| H. Molecular/image comparison | Correlations using paired columns/data; no image-to-gene inference. | Matched multi-omics correlation is established research. | Is there a specific spatial registration or validated association mechanism beyond correlation? | Association code only; no claim to gene prediction. |

**Rank for further patent investigation (not patentability):**

1. **Specific quality/scale/denominator/reliability interlock** only after exact mechanism and measurable error reduction are defined.
2. **Validated physical-scale-invariant WSI quantification** only after fixing MPP semantics and V4 memory behavior.
3. **AI–classical disagreement-based measurement qualification** only after ablation shows a benefit beyond the two separate estimators and prior-art claim mapping is complete.
4. **Compartment-aware quantification** only after licensing, training, expert annotation and external validation.
5. Provenance and molecular association are useful engineering/research features but have the weakest current independent claim story.

No combination is automatically inventive simply because it combines known software components.

## 7. Prior-art search and comparison

### 7.1 Search method and limits

Public web sources were checked through PubMed/NCBI, Crossref metadata, Google Patents and the official Indian Patent Office site. The search was targeted, not exhaustive: it is not a professional patentability search, patent-family search, claim chart, Indian file-history search or FTO opinion. Google Patents states its legal-status entries are assumptions; use official patent registers/counsel to confirm prosecution, grant, family and territory. A complete search of WIPO PATENTSCOPE, Espacenet, IPO records and IEEE/Scholar was not completed in this audit. Relevant sources are linked below.

### 7.2 Closest identified literature and patent disclosures

| Reference | Identity/status | Teaching and overlap with RenalFibro-AI | Difference / implication |
|---|---|---|---|
| **Deep-DUET** | Border S. et al., “Improving quantification of renal fibrosis using Deep-DUET,” *Proceedings of SPIE* 12471 (2023), DOI [10.1117/12.2654651](https://doi.org/10.1117/12.2654651), PubMed [PMID 37829619](https://pubmed.ncbi.nlm.nih.gov/37829619/). Research publication, not a patent. | Direct renal fibrosis image quantification; hybrid deep learning/morphometric approach. The existence of a deep+classical measurement combination is therefore not a safe novelty point by itself. | Exact method-specific distinction requires full-text, claim-level comparison. It does not establish RenalFibro-AI's QC/MPP state machine as novel. |
| **DLRS** | Suzuki N. et al., “Deep learning-based histopathological assessment of tubulo-interstitial injury in chronic kidney diseases,” *Communications Medicine* 5, 3 (2025), DOI [10.1038/s43856-024-00708-3](https://doi.org/10.1038/s43856-024-00708-3), PubMed [PMID 39757253](https://pubmed.ncbi.nlm.nih.gov/39757253/), PMC [PMC11701080](https://pmc.ncbi.nlm.nih.gov/articles/PMC11701080/). | Describes DLRS for quantifying interstitial fibrosis and inflammatory-cell infiltration from renal biopsy WSIs, with tubulo-interstitial injury scores. It is close prior literature for renal WSI fibrosis/injury quantification. | Compare actual architectures/data/metrics and independent claims if any with full paper. Generic WSI fibrosis segmentation/score is not distinctive. |
| **Jiang et al.** | “Image analysis pipeline for renal allograft evaluation and fibrosis quantification,” *Kidney International Reports* (2021), DOI [10.1016/j.ekir.2021.04.019](https://doi.org/10.1016/j.ekir.2021.04.019). | Published automated renal allograft image analysis and fibrosis quantification. | Strong overlap for image-based fibrosis area measurement; does not by itself resolve the narrower coupled gate claim. |
| **Hermsen et al.** | “Deep learning-based histopathologic assessment of kidney tissue,” *JASN* (2019), DOI [10.1681/ASN.2019020144](https://doi.org/10.1681/ASN.2019020144). | Deep-learning segmentation of kidney histologic compartments, including glomeruli/tubules/interstitium. | Generic renal compartment segmentation is established prior art; current project does not have trained validated weights for its V4 compartments. |
| **AJP renal fibrosis work** | *American Journal of Pathology* (2021), DOI [10.1016/j.ajpath.2021.05.005](https://doi.org/10.1016/j.ajpath.2021.05.005), cited in project prior-art notes. | Automated/deep-learning quantification of renal interstitial fibrosis on digitized trichrome biopsies. | Adds to density of prior art for the core fibrosis segmentation/quantification concept; details need counsel/full-text review. |
| **CN116245881A / CN116245881B** | “A method and system for evaluating renal interstitial fibrosis based on full-field recognition.” Priority 2023-05-11; published 2023-06-09; Google Patents lists granted and B publication on 2023-07-14. Applicant/assignee shown as Zhongda Hospital, Southeast University. [A publication](https://patents.google.com/patent/CN116245881A/en); [B publication](https://patents.google.com/patent/CN116245881B/en). **A is a publication; B is the grant publication in China.** | The disclosed method identifies multiple fibrosis regions on a full-field image, estimates/aggregates areas, calculates area ratios/scores, performs trend/diffusion analysis and outputs a report. This overlaps full-field renal fibrosis quantification and reports. | It does not, from the retrieved English publication, establish the exact RenalFibro-AI QC/MPP/uncertainty implementation. But it is earlier and makes broad full-field segmentation/area/report claims especially risky. Chinese grant status is not an Indian grant or assertion of enforceable rights in India. |
| **CN122089696A** | “Methods and Systems for Quantitative Assessment of Renal Pathological Section Fibrosis Degree.” Priority 2026-02-14; publication 2026-05-26; Google Patents lists pending. Applicant/assignee shown as Southwest Medical University. [Google Patents publication](https://patents.google.com/patent/CN122089696A/en). **A publication only; no grant located in this search.** | Its published disclosure describes Masson color normalization/OD and adaptive contrast, multicomponent semantic segmentation, fibrosis/cortex area ratio using glomerular distribution, fibrosis heatmaps and longitudinal progression. The detailed description also discusses tile overlap and weighted probability fusion. These are close to several proposed RenalFibro-AI themes, including normalization, multi-component processing, denominators, WSI and reporting. | This is a material obstacle to broad claims on the same combination. Whether and when it is prior art for a particular claim depends on applicable date, claim content, family and Indian prosecution facts; have counsel retrieve official claims/family/priority records and analyze. The application is not shown granted and no Indian enforceability is implied. |
| **TRI_IF** | The repository's `documentation/PRIOR_ART_SEARCH.md` names “TRI_IF” as a 2026 hybrid deep-learning/morphometric paper, but its bibliographic identity, DOI, exact paper and primary claim were not verifiable from the supplied project note and targeted PubMed search. | If the referenced paper is real and its method is as stated internally, it may overlap learned/adaptive thresholds for trichrome fibrosis. | Treat as **unverified**, not as an established citation or result. Obtain title, authors, journal/DOI and full text before relying on it in any patent analysis. |

### 7.3 Patent publications, grant status and Indian implications

The two Chinese patent records are not interchangeable. CN116245881A is the application publication, with CN116245881B identified as the later grant publication in China. CN122089696A is shown as a pending published application in the retrieved record; a published application is not a granted patent. Neither status alone establishes rights in India. For Indian novelty/inventive-step analysis, the public disclosure content and dates may still matter, subject to statutory rules and the particular claim's priority date. A patent agent should retrieve certified original-language texts/translations, prosecution histories, family members, and any Indian/PCT national-phase records before claim drafting.

### 7.4 Search conclusion

The prior-art landscape is already dense for AI renal fibrosis segmentation, WSI quantification, colour/morphometric collagen estimation, and compartment segmentation. A potential distinction would need to be a **specific, enabled and tested technical coupling** that delivers a measurable technical effect, not the general list of modules in RenalFibro-AI. The present report cannot establish that such a distinction survives the retrieved Chinese patent disclosures and literature.

## 8. Indian patent-law assessment (preliminary, not legal advice)

The official IPO resources identify the consolidated Patents Act, 1970 (amendments through 1 August 2024) and publish **Guidelines for Examination of Computer Related Inventions (CRIs) — 2025** (official page publication date 29 April 2026). Links: [Act text](https://ipindia.gov.in/acts/patent-act-1970), [Section 2](https://ipindia.gov.in/acts/patent-act-1970/section-2-5), [Section 3](https://ipindia.gov.in/acts/patent-act-1970/section-3), [Section 10](https://ipindia.gov.in/acts/patent-act-1970/section-10), [IPO CRI guidelines page](https://ipindia.gov.in/resource/patents-resources-guidelines), [2025 CRI PDF](https://ipindia.gov.in/storage/uploads/docs-operator/7fdd559b-1ff8-4a87-8c36-033e7356b39b.pdf). This is an engineering analysis of exposure, not a prediction of the Controller's decision.

### Section 2(1)(j): invention

The Act defines an invention as a new product or process involving an inventive step and capable of industrial application. A reproducible software pipeline may be industrially usable, but that does not establish newness or inventive step. Existing art already teaches renal fibrosis digital image analysis, full-field area estimation, segmentation, and hybrid stain processing. The current report does not establish a claim element absent from that art.

### Section 2(1)(ja): inventive step

The Act requires a technical advance over existing knowledge or economic significance, or both, that makes the subject matter non-obvious to a person skilled in the art. No controlled experiment currently demonstrates that RenalFibro-AI's particular gate/measurement coupling produces a technical advance (such as lower quantitative error at a stated accepted-output rate, greater cross-resolution invariance, reduced resource use, or a robustly improved reconstruction). An examiner may consider the proposed combination an aggregation of known models, metrics and reports absent a non-obvious interaction and measured result. This requires a counsel-led claim-specific analysis.

### Section 3(k): mathematical method, computer programme per se, algorithms

The claim is software-centered. A claim merely reciting a U-Net, entropy, Otsu threshold, arithmetic area ratio, model selection or report generation risks the Section 3(k) exclusion. The CRI Guidelines 2025 must be applied to the **actual claim and disclosed technical effect**. A generic CPU/GPU, storage, scanner, “system” label, or workflow label does not automatically make an algorithm patent-eligible. A potentially stronger analysis would require a concrete image-processing/resource/calibration improvement attributable to the claimed features and sufficiently enabled details. Current V4 full-slide memory and MPP issues weaken claims of resource or scale effects.

### Section 3(i): diagnostic/treatment process

Section 3(i) excludes processes for diagnostic or treatment of humans/animals. Claims expressly determining renal disease, assigning clinical grade, guiding treatment or predicting prognosis invite heightened Section 3(i) risk. A computational method processing an ex-vivo slide may require careful characterization and jurisdiction-specific legal analysis; removing the word “diagnosis” does not guarantee avoidance if substance/claim purpose remains diagnostic. Keep any preliminary claims focused on technical image acquisition/processing and quantitative quality control, not clinical decisions, pending patent-agent advice.

### Section 10: specification contents and sufficiency

The complete specification must describe the invention, operation/use and performance method, disclose the best method known and end with clear, succinct claims fairly based on disclosure; see official Section 10 text. The present code is not a substitute for an enabled specification. Before filing, disclose exact image/stain/scale eligibility rules, state transitions and thresholds, MPP source/uncertainty, tile coordinate/edge rules, mask/denominator definitions, model architecture/checkpoint/training provenance, data rights, parameter ranges, failure cases, comparative experiments and a reproducible embodiment. The record currently has conflicting physical-scale statements, missing trained anatomy weights, unresolved model/data permissions and no quantitative benefit from the proposed reliability gate.

## 9. Development directions and evidence needed

### 9.1 Priority mechanism: reliability-controlled fibrosis measurement

**Current:** QC and reliability functions can set output statuses; independent signals include QC, stain, MPP, OOD, TTA/ensemble, and AI/classical disagreement.  
**Missing:** One formally specified, versioned decision rule with prespecified thresholds, defined precedence, calibrated uncertainty, an error target, and independent validation.  
**Potential advantage:** Fewer materially erroneous numeric outputs by rejecting/qualifying slides that are unsafe to quantify.  
**Prior-art risk:** Selective prediction/abstention, image QC, entropy, OOD and renal fibrosis analysis are established; the exact coupling must be compared to CN122089696A and wider computational pathology art.  
**Evidence needed:** Report false-accept rate, accepted coverage, measurement error among accepted cases, error/coverage curves, subgroup performance, confidence intervals at patient level, independent-site holdout and prospective threshold lock.

### 9.2 Other ranked work

| Rank | Direction | Required development and evidence |
|---:|---|---|
| 1 | Scale-aware WSI quantification | Recover source MPP for every training pair or stop asserting a physical training scale; define native/preview/pyramid/tile MPP invariants; compare level selection and rescaling; demonstrate mm² invariance on calibrated reference targets and real slides with anisotropic and missing metadata. |
| 2 | AI plus collagen-associated measurement | Prespecify disagreement score and status transition; compare AI-only, classical-only, and fused/gated output; reference to blinded expert annotation and stain-specific measurements; show error reduction rather than merely correlation. |
| 3 | Adaptive eligibility/QC | Build stress tests for stain lots/scanners, blur, folds, saturation, intensity and artifacts; use blinded labels; estimate sensitivity/specificity/false accept and refusal; lock threshold on development data and evaluate externally. |
| 4 | Compartment-aware measurement | Resolve legal access to labels/weights; collect patient/slide-level cortex/glomerulus/tubule/vessel/interstitium annotations; train with reproducible split; demonstrate per-class Dice/IoU and area bias against multi-rater reference; report unavailable status when model missing. |
| 5 | Full-slide engineering | Wire out-of-core storage into reconstruction, account for both probability and weight canvases, measure process RSS on worst-case slides, verify no gaps/double counts and compare full-slide vs tile aggregation. Validate actual vendor formats. |
| 6 | Provenance and molecular comparison | Make hash coverage explicit for input, checkpoint, config and outputs; test tamper and recovery. For expression, validate specimen matching, spatial registration and patient-level statistics; retain image-to-gene prediction disabled unless separate legal/scientific gates are met. |

## 10. Experimental validation plan

All studies below are proposed. **No result is claimed.** Tiles, crops and filename families are not independent patients. Split by verified patient and slide before training or threshold tuning; retain a site/scanner/stain-batch external holdout. Define annotations, analysis plan, exclusions and endpoints before examining the held-out set.

| Experiment | Baseline vs proposed | Design and ablation | Metrics / success evidence |
|---|---|---|---|
| 1. Patient-level segmentation benchmark | Frozen U-Net vs fixed colour baseline and a justified stronger baseline | Train/tune only on patient-separated development set; external holdout from another site; independent expert annotation/adjudication | Patient-macro Dice/IoU, sensitivity/precision, boundary distances (µm only with calibrated MPP), area error/Bland–Altman, CIs at patient level. |
| 2. Gating utility | Always-output baseline vs proposed QC/uncertainty acceptance gate | Compare QC-only, uncertainty-only, OOD-only, disagreement-only and complete rule; freeze thresholds before holdout | Accepted coverage vs measurement-error curve, false-accept rate above clinically/research-defined error bound, rejection sensitivity, calibration (Brier/ECE), subgroup CIs. |
| 3. Stain variation | Current stain rule/model vs calibrated normalization or adaptive approach | Multiple staining batches and protocols, scanner models, Trichrome/PAS/Sirius as distinct domains; no cross-domain leakage | QC sensitivity/specificity; mask and area error; false acceptance; performance by stain/site. Do not pool incompatible stains as equivalent labels. |
| 4. Brightness/contrast/colour stress | Clean image vs perturbed image and gate response | Prespecified brightness, contrast, saturation, hue, white-balance and OD perturbation ranges; include physical artefacts and real variation | Dice/IoU and area delta; accepted/rejected rate; risk/coverage; identify destructive perturbations rather than claiming blanket robustness. |
| 5. Resolution and MPP | Current processing vs target-MPP-selected/rescaled input | Known calibration targets, isotropic and anisotropic MPP, pyramid level variation, repeated images at known scales | Output area error and invariance, coordinate round-trip error, tile-level drift, error vs MPP. Include absent, malformed, zero, and contradictory metadata; no default physical area when uncalibrated. |
| 6. WSI tiling/reconstruction | V2 streaming and V4 reconstructor vs corrected out-of-core version | Synthetic analytic images plus real WSIs; overlap/padding/blend ablation; include edge cases, ragged dimensions and native pyramid sampling | Uncovered/duplicated pixels, reconstruction MAE, boundary seam error, full-slide vs tile aggregation agreement, peak RSS/disk usage/latency on representative largest slides. |
| 7. Collagen/AI fusion | U-Net-only; colour/OD-only; unvalidated combination; proposed gated fusion | Compare each against blinded stain-specific manual masks or an appropriate expert consensus; locked independent set | Per-patient area bias, MAE, concordance, calibration, repeatability, and whether fusion reduces errors versus best individual estimator. A chromophore proxy is not biochemical mass. |
| 8. Compartment measurement | Existing unavailable/reference-mask route vs future trained modules | Collect pathologist annotations with inter-rater adjudication; separate patient/slide splits; evaluate each compartment and candidate interstitium separately | Per-class Dice/IoU, sensitivity, false inclusion, denominator area error, inter-rater comparison; report unavailable where weight/quality gate fails. |
| 9. Rejection boundary | Current threshold/status policy vs prespecified alternatives | Simulate empty, overexposed, blurred, folded, scant, out-of-domain, missing-scale and mismatched-report cases; blinded reviewers label eligibility | False-accept/false-reject rates, coverage and reproducibility across reviewers/sites; inspect all high-impact disagreements. |
| 10. Provenance/report parity | Existing JSON/CSV/PDF vs tampering, partial outputs and interrupted runs | Alter input/checkpoint/config/output metadata; interrupted export; missing measurement and unavailable features | Hash/tamper detection, consistent statuses and denominators across formats, deterministic run reproduction, no success-shaped fallback on failure. |
| 11. Independent clinical/reference validation | Research output vs prespecified clinical or pathology reference | Independent clinical cohort, expert annotations, ethics/DUA, blinded evaluation; patient-level split, no tile-level pseudo-replication | Predefined agreement/accuracy and subgroup uncertainty; clinical claims only after suitable independent validation and regulatory review. |
| 12. Molecular comparison | Matched measured expression association vs null/statistical baselines | Verified image/specimen pairing, spatial alignment, patient-level blocking and independent samples; multiple-testing control | Correlation/association with CIs, spatial registration error, FDR, replication; no gene-expression prediction unless separately validated. |

## 11. Preliminary claim architecture (not filing-ready)

The claims below are **discussion scaffolds only**, not a conclusion that any feature is novel, inventive, eligible or adequately enabled. They intentionally avoid diagnosis/treatment outputs. All 10 dependent concepts have code support at some level; that is not patent support. Many are conventional and/or overlap the identified prior art.

### Proposed independent system claim (high-level scaffold)

> **1.** A computer-implemented image-measurement system comprising one or more processors and memory storing instructions that, when executed, cause the system to: receive a stained renal-tissue image and associated acquisition metadata; derive an eligible-tissue mask and determine stain, image-quality and physical-scale status; conditionally process the image using a stored fibrosis segmentation model to generate a probability map and a fibrosis mask; separately generate a stain-associated collagen estimate; calculate and retain separately identified area measurements using respective available tissue denominators and physical calibration; determine an output status that distinguishes accepted, qualified, exploratory and unavailable measurements based on the determined statuses; and generate a report associating the measurements and output status with input, model and processing provenance.

**Support:** The v2 pipeline, QC, baseline loader, collagen quantifier, measurement engine and exporter contain components of this workflow.  
**Not established:** The claim's combined state machine as one fully specified mechanism, trained physical-scale validity, measurable benefit, non-obviousness, novelty over CN122089696A and other art, Section 3(k) eligibility, or sufficient disclosure. The claim is likely too broad without a specific rule and technical effect.

### Proposed independent method claim (high-level scaffold)

> **2.** A computer-implemented method of producing a research-use image measurement from a stained renal-tissue image, comprising: reading the image and any available physical calibration metadata; identifying image and tissue eligibility conditions; when physical calibration is unavailable, retaining pixel-domain fractions while withholding physical-area values; generating a fibrosis probability map and binary mask using a stored segmentation model; independently estimating stain-associated collagen-positive pixels; calculating separately labelled numerator/denominator measurements; and assigning an output state that records whether each measurement is accepted, qualified, exploratory or unavailable, together with the provenance of the image, model and parameters.

**Support:** MPP null behavior, U-Net inference, distinct collagen result and measurement/report states exist in v2.  
**Not established:** Whether this exact workflow is new/non-obvious; how the status is calculated and calibrated; consistent physical scale of training/inference; external performance; whether it is excluded under Sections 3(k)/3(i).

### Possible dependent claims

| Claim | Possible limitation | Code support | Additional work / prior-art / Section 3(k) concern |
|---:|---|---|---|
| 3 | The stain status is selected from a versioned stain compatibility map and unsupported stain produces an explicit refusal or exploratory-only state. | `qc_engine.py`; collagen quantifier. | Tests and external stain validation needed; threshold/rule-based software likely conventional and Section 3(k) risk remains. |
| 4 | Missing, invalid or anisotropic MPP is handled by preserving pixel fractions and withholding or qualifying mm² values. | loader, QC, measurement; calibration tests. | Resolve model-scale provenance; unit handling is conventional. |
| 5 | Separate fibrosis percentages are calculated against separately named eligible-tissue and other available denominators without silently substituting one denominator for another. | `measurement/engine.py`. | Validate denominator meaning with experts; area-ratio calculation is conventional; CN122089696A includes cortex denominator logic. |
| 6 | The input image is divided into overlapping tiles with boundary padding, tile coordinates and pyramid level recorded, and output probabilities are stitched by spatial weights. | v2 tiling; V4 extractor/reconstructor. | Full-slide WSI prior art is extensive; V4 memory bound must be fixed; synthetic tests alone are insufficient. |
| 7 | A per-pixel probability map is thresholded using a model-associated threshold to form the fibrosis mask. | baseline loader, configured threshold. | Standard segmentation; weak distinctiveness; strong Section 3(k) risk. |
| 8 | A separate collagen-associated estimate uses an optical-density map, stain-dominance constraints and an adaptive threshold, and is reported as distinct from the learned fibrosis estimate. | `quantifier.py`. | Compare to Deep-DUET, TRI_IF if verified, and colour deconvolution art; demonstrate measurable benefit. |
| 9 | Prediction variability is calculated from test-time transformations and/or multiple model outputs and reported with an entropy-derived reliability value. | `reliability.py`. | TTA, ensembles and entropy are conventional; existing study fails to establish error association. |
| 10 | An OOD score and QC state can downgrade or withhold numeric output. | QC and reliability routing. | OOD validation and a precise acceptance policy are missing; no evidence it improves false-output risk. |
| 11 | The system associates each report with SHA-256 input/model hashes and versioned processing parameters. | `ProvenanceLedger`, `provenance.py`. | Generic hash/provenance is conventional; V4 adapter does not verify its checkpoint; claim a specific technical security effect only if supported. |
| 12 | JSON, CSV and PDF outputs carry the same availability, denominator, calibration and provenance status. | exporter and parity tests. | Useful reporting behavior but likely presentation/information implementation; Section 3(k) and 3(n) concerns. |

**Claim-set conclusion:** Do not submit the above language as-is. The likely route, if any, is a much narrower technical claim centred on a tested and non-obvious rule that measurably reduces erroneous area measurements under defined conditions. None of the candidate dependent features should be asserted as novel merely because implemented.

## 12. Missing disclosure, data ownership and filing blockers

### 12.1 Technical blockers

1. Resolve and document training-image physical MPP. The active 4.1 µm/px setting, the V4 audit's 0.50 µm/px assertion and training script's lack of MPP metadata cannot all be treated as verified truth.
2. Specify one exact versioned eligibility/reliability state machine: inputs, thresholds, order, precedence, outputs and failure handling.
3. Demonstrate that the proposed combination reduces quantitative error or false acceptance versus each constituent module and reasonable baselines.
4. Validate on independent patient/slide/site cohorts with pathologist annotation and suitable reference standard; no patient-level identity can be inferred from filename families.
5. Train and validate any claimed compartment models or maintain explicit unavailable status; the current V4 model registry has no verified weights for major compartments.
6. Correct V4 WSI full-slide memory behavior and target-scale handling; conduct representative real-WSI benchmark.
7. Publish reproducible environment, dataset/split manifest with verified patient separation, model card, exact preprocessing, seed, checkpoint provenance and permission record.
8. Verify TRI_IF identity and retrieve official claim texts/family histories for CN patents before choosing claim scope.

### 12.2 Data, model and ownership

- The RENFAST dataset permission record is blank/unresolved; project records identify Mendeley DOI `10.17632/m2t49zf6xr.1` and state that rights for commercial/patent/redistribution and derivative checkpoint use are not established. The frozen U-Net and two Phase C checkpoints derive from RENFAST and inherit this issue unless terms prove otherwise.
- KPMP/local image and molecular resources have per-file/data-use uncertainties; “open access” is not equivalent to commercial or patent-derivative permission. The one real-slide V4 smoke is specifically noted in project records as lacking formal DUA/IRB provenance.
- Third-party libraries are declared in `RenalFibro_AI_v2/pyproject.toml` and several stage-specific requirements files. The audit did not discover vendored third-party Python source in the in-scope application. Some external binaries and model encoders/weights exist; their licences and inclusion rights must be itemized.
- Determine inventorship/ownership for all code, model training, annotation, and any university/employer/funder contributions. A patent agent should review assignments, employment/IP agreements, contributor history and dataset/model terms.
- A prior session records that selected code/audit files were successfully pushed to a GitHub repository. Whether that repository was public and the exact first-public-access date/content are not established by this audit. Preserve GitHub visibility settings, commit IDs, access logs and dates; obtain urgent counsel advice because pre-filing public availability can affect novelty. Do not make further public disclosures until advised.
- This report omits patient-level image identifiers and biological data. Keep any further patent disclosure free of identifiable sample filenames or sensitive clinical records.

### 12.3 Filing blockers

**Critical:** prior-publication/public GitHub disclosure status; unresolved RENFAST model/data rights; close external prior art including published Chinese documents; MPP training-scale contradiction; no measured benefit from a claimed inventive gate.  
**High:** no independent patient-level clinical/pathology validation; no operational trained cortex/interstitium models; no validated OOD/reliability thresholds; V4 full-slide RAM defect; incomplete claim enablement and best-mode disclosure.  
**Moderate:** confirm all data/source licenses; define exact intended use and avoid diagnostic claims; establish inventorship, ownership, and source release state; obtain official patent family and prosecution records.

## 13. Recommended next steps

1. **Immediately consult a registered Indian patent agent, confidentially.** Bring the source, this report, Git/GitHub publication history, ownership records and a candid disclosure of the CN patent references. Ask for deadline/publication triage before any further sharing.
2. **Freeze evidence and preserve provenance**: exact repository commit, checkpoint hashes, dataset archive hashes, public/private history, model configs, and permissions. Do not rewrite or erase public history.
3. **Resolve data/model rights before relying on RENFAST-derived checkpoints** in a patent application, product, or public technical disclosure.
4. **Resolve the MPP discrepancy at the training-pair level** and correct documentation—not by assuming 4.1 or 0.50. Establish the exact physical scale, if any, from actual pixel data and acquisition metadata.
5. **Choose one inventive hypothesis** (prefer the selective measurement-acceptance rule) and write its exact computational rule before experiments.
6. **Preregister and run the ablation/independent validation plan** with verified patient/slide splits, external center, expert reference, prespecified error and coverage endpoints.
7. **Repair V4 WSI resource behavior** and verify model preprocessing/MPP/checkpoint integrity before making WSI claims.
8. **Run a professional patentability search and claim chart** across Indian, PCT and international families, including full texts and prosecution history for CN116245881 and CN122089696; verify the TRI_IF citation or remove it.
9. **Draft only after claim scope is selected**. Separate patentable technical contribution from product features, clinical claims, and conventional supporting workflow.

## 14. Source references

### Project source, tests and evidence

- Main orchestrator and application: [`pipeline.py`](./RenalFibro_AI_v2/src/application/pipeline.py#L514), [`v3_orchestrator.py`](./RenalFibro_AI_v2/src/application/v3_orchestrator.py#L159), [`streamlit_app.py`](./RenalFibro_AI_v2/src/application/streamlit_app.py).
- Ingestion and calibration: [`loader.py`](./RenalFibro_AI_v2/src/ingestion/loader.py#L197), [`tiling.py`](./RenalFibro_AI_v2/src/preprocessing/tiling.py#L74), [`stain_deconv.py`](./RenalFibro_AI_v2/src/preprocessing/stain_deconv.py#L33).
- QC/model/measurement: [`qc_engine.py`](./RenalFibro_AI_v2/src/quality_control/qc_engine.py#L260), [`baseline_loader.py`](./RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py#L46), [`quantifier.py`](./RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L70), [`engine.py`](./RenalFibro_AI_v2/src/measurement/engine.py#L336), [`reliability.py`](./RenalFibro_AI_v2/src/uncertainty/reliability.py#L144).
- Reporting/molecular: [`exporter.py`](./RenalFibro_AI_v2/src/reporting/exporter.py#L25), [`parser.py`](./RenalFibro_AI_v2/src/report_extraction/parser.py#L382), [`matcher.py`](./RenalFibro_AI_v2/src/molecular_integration/matcher.py#L77), [`multimodal_disabled.py`](./RenalFibro_AI_v2/src/molecular_integration/multimodal_disabled.py#L44).
- Training and tests: [`run_renfast_baseline.py`](./stage2A_audit/run_renfast_baseline.py#L469), [`PHASEA_RESULTS.md`](./stage2A_audit/PHASEA_RESULTS.md), [`PHASEC_REPORT.md`](./stage2A_audit/PHASEC_REPORT.md), [`test_ingestion_qc_and_tiling.py`](./RenalFibro_AI_v2/tests/unit/test_ingestion_qc_and_tiling.py), [`test_compartments_collagen_measurements.py`](./RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py), [`test_stage5a_stabilisation_and_calibration.py`](./RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py).
- V4 WSI/anatomy: [`metadata.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/metadata.py#L206), [`coordinates.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/coordinates.py#L54), [`extractor.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/extractor.py#L89), [`reconstruction.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/reconstruction.py#L57), [`streaming.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/streaming.py#L20), [`storage.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/wsi/storage.py#L13), [`model_registry.py`](./RenalFibro_AI_v2/V4_Independent_Research/src/anatomy/model_registry.py#L140), [`test_stage2_2b_wsi_engine.py`](./RenalFibro_AI_v2/V4_Independent_Research/tests/test_stage2_2b_wsi_engine.py).
- Internal prior-art and rights leads: [`PRIOR_ART_SEARCH.md`](./RenalFibro_AI_v2/documentation/PRIOR_ART_SEARCH.md), [`PATENTABILITY_RISK_REGISTER.md`](./RenalFibro_AI_v2/documentation/PATENTABILITY_RISK_REGISTER.md), [`DATA_PERMISSION_REGISTER.md`](./DATA_PERMISSION_REGISTER.md), and V4 [`MEMORY_AUDIT.md`](./RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_2B_1_INDEPENDENT_AUDIT/MEMORY_AUDIT.md), [`BASELINE_ADAPTER_AUDIT.md`](./RenalFibro_AI_v2/V4_Independent_Research/releases/V4_STAGE2_2B_1_INDEPENDENT_AUDIT/BASELINE_ADAPTER_AUDIT.md).

### Public legal, patent and literature references

1. Government of India, Intellectual Property India: [Patents Act, 1970, consolidated through 1 August 2024](https://ipindia.gov.in/acts/patent-act-1970); [Section 2](https://ipindia.gov.in/acts/patent-act-1970/section-2-5); [Section 3](https://ipindia.gov.in/acts/patent-act-1970/section-3); [Section 10](https://ipindia.gov.in/acts/patent-act-1970/section-10).
2. Intellectual Property India: [Guidelines for Examination of Computer Related Inventions (CRIs) — 2025](https://ipindia.gov.in/resource/patents-resources-guidelines) (official guidelines listing and linked PDF).
3. Border et al., Deep-DUET, [DOI 10.1117/12.2654651](https://doi.org/10.1117/12.2654651), [PubMed record](https://pubmed.ncbi.nlm.nih.gov/37829619/).
4. Suzuki et al., DLRS, [DOI 10.1038/s43856-024-00708-3](https://doi.org/10.1038/s43856-024-00708-3), [PubMed record](https://pubmed.ncbi.nlm.nih.gov/39757253/), [PMC full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC11701080/).
5. Jiang et al., renal allograft fibrosis image analysis, [DOI 10.1016/j.ekir.2021.04.019](https://doi.org/10.1016/j.ekir.2021.04.019).
6. Hermsen et al., renal kidney tissue segmentation, [DOI 10.1681/ASN.2019020144](https://doi.org/10.1681/ASN.2019020144).
7. Chinese patent publication [CN116245881A](https://patents.google.com/patent/CN116245881A/en) and grant publication [CN116245881B](https://patents.google.com/patent/CN116245881B/en).
8. Chinese patent application publication [CN122089696A](https://patents.google.com/patent/CN122089696A/en).

---

**Final technical recommendation: NO-GO for broad or filing-ready claims on the current evidence; conditional GO for confidential patent-agent consultation and further invention-focused experiments.** The current product can be described as a research prototype with real segmentation and guarded measurement code. The possible invention, if any, must be narrowed to a specifically disclosed, enabled and experimentally proven technical mechanism that remains distinct after professional prior-art and Indian eligibility review.
