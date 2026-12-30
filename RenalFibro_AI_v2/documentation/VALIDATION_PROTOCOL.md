# External Clinical & Technical Validation Protocol — RenalFibro-AI v2

**Status:** Pre-Validation Research Protocol (`NOT YET EXECUTED ON EXTERNAL COHORTS`)  

---

## 1. Objectives & Pre-Registered Endpoints
Before any transition beyond internal research software, **RenalFibro-AI v2** must undergo multi-centre external validation across independent nephrology centres and scanners.

### Co-Primary Technical & Quantitative Endpoints
1. **Pixel/Patch Segmentation Overlap:** Family/patient-macro Dice, IoU, boundary F1 (`<= 2 px` tolerance at target `4.1 µm/px`), and HD95 against **consensus pathologist annotations** across **all fibrosis severity strata** (`0–5%`, `5–15%`, `15–30%`, `30–50%`, `> 50%`), specifically resolving the current RENFAST `0–15%` blind spot.
2. **Continuous Area Agreement:** Lin's Concordance Correlation Coefficient (`CCC >= 0.85` target), MAE, RMSE, Pearson $r$, Spearman $\rho$, and Bland–Altman bias & 95% Limits of Agreement (`eligible_interstitium` denominator once Module B is trained and validated; tracked separately from `eligible_cortex` and `eligible_tissue`).
3. **Reliability & Rejection Utility:** Selective prediction calibration — demonstrating that rejected/UNCERTAIN cases have materially higher out-of-distribution/artefact error rates than retained `HIGH_CONFIDENCE_EXPLORATORY` cases.

---

## 2. Annotated Dataset Requirements
- **Minimum Cohorts:** $\ge 3$ independent medical centres and $\ge 2$ scanner vendors (e.g., Aperio/Leica `.svs`, Hamamatsu `.ndpi`, 3DHISTECH `.mrxs`) with verified native `MPP_X` and `MPP_Y` (including anisotropic tests).
- **Written Data Use Agreements:** Explicit commercial/patent/research licensing logged in `data/dataset_registry/registry.json` (`DatasetRegistry.assert_training_eligible` passing without overrides).
- **Zero-Leakage Splitting:** Strictly grouped by `patient_id` (`verify_split_leakage` verified across train / val / external test); zero patient or slide overlap permitted.
- **Gold-Standard Annotation Protocol (Blinded Pathologists):**
  - $\ge 2$ board-certified renal pathologists independently outlining:
    1. Renal cortex vs. medulla vs. capsule boundaries
    2. Excluded structures (glomeruli, tubular epithelium/lumina, medium-to-large arteries/veins, folds/ink/artefacts)
    3. Fibrotic interstitium (for **both** Masson's Trichrome and Picrosirius Red where paired serial sections exist)
    4. Independent semi-quantitative Banff `ci0–ci3` and continuous visual IFTA (%) estimates recorded **blinded** to AI overlays.
  - Adjudication by a third senior nephropathologist when inter-reader visual IFTA differs by `> 10 pp`.

---

## 3. Stain, Illumination & Scanner Stress Suite
- Controlled brightness/gamma shifts (`0.7x–1.3x` exposure), out-of-focus blur sweeps (measuring Laplacian variance cutoff calibration), Ruifrok–Johnston matrix perturbation across lab stain batches, and negative controls (`H&E`, `PAS`, `TOL`, `IF` — asserting `100%` refusal rate in strict mode).
- Comparison of `UNetBaseline` against `AttentionUNet`, `UNetPlusPlus`, and `DeepLabV3Wrapper` with matched seeds, compute budgets, and family-clustered bootstrap confidence intervals (`10,000` replicates).

---

## 4. Matched Biopsy Report & Molecular Sub-Protocols
- **Module G Reconciliation Audit:** Double-blind accuracy check of extracted report entities (`F1 >= 0.95` on verified quotes/offsets) and clinical review of denominator-mismatch warnings.
- **Module I Exploratory Molecular Validation:** Only evaluated on truly paired spatial transcriptomics (`Visium`/GeoMx) or paired core RNA-seq cohorts (`FDR-corrected Spearman` for `COL1A1`, `COL1A2`, `COL3A1`, `ACTA2`, `FN1`, `POSTN`), never inferred from histology alone.
