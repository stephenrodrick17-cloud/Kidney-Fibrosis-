# Stage 5C — Dataset Provenance and Eligibility

**Status:** Metadata/document audit complete; new pixel-level inspection and model use blocked.  
**Decision:** Do not use RENFAST for new training, evaluation, or calibration until its reuse terms are resolved in writing.  
**Scope:** Existing repository records and audit outputs only. No archive was extracted and no image or mask was opened for Stage 5C.

## Executive findings

| Question | Finding |
|---|---|
| Source | RENFAST fibrosis data are documented as Mendeley Data, DOI `10.17632/m2t49zf6xr.1`, version 1. The source record describes Masson's trichrome images and manual annotations. |
| Original slides | Not established. The local task consists of PNG image/mask pairs. No source-slide IDs, scanner metadata, or traceable slide-to-patch mapping are available in the reviewed training record. |
| Patients | Unknown. Filename-prefix groups are not verified patients or slides. No patient count can be reported. |
| Historical counts | Existing audit artifacts report 550 fibrosis training entries and 50 test pairs; after reported byte-identical duplicate removal, 250 train and 50 test pairs remained. A later family-separated split reports 105 train / 18 validation / 50 test, with 127 train pairs excluded for test-family overlap. These are historical audit results, not re-counted in Stage 5C. |
| Annotations | One dataset-supplied binary `MANUAL_FIBROSIS` mask per image is reported. Annotator identity, credentials, protocol, blinding, adjudication, and inter-rater reliability are not documented. Use the term `REFERENCE_MASK`, not pathologist ground truth. |
| Physical scale | No RENFAST MPP or magnification is recorded in the reviewed dataset/training artifacts. |
| Permissions | Unresolved. The local permission record is blank, the archive is documented as having no licence file, and the permission audit records conflicting external/licence and owner-permission information. No permission wording was supplied in the local record. |
| New Stage 5C use | None. The unresolved rights gate precludes new training, benchmark execution, or calibration. |

## Reconciliation and limitations

The 2026-11-13 `stage2A_audit/DATASET_AUDIT.md` was explicitly a documentation/metadata audit and left duplicate identity unresolved. Later Phase A / Stage 3B records report content-hash duplicate checks and the 105/18/50 active split. Stage 5C accepts those as **reported historical evidence only**; it did not inspect the archive or independently reproduce those counts.

The archive-level count reconciliation also reports 350 PAS vessel-task pairs. Those are not fibrosis examples and are not part of the U-Net fibrosis split. Historical records report that the fibrosis test examples are strongly skewed toward higher mask-positive fractions; the available test set is not evidence of performance across the full fibrosis spectrum.

The available files do not establish:

- Original slide count, source-slide identities, or slide-to-patch correspondence.
- Patient count or whether filename families correspond to individual patients.
- Physical MPP, scanner magnification, or the physical area represented by a pixel.
- Image-level positive/negative case counts, beyond historical binary-mask pixel information.
- An independent expert annotation standard or annotation reproducibility.
- Current archive integrity, missing/corrupt members, or duplicate contents; Stage 5C did not read archive members.

The existing RENFAST mask comparisons therefore measure agreement with dataset-supplied reference masks, not clinical accuracy or expert-adjudicated pathology agreement. KPMP trichrome data do not currently close the gap: the existing Stage 3B eligibility audit records no verified expert fibrosis-mask cohort and unresolved use terms for the relevant files.

## Audit sources

- `stage2A_audit/DATASET_AUDIT.md` — source description and initial limits.
- `stage2A_audit/PHASEA_LICENCE_REGISTER.md` and `PHASEA_PERMISSION_RECORD.md` — rights status; permission record is blank.
- `stage2A_audit/renfast_baseline_run/audit_summary.json` — historical split/count and archive-hash record.
- `RenalFibro_AI_v2/STAGE3B_RENFAST_COUNT_RECONCILIATION.csv` — historical family/count reconciliation; identities unresolved.
- `RenalFibro_AI_v2/V3F1_1_REFERENCE_MASK_PROVENANCE.md` — required reclassification to `REFERENCE_MASK`.
- `RenalFibro_AI_v2/STAGE3B_FINAL_RECOMMENDATION.md` — no existing cohort currently meets both rights and scientific eligibility requirements.

## Recovery requirements

1. Obtain and archive the exact applicable licence or signed permission, including model-training, derivative-weights, evaluation, and publication/patent scope. Have counsel resolve the conflict; do not infer rights.
2. Obtain dataset-author documentation linking source slides to patches, including original slide identifiers, scanner, objective, MPP, resampling, and patch extraction.
3. Obtain annotation-method documentation and, if clinical claims are contemplated, a separately adjudicated expert reference with reader identities/credentials, protocol, and inter-rater analysis.
4. Establish stable de-identified patient and slide grouping keys before any split. Keep all slides/patches from a patient within one partition.
5. After clearance only, make a content-hash manifest, validate members and masks, deduplicate, then freeze the split manifest before model work.

Until these gates are met, RENFAST and its derived checkpoint remain ineligible for new Stage 5C scientific use.
