# 10 — Proposed Future Architecture: RenalFibro-AI v3 (Design Blueprint Only)

> [!IMPORTANT]
> **Design Document Only — Do NOT Implement Yet.**  
> Per Stage 5 rules, this document proposes the modular target architecture for RenalFibro-AI v3 while preserving the entire existing **v2 frozen baseline** (`checkpoint_best.pt`, `PHASEC_UNET_seed_*.pt`, and legacy parity tests) completely separate and untouched.

---

## 1. Architectural Principles for RenalFibro-AI v3

1. **Strict Separation of v2 Frozen Baseline vs. v3 Models:** The RENFAST v2 binary U-Net resides in an isolated `legacy_baseline` adapter solely for comparative benchmarking and regression parity; v3 compartment, fibrosis, and multimodal models maintain independent registries, checkpoints, and licences.
2. **Streaming-First Low-Memory Execution:** Designed explicitly for local workstation limits (`15.82 GB` RAM, `4.0 GB` VRAM RTX 3050) using true generator-based WSI tiling and MONAI/PyTorch FP16 sliding-window inference.
3. **Single Unified Provenance & Tamper-Evident Audit Backbone:** Consolidates `ValueProvenance` and `ValidationTag` into one strict enum hierarchy and embeds SHA-256 hash chaining directly into the primary SQLite + JSONL audit ledger.
4. **Hierarchical Anatomical Denominators:** Separates macro-zones (`cortex`, `medulla`, `capsule`, `artefact`) from micro-structures (`glomeruli`, `tubules`, `vessels`, `interstitium`) so medullary tubules/vessels are never miscounted as cortical.
5. **Hard Epistemic Wall Between Measured vs. Predicted Molecular Values:** Measured RNA-seq/Visium values, statistical image–gene associations, and any future experimental multimodal predictions carry distinct, mutually exclusive provenance classes and report sections.

---

## 2. Proposed RenalFibro-AI v3 Modular Architecture Diagram

