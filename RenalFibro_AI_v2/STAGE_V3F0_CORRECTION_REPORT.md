# Stage V3-F0 — Correction & Revision Report

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Original Preserved Report ID:** `v3rep_e3919460f4334c` (`outputs/v3_sample_7e638a91/`, untouched)  
**New Corrected Report ID:** `v3rep_791507eff4e740` (`outputs/v3_sample_7e638a91_rev2/`, `report_version = 3.0.1-v3f0`, `revision_of = v3rep_e3919460f4334c`)  
**Completion Date (UTC):** `2026-11-19`

---

## 1. Summary of Implemented Corrections

### Correction 1 — Exact Tissue Fraction Reconciliation (`src/application/v3_orchestrator.py`)
- Computed and exposed exact pixel counts and fractions in `section_1_case_and_image_metadata`:
  - `whole_image_pixels = 318,318`
  - `foreground_tissue_pixels = 289,832` (`foreground_tissue_fraction = 0.910511`)
  - `artefact_excluded_pixels = 1,019` (`artefact_excluded_fraction = 0.003201`)
  - `eligible_tissue_pixels = 288,813` (`eligible_tissue_fraction = 0.907310`)
  - Explicit `tissue_fraction_definition` documenting `foreground_mask` vs. `tissue_eligible_mask = foreground_mask & ~artefact_mask`.
- Preserved legacy `tissue_fraction` (`0.9105` from QC) for backward compatibility while displaying all three reconciled values cleanly across JSON, CSV, and PDF.

### Correction 2 — Explicit AI-vs-Classical Collagen Disagreement Block (`src/application/v3_orchestrator.py`, `src/reporting/v3_integrated_report.py`)
- Preserved BOTH independent estimates untouched (`57.272%` AI vs. `30.929%` classical on `eligible_tissue`; `52.233%` AI vs. `28.0622%` classical on `whole_image`).
- Added structured `ai_vs_collagen_disagreement` reporting `disagreement_pp = 26.34`, `dice = 0.6258`, `iou = 0.4553`, `fibrosis_only_fraction_of_tissue = 29.68%`, `collagen_only_fraction_of_tissue = 3.33%`, `ai_outside_eligible_pixels = 858`, `collagen_outside_eligible_pixels = 0`, `disagreement_flagged = True`, and a plain-language technical explanation across JSON, CSV, and PDF.
- Preserved `OUT_OF_DISTRIBUTION` reliability tier and `rejection_recommended = True`.

### Correction 3 — Strict Separation of Calculation Status vs. Validation & Reliability Status (`src/application/v3_orchestrator.py`, `src/reporting/v3_integrated_report.py`)
- Replaced ambiguous `"reliability_status": "COMPLETED"` with three distinct fields in Sections 2 and 3 (and CSV):
  - `calculation_status = "COMPLETED"` (numerical computation ran without error)
  - `validation_status = "UNVALIDATED_REJECTED"` (overall run rejected; never presented as validated)
  - `reliability_status = "REJECTED_OUT_OF_DISTRIBUTION"` (explicitly propagates run-level rejection)
- Preserved `SCRATCH_UNCALIBRATED` provenance on all uncalibrated pixel fractions and `UNAVAILABLE` on physical areas ($\mu\text{m}^2$, $\text{mm}^2$) and compartment denominators.

### Correction 4 — PDF Wrapping, Padding, Page Breaks & Visual Verification (`src/reporting/v3_integrated_report.py`)
- Refactored `_styled_table()` to wrap every header and body cell inside styled ReportLab `Paragraph` flowables (`fontSize=7.3–7.4`, `leading=9.2–9.4`, `splitLongWords=1`), using built-in Type-1 Helvetica-safe ASCII wrapping (no unsupported Unicode `.notdef` boxes), `repeatRows=1`, alternating subtle row shading, generous cell padding, exact `178 mm` A4 printable column widths, and `KeepTogether` section blocks.
- Visually inspected **all 3 pages** of [`outputs/v3_sample_7e638a91_rev2/v3_integrated_report.pdf`](file:///D:/patent/RenalFibro_AI_v2/outputs/v3_sample_7e638a91_rev2/v3_integrated_report.pdf):
  - **Page 1:** Title, revision metadata, red rejection banner, Section 1 (reconciled tissue fractions), 4-panel visual summary, and complete Section 2 table (zero orphaned rows).
  - **Page 2:** Complete Section 3 (separated statuses + AI-vs-classical alignment & explanation), Section 4, Section 5, Section 6, and Section 7 (full checkpoint path + SHA-256 wrapped cleanly inside margins).
  - **Page 3:** Complete Section 8 capability readiness table + all 5 explicit scientific limitations (zero text overlap, zero clipping, zero missing glyphs).

### Correction 5 — Preservation & Provenance Chain Verification
- Original directory [`outputs/v3_sample_7e638a91/`](file:///D:/patent/RenalFibro_AI_v2/outputs/v3_sample_7e638a91/) and original SQLite record `v3rep_e3919460f4334c` remain untouched.
- Unified SQLite database `outputs/renalfibro_v3.db` hash chain verified intact (`db_chain_valid = True`, `db_chain_length = 3`).
- All 8 frozen checkpoints and baseline scripts verified bit-for-bit identical (`SHA-256`).
