# RENALFIBRO-AI V4.0 — STAGE 0: COMPLETE READ-ONLY CODEBASE AUDIT

**Workspace Root:** `D:\patent\RenalFibro_AI_v2\`  
**Target V4 Workspace:** `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Document ID:** `V4_STAGE0_CODEBASE_AUDIT.md`  
**Execution Timestamp:** `2026-11-20T15:05:00Z` (`20:35:00+05:30`)  
**Audit Protocol:** Strictly Read-Only. Zero model training, zero weight modifications, zero file overwriting of V3 assets, zero external downloads.  
**Baseline Frozen Release:** `V3-F1.3 — RELEASE_FREEZE_APPROVED_WITH_LIMITATIONS`

---

## 1. EXECUTIVE AUDIT SUMMARY & ENVIRONMENT CONTEXT

### 1.1 Scope & Governance Mandate
RenalFibro-AI is transitioning from its frozen engineering baseline (`V3-F1.3`) into an independent computational research development platform (`V4.0`). The goal of V4.0 is to establish:
1. **Compartment-Aware Fibrosis Quantification:** Decoupling interstitial fibrosis from glomerular, tubular, and vascular collagen signals.
2. **Dual-Stain Collagen Analysis:** Expanding beyond Masson's Trichrome to include dedicated Periodic Acid–Schiff (PAS) and Sirius Red pipelines.
3. **Traceable Physical Metrology & WSI Calibration:** Standardizing anisotropic pixel spacing, coordinate conversions, and uncertainty propagation.
4. **Independent Molecular Integration:** Developing standalone transcriptomic and spatial transcriptomics analysis pipelines while strictly maintaining the biological separation between image morphology and molecular expression (no image-to-gene hallucination).

### 1.2 Workspace Isolation & Git State
- **Repository Root:** `D:\patent\RenalFibro_AI_v2`
- **Active Git Branch:** `main` (commit `d8300e92511fcc1f627d82bc0795e543b3b66eab`)
- **Isolation Guarantee:** All V4 design artifacts, new code, and experimental documentation reside exclusively within `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`. No historical V3-F1.3 source, report, or frozen checkpoint has been altered.
- **Python Execution Environment:** Python 3.13.1, PyTorch 2.7.1+cu118, pytest 9.0.2, OpenSlide-Python, tifffile, ReportLab, Streamlit, Scanpy/AnnData, NumPy, SciPy, OpenCV.

---

## 2. COMPREHENSIVE DIRECTORY & MODULE INVENTORY

The existing codebase in `D:\patent\RenalFibro_AI_v2\src` comprises **15 functional packages** containing **59 Python modules** (`16,543` lines of code), supported by **20 test files** (`136` verified tests) and **4 configuration specifications**.

### 2.1 Module-by-Module Technical Inventory

