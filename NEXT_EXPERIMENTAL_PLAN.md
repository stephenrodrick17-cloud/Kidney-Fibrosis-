# RenalFibro-AI v2 — Next Experimental Plan

**Audit Baseline Date:** 2026-11-19  
**Mandate:** Resolve existing scientific, engineering, and data-governance gaps strictly sequentially **without** retraining or claiming clinical validation until prerequisites pass.

---

## Pre-Experiment Mandatory Engineering & Legal Prerequisites (Before Any Compute)
Before launching Experiment 1–3 below:
1. **Fix Engineering Defect #1 (Critical WSI Scale Accounting):** Update `src/ingestion/loader.py` so `IngestedImage` distinguishes `level0_mpp_x/y` from `preview_mpp_x/y` (= `level0_mpp * downsample`), OR route `.svs`/WSIs exclusively through tiled `iter_wsi_tiles` at true target `4.1 µm/px` instead of resizing an already downsampled level-2 preview by `0.2527 / 4.1`. Fix `od_histogram` upper range (`0.0–4.0`) and wire `pipeline.py` to evaluate `collagen` and `measurements` on a consistent calibrated physical grid.
2. **Resolve Governance & IP Clearance:** Record explicit signed/licenced clearance for at least one legally usable human kidney biopsy dataset (e.g., institutional IRB/DUA Trichrome WSI cohort, or confirmed KPMP commercial/research terms + confirmed stain protocols + RENFAST author reply). Remove `0`-byte legacy `NRM2_KidneyFibro_AI` clutter from active engineering consideration.

---

## Experiment 1: Multi-Reader Pathologist Calibration & Full-Spectrum `Masson's Trichrome` External Benchmark
- **Target Modules:** `Module C1` (`UNetBaseline` / frozen baseline), `Module D` (`Ruifrok OD + Lab Otsu`), `Module A` (QC & OOD boundaries).
- **Scientific Hypothesis:** The frozen RENFAST U-Net (`checkpoint_best.pt`) and classical Ruifrok–Johnston collagen quantifier exhibit significant area bias (`> 10 pp` MAE or dropped recall) in the **`0–15%` low-fibrosis band**, on scanner profiles outside RENFAST (`RGB Z > 3`), and under Masson stain-batch shifts — making raw uncalibrated percentages unreliable for mild-to-minimal fibrosis.
- **Cohort & Design:**
  - **Minimum Sample Size:** $\ge 60$ human renal biopsy slides (strictly patient-disjoint from RENFAST/KPMP Stage 1–1d explorations; e.g., $n \ge 20$ normal/minimal `0–5%`, $n \ge 20$ mild `6–25%`, $n \ge 20$ moderate-to-severe `>25%`) spanning $\ge 2$ scanners (e.g., Aperio + Hamamatsu) with **verified Masson's Trichrome staining protocol** and **verified scanner MPP**.
  - **Annotation Protocol:** $\ge 2$ blinded renal pathologists tracing ROI-level interstitial fibrosis pixel masks (completing `PHASEB2` + external tiles) AND recording continuous visual IFTA % (`0–100%`) + Banff `ci0–ci3`, adjudicated by a 3rd senior nephropathologist when visual IFTA diverges by `> 10 pp`.
- **Compute Budget:** Inference & bootstrap evaluation only ($\le 15$ minutes on RTX 3050 GPU).
- **Pre-Registered Metrics & Acceptance Bar:**
  - Patient-clustered bootstrap `10,000` replicates (`family/patient-macro Dice`, `IoU`, `BF1`, `HD95`) reported **stratified by fibrosis band** (`0–5%`, `5–15%`, `15–30%`, `>30%`).
  - Continuous quantification: **Lin's CCC $\ge 0.85$**, **MAE $\le 5.0\text{ pp}$**, Bland–Altman 95% LoA within $\pm 12\text{ pp}$ **specifically in the `0–25%` stratum** (not inflated by high-fibrosis cases).
- **Go / No-Go Outcome:** Determines whether frozen RENFAST weights generalize externally or must be retired and retrained on multi-centre legally licensed slides.

---

