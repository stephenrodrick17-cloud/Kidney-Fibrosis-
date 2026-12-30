# RenalFibro-AI v3 — Integrated 8-Section Research Report Specification (Feature D)

**Core Modules:** [`src/application/v3_orchestrator.py`](file:///D:/patent/RenalFibro_AI_v2/src/application/v3_orchestrator.py), [`src/reporting/v3_integrated_report.py`](file:///D:/patent/RenalFibro_AI_v2/src/reporting/v3_integrated_report.py)

---

## 1. Canonical 8-Section Structure

Every RenalFibro-AI v3 report contains all 8 sections regardless of which modalities were supplied (missing modalities are explicitly reported as `UNAVAILABLE`, never silently dropped or replaced by `0`):

1. **Section 1 — Case & Image Metadata:** Pseudonymous `case_id`, `study_id`, `slide_id`, image format, scanner, stain & compatibility, pixel spacing, calibration source/status/uncertainty, QC score, tissue fraction, RGB OOD status, input SHA-256.
2. **Section 2 — Fibrosis Quantification:** Validation mode, positive pixels, whole-image %, eligible-tissue %, physical areas ($\mu\text{m}^2$, $\text{mm}^2$, $\pm$ uncertainty), separate denominators, model checkpoint & SHA-256, threshold, streaming flag.
3. **Section 3 — Collagen-Associated Staining:** Stain method, Ruifrok-Johnston OD quantification method, collagen-stained % of eligible tissue, physical area ($\mu\text{m}^2$, $\text{mm}^2$), reliability status, and explicit non-mass disclaimer.
4. **Section 4 — Renal Compartment Analysis:** Cortex, interstitium, medulla, glomeruli, tubules, vessels, and compartment-specific fibrosis; explicitly `UNAVAILABLE` unless verified reference annotations or validated Stage V3-F weights exist.
5. **Section 5 — Molecular Profile:** Assay type, expression scale, normalization, QC status, gene mapping summary, batch diagnostics, configurable 8-gene candidate panel (`MEASURED`), differential expression with BH-FDR, spatial transcriptomics summaries, and explicit `BLOCKED/DISABLED` status for image-to-gene prediction.
6. **Section 6 — Histology–Molecular Associations:** Correlation coefficients (`r`, `rho`), 95% CIs, exact p-values, BH-FDR q-values, `n_observations`, `n_patients`, aggregation level (`patient_macro` / `spatial_spot_blocked`), shuffle null mean, and explicit non-causality limitations.
7. **Section 7 — Reliability & Provenance:** Software version, Git commit, report ID, UTC timestamp, execution mode, model name & checkpoint SHA-256, calibration source, histology & molecular data sources, annotation source, reliability tier, rejection recommendation & reasons, and local SQLite provenance hash-chain link.
8. **Section 8 — Scientific Limitations & 4-State Readiness Table:** Research-use disclaimer, full `ValueProvenance` legend (`MEASURED`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `REFERENCE_ANNOTATION`, `STATISTICALLY_ASSOCIATED`, `AI_PREDICTED_MOLECULAR_EXPERIMENTAL`, `SCRATCH_UNCALIBRATED`, `UNAVAILABLE`), four-state capability table, and explicit non-claims.

## 2. Synchronized Export Formats

| Format | Output File | Consistency Guarantee |
| :--- | :--- | :--- |
| **JSON** | `v3_integrated_report.json` | Canonical 8-section machine-readable source of truth |
| **CSV** | `v3_integrated_summary.csv` | Flat unified table across Sections 2–6; exact numeric & provenance match to JSON; unavailable values written as `"UNAVAILABLE"` (never `0`) |
| **PDF** | `v3_integrated_report.pdf` | ReportLab A4 structured 8-section document with prominent red caution/rejection banner when `rejection_recommended=True`, embedded histology summary panel PNG when present, and explicit provenance labels |
| **SQLite** | `outputs/renalfibro_v3.db` | Synchronized row in `integrated_reports` linked to `cases`, `model_inferences`, `molecular_samples`, and `execution_provenance` |