```mermaid
flowchart TB
    subgraph INPUTS["Inputs (Strictly Verified & Provenance-Tagged)"]
        IN_IMG["Histology Image / WSI\n(SVS, NDPI, MRXS, SCN, BIF, OME-TIFF, PNG/JPG)"]
        IN_CAL["Optional Stage Micrometer\nCalibration Image & Certificate"]
        IN_MOL["Optional Measured Molecular Data\n(10x Visium H5/MTX, AnnData .h5ad, Bulk RNA CSV/TSV)"]
        IN_ANN["Optional Pathologist Annotations\n(WSI_CARTESIAN_IMAGE_V1 / GeoJSON / Pilot Workflow)"]
        IN_REP["Optional Clinical Biopsy Report\n(TXT / DOCX / PDF)"]
    end

    subgraph MOD_A["Module A: Calibration, Ingestion & Physical Measurement Engine"]
        A1["Multi-Format WSI & OME-XML Loader\n(Streaming Generator)"]
        A2["Stage Micrometer Calibrator\n& MPP Uncertainty Estimator"]
        A3["15-Check QC, Stain Gate &\nDouble-Rescale Guard"]
        A4["Unified Physical Area Calculator\n(um2, mm2, +/- cal uncertainty)"]
    end

    subgraph MOD_B["Module B: Hierarchical Renal Compartment Segmentation"]
        B1["Macro-Zone Model (Low-Mag ~4-8 um/px)\ncortex | medulla | capsule | artefact"]
        B2["Micro-Structure Model (Mid/High-Mag ~0.5-1 um/px)\nglomeruli | tubules | vessels | interstitium"]
        B3["Reference Annotation Adapter\n(Bridges src/annotation/ consensus masks)"]
    end

    subgraph MOD_C["Module C: Fibrosis Segmentation"]
        C1["v3 Cleared Multi-Center Fibrosis Model\n(Tiled FP16 Inference)"]
        C2["Isolated v2 Frozen RENFAST Comparator\n(Read-Only Legacy Baseline)"]
    end

    subgraph MOD_D["Module D: Collagen Staining Analysis"]
        D1["Stain-Specific Ruifrok OD + CIELAB Otsu\n(Masson's Trichrome / Picrosirius Red)"]
    end

    subgraph MOD_E["Module E: Molecular Data Integration"]
        E1["Loaders: Visium H5/MTX, .h5ad, Bulk CSV/TSV\n+ GTF / Ensembl-to-HGNC Mapper"]
        E2["QC, CPM/log1p/VST Normalization &\nBatch Diagnostics"]
        E3["8-Gene Fibrosis Panel (COL1A1..TIMP1)\n& Wilcoxon/BH-FDR Differential Expression"]
    end

    subgraph MOD_F["Module F: Image-Molecular Association"]
        F1["Spatial Spot-to-Mask Pairing\n(Visium Coordinates & Scalefactors)"]
        F2["Spatial-Block Bootstrap, Shuffle Controls &\nCompartment-Adjusted Patient Regression"]
    end

    subgraph MOD_G["Module G: Multimodal Analysis (Quarantined / Future)"]
        G1["Histology Tile Embedding / MIL Extractor"]
        G2["Multimodal Fusion & Nested Patient-CV\n(Strictly EXPERIMENTAL until External Val)"]
    end

    subgraph MOD_H["Module H: Reliability & Uncertainty"]
        H1["Calibrated Entropy, TTA/Ensemble Variance,\nRGB/Feature OOD & Rejection Gate"]
    end

    subgraph MOD_I["Module I: Unified Provenance & Tamper-Evident Audit"]
        I1["Unified ValueProvenance & TrackedValue"]
        I2["SHA-256 Hash-Chained SQLite + JSONL Ledger\n& DatasetRegistry Leakage Guard"]
    end

    subgraph MOD_J["Module J: Integrated Research Reporting & Workbench"]
        J1["Synchronized JSON / CSV / PDF / Visual Panels\n(Includes Compartments, um2/mm2 & Molecular Sections)"]
        J2["Streamlit / FastAPI Research Workbench\n(Analysis + Pilot Annotation + Validation Dashboard)"]
    end

    IN_IMG --> A1
    IN_CAL --> A2
    A1 --> A3
    A2 --> A3
    IN_ANN --> B3

    A3 --> B1
    A3 --> B2
    A3 --> C1
    A3 --> C2
    A3 --> D1

    B1 --> A4
    B2 --> A4
    B3 --> A4
    C1 --> A4
    C2 --> A4
    D1 --> A4

    A4 --> H1
    C1 --> H1
    B2 --> H1

    IN_MOL --> E1 --> E2 --> E3
    E3 --> F1
    A4 --> F1
    B2 --> F1
    F1 --> F2

    A3 -.->|"Only when cleared multi-center\npaired cohort exists"| G1
    E2 -.-> G2
    G1 --> G2

    A4 --> I1
    E3 --> I1
    F2 --> I1
    G2 --> I1
    H1 --> I1
    IN_REP --> J1
    I1 --> I2 --> J1 --> J2
```

---

## 3. Proposed Unified Input/Output Schemas

### 3.1 Module A — `CalibrationProfile` & `PhysicalAreaMeasurement`
- **Input:** Image/WSI path, `SampleMetadata`, optional `MicrometerCalibrationRecord(micrometer_image_sha256, known_distance_um, measured_pixels_list, mpp_x, mpp_y, mpp_rel_uncertainty, instrument_id, calibrated_utc)`.
- **Output (`PhysicalAreaMeasurement`):**
  - `denominator_name`: `whole_image | eligible_tissue | eligible_cortex | eligible_interstitium`
  - `available: bool`
  - `pixels: int | None`
  - `area_um2: float | None`, `area_mm2: float | None`, `area_uncertainty_mm2: float | None`
  - `fibrosis_pct: TrackedValue`, `fibrosis_area_um2: float | None`, `fibrosis_area_mm2: float | None`
  - `collagen_pct: TrackedValue`, `collagen_area_um2: float | None`, `collagen_area_mm2: float | None`
  - `calibration_source`: `header_openslide | header_ome_xml | header_tiff | stage_micrometer | user_supplied | UNAVAILABLE`

