# RenalFibro-AI v3 — Molecular Integration & Association Specification (Feature C)

**Core Modules:** [`config/molecular_panel.yaml`](file:///D:/patent/RenalFibro_AI_v2/config/molecular_panel.yaml), [`src/molecular_integration/ingestion.py`](file:///D:/patent/RenalFibro_AI_v2/src/molecular_integration/ingestion.py), [`src/molecular_integration/preprocessing.py`](file:///D:/patent/RenalFibro_AI_v2/src/molecular_integration/preprocessing.py), [`src/molecular_integration/spatial.py`](file:///D:/patent/RenalFibro_AI_v2/src/molecular_integration/spatial.py), [`src/molecular_integration/association.py`](file:///D:/patent/RenalFibro_AI_v2/src/molecular_integration/association.py), [`src/molecular_integration/multimodal_disabled.py`](file:///D:/patent/RenalFibro_AI_v2/src/molecular_integration/multimodal_disabled.py)

---

## 1. Supported Measured Molecular Inputs

- **Bulk RNA-seq:** CSV/TSV expression tables (`genes_as_rows` or `samples_as_rows`) and `.h5ad` AnnData files, explicitly tagged with `ExpressionScale` (`raw_counts`, `tpm`, `fpkm`, `log_normalized`). Negative counts in `raw_counts` raise `ValueError`.
- **Spatial Transcriptomics:** 10x Visium `.h5` (`filtered_feature_bc_matrix.h5` via `h5py` sparse read), 10x `.mtx`/`.mtx.gz` directories (`matrix.mtx`, `features.tsv`, `barcodes.tsv`), `.h5ad` with `obsm["spatial"]`, and `tissue_positions*.csv` (headered or headerless).
- **Privacy Guard:** Sample metadata columns are checked via `assert_no_direct_pii()`.

## 2. Bioinformatics Preprocessing Pipeline

1. **Gene Mapping (`map_gene_identifiers`):** Strips Ensembl version suffixes (e.g., `ENSG00000108821.14` → `COL1A1`), maps via built-in panel + optional custom GTF/TSV dictionary, and collapses duplicates using scale-appropriate rules (`sum` for `raw_counts`; `mean` for `tpm`/`fpkm`/`log_normalized` — never blindly summing TPM).
2. **Quality Control (`run_molecular_qc`):** Computes missingness fraction, zero-expression gene count, low-library observation count, median library size, and emits `PASS` / `WARN` / `FAIL`.
3. **Scale-Aware Normalization (`normalize_expression`):** `raw_counts` → `log1p_cpm`; `tpm`/`fpkm` → `log2(x + 1)`; `log_normalized` → passthrough without double-logging.
4. **Batch Diagnostics (`run_batch_diagnostics`):** SVD PC1 variance explained + one-way ANOVA & Kruskal-Wallis tests across batch labels.
5. **Differential Expression (`run_differential_expression`):** Two-sided Mann-Whitney U or Welch's t-test returning `log2_fold_change`, `p_value`, **Benjamini-Hochberg FDR `fdr_q_value`** (`statsmodels.stats.multitest.multipletests`), and `direction` (`UP`/`DOWN`/`NOT_SIGNIFICANT`).
6. **Configurable 8-Gene Candidate Panel (`config/molecular_panel.yaml`):** `COL1A1`, `COL1A2`, `COL3A1`, `ACTA2`, `TGFB1`, `FN1`, `POSTN`, `TIMP1`. Explicitly labelled as exploratory candidate genes (NOT automatically validated clinical biomarkers; vascular smooth-muscle confounding noted for `ACTA2`).

## 3. Spatial Transcriptomics & Histology–Molecular Association

- **Multi-Cellular Spot Caveat:** Every spatial summary carries `SPATIAL_MULTICELLULAR_DISCLAIMER` noting that Visium spots capture multi-cellular mixtures (not single cells) and exhibit spatial autocorrelation.
- **Anatomical Region Mapping:** Spots map to anatomical zones ONLY when verified compartment masks exist; otherwise `anatomical_region = "UNAVAILABLE"`.
- **Patient-Level Aggregation Guard:** `compute_histology_molecular_associations()` requires `patient_id` for non-spatial cohorts and aggregates multiple slides/tiles to patient means before computing Pearson `r`, Spearman `rho`, exact p-values, BH-FDR q-values, bootstrap 95% CIs, and permutation null controls.
- **Spatial-Block Bootstrap & Shuffle Control:** Spatial spot datasets use grid-blocked bootstrap resampling (`spatial_block_size`) and spatial permutation negative controls (`shuffle_null_mean`, `permutation_p_value`).

## 4. Disabled Image-to-Gene Prediction (`multimodal_disabled.py`)

Direct inference of gene expression from histology images is **permanently disabled** (`MULTIMODAL_PREDICTION_ENABLED = False`). Calling `predict_genes_from_histology()` raises `MultimodalPredictionDisabledError`.
