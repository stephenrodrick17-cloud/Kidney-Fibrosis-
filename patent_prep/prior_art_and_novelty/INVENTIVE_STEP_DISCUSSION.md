# Inventive-Step Discussion

> **Nature of this file.** A structured *technical* discussion to support the inventor's
> conversation with patent counsel. It states the technical problem, the proposed solution, the
> closest art, the objective technical effect, and the evidence for that effect. It **does not**
> conclude that an inventive step exists — that is a legal determination. Evidence is reported
> faithfully, including where it is unfavourable.

---

## 1. Technical problem

Automated Masson-trichrome renal collagen/fibrosis quantification produces a *number* with no
intrinsic indication of whether it should be trusted for the specific specimen, stain batch,
image scale and measurement denominator. Quantification outputs are routinely emitted as if
equally valid, even when:

- the stain is not the one the method was validated on;
- the image lacks a verified physical scale (µm/px), so area in mm² is meaningless;
- the tissue/denominator is empty or the stain is out of distribution;
- the AI segmentation is unstable (uncertain), or disagrees with the stain-physics estimate;
- the model checkpoint or input cannot be shown to be the one that was validated.

The technical problem: **how to control the acceptance, qualification or refusal of each
quantitative collagen/fibrosis measurement in a way that is specific to the measurement being
requested, and that is grounded in measurable specimen, calibration and model-integrity
evidence rather than in a single confidence number.**

---

## 2. Proposed solution (as implemented)

1. **Two independent estimation pathways on the same image.**
   - P1: a frozen **U-Net** fibrosis segmenter (7.76 M params, threshold 0.5, 4.1 µm/px target).
   - P2: a **classical** collagen-associated estimator using **Ruifrok–Johnston aniline-blue
     optical-density deconvolution** + CIE-Lab blue-dominance + **masked Otsu**.
   - They target **different biological quantities** and are never conflated
     (`quantifier.py`: "Never reports biochemical collagen mass").

2. **Cross-pathway disagreement as a reliability signal.**
   `compute_mask_spatial_agreement()` computes Dice/IoU and a percentage-point disagreement
   between the AI fibrosis mask and the classical collagen mask; disagreement **> 15 pp** is
   flagged and becomes a reliability reason.

3. **Measurement-kind × denominator deterministic release policy.**
   `decide_measurement()` over **16 MeasurementKinds** (fibrosis/collagen × whole-image / tissue /
   cortex / interstitium × % / mm²) enforces per-kind prerequisites and emits
   **REPORTED / DOWNGRADED / SUPPRESSED**.

4. **Multi-signal reliability aggregation.** Named components (image eligibility, physical scale,
   tissue denominator, OOD, segmentation uncertainty = entropy + 4-fold TTA std + ensemble std,
   measurement stability, cross-method agreement, acceptance policy) → tiers, with **ACCEPTED
   withheld** until a validated acceptance policy exists.

5. **Integrity/scale prerequisites:** verified input SHA-256 and checkpoint SHA-256 bound to each
   released measurement; verified MPP (x/y + source + scope) required for mm² metrics.

---

## 3. Closest art and what it does *not* teach

| Art | Teaches | Does **not** teach |
|---|---|---|
| CN122089696A | OD conversion, SVD colour norm, multi-class seg incl. collagen, cortex-via-glomeruli, ratio, Banff, heat-map, longitudinal | two independent estimators; cross-pathway disagreement; per-measurement release policy; MPP gate; hash provenance; refusal semantics |
| CN116245881A/B | Masson + DL fibrosis region + area ratio + weighted report | any reliability/refusal control |
| WO2022108912A1 / US12387321 / US10628932 / US9008405B2 | generic QC / OOD / uncertainty / image rejection | renal trichrome; dual-pathway disagreement; measurement-kind policy; hashing |
| Hermsen / DLRS / Deep-DUET / Jiang / Zheng / Athavale | DL renal segmentation & IF quantification | measurement-acceptance control of the enumerated kind |

So the *individual* building blocks are known; the **specific ordered combination** is not
disclosed in any located document. This is a *combination* inventive-step argument. `[ASSESSMENT]`

---

