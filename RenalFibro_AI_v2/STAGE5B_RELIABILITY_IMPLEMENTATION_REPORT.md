# Stage 5B — Reliability-Controlled Measurement Implementation Report

**Status:** Implemented and regression-tested software changes; scientific and clinical validation remain incomplete.  
**Branch:** `renalfibro-reliability-dev`  
**Scope:** Reliability decisions, withholding rejected measurements, report/database propagation, and regression tests. No training, checkpoint replacement, dataset edits, or clinical validation were performed.

## 1. Executive summary

RenalFibro-AI now distinguishes **ACCEPTED**, **QUALIFIED**, and **REJECTED** measurement decisions in its existing reliability engine and propagates the decision through V2/V3 reports and local ledgers. Rejected fibrosis/collagen quantitative measurements are withheld from exported results while image masks and non-fibrosis QC diagnostics can remain available. V3 retains tissue pixel counts and records that a calculation ran even when its values are not reportable.

**ACCEPTED is intentionally disabled.** No acceptance thresholds have been calibrated on training/validation data and independently verified. An otherwise eligible result is therefore QUALIFIED, not “high confidence” or clinically reliable. Heuristic uncertainty scores are no longer presented as a calibrated composite confidence score. Each reliability component carries its own status, value, and limitation.

The training-scale discrepancy remains unresolved. Inference configuration targets 4.1 µm/px; the baseline training script and recorded run metadata do not establish training MPP; the separate 0.50 µm/px assertion is not supported by those training artifacts. Neither value was changed. The assessment explicitly marks model training scale unavailable and documents why.

The full project test suite passed: **124 passed, 2 warnings**. These are software tests, many based on synthetic fixtures. No independent patient-level accuracy, accepted-measurement coverage/error, clinical validity, WSI memory benchmark, or ablation benefit is claimed.

## 2. Repository and source audit summary

The recursively inventoried repository includes the active V2 application, V3 integration and database, V4 research modules, training/evaluation scripts, model assets, tests, configuration, reports, scratch/prototype code, and image/slide assets. The preceding [patentability and novelty audit](../RENALFIBRO_AI_PATENTABILITY_AND_NOVELTY_AUDIT.md) records the path-level inventory and inspection limitations; the project also has a [codebase inventory](./CODEBASE_DISCOVERY_AUDIT/file_inventory.csv). It counted approximately 30,476 repository files after common generated/dependency exclusions, 250 Python paths, no notebooks, and substantial image/data assets. Binary assets were not all opened or independently provenance-checked.

| Area | Actual role and status |
|---|---|
| `src/application/pipeline.py` | Active V2 orchestration: ingestion/QC, baseline U-Net inference, collagen proxy, denominator measurements, reliability decision and report payload. Supports preview and tiled WSI paths. |
| `src/ingestion/`, `src/preprocessing/` | Image/WSI reading, calibration metadata, pyramid/tile selection, rescaling and masks. Numeric MPP handling is tested synthetically; scanner-wide metadata correctness is not independently validated. |
| `src/fibrosis_segmentation/` | Frozen baseline loading/inference and model/training interfaces. The baseline is not retrained in this work. |
| `src/collagen_quantification/` | Classical chromophore/optical-density area proxy, distinct from U-Net fibrosis segmentation and not a measurement of collagen mass. |
| `src/measurement/` | Pixel fractions, separate denominators and physical area conversion when source MPP is available. Cortex/interstitium availability remains dependent on validated masks/weights. |
| `src/uncertainty/` | TTA/ensemble/entropy summaries and the decision engine. Indicators remain uncalibrated; acceptance policy unavailable. |
| `src/quality_control/` | Stain, tissue, brightness/contrast, calibration and RGB screening. The configured maximum brightness is now also checked. |
| `src/reporting/`, `src/data_model/` | JSON/CSV/PDF, local SQLite and V3 report persistence; V3 schema now stores the measurement decision. |
| `V4_Independent_Research/` | Separate research implementation. Synthetic WSI tiling/reconstruction exists; anatomical candidate models without verified weights are not trained segmenters. Its full-slide reconstruction is not established as bounded-memory. |
| `stage2A_audit/` | RENFAST training/evaluation source and frozen checkpoint. Training inputs are 512×512 crops; artifacts do not record physical MPP for those crops. |

