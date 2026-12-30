# VALIDATION RUN PROVENANCE SPECIFICATION
## RenalFibro-AI (v2) Cryptographic Execution Ledger

**Document Version:** 1.0  
**Status:** Specified & Implemented  
**Date:** 2026-11-19  
**System Location:** `src/validation/execution_record.py`  
**Reference Standards:** W3C PROV-O, NIST SP 800-106  

---

## 1. Overview and Immutability Guarantee

To prevent post-hoc metric manipulation, silent parameter shifts, or historical overwrites, `RenalFibro-AI` enforces strict execution provenance:
- **Append-Only Ledger:** Historical validation records cannot be deleted or overwritten.
- **Cryptographic Fingerprint:** Every run calculates a SHA-256 digest over execution parameters, model checkpoint hashes, and emitted metrics.
- **Reproducibility Guarantee:** Any historical validation claim can be precisely reconstructed and audited against code, weights, and input configurations.

---

## 2. Schema: `ValidationExecutionRecord`

| Record Field | Type | Description |
| :--- | :--- | :--- |
| `execution_id` | `str` | Unique execution identifier (UUID or run hash) |
| `timestamp_utc` | `str` | ISO 8601 UTC execution timestamp |
| `software_version` | `str` | Pipeline semantic software version (e.g. `2.0.0`) |
| `git_commit_or_tree` | `str` | Git commit hash or source tree state |
| `model_checkpoint_sha256` | `str` | Cryptographic SHA-256 hash of the frozen model weights |
| `inference_threshold` | `float` | Exact decision threshold applied (`0.5`) |
| `preprocessing_config` | `dict` | Normalization, target MPP, and tile configuration |
| `od_measurement_policy` | `str` | Selected collagen policy (`standard_4_0` or `legacy_2_0`) |
| `annotation_version` | `str` | Version of the reference annotation package |
| `reference_mask_provenance`| `str` | Epistemic provenance tag (`EXPERT_REFERENCE`) |
| `measurement_denominator` | `str` | Tissue denominator evaluated (`eligible_tissue`, `cortex`) |
| `evaluation_metrics` | `dict` | Full dictionary of computed metrics (Dice, IoU, Bias, MAE, LoA) |
| `run_notes` | `str` | Audit commentary and execution environment metadata |
| `record_hash` | `str` | SHA-256 cryptographic digest of the execution record |

---

## 3. Cryptographic Fingerprint Generation

The `record_hash` is computed as:
$$\text{Record Hash} = \text{SHA256}\Big(\text{execution\_id} \parallel \text{timestamp} \parallel \text{checkpoint\_hash} \parallel \text{threshold} \parallel \text{od\_policy} \parallel \text{denominator} \parallel \text{metrics\_json}\Big)$$

Any modification to historical evaluation metrics or model hashes alters this digest and is immediately detected during audit verification.

---

## 4. Verification Evidence

- `test_validation_execution_record_and_ledger` in `tests/unit/test_stage3e_pilot_workflow_and_reliability.py`.
- Verified append-only persistence in JSON Lines (`validation_runs.jsonl`) and standalone JSON run descriptors.
- Verified automatic generation and verification of `record_hash`.