| Subsystem / Package | Module Path | Primary Classes / Functions | Inputs & Outputs | Current Implementation Status | V4 Reusability Status | Test Coverage & Location |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Annotation** | `src/annotation/coordinates.py` | `CoordinateSpace`, coordinate transform functions | In: (x, y), downsample factor; Out: Level-0 coordinates | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage3d_edge_cases_and_coordinates.py` |
| | `src/annotation/io.py` | `load_annotation_package`, `save_annotation_package` | In: JSON/XML; Out: PathologistAnnotation models | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_pathologist_annotation_io.py` |
| | `src/annotation/manifest.py` | `PilotCohortManifest`, `PilotCaseManifest` | In: Manifest rows; Out: Structured validation cohort | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage3e_pilot_workflow_and_reliability.py` |
| | `src/annotation/models.py` | `PathologistAnnotation`, `AnnotationClass` | In: Geometry coordinates; Out: Validated schema | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_pathologist_annotation_io.py` |
| | `src/annotation/workflow.py` | `CaseAnnotationSession`, `AdjudicationRecord` | In: Multi-rater reviews; Out: Consensus masks | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_expert_validation_metrics.py` |
| | `src/annotation/wsi_format.py` | `WsiAnnotationParser`, GeoJSON/XML parser | In: ASAP / QuPath XML; Out: Shapely polygons | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_pathologist_annotation_io.py` |
| **Application** | `src/application/pipeline.py` | `AnalysisPipelineResult`, `run_full_pipeline` | In: Image path/bytes, config; Out: Analysis report | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_pipeline_and_exports.py` |
| | `src/application/streamlit_app.py` | Streamlit interactive UI | In: User upload; Out: Interactive browser panel | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `PROTO_TESTS.py` |
| | `src/application/v3_orchestrator.py` | `V3ExecutionMode`, `run_v3_integrated_analysis` | In: Image + Molecular data; Out: V3IntegratedResult | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_v3_integrated_platform.py` |
| **Collagen Quantification** | `src/collagen_quantification/quantifier.py` | `CollagenQuantificationResult`, `quantify_collagen_staining` | In: RGB array, stain type; Out: OD intensity & mask | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_collagen_od_consistency.py` |
| **Data Model** | `src/data_model/database.py` | `RenalFibroV3Database` | In: SQL queries, records; Out: SQLite ledger rows | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/data_model/schema.py` | Pydantic / dataclass schemas (`CaseRecord`, etc.) | In: Entity dicts; Out: Validated database entities | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| **Fibrosis Segmentation** | `src/fibrosis_segmentation/architectures.py` | `UNetBaseline`, `AttentionUNet`, `UNetPlusPlus`, `DeepLabV3Wrapper` | In: (B, 3, H, W); Out: (B, 1, H, W) logits | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_v3f1_evaluation_workflow.py` |
| | `src/fibrosis_segmentation/baseline_loader.py` | `load_baseline_unet`, `run_baseline_inference` | In: RGB tile, checkpoint; Out: Probability map | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage4a_output_consistency.py` |
| | `src/fibrosis_segmentation/losses.py` | `BCEWithDiceLoss`, `FocalLoss`, `TverskyLoss` | In: Predictions, targets; Out: Scalar loss | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_pipeline_and_exports.py` |
| | `src/fibrosis_segmentation/metrics.py` | `SegmentationMetrics` (Dice, IoU, Haus) | In: Binary masks; Out: Metric dict | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_expert_validation_metrics.py` |
| | `src/fibrosis_segmentation/trainer.py` | `FibrosisTrainer`, `TrainingConfig` | In: Dataset loaders, config; Out: Trained weights | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_pipeline_and_exports.py` |
| **Ingestion & Calibration** | `src/ingestion/calibration.py` | `PhysicalCalibrationRecord`, `compute_physical_area` | In: MPP metadata, pixels; Out: $\text{mm}^2$, $\mu\text{m}^2$ | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage5a_stabilisation_and_calibration.py` |
| | `src/ingestion/loader.py` | `IngestedImage`, `load_image`, `extract_wsi_tile` | In: File path / bytes; Out: RGB array, MPP | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_ingestion_qc_and_tiling.py` |
| **Measurement Engine** | `src/measurement/engine.py` | `DenominatorMeasurement`, `QuantitativeMeasurementReport` | In: Segmentations, calibration; Out: Multi-denominator metrics | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_compartments_collagen_measurements.py` |
| **Molecular Integration** | `src/molecular_integration/association.py` | `compute_fibrosis_gene_associations` | In: Fibrosis fraction, gene matrix; Out: Correlations | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/molecular_integration/ingestion.py` | `MolecularDataset`, `load_molecular_dataset` | In: CSV, H5, MTX, AnnData; Out: Normalized matrix | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/molecular_integration/matcher.py` | `match_histology_and_molecular` | In: Slide ID, molecular metadata; Out: Linked samples | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/molecular_integration/multimodal_disabled.py` | `MultimodalPredictionDisabledError` | In: Any image-to-gene call; Out: Immediate Exception | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage4a_output_consistency.py` |
| | `src/molecular_integration/preprocessing.py` | `MolecularQCReport`, `filter_and_normalize` | In: Raw counts; Out: QC metrics, CPM/TPM matrix | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/molecular_integration/spatial.py` | `SpatialTranscriptomicsDataset` | In: Visium directory / H5; Out: Spot coordinates & matrix | `PARTIAL` | `NEW_MODULE_REQUIRED` (V4 Refactor) | `test_dataset_registry_reports_uncertainty_molecular.py` |
| **Preprocessing** | `src/preprocessing/stain_deconv.py` | `deconvolve_stain_od`, `compute_tissue_and_artefact_masks` | In: RGB image; Out: OD channels, tissue mask | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_collagen_od_consistency.py` |
| | `src/preprocessing/tiling.py` | `extract_overlapping_tiles`, `TileSpec` | In: Large image / WSI; Out: Grid of $512\times 512$ tiles | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_ingestion_qc_and_tiling.py` |
| **Quality Control** | `src/quality_control/qc_engine.py` | `QualityControlReport`, `evaluate_image_quality` | In: Image, metadata, config; Out: QC & OOD report | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_ingestion_qc_and_tiling.py` |
| **Report Extraction** | `src/report_extraction/parser.py` | `ExtractedReportFindings`, `parse_pathology_text` | In: Clinical text / PDF text; Out: Extracted IFTA | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage3e_pilot_workflow_and_reliability.py` |
| **Reporting & Ledgers** | `src/reporting/exporter.py` | `export_analysis_outputs`, `generate_pdf_report` | In: Results dict; Out: JSON, CSV, PDF, SQLite | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_pipeline_and_exports.py` |
| | `src/reporting/pilot_dashboard.py` | `generate_cohort_summary_dashboard` | In: Cohort runs; Out: Interactive HTML/PNG panel | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage3e_pilot_workflow_and_reliability.py` |
| | `src/reporting/v3_integrated_report.py` | `export_v3_integrated_report` | In: V3IntegratedResult; Out: 3-page clinical PDF | `COMPLETE` | `EXISTING_REQUIRES_MODIFICATION` | `test_v3_integrated_platform.py` |
| | `src/reporting/visuals.py` | `render_histology_summary_panel` | In: RGB, masks, OD; Out: Composite PNG visual | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_pipeline_and_exports.py` |
| **Tissue Segmentation** | `src/tissue_segmentation/compartments.py` | `CompartmentUNet`, `CompartmentAvailabilityStatus` | In: RGB tile; Out: Multi-compartment probabilities | `SCAFFOLD_ONLY` | `NEW_MODULE_REQUIRED` (V4 Priority) | `test_compartments_collagen_measurements.py` |
| | `src/tissue_segmentation/trainer.py` | `CompartmentTrainer`, loss functions | In: Multi-class masks; Out: Model checkpoint | `SCAFFOLD_ONLY` | `NEW_MODULE_REQUIRED` (V4 Priority) | `test_compartments_collagen_measurements.py` |
| **Uncertainty & Reliability** | `src/uncertainty/reliability.py` | `ReliabilityAssessment`, `assess_measurement_reliability` | In: Disagreements, QC, OOD; Out: Reliability tier | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| **Validation & Audit** | `src/validation/comparison.py` | `CohortValidationSummary`, Dice/IoU aggregators | In: Predictions, references; Out: Validation metrics | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_expert_validation_metrics.py` |
| | `src/validation/execution_record.py` | `ValidationRecordLedger` | In: Run details; Out: Cryptographic run ledger | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage3e_pilot_workflow_and_reliability.py` |
| | `src/validation/inter_rater.py` | `InterRaterComparisonResult` | In: Multi-observer masks; Out: Cohen's Kappa, ICC | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_expert_validation_metrics.py` |
| | `src/validation/provenance_tracker.py` | `ValidationTag`, provenance labels | In: Measurement; Out: Labeled scientific provenance | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage4a_output_consistency.py` |
| **Top-Level Framework** | `src/dataset_registry.py` | `DatasetRegistry`, `DatasetRecord` | In: Dataset metadata; Out: Licensing & eligibility gate | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_dataset_registry_reports_uncertainty_molecular.py` |
| | `src/provenance.py` | `ValueProvenance`, `TrackedValue` | In: Primitive values; Out: Auditable tracked values | `COMPLETE` | `EXISTING_AND_REUSABLE` | `test_stage4a_output_consistency.py` |