This implementation did not inventory every binary file anew. Dataset rights, patient/slide identity, annotation provenance, scanner generalization and clinical reference quality remain unresolved as described in the linked audit.

## 3. Actual pipeline architecture

```mermaid
flowchart TD
    A[PNG / TIFF / WSI + optional metadata] --> B[Ingestion and MPP/pyramid inspection]
    B --> C[Stain, tissue, image-quality, brightness, RGB-OOD and scale QC]
    C -->|Refused| R[REJECTED / no quantitative measurement]
    C -->|Eligible| D[Frozen U-Net probability and binary mask]
    C -->|Eligible stain| E[Classical collagen-associated colour/OD mask]
    D --> F[Tissue/artefact masks and named denominators]
    E --> F
    F --> G[Entropy, TTA/ensemble, denominator and cross-method indicators]
    G --> H{Decision}
    H -->|REJECTED| I[Withhold fibrosis/collagen quantitative values]
    H -->|QUALIFIED| J[Research-only values with explicit component status and limitations]
    H -->|ACCEPTED| K[Disabled pending calibration and independent verification]
    I --> L[JSON / CSV / PDF / SQLite + available visual diagnostics]
    J --> L
```

In the WSI tiled route, QC and inference stream tiles; measurement aggregation uses tile counts. Full-resolution canvases are optional and bounded by the existing canvas-pixel limit. This change did not replace or benchmark the WSI reconstruction algorithm.

## 4. Reliability mechanism and behavior

For a pixel probability \(p_i\), binary entropy is:

\[
H(p_i)=-p_i\log_2(p_i)-(1-p_i)\log_2(1-p_i), \quad
\bar H=\frac{1}{N}\sum_i H(p_i).
\]

For TTA or ensemble probability maps \(p_{k,i}\), the existing indicators summarize per-pixel standard deviation across transforms/models, its mean, and TTA mask IoU against the identity mask. These values are **indicators, not calibrated error probabilities**. Optional supplied statistics are checked for finite values and valid ranges; malformed maps are not used to construct the heatmap.

Eligible-tissue denominator integrity requires an available denominator \(D>0\) and a fibrosis-positive count \(F\) satisfying \(0\leq F\leq D\). Image eligibility, calibration status, RGB OOD status, component statuses, and cross-method agreement are reported separately.

The decision policy is deliberately conservative:

* **REJECTED:** prediction unavailable/invalid, input refused, low/unsuitable quality, configured RGB OOD flag, non-scratch invalid physical calibration, or inconsistent/empty denominator.
* **QUALIFIED:** not rejected, but no validation-calibrated acceptance policy exists. Scratch pixel fractions retain scratch provenance; physical areas are unavailable when source MPP is unverified.
* **ACCEPTED:** never emitted by this version. Adding it requires a prespecified policy calibrated using training/validation data and independently verified.

Existing entropy/TTA thresholds can add exploratory warnings; they are not promoted to clinical cutoffs. The composite uncertainty score is `null` and marked `NOT_CALIBRATED`. The model-training-scale component is always `UNAVAILABLE`: 4.1 µm/px is an inference target, not proven training metadata, and the 0.50 µm/px assertion is not substantiated by the baseline training artifacts.

### MPP finding

The active baseline inference loader/configuration uses a **4.1 µm/px target**. `stage2A_audit/run_renfast_baseline.py` accepts 512×512 patches; its training path and `renfast_baseline_run/run_metadata.json` do not establish their physical pixel spacing. Existing documentation asserts 0.50 µm/px in another context, but no reviewed training record ties that value to the frozen checkpoint. Consequently, the correct physical training scale cannot be recovered from current evidence. This change preserves existing target configuration, marks the model scale unavailable, and does not claim that the mismatch is resolved.

## 5. Traceability and modified files

### Implementation

