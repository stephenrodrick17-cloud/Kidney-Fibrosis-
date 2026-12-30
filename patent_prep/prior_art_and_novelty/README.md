# Prior-Art and Novelty Investigation — RenalFibro-AI

**Subject invention (as instructed):** A Masson's trichrome-based renal collagen/fibrosis
quantification system comprising (a) separate AI and classical collagen-associated estimation
pathways, (b) a multi-signal reliability assessment mechanism, and (c) controlled acceptance,
qualification or refusal of quantitative measurements.

**Analyst role:** patent research analyst (computational pathology / biomedical image analysis /
medical-device software).

**Search date:** 2026-12-30.

---

## 1. Scope and status of this dossier

This folder is a **technical prior-art assessment**, not a legal opinion and not a
patentability ruling. Every statement is tagged as one of:

- **[VERIFIED]** — read from the primary record (patent text, journal article, or the project's
  own source code) during this investigation.
- **[VERIFIED-CITE]** — bibliographic identity confirmed from an authoritative index
  (Google Patents / PubMed / DOI landing page / PMC), claim text not read in full.
- **[UNVERIFIED]** — asserted from secondary sources or recollection; **must be confirmed
  against the primary record before filing**.
- **[ASSESSMENT]** — the analyst's technical judgement, explicitly NOT a legal conclusion.

The instruction *"Do not declare a feature novel merely because it is implemented differently in
our code"* is enforced throughout: prior-art disclosures are mapped on **scope**, not on
implementation similarity. Where our implementation differs but the concept is disclosed, the
feature is recorded as **DISCLOSED**.

The instruction *"Do not fabricate patent claims or legal conclusions"* is enforced: no claim
scope is asserted for a document whose claims were not read; no conclusion of
patentability/validity is stated.

---

## 2. Deliverables (requested → file)

| # | Requested deliverable | File |
|---|---|---|
| 0 | Bibliographic register of every document | [PRIOR_ART_REGISTER.md](computer://d:\patent\patent_prep\prior_art_and_novelty\PRIOR_ART_REGISTER.md) |
| 1 | Prior-art comparison matrix | [PRIOR_ART_COMPARISON_MATRIX.md](computer://d:\patent\patent_prep\prior_art_and_novelty\PRIOR_ART_COMPARISON_MATRIX.md) |
| 2 | Claim-by-claim comparison (closest patents) | [CLAIM_BY_CLAIM_COMPARISON.md](computer://d:\patent\patent_prep\prior_art_and_novelty\CLAIM_BY_CLAIM_COMPARISON.md) |
| 3 | Novelty-risk assessment | [NOVELTY_RISK_ASSESSMENT.md](computer://d:\patent\patent_prep\prior_art_and_novelty\NOVELTY_RISK_ASSESSMENT.md) |
| 4 | Inventive-step discussion | [INVENTIVE_STEP_DISCUSSION.md](computer://d:\patent\patent_prep\prior_art_and_novelty\INVENTIVE_STEP_DISCUSSION.md) |
| 5 | Technical feature differentiation table | [TECHNICAL_FEATURE_DIFFERENTIATION.md](computer://d:\patent\patent_prep\prior_art_and_novelty\TECHNICAL_FEATURE_DIFFERENTIATION.md) |
| 6 | Proposed claim limitations supported by code + experiments | [PROPOSED_CLAIM_LIMITATIONS.md](computer://d:\patent\patent_prep\prior_art_and_novelty\PROPOSED_CLAIM_LIMITATIONS.md) |
| 7 | Missing evidence required before filing | [MISSING_EVIDENCE.md](computer://d:\patent\patent_prep\prior_art_and_novelty\MISSING_EVIDENCE.md) |

---

## 3. Headline findings (see detail files for support)

1. **CN122089696A is the closest obstacle.** It discloses, in one document: RGB→optical-density
   conversion, SVD-based stain-basis colour normalisation, CLAHE, a multi-component semantic
   segmentation network (ResNet-50 encoder + channel-space attention) with a dedicated
   **blue-collagen class**, cortex definition by glomerular distribution density, a
   **collagen/tissue area ratio**, Banff ci scoring, a fibrosis density heat-map, and
   longitudinal tracking. Several features we might have considered distinctive are therefore
   **DISCLOSED**. `[VERIFIED]`

2. **CN116245881A / CN116245881B** (full-field-recognition renal interstitial fibrosis
   assessment; 10 claims read) disclose a CNN feature-extraction model, edge/polygon area
   estimation, grey-value diffusion-trend analysis and a dual weighted score — but **do not**
   disclose colour normalisation, multi-component segmentation, OD deconvolution, a cortex
   denominator, reliability gating, refusal or provenance. It is cited as prior art *by*
   CN122089696A. `[VERIFIED]`

3. The **reliability / acceptance / refusal** element is the least crowded but **not empty**:
   WO2022108912A1 and US12387321 disclose, in neighbouring domains, quality-control gating with
   out-of-distribution detection, uncertainty, and **rejection of images** on stain/slide/focus
   quality. `[VERIFIED-CITE]`

4. Practical novelty therefore must rest on a **specific combination** (dual independent
   pathway + inter-pathway disagreement screen + measurement-kind/denominator-specific
   deterministic release policy with accept/qualify/refuse + physical-calibration and
   SHA-256 provenance prerequisites), **not** on any single one of: OD deconvolution,
   multi-component segmentation, cortex-via-glomeruli, stain normalisation, U-Net segmentation,
   TTA/ensemble uncertainty, or OOD detection — each of which is disclosed elsewhere.
   `[ASSESSMENT]`

5. The project's **experimental evidence is mixed** and is reported honestly in
   [MISSING_EVIDENCE.md](computer://d:\patent\patent_prep\prior_art_and_novelty\MISSING_EVIDENCE.md):
   reliability **risk-ranking** was supported (H4), but the gate was **not error-selective**
   for absolute error (H3 not supported), and the automated **ACCEPTED** path is intentionally
   disabled in code. Proposed claims must therefore be framed as a *measurement-control*
   mechanism, not as a demonstrated accuracy improvement.
