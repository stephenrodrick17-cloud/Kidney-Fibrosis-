# Phase 7 - Expert Review Analysis, Model Error Assessment, and Patent Evidence Gating

**Status: INCOMPLETE REVIEW; no expert observations are available.**  
**Scope:** Read-only analysis of Phases 2-6, their saved outputs, current implementation, prior technical audits, and existing tests. No inference, training, source edit, database write, threshold change, or Phase 2-6 file edit was performed.

## Executive answers

| Question | Verdict | Evidence-based answer | Confidence |
|---|---|---|---|
| Is the U-Net systematically overestimating fibrosis? | **INSUFFICIENT EVIDENCE** | On this one controlled reconstruction, U-Net-positive area exceeds the classical stain-associated area by 131,849 pixels (20.7601 percentage points of eligible tissue). The 133,406 U-Net-only pixels are inter-method disagreement, not confirmed error. Zero of the 10 selected U-Net-only review entries has an observation, category, confidence, or adjudication. This cannot establish systematic overestimation. | High confidence that evidence is insufficient; no defensible confidence in an overestimation conclusion. |
| Is classical collagen quantification missing relevant fibrosis-associated regions? | **INSUFFICIENT EVIDENCE** | There are 1,557 collagen-only pixels and 133,406 U-Net-only pixels, but neither class is expert-labelled. Zero of the 10 selected collagen-only entries has a review result. Relevance and under-detection cannot be inferred from mask membership. | High confidence that evidence is insufficient; no defensible confidence in under-detection. |
| Does tissue-boundary handling require improvement? | **PARTIALLY SUPPORTED** | Boundary-focused investigation is warranted: 1,440/1,557 collagen-only pixels (92.4855%) are within 5 px of the eligible-mask boundary, versus 120,412/635,108 eligible pixels (18.9593%). U-Net-only pixels are not enriched there (19,200/133,406, 14.3922%). This is a geometric association, not proof the boundary mask is wrong or that exclusion would help. | Moderate for prioritizing a boundary experiment; low for attributing cause or specifying a correction. |
| Which features currently have enough evidence to support patent claims? | **INSUFFICIENT EVIDENCE** | Several software capabilities are implemented and have engineering tests, but no feature has evidence here establishing novelty, inventive step, legal claimability, or rights. A narrow, fail-closed workflow coupling image/stain eligibility, denominator integrity, verified scale, result qualification/refusal, redaction, and provenance is the strongest technical-disclosure candidate for counsel to investigate, not an established patentable invention. | High confidence that current evidence does not establish patentability; legal outcome requires counsel and a verified prior-art search. |

These are technical evidence verdicts, not legal opinions or clinical conclusions.

## 1. Phase 6 review completion and integrity

### Worksheet status

`phase6_expert_review_template.csv` contains the expected 20 metadata rows (10 U-Net-only and 10 collagen-only), and all 20 component IDs/ranks/image filenames match the Phase 4 review index. All referenced Phase 4 images exist.

The expert-assessment fields are **blank in all 20 rows**:

| Field | Completed entries | Missing entries |
|---|---:|---:|
| Reviewer code | 0/20 | 20 |
| Reviewer observations | 0/20 | 20 |
| Morphological category | 0/20 | 20 |
| Confidence | 0/20 | 20 |
| Interpretable status | 0/20 | 20 |
| Consensus-required decision | 0/20 | 20 |
| Inter-reviewer disagreement | 0/20 | 20 |
| Final adjudication | 0/20 | 20 |
| Review date | 0/20 | 20 |

Thus **0/20 reviews are complete**, all 20 cases remain unresolved, and there are no category counts, reviewer agreement statistics, or consensus-supported appearances to calculate. The file has only one reviewer-code/assessment set per component, not paired independent reviewer records. With all reviewer fields blank, it is impossible to determine whether reviewers assessed independently or whether observations were shared/copied. No review agreement statistic is appropriate.

### Integrity checks

