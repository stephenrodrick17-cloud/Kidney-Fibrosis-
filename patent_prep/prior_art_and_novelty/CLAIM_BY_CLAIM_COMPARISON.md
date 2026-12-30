# Claim-by-Claim Comparison — Closest Patents

Two patents are closest and are treated here. **CN116245881A/B** claims were read in full
(10 claims). **CN122089696A** claims were **not retrievable** from the free record during this
search; its **specification was read in full**, so the comparison for A2 is made against
*disclosed subject matter* and is clearly labelled. Neither comparison is a legal
infringement/validity opinion.

---

## Part 1 — CN116245881A / CN116245881B (10 claims, read in full) `[VERIFIED]`

**Independent claim 1 (method).** Obtain raw renal tissue section → global scan → full-field
image; **stain** the section; input the to-be-identified full-field image into a **feature
extraction model** to obtain **all renal-interstitial-fibrosis regions, highlighted on output**;
obtain **edge feature points** of all fibrosis regions, build edge lines → **multiple irregular
polygonal regions**; input polygons into an **area-estimation model** → **fibrosis area**;
construct a **fibrosis assessment interval** from the section's standard area and compare →
**first score**; **sort** all fibrosis regions by scan order and label 0001, 0002…; obtain
**grey values of all pixels** in each fibrosis region and input into a **trend-change model**
→ **diffusion direction + diffusion-trend value** (virtual extension lines, two edge-extension
lines, diffusion region); obtain **trend assessment interval** compare → **second score**;
**sum and weight** first + second scores → **scoring report**.

**Dependent claims.** 2: staining is **Masson's trichrome**; fibrosis region is purple/blue.
3: feature-extraction model training (filter/conv/pool/connect; test 3–5×; comms channel).
4: interactive segmentation to separate foreground/background on highlight.
5: Canny edge + Gaussian filtering → binarised polygon. 6: virtual coordinate system +
objective function for polygon area. 7: grey-value → low/high grey region by classification
threshold. 8: equipartition extension line → trend evaluation values → evaluation function.
9: system claim (modules mirroring claim 1). 10: terminal (processor + memory) claim.

### 1.1 Mapping to RenalFibro-AI

| CN116245881 feature | Disclosed? | RenalFibro-AI counterpart | Relationship |
|---|---|---|---|
| Masson trichrome, purple/blue fibrosis | **Y** (claim 2) | P2 classical aniline-blue OD + U-Net fibrosis | **SAME stain & target** |
| CNN "feature extraction model" for fibrosis regions | **Y** | frozen U-Net (P1) | **DISCLOSED concept** (DL segmentation of fibrosis) |
| Fibrosis **area** estimation | **Y** (polygon + area model) | fibrosis area via U-Net mask + MPP | **DISCLOSED** |
| Fibrosis **ratio** vs slice standard area | **Y** | fibrosis/collagen × 4 denominators | **DISCLOSED** (denominator = whole slice only) |
| Region enumeration 0001, 0002… | **Y** | per-region masks | **DISCLOSED** |
| Grey-value **trend/diffusion** analysis | **Y** | — | **prior art only** (not in RF) |
| **Dual weighted score report** | **Y** | — | **prior art only** |
| Colour normalisation / OD deconvolution | **N** | OD deconvolution (P2) | RF additional |
| Multi-component segmentation (collagen/parenchyma/glom/tubule/vessel) | **N** | U-Net fibrosis (+cortex/interstitium) | RF additional |
| Cortex denominator via glomeruli; Banff ci | **N** | cortex/interstitium denominators | RF additional |
| **Reliability gate / accept-qualify-refuse** | **N** | RenalGuard policy | RF additional |
| Cross-method disagreement | **N** | compute_mask_spatial_agreement | RF additional |
| Physical-calibration (MPP) gate | **N** | policy requires MPP for mm² | RF additional |
| Input/model **hash provenance** | **N** | SHA-256 binding | RF additional |

**Assessment:** CN116245881A/B is a fibrosis-area + score-report patent. It does **not** occupy
the reliability-control space. Its only technical contact with the subject invention is Masson
trichrome + DL fibrosis segmentation + area ratio, all of which are also in CN122089696A. `[ASSESSMENT]`

---

## Part 2 — CN122089696A (claims **not** retrieved; **specification read in full**) `[VERIFIED desc / UNVERIFIED claims]`

Disclosure is organised by the patent's own five modules. "Disclosure unit" = an explicitly
described feature/embodiment in the specification.

