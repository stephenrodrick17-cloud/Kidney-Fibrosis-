# 06 — Feature C Readiness Audit: Molecular & Gene-Expression Integration

**Feature Scope:** Ingestion, QC, normalization, differential expression, and spatial/sample-level association of genuine measured transcriptomics (bulk RNA-seq and 10x Visium spatial transcriptomics) with quantitative histology, plus strict provenance separation and readiness assessment for future multimodal modeling.  
**Overall Readiness:** **MINIMAL PROTOTYPE (~15% engineering infrastructure; 0% multimodal predictive modeling; prior Stage 1d prediction attempt FAILED).**

---

## 1. Existing Molecular Capabilities Audit (Verified from Code & Environment)

### 1.1 Inside `D:\patent\RenalFibro_AI_v2\`
Only **one** implementation module exists: `src/molecular_integration/matcher.py` (`153` lines).

| Molecular Capability | Present in `RenalFibro_AI_v2`? | Evidence / Exact Code Check |
| :--- | :---: | :--- |
| **1. Imported measured RNA-seq expression** | **Partial (Pre-Built CSV/DF Only)** | `matcher.py:76` accepts an already-formatted `pd.DataFrame`. **Zero** file loaders for 10x `.h5`, `.mtx`, `.h5ad` (AnnData), Seurat `.rds`, or raw gene-by-sample count matrices. |
| **2. Normalized gene-expression values** | **NO** | `matcher.py` assumes values in `molecular_df` are already normalized. No library-size QC, mitochondrial % filter, CPM/TPM, `log1p`, DESeq2 size-factor, or VST normalization exists. |
| **3. Differential expression (DE) analysis** | **NO** | No high-vs-low fibrosis DE testing (Wilcoxon/Mann-Whitney, t-test, PyDESeq2), no log2 fold-change, no p-values, no Benjamini-Hochberg FDR q-values. |
| **4. Matched histology & RNA-seq sample IDs** | **Implemented (Strict Guard)** | `matcher.py:100–109` enforces `molecular_sample_id == image_sample_id` (`REFUSED_UNPAIRED_SAMPLE` on mismatch) and rejects empty/missing data (`REFUSED_NO_MATCHED_DATA`). |
| **5. Spatial transcriptomics (Visium) integration** | **NO (in v2)** | `matcher.py` expects pre-paired `spot_fibrosis_pct` in the DataFrame. No `tissue_positions.csv` + `scalefactors_json.json` coordinate projection or spot-to-mask aggregation exists in v2 *(note: legacy scripts in `D:\patent\prototype\` and `D:\patent\stage_FA\` did have spot-level alignment and spatial-block bootstrap, which were NOT ported into v2)*. |
| **6. Image-to-expression association** | **Minimal (Uncalibrated r / rho Only)** | `matcher.py:120–143` computes raw per-gene `detection_rate`, `mean_expression`, Pearson `r`, and Spearman `rho`. **No p-values, no FDR, no confidence intervals, no spatial-block bootstrap, no spatial-shuffle negative control, no patient-level mixed-effects modeling.** |
| **7. Predictive multimodal modeling** | **NO (0% in v2)** | Intentionally excluded by v2 design invariant (`matcher.py:3–6`: *"Never predicts gene expression from H&E/Trichrome histology alone"*). No image embedding extractor or multimodal fusion model exists in v2. |
| **8. Molecular validation** | **NO (Prior Stage 1d FAILED)** | `D:\patent\stage1d_freeze\frozen_model_state.pt` (legacy ResNet-50→MLP probe) **FAILED** Gate A and Stage G2 cross-participant confirmation (`Spearman = 0.1154`). Cross-participant fibrosis-vs-gene relationships were NOT established. |
| **9. Provenance separation (measured vs predicted)** | **Partial** | `ValueProvenance` (`src/provenance.py`) has `MEASURED`, `EXPERIMENTAL`, `AI_ESTIMATE`, `UNAVAILABLE`, but **lacks** distinct molecular provenance tags (e.g., `MEASURED_RNA_RAW`, `MEASURED_RNA_NORMALIZED`, `STATISTICAL_ASSOCIATION_EXPLORATORY`, `AI_PREDICTED_MOLECULAR_EXPERIMENTAL`). |
| **10. GTF/GFF, Ensembl IDs, Batch Correction, Seurat/Scanpy I/O** | **NO (in v2 code)** | Zero code in `src/` uses `scanpy`, `anndata`, `h5py`, `BioPython`, or GTF/GFF parsers — **even though `scanpy 1.12.4`, `anndata 0.13.4`, `h5py 3.16.0`, `BioPython 1.86`, and `statsmodels 0.14.6` are ALREADY installed** in `C:\Users\asus\python.exe`! |
| **11. PDF / CSV Reporting of Molecular Results** | **Missing in PDF & CSV** | `pipeline.py:731` places `molecular` in `analysis_report.json` and `streamlit_app.py:195` displays raw JSON, **but `exporter.py::generate_pdf_report()` ignores `payload["molecular"]` completely** (lines 252–277) and no molecular CSV is exported. |

---

## 2. Evaluation of the Candidate 8-Gene Fibrosis Panel

We verified the 8 candidate fibrosis genes directly against both `src/molecular_integration/matcher.py` and a real local KPMP 10x Visium matrix (`D:\patent\data\27-10157\visium\outs\filtered_feature_bc_matrix.h5`, `36,601` features × `969` spots, read-only via `h5py`):

| Gene Symbol | Ensembl Gene ID (Verified in Local KPMP Visium H5) | Biological Role in Renal Fibrosis | In `matcher.py` Default Tuple? | Assessment |
| :--- | :--- | :--- | :---: | :--- |
| **`COL1A1`** | `ENSG00000108821` | Type I collagen $\alpha_1$ chain; primary fibrillar ECM component of interstitial fibrosis | **Yes** | Core ECM structural marker |
| **`COL1A2`** | `ENSG00000164692` | Type I collagen $\alpha_2$ chain; co-assembled with COL1A1 in fibrotic stroma | **Yes** | Core ECM structural marker |
| **`COL3A1`** | `ENSG00000168542` | Type III collagen $\alpha_1$ chain; early/active interstitial ECM deposition | **Yes** | Core ECM structural marker |
| **`ACTA2`** | `ENSG00000107796` | $\alpha$-smooth muscle actin; myofibroblast activation (caution: also strongly expressed in vascular smooth muscle cells — requires vessel masking/deconvolution!) | **Yes** | Myofibroblast marker (vessel confounder) |
| **`TGFB1`** | `ENSG00000105329` | Transforming growth factor-$\beta_1$; canonical pro-fibrotic signaling cytokine (often lower mRNA abundance/higher dropout in Visium) | **Yes** | Master signaling regulator |
| **`FN1`** | `ENSG00000115414` | Fibronectin 1; provisional ECM scaffold in active tubulointerstitial fibrosis | **Yes** | Active ECM remodeling marker |
| **`POSTN`** | `ENSG00000133110` | Periostin; matricellular protein strongly upregulated in progressive CKD interstitial fibrosis | **Yes** | High-specificity matricellular marker |
| **`TIMP1`** | `ENSG00000102265` | Tissue inhibitor of metalloproteinases 1; suppresses ECM degradation (MMP inhibition) | **NO (MISSING!)** | **Must be added** to `CANDIDATE_FIBROSIS_GENES` in v3 |

**Critical Bioinformatics & Biological Caveats:**
1. **`ACTA2` Vascular Confounding:** In kidney biopsies, arteries/arterioles express very high `ACTA2` regardless of interstitial fibrosis. Correlating bulk or unmasked spot `ACTA2` without Feature B vessel/compartment awareness can produce false positive associations.
2. **Spatial Autocorrelation Inflation:** Adjacent Visium spots (`55 µm` diameter, `100 µm` center-to-center) are spatially autocorrelated; naive spot-level Pearson/Spearman p-values drastically inflate Type I error. Association testing MUST use **spatial-block bootstrap** (for within-slide spot tests) and **patient-level aggregation / mixed-effects models** (for multi-patient cohorts).
3. **Stain/Section Mismatch Risk:** Local KPMP Visium images (`tissue_hires_image.png`) are H&E / unspecified spatial capture sections (`NOT` Masson's Trichrome), whereas KPMP `_TRI_` WSIs are separate serial sections from the same participant. Cross-section biological correlation cannot assume pixel-level co-registration without validated serial-section registration.

---

## 3. Extend Existing Module vs. Build New Module?

- **Keep & Wrap `matcher.py`'s Core Invariants:** Its strict sample-ID matching guard (`REFUSED_UNPAIRED_SAMPLE`), empty-data refusal (`REFUSED_NO_MATCHED_DATA`), and explicit `EXPERIMENTAL` provenance discipline are well-designed and should be preserved.
- **New Modular Package Required for v3 (`src/molecular_integration/` expanded into 4 focused submodules):**
  1. `io_loaders.py`: Read-only loaders for 10x Visium `.h5` (`h5py`/`scanpy`), 10x MTX directories, `.h5ad` (`anndata`), bulk RNA-seq `.csv`/`.tsv`, and optional GTF/GFF / Ensembl-to-HGNC mapping tables (with Seurat interoperability via `.h5ad`/CSV/MTX).
  2. `preprocessing.py`: Library-size QC, gene detection filtering, mitochondrial fraction check, deterministic CPM/TPM + `log1p` normalization, optional cohort batch-effect inspection (PCA/silhouette) and explicit batch correction flags.
  3. `differential_expression.py`: High-vs-low fibrosis differential expression (Mann-Whitney/Wilcoxon, log2FC, Benjamini-Hochberg FDR q-values) and module-score calculation for the 8-gene fibrosis panel (`COL1A1`, `COL1A2`, `COL3A1`, `ACTA2`, `TGFB1`, `FN1`, `POSTN`, `TIMP1`).
  4. `association.py`: Spatial spot-to-mask pairing (using Visium `tissue_positions.csv` + `scalefactors_json.json`), spatial-block bootstrap CIs, spatial-shuffle negative controls, and patient-level cohort regression (strictly separating measured RNA associations from any future predictive multimodal module).

**Strict Scientific Rule Maintained:** RenalFibro-AI v3 MUST NEVER infer or fabricate gene expression from histology images alone, and any future multimodal predictive experiment must remain strictly quarantined under a dedicated `AI_PREDICTED_MOLECULAR_EXPERIMENTAL` provenance tier and blocked from clinical reporting unless externally validated across multiple independent centers.