---

## 3. ARCHITECTURAL SUBSYSTEM DEEP-DIVE AUDIT

### 3.1 Image Ingestion Subsystem (`src/ingestion/loader.py`)
- **Supported File Extensions:**
  - Standard formats: `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff` (via Pillow / OpenCV).
  - Whole-slide formats: `.svs`, `.ndpi`, `.mrxs`, `.scn`, `.bif` (via OpenSlide C-library binding).
  - Pyramidal TIFFs: `.tif`, `.tiff` (handled via OpenSlide with fallback to OME-XML via `tifffile`).
- **Tested vs. Untested Formats:**
  - Tested in CI/regression: PNG, JPEG, Aperio SVS (`test_ingestion_qc_and_tiling.py`, `test_wsi_calibration.py`).
  - Untested on physical files: Hamamatsu NDPI, 3DHISTECH MRXS, Leica SCN, Ventana BIF. These file types parse through generic OpenSlide wrappers but have no dedicated test fixtures in the repository.
- **WSI Pyramid Level Selection:**
  - Automatically selects pyramid level matching `target_mpp` ($\sim 4.1\ \mu\text{m/px}$) within `min_scale_factor` ($0.5$) and `max_scale_factor` ($1.5$).
  - For Aperio 40x ($0.2527\ \mu\text{m/px}$), level 2 ($16\times$ downsample, $\sim 4.044\ \mu\text{m/px}$) is selected.
  - Critical safeguard verified: Downsampled levels carry their actual downsampled MPP, preventing double-rescaling.

