# Collagen Measurement Validation Report — RenalFibro-AI

**Component under test:** the collagen-associated measurement pathway of RenalFibro-AI
(Masson's trichrome renal biopsy).
**Central question:** does the system deliver a *reliable collagen-associated measurement*, or
does it merely emit a fibrosis segmentation mask?

**Verdict in one line.** The system produces a *stain-derived collagen-associated area and optical-density
index* that is a distinct, reproducible, and quality-gated quantity — but its **accuracy against a
collagen reference is UNAVAILABLE** because no collagen-positive reference and no biochemical collagen
exist in this dataset. The most defensible collagen-specific contribution is therefore the **reliability-controlled
collagen measurement** (a denominator-controlled stain measurement plus a disagreement-based qualification
step), not an accuracy claim.

---

## 0. Integrity statement (what this report does NOT do)

- **No biochemical collagen is reported.** Masson's trichrome aniline-blue staining measures a chromophore
  distribution, not a collagen mass. Every "collagen" number in this report is a
  **stain-derived collagen-associated area fraction** or a **chromophore optical-density (OD) index**.
  Hydroxyproline / biochemical collagen concentration is **not measured and not inferred**.
- **No collagen accuracy number is reported.** Accuracy requires a collagen-positive reference, which does
  not exist here. Every place a collagen accuracy would go is labelled `UNAVAILABLE`.
- **No model was trained or modified.** The frozen U-Net was loaded read-only under SHA-256 verification.
- **The two pathways are never conflated.** The AI fibrosis mask and the collagen stain mask are two
  *different biological quantities*; their agreement is reported strictly as *cross-quantity* agreement.

---

## 1. What was inspected (existing system)

| Layer | Module (shipped, read-only) | Role in this study |
|---|---|---|
| Masson's trichrome preprocessing | `preprocessing/stain_deconv.py → compute_tissue_and_artefact_masks` | Eligible-tissue denominator (excludes glass + dark/ink/fold artefacts) |
| Stain deconvolution | `preprocessing/stain_deconv.py → deconvolve_stain_od` (Ruifrok–Johnston) | Aniline-blue (collagen) OD channel, index 1 |
| Fibrosis segmentation model | `fibrosis_segmentation/baseline_loader.py` (frozen U-Net, 7,760,097 params, threshold 0.5, target MPP 4.1 µm/px, tile 512) | Pathway **P1** |
| Existing fibrosis masks | `FIBROSIS_TEST/MANUAL_FIBROSIS/<stem>.tif` (n=50) | Reference for P1 only |
| Collagen quantification | `collagen_quantification/quantifier.py → quantify_collagen_staining` | Pathway **P2** |
| Measurement & reporting | `measurement/engine.py → compute_mask_spatial_agreement` | Cross-pathway overlap / disagreement |

**Frozen model provenance:** `checkpoint_best.pt`, SHA-256 `674b0045ab8c…`, threshold 0.5.
**Data provenance:** `D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST`, 50 PNG images across 10 case
families (leading `_` token). **No embedded MPP** → only **area fractions** are reported; absolute
areas in mm² are `UNAVAILABLE`.

---

## 2. The two estimation pathways (kept separate)

| | **P1 — AI fibrosis** | **P2 — Classical collagen-associated** |
|---|---|---|
| Method | Frozen 4-stage 2D U-Net, sigmoid ≥ 0.5 | Ruifrok–Johnston OD deconvolution (trichrome matrix, aniline-blue channel) + CIE-Lab blue-dominance + masked Otsu, on eligible tissue |
| Quantity | *Fibrosis-region area* (tissue architecture) | *Collagen-associated chromophore area / OD* (stain density) |
| Provenance | `AI_ESTIMATE` | `CLASSICAL_ESTIMATE` |
| Can be validated here? | Yes — against manual fibrosis masks | **No** — no collagen reference exists |

These are **not the same biological quantity** and are never subtracted as if they were.

---

## 3. Headline results (clean cohort, n = 50 images, 10 families)

### 3.1 Both pathways vs the fibrosis reference

| Quantity | Mean area (% eligible tissue) | 95% CI (family-clustered) |
|---|---|---|
| Fibrosis reference (P0) | 38.66 | — |
| AI fibrosis (P1) | 39.28 | 33.03 – 44.05 |
| Classical collagen-associated (P2) | 42.45 | 35.41 – 47.88 |

- **P1 segmentation quality:** Dice vs manual fibrosis mask **0.915** (this is a *validated* accuracy number).
- **Cross-quantity deviation** (P2 vs fibrosis reference — **not** collagen accuracy): MAE **6.29 pp**
  (95% CI 3.99 – 8.04), bias +3.79 pp, Pearson r 0.903.
- For contrast, P1's deviation from the same fibrosis reference is MAE **3.83 pp**.

**Interpretation.** The classical collagen estimate tracks the fibrosis reference at the cohort level
(r ≈ 0.90) but sits ~3.8 pp higher and is noisier per-case — consistent with it measuring a *related but
distinct* quantity (blue-stained collagen-associated matrix), not the same fibrotic region.

### 3.2 Spatial overlap and disagreement between the two pathways (clean)

| Metric | Value |
|---|---|
| Dice(P1 mask, P2 mask) | 0.904 |
| IoU(P1 mask, P2 mask) | 0.827 |
| Disagreement (pp) | 3.45 |
| Fibrosis-only tissue fraction | 0.0199 |
| Collagen-only tissue fraction | 0.0516 |

On clean images the two masks overlap strongly, but the **collagen-only** fraction is ~2.6× the
fibrosis-only fraction: the classical collagen mask covers tissue the U-Net does not call fibrosis.
This asymmetry is the first indication that P2 is not simply reproducing the fibrosis mask.

---

## 4. Robustness — sensitivity to stain variation and image quality

Area change of the classical collagen estimate vs the clean image, per controlled perturbation
(n = 50 each; family-clustered CI):

| Family | Variant | Δ collagen area (pp) | Disagreement (pp) | Dice(P1,P2) |
|---|---|---|---|---|
| stain variation | blue08 (−20% blue) | **−34.67** | 26.83 | 0.347 |
| stain variation | blue12 (+20% blue) | +9.73 | 5.27 | 0.902 |
| stain variation | hue20 (hue rotate) | −4.42 | 4.20 | 0.892 |
| illumination | bright_m40 (darkening) | **−11.48** | 10.19 | 0.830 |
| blur | blur4 | −8.88 | 12.98 | 0.785 |
| blur | blur2 | −5.66 | 8.95 | 0.834 |
| noise | noise25 | −7.45 | 4.85 | 0.714 |
| noise | noise15 | −2.00 | 1.68 | 0.795 |
| compression | jpeg10 | −2.63 | 3.08 | 0.847 |
| contrast | gamma16 | +3.68 | 5.44 | 0.900 |
| resampling | downup05 | −2.40 | 5.28 | 0.886 |

Cohort roll-up:

| Cohort | Collagen area (%) | Disagreement (pp) | Cross-quantity MAE (pp) |
|---|---|---|---|
| clean (n=50) | 42.45 | 3.45 | 6.29 |
| stain variation (n=150) | 32.67 | 12.10 | 16.62 |
| image quality (n=550) | 39.12 | 5.68 | 7.68 |
| all photometric (n=750) | 38.05 | 6.81 | 9.38 |

**Interpretation.** The classical collagen estimate is **robust to compression, mild noise, and mild
contrast changes**, but is **strongly sensitive to blue-channel and illumination changes** (blue08,
bright_m40) and to heavy blur. Crucially, **inter-pathway disagreement rises in lock-step with this
degradation** (blue08: 26.8 pp; blur4: 13.0 pp) — the disagreement signal is a usable *warning*, not a
constant.

---

## 5. Collagen-pathway ablation (what actually carries the measurement)

One component removed at a time from the shipped P2 method (clean, n = 50; cluster sign-flip
permutation; Holm–Bonferroni over 6 ablations):

| Ablation | Δ collagen area (pp) | Dice(mask, full) | p (Holm) |
|---|---|---|---|
| `wrong_matrix` (sirius-red matrix, negative control) | **−30.26** | 0.459 | 0.0126 |
| `no_od` (drop OD deconvolution term) | **−21.48** | 0.644 | 0.0126 |
| `whole_image` (no eligible-tissue denominator) | −2.10 | 0.980 | 0.0126 |
| `reinhard` (Reinhard normalization) | −1.41 | 0.887 | 0.770 (n.s.) |
| `no_otsu` (fixed threshold 0.14) | +1.30 | 0.983 | 0.0126 |
| `no_lab` (drop Lab blueness term) | +0.07 | 0.999 | 0.0126 |

**Interpretation.**
- The **OD deconvolution** and the **correct trichrome stain matrix** are the load-bearing components.
  Removing the OD term shifts the area by −21 pp (Dice 0.64); using the *wrong* (sirius-red) matrix
  collapses the mask (Dice 0.46). This is the strongest internal evidence that the collagen measurement
  is a genuine stain-specific OD measurement and not a colour heuristic.
- The **Lab-blueness term is redundant** (Δ 0.07 pp, Dice 0.999) — the OD + blue-dominance gate already
  captures it.
- **Reinhard normalization is not required** (n.s.) for area estimation.
- The **eligible-tissue denominator** matters modestly (−2.1 pp) but is what keeps artefacts out.

---

## 6. Repeatability

### 6.1 Test–retest (content-preserving repeats: resample, 3-px shift, PNG round-trip)

| Metric | Value |
|---|---|
| Mean within-image SD | 2.06 pp |
| Mean within-image CV | **4.79%** |
| Mean coefficient of repeatability (1.96·SD) | **4.03 pp** |

Most images repeat to < 2% CV; a minority show larger instability, and one image (family
`1004764`) shows 26.4% CV — an outlier that the disagreement screen is designed to catch.

### 6.2 Within-image region consistency (four quadrants)

| Metric | Value |
|---|---|
| Mean quadrant CV | **18.92%** |
| Median quadrant CV | 15.72% |
| 90th-percentile quadrant CV | 43.81% |

**Interpretation.** Collagen-associated staining is **spatially inhomogeneous within a section**, so a
single-region measurement is not interchangeable with a whole-section measurement. This is a *biological +
sampling* reality that any collagen index must report a denominator/region context for.

---

## 7. Can disagreement qualify or reject unreliable collagen measurements? (the core question)

### 7.1 Error-vs-coverage (reference-independent screening)

Ranking measurements by inter-pathway disagreement **ascending** and releasing only the lowest-disagreement
fraction (photometric cohort, n = 750; one-sided permutation vs random selection, seed 20261230):

| Coverage released | Released-subset MAE (pp) | Random MAE (pp) | Improvement | p |
|---|---|---|---|---|
| 25% | 4.27 | 9.37 | −5.11 pp | **0.0001** |
| 50% | 5.36 | 9.38 | −4.02 pp | **0.0001** |
| 75% | 6.73 | 9.38 | −2.65 pp | **0.0001** |

*(The MAE here is deviation from the fibrosis reference — reported as a labelled cross-quantity proxy,
because no collagen reference exists.)* The disagreement gate releases a subset whose cross-quantity
deviation is **substantially and significantly lower** than random at every coverage point. **Yes —
disagreement can be used to qualify/reject.**

### 7.2 Reference-independent confirmation

- AUC(disagreement → high within-image test–retest SD) = **0.618** (all photometric) / 0.515 (clean).
- AUC(disagreement → cross-quantity deviation > 5 pp) = **0.769**.
- Spearman(disagreement, test–retest SD) = **+0.275** (positive, expected).
- Spearman(disagreement, within-image quadrant CV) = **−0.177** (weak/negative — disagreement does *not*
  fully capture pure spatial inhomogeneity, a limitation).

**Interpretation.** Disagreement predicts *repeatability failure* on data with no reference available
(AUC 0.618) and predicts large cross-quantity deviation well (AUC 0.769). It is a meaningful reliability
screen, but it is **not** a substitute for biological spatial heterogeneity.

### 7.3 Refusal behaviour

| Condition | Collagen measurement outcome | Calibrated-OD completion |
|---|---|---|
| clean / stain-variation / image-quality | `COMPLETED` (calibrated OD) | 100% |
| **stain mislabelled as H&E** | `EXPLORATORY_PROXY_ONLY` (no OD; area proxy only) | **0%** |
| calibration absent | fraction valid; absolute mm² `UNAVAILABLE` | 100% |

The system **refuses the calibrated collagen-OD measurement when the declared stain is unsupported**,
emitting only a clearly-labelled, uncalibrated colour proxy. This is a *technical measurement-control*
behaviour (not a diagnostic claim).

---

## 8. Maps to the requested evaluation endpoints

| Requested evaluation | Endpoint | Result |
|---|---|---|
| Collagen-positive area fraction | E1 | Reported (P2), denominator-controlled; **accuracy `UNAVAILABLE`** |
| Collagen-associated stain intensity | E2 | OD index 4.67 (mean-positive), p90 5.97 on tissue; saturation ≈ 48% of tissue ≥ 3.999 |
| Spatial overlap between pathways | E3 | Dice 0.904, IoU 0.827 (clean) |
| Disagreement between AI & classical | E4 | 3.45 pp clean → 12.10 pp stain variation |
| Agreement with expert annotations | E5 | Fibrosis masks only; collagen agreement `UNAVAILABLE` |
| Sensitivity to stain variation | E6 | Δ up to −34.7 pp (blue08); disagreement → 26.8 pp |
| Sensitivity to image quality | E7 | Blur/noise/illumination effects quantified; robust to compression |
| Repeatability across regions | E8 | Test–retest CV 4.79%; within-image quadrant CV 18.92% |
| Disagreement as a screen | — | Significant error reduction at 25/50/75% coverage (p = 0.0001) |

---

## 9. Most defensible collagen-specific contribution

The evidence supports **one** defensible, collagen-specific contribution:

> **A reliability-controlled collagen-associated measurement**: a denominator-controlled
> Masson's-trichrome measurement — a Ruifrok–Johnston aniline-blue OD index combined with a
> Lab blue-dominance gate and masked-Otsu thresholding on eligible tissue — that is
> (i) a strictly separate quantity from the fibrosis mask, (ii) whose load-bearing components
> are proven by ablation (OD deconvolution and the correct stain matrix; removing them changes the
> area by −21 to −30 pp), and (iii) **qualified by an explicit inter-pathway disagreement screen**
> that significantly concentrates unreliable measurements out of the released set (p = 0.0001) and
> **refuses the calibrated measurement when the stain is unsupported**.

What it is **not**: a claim of collagen *accuracy*. That remains `UNAVAILABLE` until a collagen-positive
reference (and, for biochemistry, hydroxyproline) exists — see `REFERENCE_ANNOTATION_SPEC.md`.

**Secondary, defensible finding:** the Lab-blueness term and Reinhard normalization are unnecessary
(ablation: Δ ≈ 0.07 pp and n.s.), documenting a leaner, equally-performing measurement definition.

---

## 10. Limitations (explicit)

1. **No collagen reference** → no collagen accuracy/sensitivity/specificity can be reported.
2. **No embedded MPP** → absolute collagen area (mm²) `UNAVAILABLE`; fractions only.
3. Cross-quantity deviation uses the *fibrosis* mask and is **not** a collagen error measure.
4. Disagreement↔quadrant-CV association is weak; the screen targets repeatability failure, not spatial inhomogeneity.
5. Single scanner/stain protocol; stain-variation robustness is simulated (channel/hue transforms), not multi-lab.

---

## 11. Deliverables and reproduction

All under `patent_prep/experiments/collagen_validation/`:

| # | Deliverable | File |
|---|---|---|
| 1 | Validation protocol | `COLLAGEN_VALIDATION_PROTOCOL.md` |
| 2 | Reference annotation specification | `REFERENCE_ANNOTATION_SPEC.md` |
| 3 | Reproducible runner | `run_collagen_validation.py` |
| 4 | Figure builder | `build_collagen_figures.py` |
| 5 | Technical report | `COLLAGEN_VALIDATION_REPORT.md` |
| 6 | Per-measurement table | `per_sample.csv` (850 rows) |
| 7 | Pathway comparison | `pathway_comparison.csv` |
| 8 | Agreement vs reference | `agreement_vs_reference.csv` |
| 9 | Error analysis | `error_analysis.csv` |
| 10 | Robustness | `robustness.csv` |
| 11 | Repeatability | `repeatability.csv`, `region_repeatability.csv` |
| 12 | Disagreement / screening | `disagreement_analysis.csv` |
| 13 | Collagen ablation | `collagen_ablation.csv`, `collagen_ablation_statistics.csv` |
| 14 | Cohort summary | `summary_stats.csv` |
| 15 | Run manifest | `_run_manifest.json` |
| 16 | Figures (PNG+PDF) | `figures/fig01…fig07` |

**Reproduce:**

```
C:\Users\asus\python.exe run_collagen_validation.py --out . --seed 20261230
C:\Users\asus\python.exe build_collagen_figures.py --out .
```

Runtime: full run 850 records in ~711 s. No randomness affects the frozen inference; seed 20261230
governs perturbations and bootstrap/permutation resampling only.