* [pipeline.py](./src/application/pipeline.py) — routes reliability assessment through preview and tiled execution; on rejection suppresses quantitative measurements and removes per-tile tissue/fibrosis counts from the exported manifest.
* [reliability.py](./src/uncertainty/reliability.py) and [uncertainty/__init__.py](./src/uncertainty/__init__.py) — adds decision/component types, finite/range validation, structured component results, disabled acceptance policy, explicit unresolved model training scale, and cross-method agreement diagnostics.
* [qc_engine.py](./src/quality_control/qc_engine.py) — checks configured maximum mean brightness.
* [v3_orchestrator.py](./src/application/v3_orchestrator.py) — preserves the measurement decision/components and tissue pixel diagnostics; identifies a completed calculation separately from withheld values; removes the unsupported claim that the model was trained at 4.1 µm/px.
* [exporter.py](./src/reporting/exporter.py) — carries measurement decision and reliability components into PDF/CSV; maintains the legacy SQLite ledger schema with an additive migration.
* [v3_integrated_report.py](./src/reporting/v3_integrated_report.py) — carries component/reason details into V3 PDF/CSV and avoids labeling a completed-but-rejected calculation “NOT_RUN.”
* [database.py](./src/data_model/database.py) — adds `measurement_decision` to V3 inference persistence, migrates existing databases, and advances the schema version to 3.1.0.

### Tests changed or added

* [test_pipeline_and_exports.py](./tests/integration/test_pipeline_and_exports.py) — rejected-value withholding, legacy SQLite migration and component export coverage.
* [test_dataset_registry_reports_uncertainty_molecular.py](./tests/unit/test_dataset_registry_reports_uncertainty_molecular.py) — no-acceptance policy, unresolved model scale, invalid probabilities/TTA inputs.
* [test_ingestion_qc_and_tiling.py](./tests/unit/test_ingestion_qc_and_tiling.py) — over-bright QC warning.
* [test_stage4a_output_consistency.py](./tests/unit/test_stage4a_output_consistency.py) and [test_v3_integrated_platform.py](./tests/unit/test_v3_integrated_platform.py) — expected decision semantics, schema migration and V3 persistence.
* [test_stage_v3f0_audit_corrections.py](./tests/unit/test_stage_v3f0_audit_corrections.py) — retained denominator diagnostics, separate calculation/validation statuses, and withheld rejected values.
* [WSI_CALIBRATION_TESTS.py](./WSI_CALIBRATION_TESTS.py) — calibration regression fixtures explicitly neutralize synthetic-image OOD QC so those tests isolate physical geometry; this does not assert clinical distribution validity.

The report itself is the only new documentation file. Pre-existing unrelated dirty/untracked files—including the `prototype/PROTO_QUANTIFY.py` modification—were preserved and not included in this change.

## 6. Verification and evidence limits

| Verification | Result | What it establishes |
|---|---:|---|
| Full V2 test suite: `C:\Users\asus\python.exe -m pytest -q RenalFibro_AI_v2\tests` | **124 passed, 2 warnings** | Software regression behavior on repository unit/integration/synthetic fixtures. |
| Targeted rejected-output, V3 report and SQLite checks | **4 passed** | Decision/component propagation and withholding across JSON/CSV/PDF/SQLite paths. |
| WSI geometry and V3F0 regression subset | **8 passed** | Synthetic pyramid calibration arithmetic and report semantics. |
| `git diff --check` | Passed | No whitespace errors. |
| Frozen checkpoint SHA-256 | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (unchanged) | The baseline checkpoint was not replaced. |

The two suite warnings are an installed `requests` dependency-version warning and a SciPy sparse-matrix deprecation warning. The tests do **not** show improved segmentation accuracy, calibrated reliability, clinical utility, patient-level generalization, or a favorable error/coverage tradeoff.

No before/after segmentation benchmark, ablation, threshold calibration, clinical/independent cohort evaluation, real-slide runtime/memory profile, or measurement repeatability study was executed. There are insufficient verified patient-level references and no established training-scale evidence to support those claims. The WSI tests are synthetic and the reliability tests verify control flow, not clinical sensitivity/specificity.

## 7. Ablation and validation plan (not executed)