### 3.2 Image Quality Control Subsystem (`src/quality_control/qc_engine.py`)
- **Metric Definitions & Threshold Calibration:**
  1. *Focus / Blur Detection:* Laplacian variance $\sigma^2_{\text{Laplacian}}$. Heuristic threshold: $\ge 50.0$. Values $< 50.0$ trigger warning `Low focus heuristic`.
  2. *Tissue Detection:* Mean RGB $< 245.0$ within saturation mask. Calibrated minimum tissue fraction: $\ge 0.20$ ($20\%$). Failure triggers hard refusal `LOW_TISSUE`.
  3. *Exposure & Illumination:* Mean brightness in $[70.0, 242.0]$. Overexposed (white) pixels $> 90\%$ triggers warning; underexposed (dark) pixels $> 35\%$ triggers warning. Contrast standard deviation $< 15.0$ triggers low-contrast warning.
  4. *Artefact Detection:* Non-tissue dark foreign bodies/ink fraction within tissue. Heuristic threshold: $\le 0.25$ ($25\%$).
  5. *Out-of-Distribution (OOD) Gating:* 6-feature RGB distribution (mean and std across R, G, B channels). Compares sample against Phase C reference statistics (`PHASEC_ood_feature_stats.json`, fit on $N=105$ unmasked RENFAST patches).
     - Threshold: Maximum $|z| > 3.0 \implies \mathbf{UNUSUAL}$.
     - Sensitivity gap identified: Whole-canvas extraction (Case A) vs. foreground-only extraction (Case B) causes up to $0.7\ z$-score shift.
  6. *Algorithmic Disagreement Gating:* Absolute difference between U-Net positive tissue fraction and classical collagen positive tissue fraction. Threshold: $> 15.0\ \text{pp} \implies \mathbf{FLAGGED}$.

