# RenalGuard Phase 2 — Isolated Measurement Policy Prototype

**Date:** 2026-12-09  
**Phase status:** Complete — isolated policy module and focused tests  
**Decision:** **CONDITIONAL GO** for a separately tested adapter phase; **NO-GO** for clinical deployment or patentability conclusions.

## 1. Scope

Implemented a standalone policy that assigns a release state to one already-computed measurement at a time. It does not calculate masks, fibrosis values, collagen values, or physical areas. It does not modify the active V2/V3 pipeline, reports, database schema, checkpoint, datasets, or existing validation outputs.

The implementation was intentionally added as new files because the pre-existing worktree contains unrelated and in-progress modifications. No existing dirty file was overwritten.

## 2. Files added

- `src/renalguard/__init__.py` — exports the public policy types.
- `src/renalguard/policy.py` — typed measurement evidence, checkpoint digest comparison, metric policies, and deterministic decisions.
- `tests/unit/test_renalguard_policy.py` — synthetic policy and failure-injection tests.

## 3. Implemented behavior

Supported candidate measurements:

- Fibrosis percentage and physical area on eligible tissue.
- Fibrosis percentage on cortex and interstitium.
- Collagen-associated percentage and physical area on eligible tissue.

Each individual candidate returns:

- `REPORTED` when mandatory evidence is present and the relevant reliability state is `ACCEPTED` with a caller-supplied validated-policy flag.
- `DOWNGRADED` when hard prerequisites pass but reliability is only `QUALIFIED`/`UNAVAILABLE`, or a validated acceptance policy is not identified.
- `SUPPRESSED` when a required hash, denominator, stain/method, checkpoint, calibration, or reliability prerequisite fails, or the candidate value is invalid.

Suppressed results have `value=None`. A decision for one metric does not mutate or invalidate a decision for another. Fibrosis and collagen reliability are independent evidence fields. Physical area requires valid x/y MPP, verified calibration, and non-empty calibration source and scope; percentage calculations do not require MPP. Percentage and area candidate ranges are checked. The decision record carries a limited evidence summary, including source/checkpoint digests, denominator, stain, calibration scope/source, WSI level/downsample and reliability state.

Every decision is labelled: “Research software release state; not clinical validation.”

## 4. Verification

| Check | Result |
|---|---:|
| New policy tests, including injected missing MPP, missing compartment, unsupported stain, checkpoint mismatch, rejected reliability, invalid hash/denominator/value, and serialization | **14 passed** |
| Prior targeted QC/reliability, presentation/redaction, and pipeline/export regression tests | **14 passed** |
| Combined targeted test run | **28 passed** |
| Pylance syntax check for `policy.py` | No syntax errors |
| Pylance diagnostics for `policy.py` | No diagnostics |

The Pylance-selected environment is `D:\patent\.venv\Scripts\python.exe`, which lacks `pytest`; Pylance also does not currently resolve the test's `src`-layout import under the workspace settings. The tests were run successfully with the existing `C:\Users\asus\python.exe` interpreter; no packages were installed and no editor environment/settings were changed. This is a tooling/configuration limitation, not evidence that the tests fail.

## 5. Boundaries and limitations

1. The module compares expected and observed checkpoint digests; it does not read or hash model files itself. The caller must pass the digest produced by the existing verified model loader.
2. The module consumes `input_hash_verified` as evidence from its caller. It does not independently hash the source image.
3. `reliability_policy_validated` is also caller-supplied. The module does not validate calibration studies, and a `REPORTED` software state is not a scientific or clinical acceptance.
4. The prototype is not yet connected to `run_analysis_pipeline`, the V3 orchestrator, dashboard, report exporters, or SQLite. Thus existing global rejection behavior remains unchanged in active application runs.
5. Evidence records are not yet bound to the existing execution-provenance hash chain. Persistence and chain verification are deferred to integration design.
6. Tests use synthetic values and establish software control flow only. No clinical performance, biological validity, generalization, or patent novelty is claimed.

## 6. Next-phase plan

Phase 3 should add a narrow adapter that maps existing pipeline outputs to `MeasurementEvidence`, evaluates requested metrics independently, and makes the decisions available to the reporting layer without silently changing legacy behavior. Before editing any existing file, inspect its current diff and preserve all user changes. Add integration tests for independent output retention and redaction, plus a regression test that confirms the baseline checkpoint digest is unchanged. Do not write to the existing experimental output directories.

## 7. Phase verdict

**CONDITIONAL GO** to Phase 3, subject to the adapter preserving legacy outputs unless RenalGuard is explicitly enabled and to passing end-to-end failure-injection tests.

**NO-GO** for clinical deployment, public disclosure, patent filing, or asserting novelty. The prototype is not integrated, the reliability-policy evidence is caller-supplied, and no prior-art conclusion has been established.
