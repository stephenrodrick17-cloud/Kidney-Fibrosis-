# Stage V3-F0 — Regression & Full Suite Verification Results

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Execution Date (UTC):** `2026-11-19`  
**Python Environment:** `C:\Users\asus\python.exe` (Python `3.13.1`, pytest `9.0.2`, PyTorch `2.7.1+cu118`)  
**New Regression Suite:** [`tests/unit/test_stage_v3f0_audit_corrections.py`](file:///D:/patent/RenalFibro_AI_v2/tests/unit/test_stage_v3f0_audit_corrections.py)

---

## 1. Exact Test Execution Matrix

| Test Suite | Command Executed | Attempted | Passed | Failed | Skipped | Runtime |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Full `RenalFibro_AI_v2/tests/` Suite** *(includes Stage V3-F0, V3, Stage 5A, Stage 4A, Stage 3A–3F, WSI calibration)* | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\ -q` | 109 | **109** | 0 | 0 | 75.36 s |
| **Legacy Prototype Suite** | `C:\Users\asus\python.exe D:\patent\prototype\PROTO_TESTS.py` | 14 | **14** | 0 | 0 | 9.32 s |
| **Scratch Visualization Suite** | `C:\Users\asus\python.exe D:\patent\scratch\SCRATCH_TESTS.py` | 2 | **2** | 0 | 0 | 2.32 s |
| **TOTAL UNIQUE TESTS** | — | **125** | **125** | **0** | **0** | — |

### Breakdown of the `109` Tests in `RenalFibro_AI_v2/tests/`
- Pre-Stage-5A core/unit/integration/regression tests (including `6` WSI calibration tests): `70`
- Stage 5A stabilisation & controlled calibration tests: `26`
- Stage V3 integrated platform tests (`V3-A`–`V3-D`): `10`
- **New Stage V3-F0 audit regression tests:** `3` (`tests/unit/test_stage_v3f0_audit_corrections.py`):
  1. `test_v3f0_tissue_fraction_reconciliation_and_denominator_consistency` — **PASSED**
  2. `test_v3f0_disagreement_reporting_and_rejected_run_provenance_semantics` — **PASSED**
  3. `test_v3f0_pdf_table_wrapping_no_raw_str_overflow_and_json_csv_pdf_parity` — **PASSED**

### Non-Blocking Warnings Observed
- `scipy.io.mmread` future SciPy `1.20` deprecation warning (`spmatrix` → `sparray`) in `src/molecular_integration/ingestion.py:310`.
- `requests` `urllib3`/`chardet` environment warning during `monai` import.

---

## 2. Visual PDF Verification & Preservation Verification

- **Visual Inspection of All 3 Pages (`outputs/v3_sample_7e638a91_rev2/v3_integrated_report.pdf`):** Confirmed zero text overlap, zero margin clipping, zero missing/`.notdef` glyphs, clean section grouping, complete Section 2 on Page 1, Sections 3–7 on Page 2, and Section 8 + all 5 scientific non-claims on Page 3.
- **Frozen Checkpoints & Baseline Scripts:** `8 / 8` SHA-256 bit-for-bit identical (documented in [`STAGE_V3F0_ARTIFACT_HASHES.txt`](file:///D:/patent/RenalFibro_AI_v2/STAGE_V3F0_ARTIFACT_HASHES.txt)).
- **Original Input Image & Original Run Artifacts:** Preserved untouched; local SQLite hash chain valid (`chain_length = 3`).
