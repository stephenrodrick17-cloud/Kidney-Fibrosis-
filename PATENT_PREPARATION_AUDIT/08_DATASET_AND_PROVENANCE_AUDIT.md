# 08 — Dataset and Provenance Audit

## RENFAST source and available evidence

Repository artifacts identify RENFAST as Mendeley Data, DOI `10.17632/m2t49zf6xr.1`, version 1, with Masson's trichrome patch images and dataset-supplied masks. A later Stage 3B archive reconciliation (`STAGE3B_RENFAST_COUNT_RECONCILIATION.csv`) resolves the previously confusing totals:

* The archive has 500 raw `FIBROSIS_TRAIN` pairs: 250 canonical unique pairs plus 250 byte-identical duplicate copies; and 50 official test pairs.
* Thus archive fibrosis content totals 550 raw pairs, or 300 unique pairs after duplicate removal (250 train + 50 test).
* 127 unique train pairs share filename families with official test; excluding them leaves 123 clean candidate training/validation pairs.
* The deterministic family split is 105 training pairs from six families, 18 validation pairs from one family, and 50 test pairs from ten families: 173 active pairs in total.
* The older NRM2 inventory has 155 RENFAST entries because it omitted the 18 validation pairs. The reconciliation reports no unresolved image/mask pairs and zero exact byte mismatches among duplicate copies.

Some Stage 5C prose used “550” as if it were the raw training count; Stage 3B clarifies that 550 is the total raw fibrosis archive count, while raw training is 500. File pairing/split reproducibility is resolved; clinical patient/slide identity remains unresolved across filename families. A family-disjoint split is not a patient-independent split.

Filename families are not authenticated patients or source slides. Number of original slides and patients, slide-to-patch mapping, scanner, acquisition MPP, resizing and annotation provenance are not established in available training evidence. The 105/18/50 split is family-separated, not patient-independent.

## Masks and annotation quality

The archives are reported to contain binary `MANUAL_FIBROSIS` masks, but annotator identity/credentials, protocol, blinding, adjudication, inter-rater agreement and expert status are not verified. Use the term **dataset-supplied reference mask**, not clinical ground truth or pathologist consensus. The current annotation package can represent expert labels and support import/export/rasterization, but this schema is not proof that a verified expert cohort exists.

The current patent audit did not decode archive members or inspect original images/masks. It did not rerun the hash/count analysis. The Stage 3B reconciliation is secondary report evidence rather than a new reproduction in this task.

## Permission status

The task history identifies the Mendeley record as CC BY 4.0, and the later Stage 3B audit records a live Mendeley page displaying CC BY 4.0. However, that audit also records zero licence files inside the ZIP, blank local permission registers, and conflicting owner non-redistribution wording in a preregistration document. An earlier fetched page extraction rendered the licence field blank. These sources conflict or are incomplete; this is not a legal determination. Until the exact versioned terms and owner wording are archived and reconciled by counsel, patent reuse, training, derivative-weight distribution and commercial rights remain unresolved. No archive or patient images were used in this patent audit.

## Training/checkpoint provenance

The active baseline checkpoint file matches its expected SHA-256. Historical training config and run metadata record seed, training settings, filename-family split, validation score and checkpoint hash. The checkpoint does not establish original slide IDs, patient IDs, MPP or annotation credentials. Training MPP is unavailable; inference target is 4.1 um/px. A separate 0.50 um/px value is not verified for this checkpoint.

## Other data-bearing areas

The root contains additional research-data areas, including `plan_a_plan_b`, `data`, `data_confirm`, `stage2A_audit`, expression-study folders and generated output areas. These were inventoried by names/counts only. No raw patient image, WSI, archive or expression matrix was opened in this patent audit. Other dataset licenses and authorizations should be assessed independently before those materials are used.

### Existing Stage 3B multi-dataset audit (secondary evidence)

The repository's Stage 3B assessment classified 15 groups (`DS01`-`DS15`) and concluded that **0/15** currently satisfy both data-rights clearance and scientific requirements for commercial/patent-supported clinical validation or model training. This is a cited prior audit, not a new rights determination in the present task. Its findings include:

| Group | Contents | Limitation recorded in Stage 3B |
|---|---|---|
| DS01 | RENFAST fibrosis | Reference masks, but no verified patient/slide linkage, native MPP, scanner or expert-mask provenance; test severity is high-skewed. |
| DS02 | RENFAST vessel | PAS vessel task, not fibrosis; raw vessel test family leakage. |
| DS03 | KPMP trichrome-labelled SVS | Participant/slide IDs and nominal header MPP available; 0/40 Phase B and 0/20 Phase B2 completed expert masks; stain SOP/clinical scores unavailable. |
| DS04 | KPMP PAS and segmentation feature masks | Automated predictions with pathologist QC on PAS, not co-registered trichrome ground truth; slide IDs differ from trichrome set. |
| DS05 | KPMP H&E/toluidine | No fibrosis/collagen/compartment masks. |
| DS06-07 | KPMP Visium | Measured expression; no aligned trichrome fibrosis truth; image-expression prediction gate failed. |
| DS08 | KPMP multimodal/IMC/CODEX/SHG | Heterogeneous modalities and incomplete/corrupt downloads; no trichrome IFTA labels. |
| DS09 | KPMP remote catalog | Remote open status is not a commercial/patent DUA; slide headers/clinical descriptors not fully obtained or verified. |
| DS10 | GEO GSE333529 | H&E mouse/human lupus study; no renal fibrosis reference masks or relevant verified rights. |
| DS11 | Six external public candidates | 0/6 passed the Stage EXT eligibility gate. |
| DS12 | Proxy model repositories | Not a usable licensed annotated clinical dataset; one workflow requires confidential DSA upload. |
| DS13 | Frozen model assets | Predictors, not a dataset; not external validation. |
| DS14 | Scratch images | Unknown identity, no MPP or reference masks. |
| DS15 | Synthetic QA fixtures | Software verification only. |

Specific rights conclusions remain for counsel; all controlled KPMP data are explicitly out of scope unless a valid DUA/approval exists.

## Stable manifest and split state

The Stage 5C manifest/report artifacts are documentation and provenance records; they do not establish missing patient-level identifiers. A stable dataset manifest can record file/hash identity and pair linkage, but no current verified key maps RENFAST filename family to patient or slide. It is not possible to define a patient-level train/validation/sealed-test split from current evidence. Recovery requires author-supplied patient/slide grouping and original scan/patch provenance, followed by a content-hash manifest and a locked patient-disjoint split.

## Evidence classification

| Evidence question | Audit status |
|---|---|
| Dataset source DOI and nominal contents | Documented in repository; not independently validated from archive pixels. |
| Pair counts/split | Stage 3B reports 550 raw fibrosis archive pairs -> 300 unique -> 173 active (105 train, 18 validation, 50 test); not independently rerun here. |
| Patient count/source-slide count | Unknown. |
| Exact training MPP and image resampling | Unknown. |
| Annotation source/protocol/quality | Unknown beyond dataset-supplied manual masks. |
| Duplicate and corrupted files | Stage 3B reports exact duplicate hashes/0 unresolved RENFAST pairs; other archives were not re-inspected in this task. |
| Permissions for patent/derivative model use | Unresolved; obtain archived terms and legal review. |

