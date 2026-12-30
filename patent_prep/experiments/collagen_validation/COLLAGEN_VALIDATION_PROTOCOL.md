# Collagen Measurement Validation Protocol
## Validation of the Collagen-Associated Quantification Component of RenalFibro-AI on Masson's Trichrome Kidney Tissue

*Protocol version 1.0 — generated for patent evidence. Authored by the computational-pathology validation team.*

---

## 0. Scope and integrity statement

This protocol governs a **controlled, reproducible, frozen-model** study whose purpose is to determine
whether RenalFibro-AI produces a **reliable collagen-associated measurement** rather than merely a
fibrosis segmentation mask, and to identify which components of the classical collagen pathway are
responsible for any measurable behaviour.

Integrity rules applied throughout:

1. **No model is trained, fine-tuned, or overwritten.** The frozen baseline U-Net is loaded read-only
   under SHA-256 verification.
2. **No result is fabricated.** Every number is produced by the shipped code (`run_collagen_validation.py`)
   from the on-disk dataset and is byte-for-byte regenerable.
3. **No biochemical collagen masquerading.** Masson's trichrome is a *stain*, not a biochemical assay.
   The system measures **stain-derived collagen-associated area / optical-density (OD)**, never
   biochemical collagen concentration or mass. This distinction is enforced in naming, units and every
   report sentence.
4. **Two physically distinct quantities are never conflated.** The U-Net output is a **fibrosis**
   estimate; the classical pathway is a **collagen-associated chromophore** estimate. Their difference
   is reported as *disagreement between two different quantities*, not as error of either one.

---

## 1. Two independent estimation pathways (kept strictly separate)

