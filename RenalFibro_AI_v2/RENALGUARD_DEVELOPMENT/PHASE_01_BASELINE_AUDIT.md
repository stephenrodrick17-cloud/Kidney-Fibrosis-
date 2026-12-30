# RenalGuard Phase 1 — Baseline Implementation Audit

**Date:** 2026-12-09  
**Phase status:** Complete — read-only source and targeted-test inspection  
**Decision:** **CONDITIONAL GO** for an isolated RenalGuard policy prototype; **NO-GO** for patent filing or claims of novelty/clinical validity based on this phase.

## 1. Scope and handling

This phase inspected the active `RenalFibro_AI_v2` implementation, related tests, model configuration, provenance implementations, and existing project audit material. No application source, model checkpoint, validation result, dataset, or test was changed. This report is a local internal development artifact; it has not been committed or published.

The worktree was already substantially modified before this phase. `git status --short` showed 17 modified tracked files and many untracked reports, assets, and project directories. `git diff --stat` showed 845 insertions and 467 deletions across tracked modifications. These changes are treated as pre-existing user work and must be preserved. In particular, do not clean, reset, overwrite, or silently incorporate them. The frozen checkpoint inspected at `stage2A_audit/renfast_baseline_run/checkpoint_best.pt` has SHA-256:

`674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`

No model training, replacement, or checkpoint write was performed.

## 2. Verified current behavior

| Requirement | Verified implementation | Current limitation relevant to RenalGuard |
|---|---|---|
| Frozen-model integrity | `src/fibrosis_segmentation/baseline_loader.py` verifies the configured checkpoint SHA-256 before loading the frozen baseline. | Caller-supplied in-memory models are a separate path and do not have the same baseline checkpoint verification. Any RenalGuard rule must distinguish verified baseline from custom model provenance. |
| Calibration-aware measurement | `src/ingestion/` resolves MPP; `src/measurement/engine.py` only computes physical area when calibration is verified. Scratch mode can retain pixel fractions with scratch provenance. | Calibration is represented in the existing pipeline and measurement payload, but there is no independent decision record for each requested metric. |
| Tissue and compartment denominators | `src/measurement/engine.py` creates distinct whole-image, eligible-tissue, cortex, and interstitium denominator results. Unavailable compartment masks remain unavailable. | Denominator `available` values do not themselves form a complete `REPORTED` / `DOWNGRADED` / `SUPPRESSED` decision contract per metric. |
| Stain eligibility | `src/quality_control/qc_engine.py` applies stain policy; `src/collagen_quantification/quantifier.py` refuses unsupported collagen quantification unless explicitly exploratory. | Existing restrictions are spread across QC and pipeline code rather than represented as reusable, metric-specific evidence requirements. |
| Reliability | `src/uncertainty/reliability.py` exposes run-level `ACCEPTED`, `QUALIFIED`, and `REJECTED` states. In the inspected working tree, acceptance is intentionally disabled absent validation-calibrated policy. | The decision is currently run-level. This does not implement the proposed three RenalGuard output states per individual metric. |
| Suppression | `src/reporting/safety.py` redacts quantitative fibrosis and collagen values for a rejected run; the pipeline also clears the aggregate measurements on rejection. | This is broad suppression: an unreliable fibrosis result can suppress otherwise independent collagen output. This is the clearest functional gap for the proposed measurement-specific behavior. |
| Provenance chain | `src/validation/execution_record.py` implements a hash-linked validation-run ledger; `src/data_model/database.py` implements local SQLite execution-provenance chaining, called from `src/application/v3_orchestrator.py`. | These are not equivalent to externally anchored immutability. The V3 call currently binds case, software/git, checkpoint, and a small execution config; the inspected call does not bind a complete per-metric decision/evidence record into the chain. |
| Existing verification | Unit, integration, and adversarial tests cover global rejection/redaction, missing calibration/compartments, and hash-chain tampering. | Existing tests do not establish clinical validity, calibrated uncertainty, independent patient-level performance, or RenalGuard-specific per-metric independence. |

This is a software behavior audit only. `QUALIFIED` is not a clinical acceptance, and the term `REPORTED` proposed for RenalGuard must not be presented as clinical validation.

## 3. Baseline verification

