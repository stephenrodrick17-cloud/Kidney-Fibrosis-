# RenalFibro-AI — Stage 5C Closeout

**Branch:** `renalfibro-reliability-dev`  
**Outcome:** Provenance audit completed from existing records; new model/data evaluation is blocked.  
**Scientific recommendation:** **NO-GO for new RENFAST training, benchmarking, or reliability calibration** until data-use permission and reference provenance are resolved. Existing model remains a research-only frozen baseline.

## Main findings

1. RENFAST is documented as Mendeley Data `10.17632/m2t49zf6xr.1`, with Masson's trichrome patch images and dataset-supplied masks. Existing audit outputs report 300 unique fibrosis pairs, but Stage 5C did not inspect or re-count image/mask contents.
2. Patient count and source-slide mapping are unknown. The historical filename-family split is not patient-independent.
3. MPP is missing from training inputs, run metadata, and checkpoint metadata. The 4.1 µm/px value is an inference target; 0.50 µm/px appears elsewhere as an acquisition/pilot context and is not established as training scale. Neither is proven for the checkpoint.
4. A safe metadata-only checkpoint inspection reconfirmed SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`, seed `20261116`, best epoch 78, threshold 0.5, 105 train pairs, and 18 validation pairs. No checkpoint was changed.
5. Existing benchmark/Phase C numbers are historical reference-mask agreement results, not new Stage 5C results, patient-level validation, or clinical performance. The ensemble did not demonstrate improvement; the recorded entropy/error association was not established.
6. No reliability calibration, ablation, model improvement, runtime/memory comparison, or new benchmark was run. ACCEPTED remains disabled.

## Deliverables created

- `STAGE5C_DATASET_PROVENANCE_REPORT.md`
- `STAGE5C_DATASET_MANIFEST.csv`
- `STAGE5C_TRAINING_PROVENANCE_REPORT.md`
- `STAGE5C_EVALUATION_PROTOCOL.md`
- `STAGE5C_BASELINE_BENCHMARK_REPORT.md`
- `STAGE5C_EXPERIMENTAL_COMPARISON_REPORT.md`
- `STAGE5C_RELIABILITY_VALIDATION_REPORT.md`
- `STAGE5C_MODEL_EXPERIMENT_REGISTRY.csv`
- `STAGE5C_ARCHITECTURE.mmd`
- `STAGE5C_FINAL_REPORT.md`

No source code, dataset, or model checkpoint was modified. Existing Stage 5B changes and unrelated worktree changes were preserved.

## Validation and commands

- Performed read-only checkpoint hash and metadata inspection with `C:\Users\asus\python.exe`: SHA-256 via `hashlib.sha256`, metadata via `torch.load(path, map_location="cpu", weights_only=True)`, and parameter count from the state dictionary. Hash matched the frozen run record.
- Inspected worktree state with `git status --short --branch`.
- No training/evaluation command was run; no archive-inspection command was run.
- No Stage 5C tests were run because changes are documentation/manifest-only.
- Stage 5B's prior 124-passed / 2-warning test result is historical and was not rerun.
- No archive extraction, image/mask decoding, training, prediction, or test-set evaluation was run.

## Blockers and recovery

1. Resolve RENFAST permission in writing and archive exact terms; obtain legal review.
2. Request source-slide, scanner, MPP, patching/resampling, and annotation-protocol records from the data owners.
3. Establish stable de-identified patient and slide identifiers and a true patient-disjoint split.
4. Obtain an eligible, independently governed reference cohort with documented quantitative fibrosis annotations.
5. Only then run the preregistered frozen baseline and reliability-validation protocol. Keep all model changes in separate checkpoint directories and the sealed test untouched until freeze.