| Pathway | Source | Quantity produced | Provenance |
|---|---|---|---|
| **P1 — AI fibrosis-region estimation** | Frozen 4-stage 2D U-Net (7,760,097 params, threshold 0.5, checkpoint SHA-256 `674b0045ab8c…fbcbb`) | binary **fibrosis** mask; fibrosis area fraction of eligible tissue (%) | `AI_ESTIMATE` |
| **P2 — Classical collagen-associated estimation** | Ruifrok–Johnston OD colour deconvolution (Masson's trichrome matrix) + CIE-Lab blue dominance + masked Otsu, on the same eligible-tissue mask | binary **collagen-associated chromophore** mask; stained-area fraction; OD intensity statistics | `CLASSICAL_ESTIMATE` |

Both are computed on the **identical eligible-tissue denominator** (glass background and
ink/fold artefacts removed by `compute_tissue_and_artefact_masks`), so area fractions are denominator-matched.

**Design principle.** P1 and P2 are *not* two estimates of one truth; they estimate *different* stains
(fibrosis burden vs. aniline-blue chromophore). All cross-pathway statistics are therefore described as
**agreement/disagreement**, and never as the accuracy of one pathway measured against the other.

---

## 2. Data and leakage control

**Source.** `D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\`
- `IMAGES\*.png` — 50 Masson's trichrome patches, 512 × 512 × 3, uint8.
- `MANUAL_FIBROSIS\*.tif` — 50 expert binary masks, values ∈ {0, 255}.

**Family grouping.** Each stem's leading token (`_`-split) is the donor/section **family identifier**.
No model is trained here, so there is no train/test leakage to prevent; family grouping is used to
prevent **within-family duplication** from inflating the effective sample size, and **every confidence
interval and significance test is family-clustered**.

**Calibration.** The RENFAST patches carry **no embedded MPP**. Collagen **area fraction** is a ratio
and is scale-invariant, so fractions are reported directly. Absolute collagen area (mm²) requires
calibration, which is **UNAVAILABLE**; any nominal-MPP absolute area is labelled
`nominal_assumption_only` and is not used for any accuracy claim.

---

## 3. Reference annotations — what exists and what does not

See `REFERENCE_ANNOTATION_SPEC.md` for the full specification. Summary:

| Reference | Available? | Used for |
|---|---|---|
| Expert binary **fibrosis** mask (n = 50) | ✅ Yes | P1 segmentation Dice/IoU; and as a **labelled cross-quantity proxy** for collagen-vs-fibrosis deviation |
| Expert **collagen-positive** mask | ❌ No | Collagen **accuracy** is **UNAVAILABLE** and is explicitly labelled so everywhere |
| Biochemical collagen concentration (e.g. hydroxyproline) | ❌ No | Out of scope; never inferred |

**Consequence.** The study can measure *collagen-associated area fraction*, *OD intensity*, *inter-pathway
agreement*, *robustness* and *repeatability* as **absolute quantities**, but it **cannot** report a
collagen *accuracy* against a collagen reference. Where an endpoint would require a collagen ground
truth, it is reported as `UNAVAILABLE`, never substituted with a proxy presented as truth.

---

## 4. Endpoints

**E1. Collagen-positive area fraction** — classical stained-area fraction of eligible tissue (%).
**E2. Collagen-associated stain intensity** — mean collagen OD in positive pixels, p90 OD in tissue,
max OD in tissue, OD saturation fraction at the 4.0 policy cap.
**E3. Spatial overlap between pathways** — Dice, IoU, Jaccard of P1 vs P2 on eligible tissue.
**E4. Disagreement between AI and classical estimates** — |fibrosis % − collagen %| (percentage points),
one-sided "fibrosis-only" and "collagen-only" area fractions.
**E5. Agreement with available expert annotation** — P1 vs fibrosis reference (accuracy); P2 vs fibrosis
reference (**cross-quantity proxy only**, labelled).
**E6. Sensitivity to stain variation** — collagen fraction and OD under blue-channel scaling and hue rotation.
**E7. Sensitivity to image quality** — collagen fraction and OD under blur, noise, JPEG, illumination, contrast.
**E8. Repeatability across image regions** — within-image dispersion across quadrants and test–retest
coefficient of repeatability under content-preserving resampling / translation / re-encode.

---

## 5. Reliability screening question

**Can inter-pathway disagreement qualify or reject unreliable collagen measurements?**

Two lines of evidence, both computed:

- **Reference-independent (primary).** Does high inter-pathway disagreement co-occur with high
  **measurement instability** (within-image quadrant CV, test–retest SD)? This uses no cross-quantity
  assumption and is therefore the defensible finding.
- **Reference-dependent (secondary, labelled).** Does high inter-pathway disagreement co-occur with a
  large **collagen-vs-fibrosis deviation** (|collagen % − fibrosis-reference %| > 5 pp)? This is a
  *cross-quantity* association and is labelled as such; it does **not** establish collagen accuracy.

Ranking performance is quantified with an error-vs-coverage curve against a random gate of equal
coverage, with a one-sided permutation test, and with rank-AUC of the disagreement signal.

---

## 6. Ablation of the collagen pathway

Each component of the classical collagen pathway is ablated one at a time and compared to the full
shipped method (`quantify_collagen_staining`):

| Ablation | Removes |
|---|---|
| `no_od` | Ruifrok–Johnston OD deconvolution (falls back to RGB blue-minus-red) |
| `no_lab` | CIE-Lab blue-dominance term (OD + blue-dominance OCT only) |
| `no_otsu` | Adaptive masked-Otsu thresholding (fixed 0.14 floor) |
| `wrong_matrix` | Correct trichrome matrix (negative control — Sirius Red matrix applied) |
| `whole_image` | Eligible-tissue restriction (fraction over the whole tile) |
| `reinhard` | Adds Reinhard Lab stain normalisation before the full method |

For each ablation: Dice of the ablation mask against the full mask (component attribution), collagen
fraction, and OD intensity. An ablation is a **measurable contributor** only if it significantly changes
the fraction across families (Holm–Bonferroni-corrected).

---

## 7. Statistics

- **Family-clustered bootstrap** 95% CIs (10,000 resamples, seed 20261230).
- **Cluster-robust paired sign-flip permutation** test for ablation deltas.
- **One-sided permutation** test (10,000 draws) for disagreement-ranked vs random release.
- **Mann–Whitney U / rank-AUC** for disagreement as a discriminator.
- **Spearman ρ** for disagreement vs instability and vs cross-quantity deviation.
- **Holm–Bonferroni** across the ablation family.

---

## 8. Reproducible execution

```
C:\Users\asus\python.exe run_collagen_validation.py --out . --seed 20261230
C:\Users\asus\python.exe build_collagen_figures.py --out .
```

The interpreter is `C:\Users\asus\python.exe` (Python 3.13.1, torch 2.7.1+cu118, cv2 4.10.0,
tifffile, scipy, matplotlib). The bundled `.venv` lacks these packages and must not be used.

---

## 9. Deliverables

1. This protocol (`COLLAGEN_VALIDATION_PROTOCOL.md`).
2. Reference annotation specification (`REFERENCE_ANNOTATION_SPEC.md`).
3. Quantitative comparison tables (`pathway_comparison.csv`).
4. Agreement plots (`figures/fig02_agreement_*.png`).
5. Error analysis (`error_analysis.csv`, `figures/fig03_error_*.png`).
6. Ablation results (`collagen_ablation.csv`, `collagen_ablation_statistics.csv`).
7. CSV outputs (`per_sample.csv`, `robustness.csv`, `repeatability.csv`, `disagreement_analysis.csv`, `summary_stats.csv`).
8. Reproducible scripts (`run_collagen_validation.py`, `build_collagen_figures.py`).
9. Publication figures (`figures/`).
10. Technical report (`COLLAGEN_VALIDATION_REPORT.md`).

---

## 10. Unavailable / not-evaluated table

| Item | Status | Reason |
|---|---|---|
| Collagen accuracy vs collagen reference | **UNAVAILABLE** | No collagen-positive expert annotation exists in the workspace |
| Biochemical collagen concentration | **OUT OF SCOPE** | Trichrome is not a biochemical assay |
| Absolute collagen area (mm²) | **UNAVAILABLE** | No embedded MPP in RENFAST patches |
| Collagen reference on ≥2 independent annotators / inter-rater | **UNAVAILABLE** | No multi-annotator collagen masks |
| Multi-scanner / multi-stain-batch effect | **NOT EVALUATED** | Metadata does not identify scanner or stain batch |