### 3.3 Preprocessing Subsystem (`src/preprocessing/stain_deconv.py`, `tiling.py`)
- **Optical Density & Stain Deconvolution:**
  - Implements Beer-Lambert optical density transformation: $\text{OD} = -\log_{10}((I + 1) / 256)$.
  - Ruifrok-Johnston colour deconvolution using calibrated $3 \times 3$ stain matrix for Masson's Trichrome (Ponceau-Acid Fuchsin, Aniline Blue, Hematoxylin) and Picrosirius Red.
  - Missing capability: No adaptive stain-vector estimation (e.g. Macenko or Vahadane algorithms). Fixed stain vectors are vulnerable to inter-laboratory staining protocol differences.
  - Missing capability: No Reinhard stain normalization in the live inference pipeline.
- **Tiling Engine:**
  - Grid extraction with configurable tile size ($512 \times 512$) and step size ($256$ to $512$ with overlap).
  - Smooth Gaussian or linear weight blending across overlapping tile margins during whole-image reconstruction.

### 3.4 Fibrosis Segmentation Subsystem (`src/fibrosis_segmentation/`)
- **Model Architecture:** Standard U-Net (`UNetBaseline`) with 4 downsampling stages (64, 128, 256, 512 filters) and bottleneck (1024 filters), double $3\times 3$ convolutions, batch normalization, and ReLU activations.
- **Frozen Checkpoint:** Seed 20261116 (`checkpoint_best.pt`, 31,058,489 bytes, SHA-256: `674b0045ab...`).
- **Input Contract:** Tensor of shape $(1, 3, 512, 512)$ normalized to $[0.0, 1.0]$.
- **Inference Output:** Single-channel sigmoid probability map in $[0.0, 1.0]$. Decision threshold: $0.5$.
- **Known Scientific Limitation:** Trained globally on RENFAST tiles. The model lacks anatomical awareness: sclerotic glomeruli, thickened arterial walls, and peritubular basement membranes are marked positive without anatomical segregation.

### 3.5 Collagen Quantification Subsystem (`src/collagen_quantification/quantifier.py`)
- **Processing Logic:**
  - Deconvolves Masson's Trichrome image to isolate the blue optical density channel.
  - Computes adaptive masked Otsu threshold on non-artefact eligible tissue pixels.
  - Computes collagen positive fraction as $\frac{\text{Collagen Pixels}}{\text{Eligible Tissue Pixels}}$.
  - Computes classical baseline proxy: $\text{Blue} - \text{Red} \ge 2\ \text{intensity units}$.
- **Stain Restrictions:**
  - Supported: `massons_trichrome`, `sirius_red`.
  - Refused: `pas`, `he`, `toluidine_blue`, `if_fluorescence`.
- **Known Limitation:** PAS stain is completely refused by this module. PAS basement membrane matrix quantification does not currently exist.

### 3.6 Anatomical Compartment Identification (`src/tissue_segmentation/compartments.py`)
- **CRITICAL AUDIT VERDICT:** **`SCAFFOLD_ONLY` (ZERO TRAINED WEIGHTS)**.
- While the class `CompartmentUNet` (7 output classes: background, cortex, medulla, glomeruli, tubules, blood vessels, capsule/artefact) and `CompartmentTrainer` are fully implemented in Python, **there are no trained weights, no calibrated model checkpoints, and no ground-truth training datasets in the repository**.
- Honesty contract enforced in code: The module explicitly returns `CompartmentAvailabilityStatus.UNAVAILABLE` and `None` for all anatomical masks unless an external reference mask is supplied.
- Consequently, multi-denominator metrics for `eligible_cortex` and `eligible_interstitium` currently report `available = False`.

