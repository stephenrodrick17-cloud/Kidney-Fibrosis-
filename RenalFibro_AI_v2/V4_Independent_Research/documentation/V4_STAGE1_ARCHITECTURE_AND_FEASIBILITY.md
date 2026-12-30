# RENALFIBRO-AI V4.0 — STAGE 1: ARCHITECTURE & SCIENTIFIC FEASIBILITY DESIGN

**Workspace Root:** `D:\patent\RenalFibro_AI_v2\`  
**Target V4 Workspace:** `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Document ID:** `V4_STAGE1_ARCHITECTURE_AND_FEASIBILITY.md`  
**Execution Timestamp:** `2026-11-20T15:10:00Z` (`20:40:00+05:30`)  
**Parent Audit Reference:** `V4_STAGE0_CODEBASE_AUDIT.md`  
**Status Rule:** Strictly Staged Engineering Specification. Planned components are marked with authoritative statuses; none are claimed as implemented.

---

## 1. EXISTING CAPABILITIES & REUSABILITY MATRIX

Based on the forensic codebase audit (Stage 0), every component proposed for RenalFibro-AI V4.0 has been classified into exactly one status:

| V4 Component / Module | Target Subsystem | Proposed Role in V4.0 | Authoritative Status | Rationale & Scientific Dependencies |
| :--- | :--- | :--- | :---: | :--- |
| `PhysicalCalibrationRecord` | Ingestion & Calibration | Anisotropic scale conversion & physical area calculation | `EXISTING_AND_REUSABLE` | Mathematically complete; verified across 26 unit/regression tests. |
| `QualityControlReport` | Quality Control | Blur, tissue, exposure, artefact detection | `EXISTING_REQUIRES_MODIFICATION` | Core logic reusable; requires adaptive stain normalization to fix false OOD on external scanners. |
| `FrozenUNetBaseline` | Fibrosis Inference | Immutable benchmark comparator | `EXISTING_AND_REUSABLE` | Preserved bit-identical to Phase C seed 20261116; used strictly as historical baseline. |
| `RuifrokJohnstonDeconv` | Preprocessing | 3-chromophore optical density separation | `EXISTING_REQUIRES_MODIFICATION` | Fixed stain matrix works for standard trichrome; needs adaptive stain-vector estimation (Macenko). |
| `GlomerulusSegmentationModule` | Anatomical Compartments | Automated segmentation of glomerular tufts & Bowman's space | `NEW_MODULE_REQUIRED` | Essential to exclude false positive glomerular fibrosis from interstitial scoring. Requires trained weights. |
| `TubuleSegmentationModule` | Anatomical Compartments | Segmentation of proximal/distal tubular boundaries & lumen | `NEW_MODULE_REQUIRED` | Distinguishes tubular atrophy from pure interstitial expansion. |
| `VesselSegmentationModule` | Anatomical Compartments | Detection of renal arteries, arterioles & intimal elastosis | `NEW_MODULE_REQUIRED` | Excludes vascular wall collagen from interstitial fibrosis denominator. |
| `InterstitiumSegmentationModule` | Anatomical Compartments | Derivation of pure interstitial compartment mask | `NEW_MODULE_REQUIRED` | $\text{Interstitium} = \text{Tissue} \setminus (\text{Glomeruli} \cup \text{Tubules} \cup \text{Vessels})$. |
| `CortexMedullaSegmentationModule`| Anatomical Compartments | Low-power cortical vs. medullary segmentation | `EXPERIMENTAL` | Cortical tissue is required for standard Banff interstitial fibrosis scoring. |
| `PASAnalysisPipeline` | Collagen Analysis | Dedicated PAS image analysis for basement membranes | `NEW_MODULE_REQUIRED` | Current engine strictly refuses PAS stain; requires dedicated optical density & matrix logic. |
| `WSILevelCoordinateTransform` | WSI Metrology | Multi-resolution round-trip coordinate engine | `EXISTING_REQUIRES_MODIFICATION` | Base formulas exist; requires formal round-trip verification with synthetic pyramidal images. |
| `BulkRNASeqDifferentialAnalysis`| Molecular Integration | Count normalization, QC, and differential testing (DESeq2/limma) | `NEW_MODULE_REQUIRED` | Existing code only ingests count matrices; bioinformatics statistical testing must be added. |
| `SpatialTranscriptomicsClustering`| Molecular Integration | 10x Visium spot clustering & spatial gene scoring | `NEW_MODULE_REQUIRED` | Spatial coordinates load, but spatial autocorrelation / Morans I / clustering needs implementation. |
| `ImageToGenePredictionModel` | Molecular Integration | Direct prediction of transcriptomics from histology | **`UNAVAILABLE`** | **STRICTLY PROHIBITED.** Fails biological validation; permanently quarantined per governance. |
| `MultiModalProvenanceLedger` | Reporting & Provenance | Unified JSON, CSV, PDF, and SQLite export engine | `EXISTING_REQUIRES_MODIFICATION` | Reusable; requires extension to include anatomical compartment exclusion reporting. |