| # | CN122089696A disclosure unit (spec) | RenalFibro-AI counterpart | Status |
|---|---|---|---|
| D1 | HSV tissue-mask segmentation | 15-check QC tissue mask / eligible-tissue mask | **DISCLOSED** (concept) |
| D2 | **RGB → optical-density** conversion | `deconvolve_stain_od()` (P2) | **DISCLOSED** (concept) |
| D3 | **SVD** stain-basis-vector extraction + mapping to standard reference library | — (RF does not use SVD normalisation) | prior art only |
| D4 | **CLAHE** contrast enhancement | — | prior art only |
| D5 | **Multi-component semantic segmentation** network (ResNet-50 encoder + channel–space dual attention + progressive upsampling) | U-Net segmentation (P1) + cortex/interstitium masks | **DISCLOSED** (multi-class DL segmentation; different net) |
| D6 | Dedicated **blue-collagen semantic class** | P2 collagen-associated mask | **DISCLOSED** |
| D7 | Tiled inference, 64-px overlap, probability averaging | 512-px tiling, pad-to-multiple-of-16 | **DISCLOSED** (tiling concept) |
| D8 | **Cortex** defined by **glomerular distribution density** | cortex mask denominator | **DISCLOSED** |
| D9 | **Collagen pixels / cortex tissue pixels** area ratio | collagen_area_fraction_eligible_tissue | **DISCLOSED** |
| D10 | **Banff ci** grading | — | prior art only |
| D11 | Fibrosis **density heat-map** (sliding window + Gaussian + pseudo-colour) | uncertainty heat-map (different purpose) | prior art only for heat-map |
| D12 | Diffuse/mixed/focal spatial-pattern classification | — | prior art only |
| D13 | **Longitudinal** annual progression rate + linear regression | — | prior art only |
| D14 | Rigid registration by **glomerular centroids (ICP)**; residual > 300 µm → **prompt unreliable** | — | prior art only |
| D15 | **Closed-loop** feedback (module 5 → module 1 colour params) | — | prior art only |
| D16 | Visual review + clinician local correction | — | prior art only |

### 2.1 What CN122089696A does **not** disclose

| RenalFibro-AI feature | In CN122089696A? | Note |
|---|---|---|
| **Two independent estimation pathways** producing two separately-qualified quantities (AI fibrosis vs classical collagen-associated) | **N** | A2 has *one* segmentation network; collagen is one of its classes |
| **Inter-pathway disagreement** as a reliability signal | **N** | no second pathway to disagree with |
| Multi-signal reliability aggregation with named components | **P** | only a rigid-registration residual prompt and a KC coefficient |
| **Deterministic measurement-kind × denominator release policy** | **N** | — |
| Statuses **REPORTED / DOWNGRADED / SUPPRESSED** and **ACCEPTED / QUALIFIED / REJECTED** | **N** | A2 always emits a ci score |
| **Physical-calibration (MPP) prerequisite** for area | **N** | — |
| Stain-compatibility **gate** refusing unsupported stains | **P** | A2 assumes Masson; refusal not taught |
| **Input/model SHA-256 provenance binding** | **N** | — |
| Explicit **stain-derived-area ≠ biochemical mass** discipline | **P** | A2 measures ratio, does not distinguish the two biological quantities |
| Explicit disabled **ACCEPTED** state (policy-calibration gate) | **N** | — |

**Assessment:** For the *quantification* half of the invention, CN122089696A is a strong
anticipation of individual features (OD conversion, collagen class, cortex denominator, ratio,
heat-map, longitudinal). The **reliability-controlled, dual-pathway measurement control**
(distilled in [TECHNICAL_FEATURE_DIFFERENTIATION.md](computer://d:\patent\patent_prep\prior_art_and_novelty\TECHNICAL_FEATURE_DIFFERENTIATION.md))
is **not** disclosed by A2 or A1. Whether that surviving subject matter is *novel* and *inventive*
is assessed in [NOVELTY_RISK_ASSESSMENT.md](computer://d:\patent\patent_prep\prior_art_and_novelty\NOVELTY_RISK_ASSESSMENT.md)
and [INVENTIVE_STEP_DISCUSSION.md](computer://d:\patent\patent_prep\prior_art_and_novelty\INVENTIVE_STEP_DISCUSSION.md).
This dossier states **no** legal conclusion. `[ASSESSMENT]`

---

## Part 3 — Neighbouring-domain control patents (disclosure-only)

| # | Document | Disclosed control concept | Overlap with RenalFibro-AI reliability element | Gap |
|---|---|---|---|---|
| C1 | WO2022108912A1 | DL quality net + OOD + uncertainty + "prevent return of unacceptable outputs" | **High conceptual overlap** with reliability/refusal | general medical imaging; no renal trichrome; no dual-pathway disagreement; no measurement-kind policy; no hash provenance |
| C2 | US12387321 | reject image if stain/slide/fixation/focus/artefact outside range | **Overlap** with stain-compatibility/QC gate | pathology QC "catch-and-release"; not collagen quantification; no disagreement/uncertainty |
| C3 | US10628932 | quality + acceptability indicator for automated measurement | **Overlap** with "is it suitable to measure?" | ultrasound/imaging; not histology; no multi-signal path |
| C4 | US9008405B2 | image quality score + uncertainty metric | **Overlap** with quality-score + uncertainty | not histology; no refusal policy |

**Assessment:** the *generic idea* of gating/rejecting a measurement on quality/uncertainty is
**well-trodden**. Novelty cannot be claimed for gating per se; it must rest on the specific
combination and the histology-specific signals. `[ASSESSMENT]`