### 3.7 Physical Measurements & WSI Calibration (`src/ingestion/calibration.py`, `src/measurement/engine.py`)
- **Traceable Physical Conversion:**
  - Extracts micron-per-pixel metadata from OpenSlide tags (`openslide.mpp-x`, `openslide.mpp-y`), OME-XML (`PhysicalSizeX`, `PhysicalSizeY`), or TIFF resolution tags.
  - Full support for independent anisotropic pixel spacing ($mpp_x \ne mpp_y$).
  - Physical area formula:
    $$\text{Area}_{\text{mm}^2} = \text{Pixel Count} \times \left(mpp_x \times 10^{-3}\right) \times \left(mpp_y \times 10^{-3}\right)$$
  - Calibration safety gate: If MPP is missing, invalid, or out of plausible bounds ($10^{-4}\text{ to }10^3\ \mu\text{m/px}$), physical areas are withheld (`None`/`NaN`), while dimensionless pixel fractions are preserved.
- **Uncertainty Propagation:**
  - Implements relative area uncertainty calculation based on stage micrometer measurement standard deviations.

### 3.8 Molecular Analysis Subsystem (`src/molecular_integration/`)
- **Implemented Capabilities:**
  - Robust ingestion of measured bulk RNA-seq count matrices (CSV/TSV) and 10x Visium spatial datasets (HDF5 `.h5`, MTX matrices, and `tissue_positions.csv`).
  - Strict preservation of expression scale: `RAW_COUNTS`, `TPM`, `FPKM`, `CPM`, `LOG_NORMALIZED` are explicitly typed and never conflated.
  - Spearman rank correlation and Pearson correlation between whole-slide/tile fibrosis fractions and candidate gene expression.
  - Candidate fibrosis gene panel defined in `config/molecular_panel.yaml` (COL1A1, COL1A2, COL3A1, ACTA2, TGFB1, FN1, POSTN, TIMP1).
- **Quarantine Safeguard Verified:**
  - `src/molecular_integration/multimodal_disabled.py` contains `MULTIMODAL_PREDICTION_ENABLED = False`. Any function attempting to infer or predict gene expression from histology images raises `MultimodalPredictionDisabledError`.
  - Legacy Stage 1d MLP checkpoint (`frozen_model_state.pt`) is retired and prohibited from inference.

### 3.9 Reporting Subsystem (`src/reporting/exporter.py`, `v3_integrated_report.py`)
- **Supported Export Formats:**
  1. *JSON Payload:* Complete machine-readable output with full nested provenance, SHA-256 hashes, QC flags, and denominators.
  2. *CSV Summary:* Tabular per-denominator pixel counts, fractions, and physical areas.
  3. *PDF Report:* Formal multi-page document generated via ReportLab containing clinical trial warnings, non-diagnostic disclaimers, visual summary panels, and detailed metrics.
  4. *SQLite Ledger:* Appends cryptographic execution metadata, inputs, and outputs to a local SQLite database (`ProvenanceLedger`) without network egress.

---

## 4. MODEL, CHECKPOINT & ASSET INVENTORY

All 12 frozen checkpoints, pretrained weights, metadata sidecars, and baseline scripts verified in Stage V3-F1.3 were re-audited. Zero modifications or bitrot occurred:

