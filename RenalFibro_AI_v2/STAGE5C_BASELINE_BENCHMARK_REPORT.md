# Stage 5C — Frozen Baseline Benchmark Status

**Stage 5C result:** No new benchmark executed.  
**Reason:** RENFAST reuse permission remains unresolved, and Stage 5C must not use unauthorized patient-derived data. Historical results below are transcribed from existing repository reports and were not reproduced in this stage.

## Historical RENFAST reference-mask agreement

The 2026-11-16 baseline report records a 50-pair, filename-family-separated test evaluation of the frozen U-Net:

| Metric | Historical mean | 95% filename-family bootstrap interval |
|---|---:|---:|
| Dice | 0.9153 | 0.8830–0.9351 |
| IoU | 0.8484 | 0.7976–0.8798 |
| Sensitivity/recall | 0.9139 | 0.8423–0.9568 |
| Specificity | 0.9462 | 0.9239–0.9737 |
| ASSD | 0.6127 pixels | 0.4612–0.7578 |
| HD95 | 2.7640 pixels | 1.9696–3.4155 |

The benchmark report does not establish physical boundary distances, because MPP is unavailable. The metrics are agreement with dataset-supplied masks; the mask audit does not establish certified pathologist authorship or adjudication. Ten filename families are not verified patients. Existing audit records also note that test examples cover a restricted, higher mask-positive range.

Precision and confusion counts were not included in this Stage 5C reanalysis; F1 is mathematically identical to Dice for a binary mask but was not separately reported. No metric is newly calculated here.

## Frozen model identity

- Checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.
- Stage 5C recomputed the hash and safely inspected checkpoint metadata; it matches the historical run record.
- This confirms file identity, not training-data rights, source MPP, or scientific validity.

## Required next step

Do not rerun the test until legal/data-use clearance is archived. After clearance, first freeze the dataset manifest and patient/slide group split. If patient identities cannot be established, retain the result as a restricted filename-family benchmark, not patient-independent evidence. A new external cohort with traceable source slides, verified MPP, and independent reference masks is needed for generalization claims.

**Source:** `stage2A_audit/RENFAST_VALIDATION_REPORT.md`, `stage2A_audit/PHASEC_REPORT.md`, and `RenalFibro_AI_v2/V3F1_1_REFERENCE_MASK_PROVENANCE.md`.