---

## 2. DETAILED ARCHITECTURAL BLUEPRINT (V4 SUBSYSTEMS)

```mermaid
flowchart TD
    subgraph INGESTION["1. Ingestion & Physical Metrology"]
        RawImage["Input Histology Image\n(PNG, JPG, TIFF, SVS)"]
        MetaExtract["Metadata Parser\n(OpenSlide / OME-XML / TIFF)"]
        ScaleEngine["Physical Calibration Engine\n(mpp_x, mpp_y, uncertainty)"]
        RawImage --> MetaExtract --> ScaleEngine
    end

    subgraph QC["2. Quality Control & Normalization"]
        QC_Engine["QC Engine\n(Blur, Tissue %, Artefact, Overexp)"]
        Norm_Engine["Adaptive Normalization\n(Macenko Stain Vectors / Reinhard)"]
        ScaleEngine --> QC_Engine --> Norm_Engine
    end

    subgraph COMPARTMENTS["3. Anatomical Compartment Identification (Stage 2)"]
        GlomMod["Glomerulus Module\n(Exclude Sclerosis)"]
        TubMod["Tubule Module\n(Tubular Boundary)"]
        VessMod["Vessel Module\n(Exclude Intima)"]
        TissueMod["Eligible Tissue\n(Foreground Mask)"]
        Norm_Engine --> GlomMod
        Norm_Engine --> TubMod
        Norm_Engine --> VessMod
        Norm_Engine --> TissueMod
    end

    subgraph FIBROSIS_QUANT["4. Compartment-Aware Quantification (Stage 3 & 4)"]
        UNet_Baseline["Frozen V3 U-Net\n(Whole-Tile Baseline)"]
        Collagen_Tri["Masson's Trichrome\n(Blue OD Deconv)"]
        Collagen_PAS["PAS Analysis\n(Basement Membrane OD)"]
        ExclusionEngine["Compartment Exclusion Engine\nInterstitium = Tissue \\ (Glom ∪ Vess)"]
        Norm_Engine --> UNet_Baseline
        Norm_Engine --> Collagen_Tri
        Norm_Engine --> Collagen_PAS
        GlomMod & TubMod & VessMod & TissueMod --> ExclusionEngine
        UNet_Baseline & Collagen_Tri & Collagen_PAS --> ExclusionEngine
    end

    subgraph MOLECULAR["5. Standalone Molecular Subsystem (Stage 6)"]
        RawCounts["Bulk RNA-seq / Visium\n(Count Matrices, H5, MTX)"]
        MolQC["Molecular QC & Normalization\n(Library size, CPM/TPM)"]
        DiffExpr["Differential Expression & GSEA\n(Candidate Fibrosis Panel)"]
        SpatialClust["Spatial Clustering & Gene Maps\n(Tissue Coordinates)"]
        RawCounts --> MolQC --> DiffExpr
        MolQC --> SpatialClust
    end

    subgraph REPORTING["6. Provenance-Aware Research Reporting (Stage 7)"]
        ExclusionEngine --> ReportEngine["Unified Reporting & Ledger\n(JSON, CSV, PDF, SQLite)"]
        DiffExpr & SpatialClust -. Matched Metadata .-> ReportEngine
    end
```

---

## 3. SUBSYSTEM SCIENTIFIC & TECHNICAL SPECIFICATIONS

### 3.1 Anatomical Compartment Identification Framework (Stage 2)
The platform requires modular, independent segmentation interfaces inheriting from a common abstract base class:

```python
class BaseCompartmentSegmentationModule(ABC):
    @abstractmethod
    def segment(
        self, 
        image_rgb: np.ndarray, 
        pixel_spacing_mpp: tuple[float, float] | None = None
    ) -> CompartmentSegmentationResult:
        """Return probability map, binary mask, confidence, and provenance."""
        pass
```