Use patient-level (or slide-level where patient IDs are unavailable) disjoint train/validation/test partitions. Keep the final test partition sealed until all thresholds and policies are fixed. Never treat tiles, crops, repeated filename families, or fields from one patient as independent patients.

| Arm | Added mechanism | Primary comparison |
|---|---|---|
| A | Existing segmentation and quantification | Baseline error and repeatability on reference-annotated slides. |
| B | Image eligibility and verified scale checks | Error and rejection sensitivity by stain, brightness, resolution, and missing metadata. |
| C | Denominator integrity | Invalid/empty denominator detection and denominator agreement against reviewed masks. |
| D | Entropy, TTA/ensemble and perturbation stability | Measurement error versus uncertainty; accepted coverage/error after validation calibration. |
| E | Combined selective reliability policy | Error-versus-coverage, false-accept rate, rejection reasons, and stability across acquisition conditions. |

Predefine the reference fibrosis measurement and annotation protocol. Report Dice/IoU, precision/recall, sensitivity/specificity, boundary metrics, absolute and relative percentage error, repeatability, and calibration metrics where appropriate. For selective reporting, report coverage plus error among accepted/qualified cases and count/describe rejected cases; high rejection alone is not success. Stress-test brightness/contrast, stain, MPP, missing/inconsistent metadata, tile boundaries, and source scanner/site. An independent cohort is required before generalization or clinical claims.

## 8. Reproduction commands and operational limits

From `D:\patent\RenalFibro_AI_v2`:

```powershell
C:\Users\asus\python.exe -m pytest -q tests
C:\Users\asus\python.exe scripts\run_smoke_demo.py
```

The smoke demo creates synthetic reports/artifacts under `outputs`; it is not a clinical evaluation.

The baseline script supports `--mode smoke`, `train`, `evaluate`, `evaluate-all`, and `predict`:

```powershell
C:\Users\asus\python.exe D:\patent\stage2A_audit\run_renfast_baseline.py --mode smoke
C:\Users\asus\python.exe D:\patent\stage2A_audit\run_renfast_baseline.py --mode predict --image D:\authorized_data\patch_512.png --prediction D:\new_outputs\mask.png --output-dir D:\patent\stage2A_audit\renfast_baseline_run
```

`predict` requires a 512×512 patch and a verified checkpoint/run-metadata pair in `--output-dir`; it writes the prediction and sidecar JSON only to the chosen new output path. Training was **not run**. If training is later authorized, use an empty, new output directory and the verified authorized archive so the frozen checkpoint cannot be overwritten:

```powershell
C:\Users\asus\python.exe D:\patent\stage2A_audit\run_renfast_baseline.py --mode train --archive D:\authorized_data\renfast.zip --output-dir D:\patent\stage2A_audit\renfast_reproduction_new
```

The current V3-F1 evaluation script contains hard-coded cohort paths and user-upload references; it was not run and should not be treated as an independently reproducible evaluation command until replaced with an authorized, versioned manifest and reference annotations. The baseline's existing internal metrics are not a substitute for that study.

## 9. Limitations, risks and next steps

1. Establish training-image physical MPP and preprocessing from original source metadata/checkpoint provenance; until then do not describe the model as trained at either 4.1 or 0.50 µm/px.
2. Obtain data/model reuse permissions and verify patient/slide identities, annotation provenance and a patient-level split.
3. Prespecify reliability thresholds on training/validation data, then evaluate once on an independent, sealed test cohort. Do not enable ACCEPTED before this.
4. Confirm whether physical fibrosis areas should remain reportable as QUALIFIED while model training scale is unresolved; current output makes the limitation explicit but does not establish biological measurement validity.
5. Profile memory and processing time on authorized representative WSIs; the current tests do not establish a clinical-scale resource bound.
6. Validate stain-specific collagen-area proxies against a defined reference; do not describe them as collagen mass or as a second AI model.
7. Keep cortex/interstitium and other anatomical results unavailable until appropriate weights/reference annotations and validation exist.

**Overall engineering recommendation:** The software is more explicit and safer about uncertain/rejected outputs, but the *measurement policy is not scientifically validated*. Continue development and data/scale verification before presenting accepted measurements, clinical performance, patentable technical effect, or clinical deployment claims.
