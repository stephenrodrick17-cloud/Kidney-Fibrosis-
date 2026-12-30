# Missing Evidence Required Before Filing

Two categories: **(I) prior-art/search gaps** to close so the novelty picture is trustworthy, and
**(II) technical/experimental gaps** to close so any asserted effect is supported. Each item has
an owner-agnostic "how to close" note.

---

## I. Prior-art / search gaps

| # | Gap | Why it matters | How to close |
|---|---|---|---|
| I1 | **CN122089696A claims not obtained.** Only the specification was read. | It is the closest obstacle; its *claim scope* determines the real risk. | Retrieve the CNIPA record / machine translation of the granted claims (or the A-publication claims) via Espacenet / PATENTSCOPE / Google Patents CN page. |
| I2 | **Exact publication + priority dates** for CN122089696A and CN116245881A/B. | Priority dates set the effective date for prior art; number-series guesses are insufficient. | CNIPA register / Espacenet INPADOC legal status. |
| I3 | **Legal status & family** of CN116245881B (granted? in force? family members). | Determines enforceability/freedom-to-operate exposure. | Espacenet INPADOC; CNIPA. |
| I4 | **Whether CN122089696A has a granted (B) member** and its prosecution history. | A granted claim, not the application text, is the enforceable scope. | Espacenet family view; CNIPA file. |
| I5 | **Indian patent records (InPASS)** not yet searched in a structured way. | The filing jurisdiction is India; a local prior-art/FT search is essential. | Professional InPASS search on CPC/IPC classes G06T7/0012, G06T2207/30024, G06T2207/30084, G16H30/40, A61B5/00; obtain legal-status report. |
| I6 | **WIPO PATENTSCOPE / Espacenet equivalents** for the reliability/refusal concept (PCT/EP). | Confirms whether the neighbouring-domain control art (C1–C4) has local family members. | PATENTSCOPE + Espacenet search on the C1–C4 families and citing/cited sets. |
| I7 | **Freedom-to-operate on colour deconvolution / stain normalisation.** | OD deconvolution (Ruifrok–Johnston) and Macenko/Reinhard normalisation are publications, but the *practice* may be covered by downstream patents. | FTO search on "colour/stain deconvolution histology" claims; review ImageJ plugin licensing. |
| I8 | **Citation graph around CN122089696A** (forward/backward citations). | Reveals siblings anticipated by the same examiner. | Google Patents "Similar/Cited" and Espacenet citation search. |
| I9 | **Forward citations of Hermsen 2019 / DLRS / Deep-DUET** into patents. | Methods often reappear in patent claims later. | Google Scholar "cited by" cross-checked against patent databases. |

---

## II. Technical & experimental evidence gaps

### II.1 Measurement-control claims need an operating policy

| # | Gap | Current state | How to close |
|---|---|---|---|
| II1 | **Disagreement threshold not calibrated.** `disagreement_pp_threshold = 15.0` is a configured heuristic. | `[CODE]` only; no held-out calibration. | Fit the threshold on a held-out set; report the operating point and its CI; apply Holm correction. |
| II2 | **Acceptance policy does not exist.** `ACCEPTED` deliberately disabled. | `reliability.py`: acceptance_policy UNAVAILABLE. | Calibrate acceptance thresholds on training/validation data, then verify on an independent set (prerequisite to asserting any "accept" limitation). |
| II3 | **Uncertainty cutoffs uncalibrated.** entropy 0.30 / TTA-std 0.08 are exploratory. | `[CODE]` + notes "uncalibrated indicators". | Calibrate (e.g. reliability-diagram / ECE) before citing uncertainty as a control signal. |
| II4 | **Gate is not error-selective.** H3 NOT SUPPORTED (released MAE 5.57 vs suppressed 3.90). | already measured | Either (a) drop any accuracy claim, or (b) redesign the operating point and re-test; do not publish the opposite claim. |
| II5 | **Risk-ranking effect needs robustness.** H4 SUPPORTED (p < 1e-4) but single study. | already measured | Replicate across cohorts/perturbations; confirm survival under multiple-comparison correction. |
| II6 | **Only calibration + stain gates significant** after Holm (p = 0.0126). | already measured | Re-examine other gates with adequate power; report honestly. |

### II.2 Biological/quantitative scoring claims need reference data

| # | Gap | Current state | How to close |
|---|---|---|---|
| II7 | **No collagen accuracy vs a reference.** | `COLLAGEN_VALIDATION_REPORT.md`: "no collagen accuracy available". | Annotate a reference (pathologist or biochemical) cohort; compute agreement (ICC/CCC) with CIs. |
| II8 | **Two-pathway distinction is conceptual + ablation-supported, not ground-truth-validated.** | ablation (−30.26 pp wrong matrix; −21.48 pp no-OD) | Validate against a biological reference to support the "distinct quantities" assertion. |
| II9 | **OD saturation / dynamic range.** `standard_4_0` vs `legacy_2_0`. | `[CODE]` | Justify the OD range against measured spectra; document saturation handling. |
| II10 | **Physical-scale provenance of the model.** `model_training_scale` is UNAVAILABLE; 4.1 µm/px target vs a 0.50 µm/px documentation claim. | `[CODE]` notes this is unverified. | Reconcile and document the true training scale; without it, the "4.1 µm/px" limitation is unsupported. |

### II.3 Design-integrity gaps already recorded in project files

| # | Gap | Source | How to close |
|---|---|---|---|
| II11 | Validation uses **filename families, not patient/family-level** separation (10 test families). | `PATENT_LIMITATIONS.md` | Re-partition at patient level to exclude leakage; re-run. |
| II12 | **No external multi-centre validation.** | `PATENT_LIMITATIONS.md` | External cohort test. |
| II13 | **No provenance log distinguishing local vs cloud runs** for the *control* experiments. | project convention (hash registers) | Produce a signed run manifest binding code hash + data hash + checkpoint hash for each reported result. |

---

## III. Filing-process items (administrative)

| # | Item |
|---|---|
| III1 | Confirm **inventorship** and **dates of conception/reduction to practice** (for any priority/provisional strategy). |
| III2 | Decide **framing** to address **s.3(k)** (computer programme *per se*) and **s.3(i)** (diagnosis) — with counsel; emphasise technical means and a measurement-release output, not a diagnosis. |
| III3 | Prepare a **claims chart** against CN122089696A and CN116245881B once their final claim texts are obtained (I1, I2). |
| III4 | Confirm **internal disclosure / public-use** timeline to avoid self-collision with any earlier public release of the software. |

---

## Priority of work (assessment)

1. **I1 + I2** — obtain CN122089696A claims and exact dates. *Blocks a reliable novelty verdict.*
2. **I5** — structured Indian patent-registry search. *Required for the filing jurisdiction.*
3. **II2 + II1 + II3** — calibrate the acceptance/disagreement policy on held-out data. *Required
   before asserting any "accept / control" claim.*
4. **II7 + II11 + II12** — reference data and patient-level external validation. *Required before
   asserting quantitative performance.*
5. Everything else as resources permit.
