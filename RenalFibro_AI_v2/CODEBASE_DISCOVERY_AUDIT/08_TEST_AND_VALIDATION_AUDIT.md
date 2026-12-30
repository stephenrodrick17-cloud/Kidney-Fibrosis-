# 08 — Existing Test Suite & Validation Audit

This audit inspects all test suites across `D:\patent\RenalFibro_AI_v2\`, `D:\patent\prototype\`, and `D:\patent\scratch\` strictly via static AST analysis and cross-checking against Stage 4A claims (no expensive test executions launched).

---

## 1. Exact Unique Test Inventory & Collection Architecture

| Suite / Collection Path | Runner | Collected Items | Overlapping Items | Unique Tests | Data Type Tested |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`RenalFibro_AI_v2/tests/`** *(configured in `pyproject.toml` `testpaths = ["tests"]`)* | `pytest` | **70** | 0 *(canonical)* | **70** | 67 synthetic/unit + 3 checkpoint-hash/registry checks |
| — `tests/unit/` (`10` files) | `pytest` | 59 *(incl. 11 parametrized cases)* | 0 | 59 | Unit, coordinate, annotation, security, Stage 4A consistency |
| — `tests/integration/` (`2` files) | `pytest` | 4 | 0 | 4 | End-to-end synthetic pipeline, exports, synthetic WSI benchmark |
| — `tests/regression/` (`2` files) | `pytest` | 7 *(1 baseline parity + 6 WSI shims)* | 0 | 7 | Frozen baseline SHA-256 + 6 synthetic pyramidal WSI tests |
| **`RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py`** | `pytest` | 6 | **6** *(re-exported by `tests/regression/test_wsi_calibration.py`)* | 0 *(duplicate)* | Synthetic pyramidal TIFFs (anisotropic & cross-level) |
| **`D:\patent\prototype\PROTO_TESTS.py`** | `unittest` | **14** | 0 | **14** | Legacy prototype regression (5 real RENFAST tiles + 3 Stage FA Visium parity + refusal guards) |
| **`D:\patent\scratch\SCRATCH_TESTS.py`** | `unittest` | **2** | 0 | **2** | Scratch RGBA warning banner + strict weight immutability |
| **PLATFORM TOTAL** | | **92** *(if root WSI file also invoked)* | **6** | **86 UNIQUE** | **Mostly synthetic QA; 5 real RENFAST parity tiles in legacy suite** |

*Note on `D:\patent\NRM2_KidneyFibro_AI\tests\` (`8` files):* Belongs to an earlier separate prototype folder outside `RenalFibro_AI_v2` and is not part of the `86`-test RenalFibro-AI v2 + legacy suite.

---

## 2. Classification of the 70 `RenalFibro_AI_v2` Pytest Tests by Domain

| Test File | Collected Cases | Category | Synthetic vs. Real | What Is Verified |
| :--- | :---: | :--- | :---: | :--- |
| `tests/integration/test_pipeline_and_exports.py` | 3 | Integration / Export | Synthetic | Full calibrated pipeline, scratch provenance, gated trainer smoke test |
| `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | 1 | Integration / WSI | Synthetic | Synthetic WSI + annotation rasterization + comparison end-to-end |
| `tests/regression/test_legacy_parity_and_baseline_immutability.py` | 1 | Regression / Real Ckpt | **Real Checkpoint** | Frozen `checkpoint_best.pt` SHA-256 & `UNetBaseline` exact architecture parity |
| `tests/regression/test_wsi_calibration.py` *(shim → `WSI_CALIBRATION_TESTS.py`)* | 6 | Regression / WSI | Synthetic Pyramidal TIFF | Resolution hierarchy, no double rescale, strict refusal, tiled coords, anisotropic area, cross-level consistency |
| `tests/unit/test_collagen_od_consistency.py` | 1 | Unit / Collagen | Synthetic | `standard_4_0` OD dynamic range & 16-bin histogram |
| `tests/unit/test_compartments_collagen_measurements.py` | 7 *(4 defs, 4 archs)* | Unit / Measurement | Synthetic | Module B `UNAVAILABLE` gate, Trichrome/Sirius/H&E rules, 4 denominators, 4 untrained arch forward shapes |
| `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | 3 | Unit / Governance / Molecular | Synthetic + **Real `registry.json`** | Registry blocks unresolved local datasets, leakage detection, report extraction, molecular ID mismatch refusal |
| `tests/unit/test_expert_validation_metrics.py` | 5 | Unit / Validation | Synthetic Masks | Perfect/partial/mutual-absence/missing ref metrics + patient-macro aggregation |
| `tests/unit/test_ingestion_qc_and_tiling.py` | 11 *(5 defs, 7 stains)* | Unit / Ingestion / QC | Synthetic | RGBA ingest, anisotropic TIFF rescale, overlap tile stitch, 7-stain matrix, corrupt input refusal |
| `tests/unit/test_pathologist_annotation_io.py` | 3 | Unit / Annotation | Synthetic | Coordinate transforms, Shapely polygon validation, GeoJSON round-trip & rasterization |
| `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | 7 | Unit / Edge Cases | Synthetic | Anisotropic coords, Cartesian metadata, empty/one-sided metrics, missing patient IDs, multi-res alignment, OD policy isolation |
| `tests/unit/test_stage3e_pilot_workflow_and_reliability.py` | 8 | Unit / Pilot Workflow | Synthetic | `WSI_CARTESIAN_IMAGE_V1` roundtrip, blinding lifecycle, inter-rater metrics, manifest PII rejection, validation ledger, dashboard |
| `tests/unit/test_stage3f_adversarial_security.py` | 8 | Security / Adversarial | Synthetic | Cross-rater isolation, unallowlisted metadata rejection, PII in values, ledger tamper detection (modify/delete/reorder/dup/hash), patient-macro bias |
| `tests/unit/test_stage4a_output_consistency.py` | 6 | Unit / Export / Real Ckpt | Synthetic + **Real Checkpoints** | JSON/PDF/CSV consistency, missing MPP gating, rejection propagation, compartment honesty, **4 checkpoint SHA-256s**, no image-only gene inference |

