# Prior-Art Comparison Matrix

Legend: **Y** = disclosed/claimed · **P** = partially disclosed · **N** = not disclosed/not found ·
**?** = not determinable from the record obtained. "RenalFibro-AI col." reflects the actual
implementation (source files named in each row of
[TECHNICAL_FEATURE_DIFFERENTIATION.md](computer://d:\patent\patent_prep\prior_art_and_novelty\TECHNICAL_FEATURE_DIFFERENTIATION.md)).

---

## Table 1 — Architecture / measurement method

| # | Document | Type | Pub / priority | Stain | Estimation pathway(s) | Segmentation | Colour-norm / OD deconvolution | Denominator for ratio | 
|---|---|---|---|---|---|---|---|---|
| A1 | **CN116245881A / B** | CN app / grant | 2023 filing (dates TO CONFIRM) | **Masson trichrome** (claim 2; purple/blue fibrosis) | CNN "feature extraction model" → CNN "area prediction model" (polygon area) | CNN classification of highlighted fibrosis regions + Canny edge + polygon | **N** (none; the patent is *criticised* for lacking it in CN122089696A background) | renal tissue **slice total area** | 
| A2 | **CN122089696A** | CN app | recent (dates TO CONFIRM) | **Masson trichrome** | one multi-component semantic segmentation network | **multi-class semantic seg** (ResNet-50 + channel–space attention), classes C0–C5 incl. **blue collagen C1** | **Y** — RGB→OD, **SVD stain basis**, CLAHE | **cortex** = glomerular-density region; ratio = blue-collagen px / cortex tissue px | 
| B1 | Deep-DUET (SPIE 2023) | paper | 2023 | (fibrosis, renal) | hybrid DL + morphometric | DL segmentation + morphometry | P | tissue / region | 
| B2 | DLRS (Commun Med 2025) | paper | 2025 | (human CKD) | multi-class segmentation + nuclei detection | DL multi-class (non-tissue/glom/tubule/interstitium/artery) | ? | interstitium / tubules | 
| B3 | Hermsen et al. JASN 2019 | paper | 2019 | **PAS** (not trichrome) | multi-class CNN segmentation | DL multi-class (10 classes) | N (PAS; not trichrome) | tissue classes | 
| B4 | Jiang et al. 2021 | paper | 2021 | (allograft) | glomeruli detection (VGG19) + **positive-pixel count** fibrosis | DL glomeruli detection | ? | **cortical ROI** | 
| B5 | Zheng et al. AJP 2021 | paper | 2021 | **trichrome** | DL classification + WSI-level IFTA prediction | DL (classification) | ? | WSI / region | 
| B6 | Athavale et al. TRI_IF | paper | 2026 | **trichrome** | **hybrid**: Xception + **XGBoost regressor** predicts image-specific blue/red **intensity threshold** | DL feature + morphometric threshold | P (per-image intensity threshold) | tissue | 
| B7 | Liu et al. NDT | paper | TO CONFIRM | (biopsy) | cortex+glomerulus+tubule segmentation → IF extent | DL multi-class | ? | cortex | 
| B8 | Diag Pathol 2026 (ResNet-50) | paper | 2026 | **trichrome** | DL classification of IF grade | DL classification | ? | WSI / patch | 
| C1 | WO2022108912A1 | PCT | 2022 | (any medical image) | DL quality network + discriminative quality model | — | — | — | 
| C2 | US12387321 | US grant | ~2025 | (digital pathology, any stain) | analysis + validation layers | — | — | — | 
| **RF** | **RenalFibro-AI** | software | 2026 (dev) | **Masson trichrome** (+ Sirius Red) | **TWO independent pathways:** (P1) frozen U-Net AI fibrosis; (P2) Ruifrok–Johnston **aniline-blue OD deconvolution + Lab blue-dominance + masked Otsu** collagen | U-Net semantic seg (7.76 M params, 0.5 thr, 4.1 µm/px) | **Y** — OD deconvolution (P2) + 15-check QC stain-compat gate | **whole-image / eligible-tissue / cortex / interstitium** (4 denominators × 2 sources) | 

---

## Table 2 — Reliability, measurement control and provenance

| # | Document | Multi-signal reliability | Inter-pathway (AI vs classical) disagreement | Physical-calibration (MPP) gate | Stain-compatibility gate | Uncertainty (entropy / TTA / ensemble) | OOD screen | Explicit accept / qualify / **refuse** | Input/model hash provenance | 
|---|---|---|---|---|---|---|---|---|---|
| A1 | CN116245881A/B | **N** | **N** | **N** | **N** (Masson fixed by claim) | **N** | **N** | **N** (always emits score report) | **N** | 
| A2 | CN122089696A | **P** (rigid-registration residual → reliability prompt; KC coefficient) | **N** | **N** | **P** (colour-norm assumes Masson) | **N** | **N** | **N** (emits ci score; prompts clinician if registration residual high) | **N** | 
| B1 | Deep-DUET | N | N | ? | N | ? | N | N | N | 
| B2 | DLRS | N | N | ? | N | N | N | N | N | 
| B3 | Hermsen 2019 | N | N | N | N | N | N | N | N | 
| B4 | Jiang 2021 | N | N | N | N | N | N | N | N | 
| B6 | Athavale TRI_IF | P (hybrid confidence) | N | N | N | N | N | N | N | 
| C1 | WO2022108912A1 | **Y** (DL quality + OOD + uncertainty) | N | N | N | **Y** (uncertainty estimate) | **Y** | **Y** — "prevents return of unacceptable outputs" | N | 
| C2 | US12387321 | **Y** (multi-parameter validation) | N | N | **Y** (staining-quality parameter) | N | N | **Y** — **reject** image on stain/slide/focus/artefact | N | 
| C3 | US10628932 | **Y** (quality + acceptability indicator) | N | N | N | P | N | **Y** — acceptability for auto-measurement | N | 
| C4 | US9008405B2 | **Y** (image quality score + uncertainty) | N | N | N | P | N | P | N | 
| **RF** | **RenalFibro-AI** | **Y** — aggregated named components: image_eligibility, physical_scale, tissue_denominator, out_of_distribution, segmentation_uncertainty, measurement_stability, cross_method_agreement, acceptance_policy | **Y** — `compute_mask_spatial_agreement()`, disagreement_pp threshold 15 pp → reliability reason | **Y** — mm² kinds require verified MPP x/y + source + scope | **Y** — COMPATIBLE / EXPLORATORY / UNSUPPORTED (fibrosis vs collagen) | **Y** — predictive entropy + 4-fold TTA std + ensemble std | **Y** — RGB OOD z-score vs RENFAST | **Y** — REPORTED / DOWNGRADED / SUPPRESSED (policy) and ACCEPTED / QUALIFIED / REJECTED (reliability); **ACCEPTED deliberately disabled** | **Y** — input SHA-256 + checkpoint SHA-256 bound to each released measurement | 

---

## Matrix observations (assessment)

1. **Row A2 vs Row RF — heaviest overlap.** Every *individual* stain-processing and
   segmentation primitive in the RenalFibro-AI classical/AI pipeline has a counterpart in
   CN122089696A **except** the reliability-control layer (Table 2, A2 column) and the
   *dual-independent-pathway + disagreement-screen* concept. `[ASSESSMENT]`

2. **"Reliability/refusal" is disclosed in neighbouring domains, not for this invention.**
   C1/C2/C3/C4 disclose generic quality gating, OOD, uncertainty and even image rejection, but
   none discloses (a) renal trichrome collagen quantification, (b) two independent estimators
   whose *mutual disagreement* is a reliability signal, or (c) a measurement-kind × denominator
   specific deterministic release policy. `[ASSESSMENT]`

3. **`Y` in the RF column is not itself evidence of novelty.** See the "no-implementation-difference
   novelty" warning in [NOVELTY_RISK_ASSESSMENT.md](computer://d:\patent\patent_prep\prior_art_and_novelty\NOVELTY_RISK_ASSESSMENT.md) §5.
