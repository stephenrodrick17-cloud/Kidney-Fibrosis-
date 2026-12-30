# RenalFibro-AI v3 — Multi-Domain Validation & Scientific Governance Plan

**Supporting Modules:** [`src/validation/comparison.py`](file:///D:/patent/RenalFibro_AI_v2/src/validation/comparison.py), [`src/validation/inter_rater.py`](file:///D:/patent/RenalFibro_AI_v2/src/validation/inter_rater.py), [`src/validation/execution_record.py`](file:///D:/patent/RenalFibro_AI_v2/src/validation/execution_record.py)

---

## 1. Four-Pillar Validation Protocol

1. **Physical Measurement Metrology (Feature A):**
   - *Completed (Software/Synthetic):* 10 controlled calibration tests (isotropic, anisotropic, missing/invalid MPP, OME-XML unit conversion, stage-micrometer quadrature uncertainty, cross-pyramid invariance, partial edge tiles, preview vs. streaming tiled agreement, exact `px → µm² → mm²`).
   - *Pending Stage V3-E Data:* Real multi-scanner verification across `.svs`, `.ndpi`, `.mrxs`, `.scn`, `.bif`, plus NIST-traceable optical stage-micrometer slides.
2. **Segmentation & Compartment Validation (Feature B — Stage V3-F):**
   - Patient-macro Dice, IoU, precision, recall, confusion matrices per compartment (`cortex`, `medulla`, `interstitium`, `glomeruli`, `tubules`, `vessels`).
   - Agreement of automated cortical & interstitial fibrosis % against multi-pathologist consensus (MAE, RMSE, Bland-Altman bias/LoA, Pearson `r`, tie-aware Spearman `rho`, Lin's CCC `ddof=0`).
   - External-center & cross-scanner stratification (zero patient leakage).
3. **Molecular & Association Validation (Feature C):**
   - Input scale fidelity, Ensembl→HGNC mapping recall, library-size QC, batch-effect diagnostics, DE BH-FDR calibration.
   - Patient-level aggregation verification (`n_patients` strictly equal to unique patients), spatial-block bootstrap CI stability, and spatial permutation negative-control validation (verifying shuffled coordinates collapse artificial spatial correlations toward `0`).
4. **Integrated Platform & Clinical Governance:**
   - Modality-independence tests (`HISTOLOGY_ONLY`, `MOLECULAR_ONLY`, `UNPAIRED`, `FULL_INTEGRATED`), PII rejection, explicit sample-pairing checks, PDF/JSON/CSV/SQLite exact numeric/provenance parity, and hash-chain verification.
   - **Non-Claim Rule:** Software test passage NEVER constitutes clinical validation, Banff/IFTA diagnostic grading approval, or regulatory clearance.
