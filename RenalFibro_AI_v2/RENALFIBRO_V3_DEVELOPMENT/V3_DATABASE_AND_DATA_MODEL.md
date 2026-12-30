# RenalFibro-AI v3 — Unified Database & Relational Data Model

**Core Modules:** [`src/data_model/schema.py`](file:///D:/patent/RenalFibro_AI_v2/src/data_model/schema.py), [`src/data_model/database.py`](file:///D:/patent/RenalFibro_AI_v2/src/data_model/database.py)  
**Default Database Path:** `D:\patent\RenalFibro_AI_v2\outputs\renalfibro_v3.db` *(separate from legacy v2 `renal_fibro_ledger.db` to preserve backward compatibility)*

---

## 1. Unified 15-Table Relational Schema (`PRAGMA foreign_keys = ON`)

| # | Table Name | Primary Key | Foreign Keys | Purpose |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `cases` | `case_id` | — | Pseudonymous patient/case registry (`study_id`, `cohort_label`) |
| 2 | `tissue_samples` | `sample_id` | `case_id → cases` | Explicit tissue sample provenance (`modality_scope`, `pairing_provenance`, `linked_sample_id`) |
| 3 | `slides` | `slide_id` | `sample_id → tissue_samples`, `case_id → cases` | Histology slide metadata (`stain`, `scanner`, `magnification`) |
| 4 | `images` | `image_id` | `slide_id → slides` | Digitial image / WSI metadata (`input_sha256`, `image_format`, dimensions, `is_wsi`, `pyramid_levels`) |
| 5 | `wsi_tiles` | `tile_id` | `image_id → images` | Per-tile coordinates, level MPP, and tile pixel counts |
| 6 | `calibration_records` | `calibration_id` | `image_id → images` | Native & analysed MPP-x/y, source, verification flag, uncertainty, invalid reason |
| 7 | `annotations` | `annotation_id` | `slide_id → slides`, `image_id → images` | Pathologist annotation provenance (`annotator_id`, `rater_arm`, `annotation_class`, `review_status`, `package_sha256`) |
| 8 | `model_inferences` | `inference_id` | `image_id → images` | Model name, checkpoint SHA-256, threshold, mode, streaming flag, QC score, reliability tier, rejection flags |
| 9 | `physical_measurements` | `measurement_id` | `inference_id → model_inferences` | Per-denominator pixels, $\mu\text{m}^2$, $\text{mm}^2$, uncertainty, fibrosis %, collagen %, explicit `ValueProvenance` |
| 10 | `molecular_samples` | `mol_sample_id` | `sample_id → tissue_samples`, `case_id → cases` | Measured assay metadata (`assay_type`, `expression_scale`, `normalization_method`, `qc_status`, `input_sha256`) |
| 11 | `gene_expressions` | `expr_id` | `mol_sample_id → molecular_samples` | Gene ID/symbol, measured expression value, scale, DE log2FC/p/BH-FDR q, direction, provenance |
| 12 | `spatial_spots` | `spot_id` | `mol_sample_id → molecular_samples` | Spot barcode, `(x_coord, y_coord)`, `in_tissue`, `anatomical_region`, `local_fibrosis_pct`, `total_counts` |
| 13 | `histology_molecular_associations` | `assoc_id` | `case_id`, `inference_id`, `mol_sample_id` | Correlation method, statistic, p-value, BH-FDR q, 95% CI, `n_observations`, `n_patients`, shuffle null mean |
| 14 | `integrated_reports` | `report_id` | `case_id`, `inference_id`, `mol_sample_id` | Unified report index linking execution mode, modalities present, and exported PDF/JSON/CSV paths |
| 15 | `execution_provenance` | `exec_id` | `case_id → cases` | Local SHA-256 hash-chained audit trail (`prev_hash` → `record_hash`) verified by `verify_provenance_chain()` |

## 2. Privacy & Cross-Modal Pairing Invariants

- **Zero Direct PHI/PII:** `assert_no_direct_pii()` blocks 19 forbidden direct identifier keys (`patient_name`, `mrn`, `dob`, `ssn`, `email`, `phone`, `address`, etc.) plus email/SSN regex patterns.
- **Zero Filename-Based Sample Matching:** `verify_explicit_sample_pairing()` requires identical pseudonymous `case_id` AND either identical verified `sample_id` or explicit documented `pairing_provenance`.
- **Tamper Evidence Caveat:** `verify_provenance_chain()` detects local edits/deletions to `execution_provenance`; external cryptographic immutability requires off-host signing or WORM backup.
