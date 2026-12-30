# RenalFibro-AI v3 — Security, Privacy, Blinding & Provenance Audit

**Date (UTC):** `2026-11-19`

---

## 1. Privacy & De-Identification Controls

- **Pseudonymous Schema (`src/data_model/schema.py`):** All 15 database tables use pseudonymous keys (`case_id`, `sample_id`, `slide_id`, `mol_sample_id`, `annotator_id`).
- **Automated Direct-Identifier Blocking (`assert_no_direct_pii`):** Rejects direct PHI/PII keys (`patient_name`, `mrn`, `dob`, `ssn`, `email`, `phone`, `address`, `aadhaar`, etc.) and regex-detected emails/SSNs across case metadata, tissue sample metadata, bulk RNA-seq metadata, and AnnData `.obs` tables.
- **Zero External Data Egress:** All ingestion, inference, SQLite persistence, and ReportLab PDF generation execute strictly locally with zero network uploads.

## 2. Multi-Pathologist Blinding Integrity (`src/annotation/workflow.py`)

- **Cross-Rater Isolation:** `get_package_for_user()` restricts Rater 1 strictly to Rater 1's package and Rater 2 strictly to Rater 2's package; unauthorized user IDs raise `PermissionError`.
- **Single-User Dual-Arm Prevention:** `submit_rater_package()` blocks the same individual from submitting both Rater 1 and Rater 2 arms.
- **Adjudicator Conflict-of-Interest & Premature-Access Guard:** `get_adjudicator_packages(adjudicator_id)` refuses access while `workflow_state` is `AWAITING_RATERS` or `AWAITING_RATER_2` AND blocks either independent rater from adjudicating their own case.

## 3. Sample Pairing & Anti-Leakage Governance

- **Explicit Pairing Gate (`verify_explicit_sample_pairing`):** Histology and molecular datasets are NEVER paired based on filename similarity; pairing requires identical pseudonymous `case_id` plus identical verified `sample_id` or explicit `pairing_provenance`.
- **Training Permission & Split-Leakage Gates:** Both `FibrosisTrainer` and `CompartmentTrainer` enforce `DatasetRegistry.assert_training_eligible()` and `verify_split_leakage(group_key="patient_id")` prior to fitting.
- **Disabled Multimodal Inference:** `predict_genes_from_histology()` raises `MultimodalPredictionDisabledError` unconditionally.

## 4. Provenance Chain & Honest Immutability Boundary

- `RenalFibroV3Database.append_execution_provenance()` and `ValidationRecordLedger` maintain local SHA-256 hash chains (`prev_hash → record_hash`), verified by tamper-detection unit tests.
- **Honest Security Caveat:** Local SQLite and JSONL hash chains detect accidental or partial tampering locally, but they are **not** cryptographically immutable against an adversary with write access to the host filesystem unless anchored externally (e.g., HSM/KMS digital signatures or write-once external storage).
