# Proposed Claim Limitations — Supported by Code and Evidence

> **Not legal claim drafting.** This is an inventor→counsel support document: each candidate
> limitation is listed with the **code** that implements it and the **experimental evidence**
> (if any) that supports it. Counsel decides final wording and scope. Limitations whose evidence
> is missing or weak are flagged **[EVIDENCE GAP]** and must not be asserted as demonstrated
> effects.

Support tags: `[CODE]` implemented · `[EVIDENCE]` experiment supports · `[EVIDENCE GAP]`
needs work before filing.

---

## A. Independent claim scaffold (system)

**A1.** A computer-implemented **measurement-control system** for Masson-trichrome-stained renal
tissue images, comprising:
- a **first (AI) estimation pathway** configured to segment fibrosis regions with a **frozen**
  segmentation model; `[CODE]` [baseline_loader.py](file:///d:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py)
- a **second, independent (classical) estimation pathway** configured to derive a
  **collagen-associated** quantity by **optical-density deconvolution** of the stain into
  chromophore channels and thresholding in a colour space, **separate from** the first pathway; `[CODE]` [quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L174-L196) · `[EVIDENCE]` OD deconvolution load-bearing (−30.26 pp / −21.48 pp ablation)
- a **disagreement module** configured to compute a **spatial disagreement** between the first-
  pathway fibrosis mask and the second-pathway collagen mask and to flag it against a threshold; `[CODE]` [engine.py](file:///d:/patent/RenalFibro_AI_v2/src/measurement/engine.py#L282-L327) · `[EVIDENCE]` disagreement screening significant p = 0.0001 at 25/50/75 % coverage
- a **release-policy module** configured to, **for a requested measurement kind among a
  plurality of measurement kinds differing in numerator source (fibrosis vs collagen) and
  denominator (whole-image, eligible tissue, cortex, interstitium) and in unit (%, mm²)**,
  evaluate an ordered set of prerequisites and assign a **release state**; `[CODE]` [policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L136-L173), [#L277-L433](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L277-L433)

**A2.** The system of A1 wherein the prerequisites comprise at least: a **verified input-image
hash**; an **eligible-tissue mask** and a **non-empty denominator** for the requested kind; a
**stain-compatibility** determination specific to fibrosis vs collagen; and, for the AI pathway,
a **verified frozen-model checkpoint integrity**; and, **only for physical-area (mm²) kinds, a
verified physical calibration** comprising pixel spacing (x and y), calibration source and
scope. `[CODE]` [policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L293-L388)

**A3.** The system of A1–A2 wherein each **released** measurement is associated with the
**input-image hash and the model-checkpoint hash** under which it was produced. `[CODE]` [policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L410-L432)

**A4.** The system of A1–A3 wherein the release state is selected from **reported, downgraded and
suppressed**, such that a failed prerequisite yields suppression with the failed prerequisite
recorded. `[CODE]` [policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L389-L403)

---

## B. Independent claim scaffold (method)

**B1.** A method comprising: obtaining a Masson-trichrome renal image; computing **two
independent quantities** (AI fibrosis estimate; classical OD-deconvolved collagen-associated
estimate); computing a **cross-pathway disagreement**; and **conditionally releasing** a
requested one of a plurality of measurement kinds based on the disagreement and the
kind-specific prerequisites of A2, assigning reported/downgraded/suppressed. `[CODE]` as A1–A4.

---

## C. Dependent limitations (each independently supportable)

| # | Candidate dependent limitation | Support | Status |
|---|---|---|---|
| C1 | Classical pathway uses **Ruifrok–Johnston** OD deconvolution with **aniline-blue** chromophore channel and a **Lab blue-dominance** term, combined as a weighted score, thresholded by **masked Otsu** with a minimum threshold. | `[CODE]` [quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L180-L196) | Supported (code) |
| C2 | **Refusal** of collagen quantification for **unsupported/unconfirmed stains**, returning an explicit refused status instead of a value. | `[CODE]` [quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L123-L146) | Supported (code) |
| C3 | A **stain-compatibility classification** into compatible / exploratory / unsupported governing which pathways may run. | `[CODE]` [qc_engine.py](file:///d:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py) | Supported (code) |
| C4 | Multi-signal reliability aggregation producing a tier, wherein a **tier is refused** when image eligibility or prediction availability fails, and **out-of-distribution** when the image colour distribution exceeds a reference range. | `[CODE]` [reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L244-L279), [#L375-L404](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L375-L404) | Supported (code) |
| C5 | Uncertainty signals comprising **predictive entropy** and **test-time-augmentation standard deviation** over symmetry transforms (identity/flip/rot90), and optionally **ensemble** variance. | `[CODE]` [reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L103-L193) | Supported (code); **[EVIDENCE GAP]** no calibrated cutoff |
| C6 | **Withholding an accepted state** unless an independently-validated acceptance policy is available, so outputs are at most *qualified*. | `[CODE]` [reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L491-L495) | Supported (code); distinctive |
| C7 | Disagreement **threshold** applied in percentage points, above which disagreement is flagged. | `[CODE]` [engine.py](file:///d:/patent/RenalFibro_AI_v2/src/measurement/engine.py#L287) | Supported (code); **[EVIDENCE GAP]** operating threshold not calibrated on held-out data |
| C8 | Separating the output semantics so the classical quantity is **stain-derived collagen-associated area, not biochemical collagen mass**. | `[CODE]` [quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L231-L234) | Supported (code) |
| C9 | Emitting, for each released value, the **denominator identity** and the **calibration status**. | `[CODE]` [policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L113-L119) | Supported (code) |

---

## D. Limitations with evidence gaps (do **not** assert as demonstrated)

| # | Tempting limitation | Why it cannot be asserted yet |
|---|---|---|
| D1 | "…thereby **reducing measurement error** in the released subset." | **H3 NOT SUPPORTED** — released MAE 5.57 > suppressed MAE 3.90. Do not claim error reduction. `[EVIDENCE GAP]` |
| D2 | "…producing a **calibrated confidence** for each measurement." | `uncertainty_score_0_to_1 = None` (NOT_CALIBRATED); reliability notes say values are uncalibrated. `[EVIDENCE GAP]` |
| D3 | "…**accepting** measurements that meet thresholds." | ACCEPTED is disabled; no validated acceptance policy. `[EVIDENCE GAP]` |
| D4 | "…**validated for clinical use.**" | Code states research-only, not clinical validation. `[EVIDENCE GAP]` |
| D5 | "…**quantifying collagen concentration**." | The classical quantity is a stain-area index, not concentration; do not conflate. `[EVIDENCE GAP]` |
| D6 | "…demonstrated on an **external multi-centre** cohort." | Current limitation: filename-family, not patient-level; no external validation (see PATENT_LIMITATIONS.md). `[EVIDENCE GAP]` |

---

## E. Recommended claim focus (technical)

The strongest, evidence-aligned focus:

> **A1 + A2 + A3 + A4** (system) and **B1** (method), with dependents **C1, C2, C3, C6, C7, C8, C9**,
> *without* asserting D1–D6. The point of novelty is the **ordered combination of two independent
> estimators, their disagreement as a control signal, and a per-measurement deterministic release
> policy gated by stain compatibility, physical calibration and hash-verified integrity, with a
> withheld acceptance state.**