## 4. Objective technical effect — and the evidence, reported honestly

The claim to a technical effect must be matched by evidence. The project's two experiments were
reviewed; results are mixed and are reproduced without spin.

### 4.1 What is supported

| Effect | Evidence | Strength |
|---|---|---|
| Reliability ranking **concentrates** unreliable measurements into a suppressed subset (risk-ranking) | `TECHNICAL_BENEFIT_REPORT.md` **H4 SUPPORTED**; 1.09–2.08 pp improvement, **p < 1e-4** | **Supported** |
| **Inter-pathway disagreement screening** improves the *released* subset | `COLLAGEN_VALIDATION_REPORT.md`: significant at 25/50/75 % coverage, **p = 0.0001** | **Supported** |
| **OD deconvolution is load-bearing** (removing/corrupting it degrades the classical estimate) | `COLLAGEN_VALIDATION_REPORT.md` ablation: wrong matrix **−30.26 pp**, no-OD **−21.48 pp**; Dice degradation | **Supported** |
| The two pathways represent **distinct biological quantities** | `COLLAGEN_VALIDATION_REPORT.md` | **Supported** |

### 4.2 What is NOT supported (must not be claimed)

| Asserted effect | Evidence | Status |
|---|---|---|
| The gate is an **error-selective** filter (released subset has *lower absolute error* than suppressed) | `TECHNICAL_BENEFIT_REPORT.md` **H3 NOT SUPPORTED**: released MAE **5.57** vs suppressed **3.90** (i.e. the opposite direction) | **NOT supported** |
| The gate **reduces absolute error** | not demonstrated | **NOT supported** |
| **ACCEPTED** outputs are reliable | `reliability.py`: ACCEPTED is **intentionally disabled** ("ACCEPTED is disabled until acceptance thresholds are calibrated … and independently verified") | **Not available** |
| Only the **calibration + stain** gates were statistically significant | `TECHNICAL_BENEFIT_REPORT.md`: only these two survived Holm correction (**p = 0.0126**) | **Partial** |
| Collagen **accuracy** vs a reference | `COLLAGEN_VALIDATION_REPORT.md`: "no collagen accuracy available" | **Not available** |

**Consequence for drafting.** The defensible technical effect is the **reliable
concentration/risk-ranking and controlled release of measurements** and the **load-bearing role
of stain-physics deconvolution**, *not* an accuracy improvement. Claims and the specification
must not assert that the gate lowers error or that ACCEPTED outputs are validated. `[ASSESSMENT]`

---

## 5. Problem–solution reasoning `[ASSESSMENT]`

- **Problem posed** (controlled release of a stain-derived measurement under specimen,
  calibration and model-integrity uncertainty).
- **Solution means** are **technical**: stain-chemistry optical-density deconvolution, CIE-Lab
  chromophore discrimination, masked-Otsu segmentation, physical-scale (µm/px) gating,
  cryptographic hash verification, deterministic per-measurement policy.
- **Effect** is a **technical** change in the output state of the data-processing system
  (a measurement is suppressed/downgraded/reported per measurable evidence), which is a
  plausible technical-effect argument to counter a "computer programme *per se*" objection
  (Indian Patents Act **s.3(k)**) and to avoid the diagnosis exclusion (**s.3(i)**).
- **Non-obviousness argument** rests on the **combination** and on the **counter-intuitive
  design choice** that the system *refuses to assert acceptance* (ACCEPTED disabled) even when
  all routine quality checks pass — a departure from the art's practice of always emitting a
  score. Whether this rises to an inventive step is for counsel to judge. **No conclusion is
  stated here.**

---

## 6. Drafting cautions

1. Do not claim novelty for OD deconvolution, stain normalisation, multi-class segmentation,
   cortex-via-glomeruli, TTA/ensemble uncertainty or OOD detection — each is disclosed.
2. Anchor the independent claim on the **ordered combination** (dual independent pathways +
   disagreement screen + measurement-kind-specific release policy with the enumerated
   prerequisites), not on any single element.
3. Do not assert an accuracy improvement the experiments do not support.
4. Frame outputs as a **measurement release state**, not a diagnosis.
