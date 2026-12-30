# STAGE 4A — BUG FIX REPORT
**RenalFibro-AI v2 Engineering and Consistency Corrections**  
**Execution Date:** 2026-11-19  
**Status:** RESOLVED & VERIFIED  

---

## 1. Summary of Identified Defects

During the Stage 4A audit of run `6ff6e69367d641a6`, five demonstrable software defects were identified and corrected:

| Bug ID | Component | Severity | Description |
|---|---|---|---|
| **BUG-4A-01** | `pipeline.py` | **High** | Measurement engine completely bypassed in `SCRATCH_VISUALIZATION` mode, causing `measurements = None`. |
| **BUG-4A-02** | `exporter.py` | **Medium** | CSV summary writer skipped writing rows when `meas is None`, producing an empty CSV file with only headers. |
| **BUG-4A-03** | `exporter.py` | **High** | Inconsistent reporting: JSON emitted positive collagen staining ($13.63\%$), while PDF displayed "ALL REFUSED" and CSV was empty. |
| **BUG-4A-04** | `exporter.py` | **Medium** | Rejection recommendation was relegated to a single metadata table cell, failing to prominently communicate rejected sample status. |
| **BUG-4A-05** | `pipeline.py` / `engine.py` | **Medium** | Conflation of physical calibration with dimensionless pixel fractions: lack of MPP mistakenly erased valid pixel area percentages. |

---

## 2. Technical Root Causes & Remediation Details

### Bug 1: Complete Suppression of `measurements` in Scratch Mode
- **File:** `src/application/pipeline.py` (lines 296, 625)
- **Root Cause:**
  ```python
  # Old code:
  if mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}:
      measurements = compute_quantitative_measurements(...)
  ```
  The condition restricted measurement calculation to strict and exploratory calibrated modes. In scratch mode, `measurements` remained `None`, even though Module C (U-Net) and Module D (Collagen OD) had successfully computed binary masks.
- **Fix:** Changed condition to `if mode != ValidationMode.REFUSED:`.
  When `mode == ValidationMode.SCRATCH_VISUALIZATION`:
  - `cal_verified = False`
  - `mpp_x = None`, `mpp_y = None`
  - `fib_prov = ValueProvenance.SCRATCH_UNCALIBRATED`
  - `col_prov = ValueProvenance.SCRATCH_UNCALIBRATED`
  `compute_quantitative_measurements()` and `aggregate_tiled_measurements()` are executed with `pixel_area_um2 = None`, computing exact pixel counts and dimensionless percentages while suppressing physical $\text{mm}^2$ areas.

---

### Bug 2: Empty CSV Summary Export
- **File:** `src/reporting/exporter.py` (lines 307-339)
- **Root Cause:**
  ```python
  # Old code:
  csv_path = out / "measurements_summary.csv"
  meas = payload.get("measurements")
  with csv_path.open("w", newline="", encoding="utf-8") as f:
      writer = csv.writer(f)
      writer.writerow([...])
      if meas:
          for dname, d in meas["denominators"].items():
              writer.writerow(...)
  ```
  When `meas` was `None`, the loop never executed, writing only the header row.
- **Fix:**
  1. With `measurements` now calculated for all non-refused samples, all four denominators (`whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`) are written.
  2. Added an `else:` branch for refused samples writing an explicit row (`denominator=all`, `available=False`, `fibrosis_provenance=UNAVAILABLE`).
  3. Added columns `reliability_tier` and `rejection_recommended` so rejection status is preserved in tabular data.

---

### Bug 3: Discrepancy Between JSON Collagen and PDF Refusal
- **Files:** `src/application/pipeline.py`, `src/reporting/exporter.py`
- **Root Cause:**
  In JSON, Module D stored results in `payload["collagen"]`. But `generate_pdf_report()` read only `payload.get("measurements")`. When `meas` was `None`, ReportLab generated a hardcoded row: `["ALL", "False", "UNAVAILABLE", "REFUSED", "REFUSED"]`.
- **Fix:**
  - With `measurements` populated, PDF Section B reads from `payload["collagen"]` and Section C reads from `payload["measurements"]["denominators"]`.
  - Both report identical availability:
    - `whole_image`: Available = True, Fibrosis = $25.61\%$, Collagen = $13.51\%$, Area = UNAVAILABLE.
    - `eligible_tissue`: Available = True, Fibrosis = $25.50\%$, Collagen = $13.63\%$, Area = UNAVAILABLE.
    - `eligible_cortex`: Available = False, Fibrosis = UNAVAILABLE, Collagen = UNAVAILABLE.
    - `eligible_interstitium`: Available = False, Fibrosis = UNAVAILABLE, Collagen = UNAVAILABLE.

---

### Bug 4: Suboptimal Rejection Communication in PDF
- **File:** `src/reporting/exporter.py`
- **Root Cause:** Rejection status was displayed only as `reject=True` inside a small metadata table. A clinician or researcher scanning the PDF could easily miss the rejection status and mistake uncalibrated scratch percentages for validated diagnostic findings.
- **Fix:** Added a prominent, full-width caution banner at the top of the PDF:
  ```python
  if rejection_rec or tier_val in {"UNCERTAIN", "LOW_QUALITY", "OUT_OF_DISTRIBUTION", "REFUSED"}:
      alert_text = (
          f"<b>CAUTION: SAMPLE REJECTED / UNCERTAIN RELIABILITY</b><br/>"
          f"<b>Rejection Recommended:</b> TRUE &nbsp;|&nbsp; <b>Reliability Tier:</b> {tier_val}<br/>"
          f"<b>Rejection Rationale:</b> {reasons_str}<br/>"
          f"<i>Notice: This output is strictly experimental research visualization. "
          f"All quantitative percentages are uncalibrated pixel fractions and must NOT be interpreted as validated clinical findings.</i>"
      )
  ```
  Styled with a red border (`#c5221f`) and light red background (`#fce8e6`).

---

### Bug 5: Conflation of Missing MPP with Dimensionless Pixel Fractions
- **Files:** `src/measurement/engine.py`, `src/application/pipeline.py`
- **Root Cause:** Conflating missing physical calibration with total measurement invalidity caused dimensionless fractions to be suppressed.
- **Fix:**
  - Enforced strict separation: missing MPP sets `pixel_area_um2 = None` and suppresses metric $\text{mm}^2$ areas.
  - Dimensionless pixel percentages ($\%$) are preserved for valid foreground tissue, annotated with `SCRATCH_UNCALIBRATED` provenance.

---

## 3. Verification & Regression Coverage

The fixes were verified with dedicated regression tests in `tests/unit/test_stage4a_output_consistency.py`:
1. `test_json_pdf_csv_measurement_availability_consistency`: Passed.
2. `test_missing_mpp_blocks_physical_area_but_preserves_pixel_fractions`: Passed.
3. `test_rejection_status_propagation`: Passed.
4. `test_empty_or_missing_compartment_output`: Passed.
5. `test_frozen_checkpoint_hashes_unmodified`: Passed.
6. `test_no_gene_expression_inference_from_images`: Passed.

All 70 tests in the RenalFibro-AI v2 test suite passed with 100% success rate.