- Phase 3 manifest: 3 files; aggregate SHA-256 `1c87f303f992cc20f64dee98d86f69e9048d262b2ea78d6625fbd4bdfb5cd3d3`.
- Phase 4 manifest: 23 files; aggregate SHA-256 `0df5a73fc90ddb291c6d74dbad42a9149aec75053d7a27185291c1ed6d2e3941`.
- Phase 5 manifest: 2 files; aggregate SHA-256 `ea861e4bdd66e81c96a7769a52a0a40c723321212a3cf2a4a1950641d9f2ba79`.
- Phase 6 manifest captured before Phase 7: 4 expected files; aggregate SHA-256 `3bc0bc0aa3c82f81455c2e1d2bbb94faf80f55cb2a81b3cc1cc9202fc64e1b50`. Phase 6 did not include a historical integrity manifest; this hash establishes the Phase 7 starting state, not an earlier provenance baseline.
- Verified input image SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf`.
- Verified frozen checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.
- The prior root-level metrics report, [pixel_comparison_metrics.json](../../pixel_comparison_metrics.json), still carries the earlier `PARTIAL_BLOCKED_EXACT_INPUT_AND_MASKS_UNAVAILABLE` status. It is an earlier marginal-only report; the later exact-reconstruction directory contains the verified input and reconstructed masks. The earlier report was not overwritten.

Per-file hashes and generated-output hashes are in [phase7_integrity_manifest.json](./phase7_integrity_manifest.json). The Phase 3-6 source hashes are rechecked after report generation.

## 2. Numerical evidence (one image only)

The saved Phase 2 arrays were read without re-running inference. The Phase 3 report values were independently recomputed from those arrays and the saved eligible mask:

| Eligible-tissue class | Pixels | Percent of 635,108 eligible pixels |
|---|---:|---:|
| Shared-positive | 319,619 | 50.3251% |
| U-Net-only positive | 133,406 | 21.0052% |
| Collagen-only positive | 1,557 | 0.2452% |
| Shared-negative | 180,526 | 28.4245% |
| Total | 635,108 | 100.0000% |

U-Net eligible positives are 453,025; classical collagen-associated positives are 321,176. Their difference is 131,849 pixels, or **20.7601 percentage points** of eligible tissue. This marginal rate difference is not total pixelwise disagreement: the total disagreement is 133,406 + 1,557 = **134,963 pixels (21.2504%)**. The classical mask is a comparator, not ground truth.

Phase 3's 8-connected U-Net-only component table contains 3,332 components. The Phase 4 selection is the ten largest, 10/3,332 = 0.30% of components, and their 69,631 pixels comprise 52.1948% of U-Net-only pixels. Phase 4 selected ten collagen-only components from 734; their combined 135 pixels are 8.6705% of the 1,557 collagen-only pixels. Both selections are size-ranked, not random or population-representative.

The Phase 2 report describes a **controlled reconstruction**, not an exact replay: the input and checkpoint hashes are verified and persisted positive counts match, but the original per-pixel maps and complete original runtime snapshot were not preserved. Counts matching does not prove pixel identity with the original inference.

## 3. Patent evidence gating

The codebase demonstrates technical implementation of stain/QC gates, binary U-Net inference, stain-associated area quantification, denominator separation, an unavailable compartment state, MPP-gated physical area, WSI tiling, uncalibrated uncertainty indicators, qualification/refusal/redaction, hash-linked provenance, exports, and guarded matched-molecular analysis. The sources and existing tests are summarized feature-by-feature in [phase7_patent_claim_evidence_matrix.csv](./phase7_patent_claim_evidence_matrix.csv).

**Technically implemented is not experimentally validated. Experimentally demonstrated is not patentable or legally claimable.** Most software tests are synthetic. The historic RENFAST comparison is not verified patient/slide-independent expert validation; the eight exploratory KPMP cases were OOD and do not establish external performance. No expert review of the selected regions exists.

The strongest specification-level candidates are fail-closed MPP/area handling, explicit denominator separation and unavailable compartment outputs, and a controlled reject/qualify/redact/provenance workflow. Their novelty, technical effect, rights, sufficiency, and claim scope are unestablished. Generic U-Net, OD/Otsu, MPP conversion, tiled processing, entropy/TTA/ensembles, hashes, and report exports cannot be treated as novel merely because they are present.

The existing prior-art report flags relevant renal image-analysis publications and unverified patent claim trees, including CN122089696A and CN116245881A. The workspace also records critical RENFAST/KPMP rights gaps. Indian Section 3(k) risk may arise for claims directed to software or mathematical algorithms per se; diagnosis-oriented language may raise separate Section 3(i) concerns. This report does not determine how those provisions apply. Obtain a registered patent professional's claim-specific analysis and verified prior-art search before filing or public disclosure.

## 4. Decision and next action

Do not characterize this sample as showing U-Net overestimation, collagen under-detection, false positives/negatives, or a boundary defect. Do not change boundary exclusion or erode the eligibility mask on this evidence. First complete the two-reviewer, staged Phase 6 protocol for the 20 regions, preserve independent initial observations, record adjudication separately, and then run a preregistered, slide-level boundary study against independent tissue and morphology annotations.

Even completed review of these 20 size-selected crops would support only a targeted qualitative case review. A systematic model-error conclusion requires a broader, patient/slide-disjoint and appropriately sampled reference study. The recommended study and claim-development gates are in [phase7_recommendations_and_next_experiments.md](./phase7_recommendations_and_next_experiments.md).

**No clinical validation, diagnostic accuracy, or patentability is established by Phase 7.**
