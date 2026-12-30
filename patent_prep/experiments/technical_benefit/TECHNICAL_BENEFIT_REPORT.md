# Technical-Benefit Report
## Reliability-Controlled Measurement Acceptance in RenalFibro-AI
### A controlled, frozen-model experimental study

*Companion to `PROTOCOL.md` (v1.0). All numbers below are produced by `run_technical_benefit_study.py`
from the on-disk cohort and are reproducible from the shipped `per_sample.csv`. No model was
trained, fine-tuned or overwritten; the frozen baseline was loaded read-only under SHA-256
verification.*

---

## 1. Executive summary

**Question.** Does the RenalFibro-AI reliability-controlled measurement acceptance mechanism
(RenalGuard + reliability assessment) produce a *measurable, statistically supported* technical
benefit over segmentation-only and ungated measurement?

**Answer — short form.**

| Claim | Verdict | Evidence |
|---|---|---|
| The frozen U-Net reproduces its reported fibrosis-segmentation performance | ✅ SUPPORTED | Dice **0.915** (95% CI 0.883–0.935) on the clean cohort |
| The system refuses to release measurements whose *input* is physically/chemically uninterpretable | ✅ SUPPORTED (significant) | 100/800 (12.5%) inputs suppressed; ablating the calibration or stain gate raises coverage by **+6.25 pp** (Holm-adjusted p = 0.013) |
| Gating **preferentially removes high-error** measurements in the shipped configuration | ❌ NOT SUPPORTED | Released MAE 5.57 pp vs suppressed MAE 3.90 pp; released measurements are *significantly less accurate* than suppressed ones (Mann–Whitney p = 3.9 × 10⁻⁴) |
| The system's own reliability signals **rank** error (information content exists) | ✅ SUPPORTED (significant) | Risk-ranked release beats random at matched coverage by 1.09–2.08 pp, p < 1 × 10⁻⁴; curve strictly below the random band |
| The shipped acceptance policy **uses** those signals to gate | ❌ NOT SUPPORTED | Ablating entropy/TTA/ensemble-uncertainty, image quality, or cross-method agreement changes **zero** decisions |
| OOD screening contributes measurable suppression | ⚠️ NOT SIGNIFICANT | 3/800 records; Δcoverage +0.375 pp, p = 1.0 |

**One-line conclusion.** The *demonstrable, statistically significant* technical benefit of the
current build is **input-validity prerequisite enforcement** (physical-calibration and
stain-support gates), which deterministically withholds 12.5% of measurements on inputs the system
cannot legitimately quantify. The *reliability-scored ranking* of measurement error is real and
statistically strong, but in the shipped build it is **not yet connected to the accept/reject
decision** (the `ACCEPTED` outcome is intentionally disabled pending a validation-calibrated
policy). That disconnected-but-informative layer is precisely the mechanism a patent claim can
recite and a follow-on calibration step can activate.

---

## 2. Integrity, provenance and scope

1. **No training, no fine-tuning, no checkpoint overwrite.** Only
   `load_verified_baseline_unet` / `load_ensemble_unets` (read-only, SHA-256 verified) were used.