### 3.2 Module B — `HierarchicalCompartmentResult`
- **Input:** Streaming RGB tiles + `CalibrationProfile`, optional `SlideAnnotationPackage` (consensus reference), or verified macro/micro checkpoint paths.
- **Output:**
  - `status`: `UNAVAILABLE | REFERENCE_ANNOTATION_ONLY | VALIDATED_MODEL`
  - `macro_zone_mask`: `{0: background, 1: cortex, 2: medulla, 3: capsule_or_perirenal, 4: excluded_artefact}`
  - `micro_structure_mask`: `{0: interstitium_stroma, 1: glomeruli_non_sclerotic, 2: glomeruli_globally_sclerotic, 3: tubules_normal, 4: tubules_atrophic, 5: blood_vessels}`
  - Derived non-conflated boolean masks: `eligible_cortex_mask`, `eligible_interstitium_mask`, `medulla_mask`, `excluded_mask`.

### 3.3 Modules E & F — `MolecularDataset` & `ImageMolecularAssociationReport`
- **Input:** Measured RNA-seq/Visium file(s), verified `sample_id` / `patient_id` crosswalk, optional `tissue_positions.csv` & `scalefactors_json.json`, and histology masks from Modules B/C/D.
- **Output:**
  - `assay_type`: `bulk_rnaseq | visium_spatial | single_cell_pseudobulk`
  - `normalization_method`: `cpm_log1p | tpm_log1p | vst | pre_normalized_user`
  - `panel_genes`: `("COL1A1", "COL1A2", "COL3A1", "ACTA2", "TGFB1", "FN1", "POSTN", "TIMP1")` with verified Ensembl IDs
  - `differential_expression`: per-gene `log2fc`, `stat`, `p_value`, `fdr_q_value`, `detection_rate`
  - `associations`: per-gene `spearman_rho`, `pearson_r`, `p_value`, `fdr_q_value`, `spatial_block_ci_95`, `shuffle_null_effect`, `compartment_adjusted: bool`

---

## 4. Proposed Unified Provenance Taxonomy (`ValueProvenance` v3)

Replaces the duplicated v2 `ValueProvenance` and `ValidationTag` enums with a single canonical taxonomy enforced across JSON, CSV, PDF, UI, and SQLite:

| Provenance Tag | Meaning | Allowed Use in Reports |
| :--- | :--- | :--- |
| `MEASURED_OPTICAL_HEADER` | Physical MPP / metadata read directly from calibrated scanner/OME-XML header | Calibrated physical area computation |
| `MEASURED_STAGE_MICROMETER` | Physical MPP derived from traceable stage-micrometer image | Calibrated physical area computation (with $\pm$ uncertainty) |
| `MEASURED_RNA_RAW` / `MEASURED_RNA_NORMALIZED` | Laboratory-measured RNA-seq / Visium gene counts or normalized values | Molecular summary, DE, and statistical association |
| `REFERENCE_ANNOTATION_CONSENSUS` | Blinded multi-pathologist consensus / adjudicated mask | Ground-truth validation & training |
| `CLASSICAL_IMAGE_DERIVED` | Deterministic optical-density / image-processing output (e.g., Ruifrok collagen OD) | Orthogonal comparator (never biochemical mass) |
| `AI_SEGMENTATION_VALIDATED` | Output from an externally validated, cleared v3 segmentation model | Research quantitative summary (with validation citation) |
| `AI_SEGMENTATION_EXPLORATORY` | Output from internal/legacy model (e.g., frozen v2 RENFAST U-Net) | Exploratory benchmark only |
| `STATISTICAL_ASSOCIATION_EXPLORATORY` | Image-vs-measured-RNA statistical association (paired samples only) | Research hypothesis generation only |
| `AI_PREDICTED_MOLECULAR_EXPERIMENTAL` | Future multimodal prediction (strictly isolated from measured RNA) | Quarantined experimental appendix only; never clinical |
| `SCRATCH_UNCALIBRATED` | Dimensionless pixel fraction from uncalibrated image (no physical MPP) | Diagnostic visualization only; $\text{mm}^2$ blocked |
| `USER_CLINICAL_REPORT` | Verbatim-quoted value extracted from user-provided biopsy report | Report reconciliation only |
| `UNAVAILABLE` | Metric cannot be computed due to missing model, calibration, or reference data | Rendered explicitly as `UNAVAILABLE` / `N/A` across all channels |
