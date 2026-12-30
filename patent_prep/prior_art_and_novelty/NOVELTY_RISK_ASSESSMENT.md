# Novelty-Risk Assessment

> **Nature of this file.** This is a *technical* risk assessment prepared for the inventor and
> patent counsel. It is **not** a legal opinion on novelty, inventive step, validity or
> infringement. Risk levels are an analyst's judgement of how much of a proposed feature is
> already in the public prior art, to guide claim drafting and further search.

Risk scale: **HIGH** = essentially disclosed / anticipated in the art as found ·
**MEDIUM** = disclosed in a different combination or neighbouring domain; survivable only in
combination · **LOW** = no close disclosure found, but a professional search is still required ·
**N/A** = not a patentable-technical question by itself.

---

## 1. Feature-level novelty risk (against all art found)

| Proposed RenalFibro-AI feature | Closest disclosure | Risk | Why |
|---|---|---|---|
| Masson-trichrome renal fibrosis/collagen quantification from WSI | A1, A2, B6, B8, Jiang, Zheng | **HIGH** | Crowded field; A1 claims Masson + DL fibrosis; A2 discloses blue-collagen class + ratio |
| CNN/U-Net semantic segmentation of fibrosis | Hermsen, DLRS, Deep-DUET, A2, B7 | **HIGH** | Standard method |
| **OD (Ruifrok–Johnston) deconvolution** for collagen | Ruifrok & Johnston 2001; ImageJ Colour Deconvolution; A2 (OD conversion) | **HIGH** | Foundational, decades old |
| Colour / stain normalisation (SVD, Macenko-type) | A2 (SVD basis → reference); Macenko 2009; Reinhard 2001 | **HIGH** | A2 discloses SVD stain-basis normalisation |
| CLAHE pre-processing | A2 | **HIGH** | Disclosed |
| **Multi-component segmentation** incl. blue-collagen class | A2 (C0–C5); Hermsen; DLRS | **HIGH** | Disclosed |
| **Cortex denominator via glomerular distribution** | A2; B7 (cortex ROI); Jiang | **HIGH** | Disclosed |
| Collagen/tissue **area ratio** | A2; Jiang (positive-pixel count) | **HIGH** | Disclosed |
| Banff ci grading output | A2; Hermsen (Banff components) | **HIGH** | Standard |
| Fibrosis heat-map / spatial pattern | A2 | **HIGH** | Disclosed |
| Longitudinal progression tracking | A2 | **HIGH** | Disclosed |
| **TTA / ensemble uncertainty** | Generic ML literature (PMC9630455 etc.); WO2022108912A1 | **HIGH** | Generic technique; **not** novel per se |
| **OOD detection** | WO2022108912A1 | **HIGH** | Disclosed for medical images |
| **Quality-based rejection of an image/measurement** | WO2022108912A1, US12387321, US10628932, US9008405B2 | **HIGH** | Disclosed in neighbouring domains |
| **Two independent, separately-qualified estimation pathways on one slide** (AI fibrosis vs classical collagen-associated) | not found | **LOW–MEDIUM** | A2 has a *single* network; no second estimator found |
| **Inter-pathway (AI vs classical) disagreement as a reliability signal** | not found | **LOW** | No closely analogous disclosure located |
| **Measurement-kind × denominator deterministic release policy** (16 kinds × 4 denominators × 2 sources) with accept/qualify/refuse | not found | **LOW–MEDIUM** | Generic gating exists (C1–C4) but not this parameterised policy |
| **Physical-calibration (verified MPP x/y + source + scope) prerequisite** for area metrics | not found for this context | **LOW–MEDIUM** | Calibration is known in digital pathology; the *gating-role* not located |
| **Stain-compatibility gate** (Masson/Sirius supported; others EXPLORATORY/UNSUPPORTED → refuse) | C2 (stain-quality rejection) | **MEDIUM** | Concept of stain-based rejection disclosed; specific refusal semantics for collagen quantification not located |
| **Input-image + frozen-model SHA-256 provenance bound to each released measurement** | not found | **LOW** | Provenance hashing is generic IT, but its binding to a released quantitative pathology measurement was not located |
| Explicit **"ACCEPTED" disabled until an independently-verified acceptance policy exists** | not found | **LOW** | Unusual; but may be argued as an administrative choice |
| **Stain-derived collagen-associated area ≠ biochemical collagen concentration** discipline | not found as a claim element | **LOW** | More likely a clarity/sufficiency point than a novelty point |
| **Combination** of the above into one controlled-measurement pipeline | — | **LOW–MEDIUM** | The strongest candidate subject matter |

---