## Experiment 2: Co-Registered Multi-Class Compartment Segmentation (`Module B`) & Cross-Denominator Reconciliation
- **Target Modules:** `Module B` (`CompartmentUNet`), `Module E` (`eligible_cortex`, `eligible_interstitium`), `Module C2` (`AttentionUNet`, `UNetPlusPlus`, `DeepLabV3Wrapper`), `Module G` (Report Reconciliation).
- **Scientific Hypothesis:** Isolating `eligible_interstitium` (subtracting glomeruli, tubular lumina/epithelium, muscular arteries, capsule, medulla, and ink/fold artefacts via `Module B`) materially changes fibrosis % vs. `eligible_tissue` (by removing healthy parenchymal area and normal vascular/periglomerular collagen) and improves concordance with pathologist cortical IFTA & biopsy report statements (`Module G`).
- **Cohort & Design:**
  - **Training Data:** Legally cleared multi-class annotated kidney biopsies containing co-registered **Masson's Trichrome** regions (or serial registered PAS→Trichrome WSIs verified by rigid/non-rigid landmark registration `TRE < 10 µm`) annotated across all 6 anatomical classes (`background`, `cortex`, `medulla`, `glomeruli`, `tubules`, `blood_vessels`, `capsule_or_artefact`).
  - **Strict Patient-Disjoint Split (`verify_split_leakage`):** Zero patient or slide overlap (`~60% train / 20% val / 20% locked multi-centre external test`).
  - **Comparative Benchmark:** Train matched-seed `UNetBaseline`, `AttentionUNet`, `UNetPlusPlus`, and `DeepLabV3Wrapper` (guarding `batch_size >= 2` for BatchNorm) under fixed compute cap (`<= 2 hours` per run).
- **Pre-Registered Metrics & Acceptance Bar:**
  - Compartment class macro-Dice $\ge 0.85$ on cortex/glomeruli/tubules on held-out external scanner test slides.
  - Paired comparison proving `fibrosis_pct_eligible_interstitium` achieves **lower MAE & higher Lin's CCC** against pathologist cortical IFTA (and higher `AGREE` precision in `Module G` report reconciliation) than `fibrosis_pct_eligible_tissue` alone.

---

## Experiment 3: Empirical Uncertainty-Error Calibration & Stain/Focus Stress Curve Validation (`Modules A, D & F`)
- **Target Modules:** `Module A` (`qc_engine.py`), `Module D` (`quantifier.py` Masson's vs. Picrosirius Red), `Module F` (`reliability.py`).
- **Scientific Hypothesis:** Empirical thresholds fitted via nested cross-validation over `mean_tta_std`, `predictive_entropy`, `fibrosis_vs_collagen_disagreement`, `lap_var` blur curves, and channel-wise OD/Reinhard robustness can reliably separate high-error failure cases (`Dice < 0.70` or `|Error| > 10 pp`) from acceptable cases, whereas fixed heuristic cutoffs (`0.08`, `0.30`, `RGB Z > 3`) either under-detect OOD mistakes (as seen in the `0.0223` synthetic smoke failure) or over-reject valid scanners.
- **Cohort & Design:**
  - **Calibration & Stress Suite:** Generate systematic controlled perturbations across real validated test tiles from Experiment 1:
    1. Optical defocus Gaussian blur kernels + resolution downsampling sweep
    2. Illumination/brightness shifts (`0.6x–1.4x`) matching real dark/bright scanner drift
    3. Multi-center Trichrome stain shift matrix perturbation (with vs. without explicit Reinhard/Macenko normalization) + paired **Picrosirius Red** serial sections (benchmarking Module D Sirius Red against polarized collagen quantification / pathologist tracings)
    4. True negative controls (`H&E`, `PAS`, `TOL`, `blank glass`) verifying `100%` strict refusal.
- **Pre-Registered Metrics & Acceptance Bar:**
  - **Selective Prediction Utility:** Selective AUROC $\ge 0.85$ for predicting sample failure (`Dice < 0.75` or `Area Error > 10 pp`); Risk-Coverage curve showing at least a **30% reduction in MAE** among retained cases vs. rejected cases.
  - **Confidence Calibration:** Expected Calibration Error (`ECE <= 0.05`) post temperature scaling / isotonic recalibration.
  - **Module D Chromophore Validation:** Spearman $\rho \ge 0.80$ between Masson Aniline Blue OD index and serial-section Picrosirius Red OD index across patient-matched blocks (explicitly resolving the Otsu `min=0.14` floor flaw on normal `0–5%` kidney tissue).