- **Target Classes & Boundaries:**
  1. `GlomerulusSegmentationModule`: Segments glomerular tufts and Bowman's capsule. Crucial for nephrosclerosis where obsolescent glomeruli fill with collagen that must not be counted as interstitial fibrosis.
  2. `TubuleSegmentationModule`: Identifies proximal and distal tubular cross-sections, tubular basement membranes, and lumina.
  3. `VesselSegmentationModule`: Identifies interlobular arteries, arterioles, and veins. Essential to prevent elastosis/adventitial collagen from falsely inflating interstitial fibrosis.
  4. `InterstitiumSegmentationModule`: Computed deterministically:
     $$\mathcal{M}_{\text{interstitium}} = \mathcal{M}_{\text{tissue}} \setminus \left(\mathcal{M}_{\text{glomeruli}} \cup \mathcal{M}_{\text{vessels}} \cup \mathcal{M}_{\text{tubules}}\right)$$
- **Candidate Public Models & Datasets for Investigation:**
  - *HuBMAP / HPA Kidney Segmentation Challenge (Kaggle/HuBMAP):* Glomeruli and functional tissue units (FTU) annotated on high-resolution PAS whole-slide images.
  - *KPMP Atlas PAS Segmentation Masks (`KPMP_LOCAL_PAS_SEG`):* 15 WSIs with multi-channel OME-TIFF masks covering glomeruli, tubules, and vessels.
  - *MONAI / PathoSeg Pretrained U-Net/Swin-UNETR:* Candidates for transfer learning or zero-shot inference.

### 3.2 Compartment-Aware Fibrosis Quantification (Stage 3)
To overcome the single-denominator limitation of V3, V4 defines four strictly separated mathematical denominators:

1. **Whole-Image Denominator:**
   $$\text{Fraction}_{\text{canvas}} = \frac{N_{\text{fibrosis}}}{H \times W} \times 100\%$$
2. **Total Tissue Denominator:**
   $$\text{Fraction}_{\text{tissue}} = \frac{N_{\text{fibrosis}} \cap \mathcal{M}_{\text{tissue}}}{N_{\text{tissue}}} \times 100\%$$
3. **Eligible Tissue Denominator:**
   $$\text{Fraction}_{\text{eligible}} = \frac{N_{\text{fibrosis}} \cap \mathcal{M}_{\text{eligible}}}{N_{\text{eligible}}} \times 100\% \quad (\text{Artefacts Excluded})$$
4. **Primary Interstitial Denominator (New V4 Gold Standard):**
   $$\text{Fraction}_{\text{interstitial}} = \frac{N_{\text{fibrosis}} \cap \mathcal{M}_{\text{interstitium}}}{N_{\text{interstitium}}} \times 100\%$$

Each metric is accompanied by:
- Associated physical area ($\text{mm}^2$) if and only if valid calibration exists.
- Separate reporting of excluded glomerular-associated signal and vascular-associated signal.

### 3.3 Collagen Analysis Engine Enhancement (Stage 4)
- **Masson's Trichrome Improvements:**
  - Implement Macenko adaptive stain-vector estimation to derive image-specific Ponceau-Acid Fuchsin and Aniline Blue absorption vectors.
  - Mitigate scanner-specific color shifts (such as the Aperio KPMP RGB divergence observed in V3-F1).
- **Periodic Acid–Schiff (PAS) Pipeline Design:**
  - New dedicated module: `PASMatrixQuantifier`.
  - Deconvolves Basic Fuchsin/Sulfurous Acid chromophore from Hematoxylin counterstain.
  - Quantifies mesangial matrix expansion, basement membrane thickening, and tubular brush border loss.
  - Explicit non-claim: Documented clearly as carbohydrate/glycoprotein staining area, not collagen type I/III.

### 3.4 Physical Metrology & WSI Verification (Stage 5)
- Standardize full coordinate provenance across zoom levels:
  $$(X_0, Y_0) = \left(X_{\text{tile}} \cdot 2^{\text{level}} + X_{\text{origin}}, Y_{\text{tile}} \cdot 2^{\text{level}} + Y_{\text{origin}}\right)$$
- Create synthetic multiscale pyramidal images with known pixel spacings and geometric fiducials (circles, squares of known $\text{mm}^2$ area) to prove coordinate transformation reversibility ($< 10^{-6}\ \text{px}$ error).