---

## 3. Direct Verification of Stage 4A Claims Against Actual Source Code

Per Part 1 Rule #2 & Part 9, we audited the Stage 4A claims directly against `src/application/pipeline.py` and `src/reporting/exporter.py`:

| Stage 4A Reported Claim | Verified in Actual Source Code? | Discrepancy / Evidence Found |
| :--- | :---: | :--- |
| Standard/preview branch computes dimensionless `%` in `SCRATCH_VISUALIZATION` while blocking `mm²` | **CONFIRMED** | `src/application/pipeline.py:627–662` (`if mode != ValidationMode.REFUSED:`). |
| Tiled WSI branch also updated to `if mode != ValidationMode.REFUSED:` | **FALSE (BUG REMAINS)** | `src/application/pipeline.py:296` STILL reads `if mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}:` — measurements are STILL `None` in tiled `SCRATCH_VISUALIZATION`! |
| CSV exports `reliability_tier` and `rejection_recommended` + fallback row for refused samples | **PARTIAL (BUG IN FALLBACK)** | `exporter.py:311–361` adds the columns, **but lines 355 & 357 reference `ValueProvenance.UNAVAILABLE.value` without importing `ValueProvenance`** (crashes with `NameError` whenever `measurements is None`). |
| PDF renders prominent red alert banner when `rejection_recommended=True` | **FALSE (DRIFT)** | `exporter.py:164–195` renders `Validation Mode` as plain `styles["Normal"]` and `Reliability Tier / Rejection` as a standard black-and-white row inside Table 1 — **no red caution banner exists in `generate_pdf_report()`**. |
| Frozen checkpoints bit-for-bit unmodified | **CONFIRMED** | All 4 SHA-256 hashes verified identical in Part 4. |
| Unique test count is 86 (`70 + 14 + 2`) | **CONFIRMED** | `64` pre-existing + `6` Stage 4A = `70` in `tests/`; `+ 14` legacy + `2` scratch = `86` unique tests. |

---

## 4. Strict Validation Hierarchy Distinction

Passing `86 / 86` automated tests MUST NOT be conflated with biological or clinical proof:

| Validation Level | Current Status in RenalFibro-AI v2 | Concrete Evidence |
| :--- | :---: | :--- |
| **1. Software Engineering Verification** | **Largely Passed** *(with 9 newly identified defects to fix)* | `70` v2 tests + `16` legacy/scratch tests verify schemas, math, security, and SHA-256 parity. |
| **2. Synthetic Data Verification** | **Passed** | `67 / 70` v2 tests run on programmatic geometric phantoms & synthetic DataFrames. |
| **3. Real-Image Technical Feasibility** | **Limited / Exploratory Only** | Demonstrated on `5` RENFAST test tiles (`PROTO_TESTS.py`), `2` uncalibrated user JPEGs (`SCRATCH_VISUALIZATION`), and header inspection of `58` KPMP `.svs` slides. Zero real NDPI/MRXS/SCN/BIF slides tested. |
| **4. Pathologist Agreement** | **NOT ESTABLISHED (`0` Slides)** | `0` completed multi-pathologist consensus annotations exist locally (`0/40` Phase B, `0/20` Phase B2). |
| **5. External Biological Validation** | **NOT ESTABLISHED (`0` Cohorts)** | Zero independent multi-center Masson's Trichrome validation cohorts; prior Stage 1d molecular confirmation **FAILED** (`Spearman = 0.1154`). |
| **6. Clinical / Regulatory Validation** | **NOT ESTABLISHED** | Software is strictly Research Use Only — not FDA-cleared, CE-marked, or validated for diagnosis, prognosis, or treatment decisions. |