## 2. Document-level risk ranking

| Rank | Document | Risk to the invention | Dominant overlap |
|---|---|---|---|
| 1 | **CN122089696A** | **HIGH** | OD conversion, SVD colour norm, CLAHE, multi-component seg incl. collagen class, cortex-via-glomeruli, collagen/tissue ratio, Banff, heat-map, longitudinal |
| 2 | **CN116245881A / B** | **MEDIUM** | Masson + DL fibrosis region + area ratio + score report (cited by A2) |
| 3 | **Athavale TRI_IF (2026)** | **MEDIUM** | trichrome IF quantification by hybrid DL + morphometric threshold, no manual annotation |
| 4 | **WO2022108912A1** | **MEDIUM** | QC + OOD + uncertainty + "prevent return of unacceptable outputs" |
| 5 | **US12387321** | **MEDIUM** | reject image on stain/slide/focus/artefact quality |
| 6 | **Deep-DUET / DLRS / Hermsen / Jiang / Zheng / Liu / B8** | **LOW–MEDIUM** | DL renal segmentation & IF quantification (method-level, not control-level) |
| 7 | **US10628932, US9008405B2** | **LOW–MEDIUM** | quality/acceptability indicators for automated measurement |

---

## 3. Most likely surviving subject matter `[ASSESSMENT]`

The following **combination** is the least-anticipated subject matter found, and is the
recommended claim focus (superset of
[PROPOSED_CLAIM_LIMITATIONS.md](computer://d:\patent\patent_prep\prior_art_and_novelty\PROPOSED_CLAIM_LIMITATIONS.md)):

> A **measurement-control** system for Masson-trichrome renal collagen/fibrosis quantification
> that (i) computes **two independent quantities** on the same image — an AI (frozen-U-Net)
> fibrosis-region estimate and a classical OD-deconvolution collagen-associated estimate —
> (ii) derives a **cross-pathway disagreement** signal from their spatial masks, and
> (iii) releases each candidate value through a **measurement-kind- and denominator-specific
> deterministic policy** that requires verified input hash, eligible-tissue denominator,
> (for the AI quantity) frozen-model integrity, stain compatibility, and (for physical-area
> metrics) verified MPP calibration, and that **suppresses, downgrades or reports** the value
> accordingly, with the **ACCEPTED** state withheld until an independently-validated acceptance
> policy exists.

None of the located documents discloses this combination. Whether it is *novel* and involves an
*inventive step* is a legal question for counsel (see next file). The dossier deliberately stops
short of that conclusion.

---

## 4. Residual legal-risk flags (to raise with counsel — not decided here)

- **Eligibility.** A large part of the subject matter is implemented in software. Under the
  Indian Patents Act, **Section 3(k)** (computer programmes *per se*) may be raised; a technical
  effect and technical means (stain-physics OD deconvolution; physical-scale MPP calibration;
  hashing integrity) should be emphasised. `[ASSESSMENT]`
- **Diagnosis exclusion.** **Section 3(i)** (diagnostic methods) must be avoided by framing the
  output as a **measurement/release-control** result, not a diagnosis. The code already carries
  `interpretation = "Research software release state; not clinical validation."` `[ASSESSMENT]`
- **CN122089696A status.** Whether it is A-only or granted, and its claim scope, materially
  affects the risk — **must be confirmed** (see MISSING_EVIDENCE). `[ASSESSMENT]`

---

## 5. Mandatory caution — "different in our code" ≠ novel

Per the instruction, this dossier does **not** treat an implementation difference as novelty.
Concrete examples where RenalFibro-AI differs in implementation but the concept is **DISCLOSED**:

| RenalFibro-AI implementation detail | Concept | Status |
|---|---|---|
| 512-px tiling, pad-to-multiple-of-16 | WSI tiling for segmentation | **DISCLOSED** (A2: 64-px overlap tiling) |
| U-Net (vs A2's ResNet-50+attention) | DL semantic segmentation of fibrosis/collagen | **DISCLOSED** |
| Lab blue-dominance + masked Otsu | classical collagen thresholding | **DISCLOSED** as a *class* of method (ImageJ, Athavale) |
| Cortex mask computed internally | cortex denominator | **DISCLOSED** |
| combined_score = 0.65·OD + 0.35·blueness | weighted OD/colour score | **DISCLOSED** in kind (A2 OD; generic colour thresholds) |
| TTA 4-fold symmetry (id/hflip/vflip/rot90) | test-time augmentation | **DISCLOSED** (generic) |

A feature may only be treated as a differentiator if it adds subject matter that is **absent from
the art's scope**, which is not the same as being absent from the art's source code.