### 3.5 Standalone Molecular Subsystem (Stage 6)
- **Bulk RNA-seq Pipeline:**
  - Standardized count normalization: Median-of-ratios (DESeq2-style) or TMM (edgeR-style).
  - Outlier detection via PCA and sample-to-sample distance matrices.
  - Differential expression testing between user-defined exploratory groups with Benjamini-Hochberg FDR correction.
  - Gene Set Enrichment Analysis (GSEA) on GO Fibrosis / Extracellular Matrix gene sets.
- **Spatial Transcriptomics (10x Visium):**
  - Graph-based spatial clustering (Leiden/Louvain on spatial spot expression).
  - Spatially variable gene (SVG) identification via SpatialDE or Moran's $I$.
  - Candidate Fibrosis Panel mapping (COL1A1, COL1A2, COL3A1, ACTA2, TGFB1, FN1, POSTN, TIMP1).
- **Strict Biological Non-Hallucination Guard:**
  - The molecular and imaging pipelines run as independent microservices.
  - No synthetic expression values are ever generated from image tiles.

---

## 4. LICENSING, ETHICS & DATA GOVERNANCE REQUIREMENTS

| Asset / Dataset | Local Path | License / Access Terms | Permitted in V4 Research? | Derivative Model Training Permitted? | Commercial / Patent Use Permitted? |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **RENFAST Benchmark** | `D:\patent\m2t49zf6xr-1.zip` | Mendeley Open (blank license) | **YES** (Research Baseline) | **YES** (Frozen Baseline Only) | **UNRESOLVED** (Requires formal clearance) |
| **KPMP Trichrome WSIs** | `D:\patent\data\*\wsi\*.svs` | KPMP Data Use Agreement (Open Access) | **YES** (Computational Research) | **RESTRICTED** (Research use; commercial rights unstated) | **UNRESOLVED** |
| **KPMP PAS Segmentation**| `D:\patent\data\*\wsi\*.svs` | KPMP Data Use Agreement | **YES** (Compartment Exploration) | **RESTRICTED** | **UNRESOLVED** |
| **KPMP 10x Visium** | `D:\patent\data\*\visium\` | Mixed: CC BY 4.0 / KPMP Open Catalog | **YES** (Spatial Validation) | **YES** (Where CC BY 4.0 verified) | **RESTRICTED** |
| **ImageNet ResNet-50** | `.../resnet50-11ad3fa6.pth` | BSD 3-Clause | **YES** | **YES** | **YES** |

**Mandatory Rule:** In all V4 code and documentation, models trained on academic or unresolved-license datasets must be watermarked with `FOR_RESEARCH_USE_ONLY`.

---

## 5. TESTING & VERIFICATION STRATEGY

1. **Unit Test Coverage Requirement:** Every new V4 class must achieve $\ge 90\%$ branch coverage in `tests/unit/`.
2. **Frozen V3 Regression Guard:** The existing 136-test regression suite (`pytest tests -v`, `PROTO_TESTS.py`, `SCRATCH_TESTS.py`) must be executed prior to any release, with 0 allowable regressions.
3. **Metrological Invariance Testing:** Synthetic images resized across $1.0\times, 1.5\times, 2.0\times$ downsamples must produce identical physical area measurements within $\pm 0.1\%$ numerical tolerance.
4. **Biological Separation Verification:** Automated AST test confirming zero import statements or function calls connecting image features directly to predicted gene expression.

---

## 6. IMPLEMENTATION ROADMAP & SEQUENCING

```mermaid
flowchart LR
    S0["Stage 0: Audit\n(COMPLETE)"] --> S1["Stage 1: Architecture\n(CURRENT)"]
    S1 --> S2["Stage 2: Compartment\nSegmentation"]
    S2 --> S3["Stage 3: Compartment-Aware\nFibrosis"]
    S3 --> S4["Stage 4: Dual-Stain\nCollagen Engine"]
    S4 --> S5["Stage 5: WSI Calibration\n& Metrology"]
    S5 --> S6["Stage 6: Independent\nMolecular Engine"]
    S6 --> S7["Stage 7: Integrated\nReporting"]
    S7 --> S8["Stage 8: Regression\n& Release Freeze"]
```

- **Immediate Next Step:** Review Stage 0 and Stage 1 reports. Upon user alignment, proceed to **Stage 2: Anatomical Compartment Identification Interface Design**.