The active project `pytest` configuration was used with the available system Python. The project `.venv` did not contain `pytest`, so no packages were installed and the alternate existing interpreter was used.

| Command coverage | Result |
|---|---:|
| `test_dataset_registry_reports_uncertainty_molecular.py`, `test_dashboard_redaction_and_presentation.py`, `test_pipeline_and_exports.py` | **14 passed** |
| Ledger tamper/reordering/duplicate and V3 database hash-chain tests | **5 passed, 14 deselected** |
| Frozen checkpoint SHA-256 inspection | Matched configured baseline digest above |

These are software tests, including synthetic fixtures; they are not biological or clinical validation.

## 4. RenalGuard gap statement

The repository already contains many prerequisite components, so RenalGuard must not be described as inventing MPP calibration, U-Net segmentation, optical-density quantification, denominator calculations, uncertainty metrics, or SHA-256/hash chaining by themselves.

The proposed software gap to address is narrower:

> Given a set of independently requested measurements, evaluate the evidence prerequisites for each measurement separately, produce a deterministic `REPORTED`, `DOWNGRADED`, or `SUPPRESSED` decision with reasons and provenance, and prevent failure of one measurement from silently invalidating or legitimizing another.

Examples to test include:

- Missing MPP suppresses physical-area output while allowing an explicitly labelled pixel fraction only when its own conditions pass.
- Missing cortex evidence suppresses cortex metrics without suppressing eligible-tissue metrics.
- Unsupported stain suppresses collagen-associated output while leaving unrelated eligible measurements to their own policy.
- A baseline checkpoint-integrity failure suppresses AI-derived metrics that depend on that checkpoint.
- Reliability failure applies the configured abstention policy to the affected output.

These are requirements for a prototype, not proof of novelty or patentability.

## 5. Proposed phase sequence

### Phase 2 — Isolated policy contract

Create a small, typed RenalGuard package separate from the existing global pipeline gate. Define metric requests, evidence inputs, decision states, structured reasons, and deterministic evaluation. Begin with pure functions and synthetic unit tests. Do not retrain, replace, or alter the frozen model.

### Phase 3 — Adapters and integration

Map existing pipeline outputs into the policy contract without changing legacy behavior by default. Integrate only after the standalone API and compatibility tests pass. Because core files are already modified in the worktree, inspect the current diffs before any edit and prefer new adapter files over overlapping edits.

### Phase 4 — Failure-injection and regression suite

Test independent outcomes for calibration, stain, compartment, checkpoint, reliability, and missing/contradictory evidence. Confirm that redaction and exports cannot leak suppressed metric values, that unrelated metrics remain available where justified, and that baseline checkpoint/hash artifacts remain unchanged.

### Phase 5 — Reproducible software experiment

Use deterministic synthetic cases to verify decision tables and output invariants. Separately design (but do not fabricate results for) patient/slide-level validation of error-versus-coverage, false reporting/suppression rates, robustness across acquisition settings, and repeatability. Do not call synthetic tests biological validation.

### Phase 6 — Prior-art investigation

Perform a documented, source-verified international and Indian search only after the technical mechanism is concrete enough to compare. Treat existing project patent audits as leads, not verified legal conclusions. Record search terms, databases, publication identifiers, dates, family/status checks, and claim-element comparisons. Obtain an Indian patent professional’s review.

### Phase 7 — Disclosure and claim analysis

Only after technical development and the prior-art investigation, prepare a technical architecture/invention disclosure and preliminary claim-by-claim comparison. Drafting a formal Indian specification or claims is deferred until the preceding evidence and professional review.

### Phase 8 — Filing-readiness review

Assess ownership/inventorship, source-data/model rights, public disclosures, technical support, validation evidence, Indian statutory issues, and filing strategy with counsel. No grant or novelty outcome is guaranteed.

## 6. Phase 1 verdict

**CONDITIONAL GO** to Phase 2, limited to a standalone, deterministic, measurement-specific evidence policy and tests. The baseline has useful building blocks and targeted tests pass, but its current run-level rejection/redaction does not satisfy the central RenalGuard requirement.

**NO-GO** for filing, public disclosure, clinical claims, or assertions that the proposed combination is novel. The patentability and prior-art status remain unresolved, and the working tree is already dirty. All existing user modifications and research outputs must be preserved.