| Asset Name | Category | File Path | Byte Size | SHA-256 Checksum | Validation & Licence Status | V4 Reusability Verdict |
| :--- | :--- | :--- | ---: | :--- | :--- | :--- |
| `checkpoint_best.pt` | Frozen Model Checkpoint | `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` | 31,058,489 | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | Frozen Phase A U-Net; trained on RENFAST trichrome; research use only | `EXISTING_AND_REUSABLE` (as frozen baseline benchmark only) |
| `PHASEC_UNET_seed_20261122_checkpoint.pt` | Frozen Model Checkpoint | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` | 31,059,865 | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | Phase C Ensemble Member 2 (seed 20261122); research use only | `EXISTING_AND_REUSABLE` (ensemble benchmarking) |
| `PHASEC_UNET_seed_20261123_checkpoint.pt` | Frozen Model Checkpoint | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` | 31,059,865 | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | Phase C Ensemble Member 3 (seed 20261123); research use only | `EXISTING_AND_REUSABLE` (ensemble benchmarking) |
| `frozen_model_state.pt` | Retired Model State | `D:\patent\stage1d_freeze\frozen_model_state.pt` | 1,057,739 | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | Legacy Stage 1d MLP expression probe; FAILED biological generalization | **`RETIRED_DO_NOT_USE`** |
| `resnet50-11ad3fa6.pth` | Pretrained Backbone | `D:\patent\stage1_expression\model_cache\checkpoints\resnet50-11ad3fa6.pth` | 102,540,417 | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` | Torchvision official ImageNet-1K V2 weights; BSD-3-Clause | `EXISTING_AND_REUSABLE` (feature extraction) |
| `PHASEC_ood_feature_stats.json` | OOD Reference Stats | `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json` | 586 | `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` | Reference RGB 6-feature mean/std fit on N=105 RENFAST training patches | `EXISTING_AND_REUSABLE` (trichrome OOD gate) |
| `PROTO_VALIDATE.py` | Baseline Script | `D:\patent\prototype\PROTO_VALIDATE.py` | 10,809 | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | Frozen prototype validation script | `EXISTING_AND_REUSABLE` |
| `PROTO_TESTS.py` | Baseline Script | `D:\patent\prototype\PROTO_TESTS.py` | 18,935 | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | Frozen 14-test regression suite | `EXISTING_AND_REUSABLE` |
| `PHASEC_UNET_seed_20261122_metadata.json` | Metadata Sidecar | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_metadata.json` | 834 | `b72daa0173d18e9e1b4cff11f3a3a6b301e572af25a115759e5c6ff6b9689677` | Metadata sidecar for seed 20261122 | `EXISTING_AND_REUSABLE` |
| `PHASEC_UNET_seed_20261123_metadata.json` | Metadata Sidecar | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_metadata.json` | 835 | `b44884d42159416bf1573038414daeac97a9cf35fba5cd76ed9ce90c994186cb` | Metadata sidecar for seed 20261123 | `EXISTING_AND_REUSABLE` |
| `PHASEC_VERIFICATION.json` | Verification Record | `D:\patent\stage2A_audit\PHASEC_VERIFICATION.json` | 1,084 | `397dd5e42442965aaea189a3657e4a9c9346c49e3dc3eb922c1a92596209c8dc` | Authoritative Phase C run record | `EXISTING_AND_REUSABLE` |
| `m2t49zf6xr-1.zip` | Frozen Dataset Archive | `D:\patent\m2t49zf6xr-1.zip` | 518,896,940 | `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e` | Mendeley RENFAST dataset archive (2,350 entries); unverified licence | `EXISTING_AND_REUSABLE` (exploratory baseline only) |

---

## 5. LOCAL DATASET & ANNOTATION INVENTORY

Audit of data assets currently resident on local disk:

| Dataset Identifier | Physical Path | Modality & Stain | Image Format | Verified Patient IDs? | Verified Micron-per-Pixel? | Available Annotations | Legal & Licensing Classification | Compatibility with V4 Tasks |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`RENFAST_FIBROSIS_V1`** | `D:\patent\m2t49zf6xr-1.zip` | Histology (Masson's Trichrome reported) | PNG patches ($512\times 512$) | **NO** (Filename clusters only) | **NO** ($4.1\ \mu\text{m/px}$ unverified assumption) | Binary manual fibrosis masks ($N=300$ unique) | `Class D` (Mendeley Open; commercial & patent terms unstated) | Baseline U-Net benchmark only; unsuitable for compartment training or physical calibration. |
| **`KPMP_LOCAL_TRI_WSI`** | `D:\patent\data\*\wsi\*.svs` | Histology (Trichrome stain) | Aperio SVS ($40\times$ pyramid) | **YES** ($N=29$ patients, 34 WSIs) | **YES** ($0.2527\ \mu\text{m/px}$ from SVS header) | **NONE** (0 expert masks) | `Class E` (KPMP Open Access; commercial use unstated) | WSI calibration testing, tiling, and exploratory collagen analysis; blocked from supervised training. |
| **`KPMP_LOCAL_PAS_SEG`** | `D:\patent\data\*\wsi\*.svs` | Histology (Periodic Acid–Schiff) | Aperio SVS + OME-TIFF | **YES** ($N=14$ patients, 15 WSIs) | **YES** ($0.2527\ \mu\text{m/px}$) | Automated DL compartment masks with pathologist QC | `Class F` (KPMP Open Access; slide IDs do not match TRI slides) | Candidate for PAS compartment feature discovery; unsuitable for trichrome training. |
| **`KPMP_LOCAL_VISIUM`** | `D:\patent\data\*\visium\` | Spatial Transcriptomics + H&E / Brightfield | 10x Visium H5/MTX + PNG | **YES** ($N=40$ patients, 41 samples) | **YES** ($3.310\text{--}3.627\ \mu\text{m/px}$) | Spot coordinates (`tissue_positions.csv`), computational masks | `Class B` (16 files CC BY 4.0; mixed accession) | Ideal for Stage 6 Spatial Transcriptomics & gene correlation modules. |

---

## 6. GAP ANALYSIS & TECHNICAL READINESS FOR V4

### 6.1 What is Production-Ready in V3 and Can Be Directly Reused in V4:
1. **Mathematical Metrology & Calibration (`src/ingestion/calibration.py`):** The anisotropic pixel spacing, unit conversion, and uncertainty propagation code is mathematically complete and tested with 26 dedicated regression tests.
2. **Quality Control & Gating Engine (`src/quality_control/qc_engine.py`):** Blur, exposure, tissue fraction, and artefact detection engines are mature.
3. **Molecular Ingestion Subsystem (`src/molecular_integration/ingestion.py`):** Reading AnnData, HDF5, and MTX spatial files with strict expression-scale checking is fully functional.
4. **Export & Reporting Framework (`src/reporting/exporter.py`):** JSON, CSV, PDF, and SQLite ledger infrastructure is fully operational.
5. **Frozen Baseline Inference Harness (`src/fibrosis_segmentation/baseline_loader.py`):** Provides an immutable, bit-identical reference point for future benchmarking.

### 6.2 Critical Gaps That Must Be Built or Redesigned in V4:
1. **Gap 1: Absence of Compartment Segmentation Models:**  
   `src/tissue_segmentation/compartments.py` is an unweighted architecture scaffold. V4 requires functional, trained segmentation models for glomeruli, tubules, vessels, and interstitium.
2. **Gap 2: Absence of PAS Analysis Pipeline:**  
   The current collagen engine supports only Masson's Trichrome and Picrosirius Red. V4 must implement an independent PAS image analysis pipeline.
3. **Gap 3: Adaptive Stain Normalization:**  
   The current preprocessing pipeline lacks adaptive stain-vector estimation (Macenko/Vahadane) or Reinhard normalization, leaving it vulnerable to scanner colour shifts (as seen in the KPMP OOD failures).
4. **Gap 4: Molecular Differential Expression & Spatial Clustering:**  
   While `molecular_integration` can load count matrices, it lacks actual bioinformatics pipelines (e.g., DESeq2/limma-voom differential expression, spatial clustering, gene set enrichment).
5. **Gap 5: WSI Metrology Verification:**  
   Coordinate transformations from tile to Level 0 need formal round-trip verification using synthetic pyramidal images with known ground-truth geometries.

---

## 7. AUDIT CONCLUSION & NEXT STEPS

Stage 0 audit is **COMPLETE**. The workspace integrity is preserved, all frozen assets match historical hashes, and the technical landscape for RenalFibro-AI V4.0 is fully documented.

**Proceeding Condition:**  
Per Section 3 of the Master Implementation Prompt, work now advances to **Stage 1: V4 Architecture and Scientific Feasibility Design**, to be documented in `V4_Independent_Research\documentation\V4_STAGE1_ARCHITECTURE_AND_FEASIBILITY.md`.