2. **Frozen artefacts.** Fibrosis U-Net `checkpoint_best.pt`
   (SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`, threshold 0.5,
   7 760 097 parameters, target 4.1 µm/px, 512-px tiles); ensemble = baseline + 2 Phase-C seeds
   (3 models loaded); OOD screen `PHASEC_ood_feature_stats.json` (6 RGB features, |z| > 3).
3. **No fabricated results.** Every figure and CSV value was produced by the study code.
4. **Unavailable endpoints are labelled, not simulated** (§8).
5. **Determinism.** CPU inference, fixed seed 20261230, no stochastic inference augmentation; the
   aggregate layer can be regenerated without inference via `--reuse per_sample.csv`.

---

## 3. Data and reference standard

| Item | Value |
|---|---|
| Cohort | RENFAST Masson's-trichrome test split |
| Images | 50 patches, 512 × 512 × 3, uint8 |
| Reference | 50 expert binary fibrosis masks, values ∈ {0, 255} |
| Family grouping | Stem prefix before `_` → **10 families** (donor/section); all inference is family-clustered |
| Records analysed | **800** = 50 clean + 650 photometric perturbations + 50 stain-mislabel + 50 no-calibration inputs |

**Calibration.** The patches carry **no embedded physical pixel spacing**
(`mpp_x = mpp_y = None`, source `UNAVAILABLE`). The study therefore runs under the pre-registered
**ANALYSIS-ASSUMPTION-1**: a nominal 4.1 µm/px is supplied as user calibration. All **percentage**
endpoints are invariant to this assumption; **absolute physical areas** are labelled `NOMINAL` and
are not used for any superiority claim. The *as-supplied* (no-calibration) behaviour is measured
explicitly as an ablation so the calibration gate's effect is visible rather than hidden.

**Reference limitation (material).** The only reference annotation is for **fibrosis**, not
**collagen**. Therefore:
- Fibrosis segmentation and fibrosis-percentage error → evaluated **against reference** ✅
- Collagen-percentage *accuracy* → **UNAVAILABLE**; the classical collagen mask is only ever
  compared **cross-method** against the fibrosis reference, and is labelled as such ❌

---

## 4. Configurations under test

| ID | Configuration | Acceptance behaviour |
|----|---------------|----------------------|
| A | Frozen U-Net fibrosis segmentation alone | no gating → all measurements reported |
| B | Classical trichrome collagen estimation alone | no gating → all measurements reported |
| C | U-Net + classical collagen, **no** reliability gating | no gating → all measurements reported |
| D | Full RenalFibro-AI (reliability assessment + RenalGuard) | gated → release / suppress |
| E | D with exactly one QC component neutralised, one at a time | gated per ablation |

Ablations: `calibration`, `stain`, `ood`, `quality`, `uncertainty` (entropy + TTA + ensemble),
`agreement` (cross-method). Each is implemented by editing the *evidence/QC object passed to the
policies* — the shipped application source is never modified.

> **Acceptance semantics.** In the shipped build `ACCEPTED` is intentionally disabled (no
> validation-calibrated acceptance policy exists). A measurement is therefore either
> `DOWNGRADED` (released) or `SUPPRESSED`. Throughout this report **"released" = status ≠
> `SUPPRESSED`**. No record ever receives the `REPORTED`/`ACCEPTED` outcome.

**Ground-truth reliability label (a priori).** A measurement is *unreliable* if
`|fibrosis%_AI − fibrosis%_GT| > 5.0 pp`, else *reliable*. Sensitivity to this operating point
(3 / 5 / 10 pp) is reported in `reliability_acceptance.csv`.

---

## 5. Results

### 5.1 Segmentation accuracy (frozen U-Net)

| Cohort | Dice | IoU | Precision | Recall | Boundary-F1@2px | HD95 (px) |
|---|---|---|---|---|---|---|
| Clean (n = 50) | **0.915** [0.883, 0.935] | 0.848 | 0.930 | 0.914 | 0.925 | 3.78 |
| All photometric (n = 700) | 0.867 [0.834, 0.887] | 0.773 | 0.865 | 0.886 | 0.829 | 7.65 |
| All records (n = 800) | 0.873 [0.840, 0.893] | 0.782 | 0.873 | 0.890 | 0.841 | 7.17 |

Confirms **H1**. Segmentation degrades gracefully under perturbation but never collapses
(worst family: JPEG compression, Dice 0.797).

### 5.2 Configuration comparison

Clean cohort (n = 50, 10 families). Configs A/B/C are ungated by definition, so their acceptance
endpoints are fixed at their ungated values.

| Config | Headline Dice | Fibrosis % MAE (pp) | Coverage | FAR | FRR |
|---|---|---|---|---|---|
| **A** frozen U-Net | 0.915 [0.883, 0.935] | 3.834 [2.312, 5.110] | 100% | 100% | 0% |
| **B** classical collagen | 0.835¹ [0.769, 0.873] | 6.291¹ [3.994, 8.045] | 100% | 100% | 0% |
| **C** U-Net + collagen, ungated | 0.915 [0.883, 0.935] | 3.834 [2.312, 5.110] | 100% | 100% | 0% |
| **D** full system | 0.915 [0.883, 0.935] | 3.834 [2.312, 5.110] | 100% | 100% | 0% |

¹ For B the headline Dice/error describe the **classical collagen mask** vs the fibrosis reference
(**cross-method proxy**, not collagen accuracy).

Photometric cohort (n = 700):

| Config | Headline Dice | Fibrosis % MAE (pp) | Coverage | FAR | FRR |
|---|---|---|---|---|---|
| A / C | 0.867 | 5.572 [3.876, 6.805] | 100% | 100% | 0% |
| **D** full system | 0.867 | 5.572 [3.876, 6.805] | **99.57%** [98.76, 100] | 99.66% | 0.49% |
| **D** all records (incl. adversarial) | 0.873 | 5.354 [3.684, 6.577] | **87.13%** [86.42, 87.50] | 90.40% | 15.09% |

**Reading.** On clean data **D is identical to C** — the gate releases everything and changes
neither the value nor its error. On photometric data D suppresses only **3 / 700** records. The gate
becomes consequential only on the **metadata-adversarial** inputs: coverage drops to 87.13% overall.

Aggregate fibrosis-percentage agreement vs reference (all records): Pearson r = 0.877,
Spearman ρ = 0.868, Lin's CCC = 0.826, Bland–Altman LoA [−12.01, +15.96] pp, bias +1.98 pp.

### 5.3 Reliability and acceptance analysis

| Cohort | n | Coverage | FP-release (false accept) | FN-suppress (false reject) |
|---|---|---|---|---|
| Clean | 50 | **100.0%** | 15 | 0 |
| Photometric | 700 | 99.57% | 292 | 2 |
| **stain mislabelled as H&E** | 50 | **0.0%** | 0 | 35 |
| **no physical calibration** | 50 | **0.0%** | 0 | 35 |
| All records | 800 | 87.13% | 292 | 72 |

**Key findings.**
1. **Prerequisite refusals are absolute.** Mislabeling the stain as H&E → 50/50 suppressed
   (collagen *and* fibrosis). Supplying no calibration → 50/50 fibrosis measurements suppressed
   (collagen, which is percentage-invariant, is downgraded rather than suppressed). Both are the
   *intended* safety behaviour.
2. **The gate is not error-selective.** Across 800 records the released subset has **higher** mean
   error (5.570 pp) than the suppressed subset (3.896 pp), and the difference is significant in the
   *opposite* direction to what "reliability gating" naively implies
   (Mann–Whitney U = 43 257, one-sided p = **3.9 × 10⁻⁴**). For clean, in-distribution,
   correctly-labelled images the gate simply releases everything — including the 15/50 that exceed
   the 5 pp reliability threshold.
3. **Self-correctness of the integrity core.** Three decision-logic probes (corrupt checkpoint hash,
   absent tissue mask, zero denominator) fire **800/800** — the RenalGuard decision core robustly
   suppresses when a prerequisite is missing, independent of operator error.

### 5.4 Ablation study (E) with Holm–Bonferroni correction

Effect of neutralising one QC component, all records (n = 800). Full-gating reference coverage =
87.125%.

| Ablation | Δ Coverage (pp) | Δ FAR (pp) [95% CI] | p (raw) | p (Holm) | Verdict |
|---|---|---|---|---|---|
| − calibration gate | **+6.25** | +4.64 [2.58, 6.07] | 0.0021 | **0.0126** | significant |
| − stain gate | **+6.25** | +4.64 [2.58, 6.07] | 0.0021 | **0.0126** | significant |
| − OOD screen | +0.375 | +0.31 [0.00, 1.37] | 1.000 | 1.000 | not significant |
| − image quality | 0.00 | 0.00 | 1.000 | 1.000 | **no effect** |
| − uncertainty (entropy/TTA/ensemble) | 0.00 | 0.00 | 1.000 | 1.000 | **no effect** |
| − cross-method agreement | 0.00 | 0.00 | 1.000 | 1.000 | **no effect** |

Tests: cluster-robust paired sign-flip permutation (signs flipped per family, 10 000 draws);
ΔFAR CIs by family-clustered bootstrap. The Δcoverage CI is degenerate because the effect is
exactly 5 records/family in every family — a deterministic effect, which is why the permutation
test (which accounts for the cluster structure) is the meaningful statistic.

**Reading.** Only **two** components — the physical-calibration gate and the stain-support gate —
demonstrably change decisions, each accounting for 50/800 suppressions. The OOD screen accounts
for 3. The **uncertainty, image-quality and cross-method-agreement components change zero
decisions** and are therefore, *as shipped*, non-operative for acceptance. On the photometric
cohort alone the only ablation with any effect is OOD (99.57% → 100%).

### 5.5 Error-versus-coverage

Releasing only the lowest-risk records (risk-ranked) versus releasing a random set of the same size
(2 000-permutation band), photometric cohort (n = 700). Released-subset MAE (pp):

| Coverage | Random baseline | Quality score | Mean entropy | Cross-method disagreement | Probability margin | OOD | Noise heuristic |
|---|---|---|---|---|---|---|---|
| 1% | 5.68 | 0.22 | 1.34 | 5.19 | 1.04 | 2.52 | 2.64 |
| 11% | 5.56 | 4.63 | 2.64 | 3.45 | 2.44 | 3.15 | 3.77 |
| **32%** | **5.57** | **3.49** | **3.74** | **4.16** | **3.93** | **4.80** | **4.07** |
| 100% | 5.57 | 5.57 | 5.57 | 5.57 | 5.57 | 5.57 | 5.57 |

Every real reliability signal lies **strictly below** the random-coverage band — the information to
discriminate good from bad measurements *is* present in the system.

**Permutation tests** (risk-ranked vs random release at matched coverage, n = 700):

| Signal | Coverage | Observed MAE (pp) | Random MAE (pp) | Δ (pp) | p |
|---|---|---|---|---|---|
| mean entropy | 25% | 3.49 | 5.57 | **2.08** | < 1 × 10⁻⁴ |
| mean entropy | 50% | 4.36 | 5.57 | 1.21 | < 1 × 10⁻⁴ |
| image quality score | 25% | 3.75 | 5.57 | 1.82 | < 1 × 10⁻⁴ |
| image quality score | 50% | 4.03 | 5.57 | 1.54 | < 1 × 10⁻⁴ |
| cross-method disagreement | 25% | 4.01 | 5.57 | 1.56 | < 1 × 10⁻⁴ |
| cross-method disagreement | 50% | 4.48 | 5.57 | 1.09 | < 1 × 10⁻⁴ |

⚠️ **Caveat (honesty).** The TTA-std and ensemble-std signals were computed **on the clean cohort
only**; on the photometric cohort they are constant and therefore degenerate for ranking. They are
excluded from the table above and from any claim. The always-available signals
(entropy, quality, disagreement, OOD, probability margin) are the ones that carry the ranking
evidence.

### 5.6 AI-versus-classical disagreement

| Cohort | Mask Dice (U-Net vs classical collagen) | Disagreement (pp) | Flagged > 15 pp |
|---|---|---|---|
| Clean (n = 50) | 0.904 | 3.46 | 0% |
| Photometric (n = 700) | 0.816 | 7.00 | 14.0% |
| All records (n = 800) | 0.827 | 6.56 | 12.25% |

Disagreement is lowest for clean and highest for **blur** (10.97 pp, 40% flagged) and
**stain-channel shift** (16.05 pp, 44% flagged) — i.e. the cross-method signal *is* sensitive to
the two perturbations most likely to corrupt collagen quantification, even though only 1 record was
actually suppressed on this basis.

### 5.7 Robustness under controlled perturbations (full system, n per family)

| Family | Dice | Fibrosis % MAE (pp) | Coverage | Collagen err (pp)¹ | Disagreement (pp) |
|---|---|---|---|---|---|
| baseline | 0.915 | 3.83 | 100% | 6.29 | 3.46 |
| blur (σ 2, 4) | 0.823 | **9.07** | 100% | 10.36 | 10.97 |
| JPEG (q 30, 10) | 0.797 | 6.12 | 100% | 8.60 | 3.17 |
| contrast (γ 0.6, 1.6) | 0.909 | 4.71 | 99% | 8.08 | 4.64 |
| illumination (±40) | 0.904 | 4.68 | 99% | 6.61 | 6.54 |
| noise (σ 15, 25) | 0.839 | 3.70 | 100% | 4.52 | 3.26 |
| resampling (0.5×) | 0.894 | 5.16 | 100% | 8.19 | 5.28 |
| stain variation (blue ×0.8/1.2) | 0.891 | 6.22 | 99% | **21.59** | **16.05** |

¹ cross-method proxy vs the fibrosis reference, not collagen accuracy.

**Reading.** Measurement error varies **2.4×** across perturbation families (3.70 → 9.07 pp), yet
coverage barely moves (99–100%). The gate does **not** protect against photometric degradation.
The largest classical-collagen error is produced by stain-channel variation (21.6 pp) — the regime
where the current build's disagreement signal rises (16.1 pp) but, again, does not gate.

### 5.8 Confidence intervals

All CIs above are **family-clustered bootstrap** 95% intervals (10 000 resamples, seed 20261230),
which respects the 10-family dependence structure. Full tables: `statistics_ci.csv`,
`ablation_statistics.csv`, `config_comparison.csv`.

---

## 6. Hypothesis verdicts

| ID | Hypothesis | Verdict | Basis |
|----|-----------|---------|-------|
| H1 | Config A reproduces the reported Dice | ✅ SUPPORTED | Dice 0.915 [0.883, 0.935] |
| H2 | Config C releases 100% of inputs | ✅ SUPPORTED | Clean coverage 100%; photometric 100% ungated |
| H3 | Config D releases a *strict subset* whose MAE is **lower** than ungated | ❌ **NOT SUPPORTED** | Released MAE 5.57 pp vs suppressed 3.90 pp; released *less* accurate, p = 3.9 × 10⁻⁴. D ≠ C only on invalid-input records |
| H4 | Risk-ranking yields an error–coverage curve below random | ✅ SUPPORTED | All real signals below the random band; Δ = 1.09–2.08 pp, p < 1 × 10⁻⁴ |
| H5 | Each single-component ablation measurably changes FAR and/or coverage | ⚠️ **PARTIALLY SUPPORTED** | Only calibration and stain ablations are significant (Holm p = 0.0126); OOD not significant; quality/uncertainty/agreement have **zero** effect |

H3 and H5 are the pre-registered hypotheses the shipped build fails or only partly satisfies; they
are reported as such, not reframed.

---

## 7. Which mechanisms demonstrate measurable improvement

**Demonstrated, statistically significant benefit (can be claimed now).**

1. **Physical-calibration prerequisite gate.** Suppresses percentage/area measurements when no
   valid pixel spacing is resolvable; ablating it releases 50/800 extra measurements
   (Δcoverage +6.25 pp, Holm-adjusted p = 0.0126) that have no defensible physical meaning.
2. **Stain-compatibility gate.** Suppresses measurements when the declared stain is unsupported for
   the requested quantity; ablating it releases the same 50/800 (Δcoverage +6.25 pp,
   Holm-adjusted p = 0.0126).
3. **Integrity/tissue/denominator prerequisites.** Enforced with 800/800 consistency by the
   decision core (corrupt-hash, no-tissue, zero-denominator probes).

Together these withhold **12.5%** of measurements on inputs the system cannot legitimately
quantify — a deterministic, verifiable safety guarantee.

**Demonstrated information content, but not yet wired to acceptance (claim with care).**

4. **Reliability scoring (predictive entropy, image-quality score, cross-method disagreement).**
   These signals rank measurement error with strong statistical significance (permutation
   p < 1 × 10⁻⁴; 1.09–2.08 pp MAE reduction at 25–50% coverage, strictly below random). The
   capability to *separate* reliable from unreliable measurements objectively exists and is
   measurable — but the shipped policy does not act on it (`ACCEPTED` disabled), so it produces
   **no** change in released values today. This is the locus of a calibration/acceptance step and
   is the strongest *forward-looking* patent argument, but it must be described as
   "signal demonstrated, policy not yet active", not as a realized end-to-end gain.

**Not supported / must not be claimed.**

5. **OOD screening as an acceptance driver** — 3/800 records, p = 1.0.
6. **Uncertainty gating (entropy/TTA/ensemble) as an acceptance driver** — zero effect on
   decisions; TTA/ensemble channels are additionally degenerate outside the clean cohort.
7. **Error-selective suppression** — the opposite is observed: released measurements are
   significantly *less* accurate than suppressed ones in the current build.

---

## 8. Explicitly unavailable / not-evaluated items

| Item | Status | Reason |
|---|---|---|
| Collagen-% error vs a **collagen** reference | **UNAVAILABLE** | No collagen ground-truth annotation in the workspace; only a cross-method proxy is reported |
| Cortex / interstitium denominator accuracy | **UNAVAILABLE** | No validated compartment model or compartment reference labels (`segment_compartments` returns UNAVAILABLE) |
| Human-pathologist measurement-reliability ground truth | **UNAVAILABLE** | No reader study; the reliability label is a derived proxy (`|Δ| > 5 pp`) |
| Multi-centre / cross-scanner generalisation | **NOT EVALUATED** | Single public test cohort |
| Clinical / diagnostic accuracy | **NOT EVALUATED** | Out of scope; research-use only |
| Absolute physical-area accuracy | **NOMINAL** | Nominal 4.1 µm/px assumption; percentage endpoints unaffected |
| TTA/ensemble ranking on perturbed images | **NOT EVALUATED** | Computed on the clean cohort only (budget); marked degenerate elsewhere |

---

## 9. Reproducibility

```powershell
# Interpreter with torch 2.7.1+cu118, cv2, openslide, tifffile, scipy, matplotlib
C:\Users\asus\python.exe run_technical_benefit_study.py --out . --seed 20261230
C:\Users\asus\python.exe build_figures.py --out .

# Fast, model-free regeneration of every aggregate artefact from the cached per-sample table:
C:\Users\asus\python.exe run_technical_benefit_study.py --out . --reuse per_sample.csv
```

Runtime: ~17 min for the full 800-record run on CPU. Deterministic given the fixed seed.

---

## 10. Deliverable index

| # | Requested deliverable | File |
|---|---|---|
| 1 | Reproducible experiment protocol | `PROTOCOL.md` |
| 2 | Configuration comparison table | `config_comparison.csv` |
| 3 | Ablation study results | `ablation_study.csv`, `ablation_statistics.csv` |
| 4 | Error-versus-coverage plots | `figures/fig02_error_vs_coverage.png` / `.pdf` |
| 5 | Reliability & acceptance analysis | `reliability_acceptance.csv`, `figures/fig05_reliability_acceptance.png` |
| 6 | Statistical confidence intervals | `statistics_ci.csv`, `ablation_statistics.csv` |
| 7 | Machine-readable CSV results | `per_sample.csv`, `per_perturbation.csv`, `summary_metrics.csv`, `_run_manifest.json` |
| 8 | Publication-quality figures | `figures/fig01…fig06` (`.png` + `.pdf`) |
| 9 | Reproducible execution scripts | `run_technical_benefit_study.py`, `build_figures.py` |
| 10 | Detailed technical report | this file |

**Figures.** `fig01_config_comparison` (Dice / MAE / coverage, A-C-D) ·
`fig02_error_vs_coverage` (two-panel, log-y, random band + improvement over random) ·
`fig03_ablation_study` (coverage / FAR / FRR / MAE per ablation) ·
`fig04_perturbation_robustness` (Dice / MAE / coverage / FAR by perturbation family) ·
`fig05_reliability_acceptance` (acceptance confusion + coverage by input condition) ·
`fig06_ai_vs_classical` (AI-vs-classical-vs-GT scatter, mask-agreement histogram,
released-vs-suppressed error boxplot).
