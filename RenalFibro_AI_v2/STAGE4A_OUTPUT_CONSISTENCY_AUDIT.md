# STAGE 4A — OUTPUT CONSISTENCY AND SAMPLE VALIDATION AUDIT
**RenalFibro-AI v2 Platform Audit**  
**Audit Date:** 2026-11-19  
**Status:** COMPLETE — HARDENED & VERIFIED  

---

## 1. Executive Summary & Audit Mandate

Following the real-biopsy image evaluation in Stage 3F, an adversarial output consistency audit was conducted on the generated reports. The primary objective was to investigate, diagnose, and correct discrepancies between JSON manifests, PDF documents, CSV measurement tables, and visual panels, while maintaining complete immutability of frozen neural network checkpoints.

### Key Governance Guarantees
- **Zero Retraining or Model Modifications:** Checkpoints (`checkpoint_best.pt`, `PHASEC_UNET_seed_*.pt`, `frozen_model_state.pt`) and the $0.50$ probability threshold remain bit-for-bit unchanged.
- **Original Run Preservation:** The historical run `6ff6e69367d641a6` is preserved as an immutable audit record with documented provenance and checksums.
- **Scientific Availability Parity:** JSON, PDF, and CSV now share identical measurement availability logic, provenance annotations, and denominator breakdowns.
- **Strict Distinction:** Missing optical pixel spacing ($\mu\text{m/px}$) blocks metric physical area ($\text{mm}^2$), but dimensionless pixel area fractions ($\%$) are preserved with explicit `SCRATCH_UNCALIBRATED` provenance.

---

## 2. Forensic Audit of Original Run (`6ff6e69367d641a6`)

### 2.1 Artifact Inspection Summary

| Output File | Original State / Observation | Defect / Inconsistency |
|---|---|---|
| `analysis_report.json` | `"collagen"` object reported `stained_area_fraction_eligible_tissue = 0.136345` ($13.63\%$) and `classical_area_fraction_eligible_tissue = 0.250147` ($25.01\%$). However, `"measurements"` was `null`. | **Inconsistency:** Module D results existed in JSON, but multi-denominator measurements were suppressed entirely. |
| `analysis_report.pdf` | Sections E & F table printed: `["ALL", "False", "UNAVAILABLE", "REFUSED", "REFUSED"]`. | **Inconsistency:** Stated that all measurements were refused, conflicting directly with the positive collagen fraction reported in JSON. |
| `measurements_summary.csv` | File contained only the header row (`run_id,mode,denominator,available,pixels,area_mm2,fibrosis_pct,...`) with zero data rows. | **Defect:** Measurement rows were completely skipped during export. |
| `analysis_ledger.db` | Run metadata was recorded in `analysis_runs`, but `denominator_measurements` table had 0 rows. | **Defect:** SQLite provenance ledger lacked denominator records. |
| `summary_panel.png` | 4-panel contact sheet rendered with permanent top banner: `RESEARCH VISUALIZATION ONLY - UNCALIBRATED SCRATCH - NOT VALIDATED`. | **Verified:** Spatial alignment between raw input, U-Net mask, collagen mask, and entropy map was exact ($596 \times 448$ px). |

### 2.2 Root Cause Analysis

In `src/application/pipeline.py`:
```python
# Legacy code:
if mode in {ValidationMode.STRICT, ValidationMode.EXPLORATORY}:
    measurements = compute_quantitative_measurements(...)
```
When an uncalibrated optical image was ingested in `ValidationMode.SCRATCH_VISUALIZATION`:
1. `pipeline.py` bypassed `compute_quantitative_measurements()`, leaving `measurements = None`.
2. As a consequence, `payload["measurements"]` was serialized as `null` in the JSON.
3. In `src/reporting/exporter.py`, `generate_pdf_report()` inspected `payload.get("measurements")`. Finding `None`, it fell back to a hardcoded placeholder: `["ALL", "False", "UNAVAILABLE", "REFUSED", "REFUSED"]`.
4. In `export_analysis_outputs()`, the CSV export loop `if meas:` was skipped entirely, writing only the CSV header.
5. In `ProvenanceLedger.record_run()`, `if meas:` was skipped, writing zero rows to `denominator_measurements`.
6. Meanwhile, Module D had executed collagen deconvolution and stored its summary under `payload["collagen"]`.
7. This produced the irreconcilable discrepancy: JSON reported a $13.63\%$ collagen staining fraction, while PDF reported "REFUSED", and CSV was empty.

---

## 3. Dimensional Analysis & Scientific Correction

### 3.1 Pixel-Area Fraction vs. Physical Metric Area

A fundamental principle of computational pathology is the mathematical separation between **dimensionless pixel fractions** and **calibrated physical areas**:

1. **Dimensionless Pixel Fraction:**
   $$\text{Fraction}_{\text{pixels}} = \frac{\sum_{(x,y) \in D} M(x,y)}{\sum_{(x,y) \in D} 1} \times 100\%$$
   where $D$ is the denominator mask (e.g. viable tissue) and $M(x,y) \in \{0, 1\}$ is the positive binary segmentation mask. This calculation relies purely on pixel topology and array geometry. It is fully computable on any digitized RGB field regardless of microscope magnification.
2. **Physical Metric Area:**
   $$\text{Area}_{\text{physical}} = \left( \sum_{(x,y) \in D} 1 \right) \times \frac{\text{MPP}_x \times \text{MPP}_y}{10^6} \quad [\text{mm}^2]$$
   This calculation strictly requires certified physical microscope pixel calibration ($\mu\text{m/px}$).

### 3.2 Implemented Engineering Correction
- In `src/application/pipeline.py`, `compute_quantitative_measurements()` and `aggregate_tiled_measurements()` are now invoked for all non-refused modes (including `SCRATCH_VISUALIZATION`).
- When optical pixel spacing is missing or unverified:
  - `mpp_x = None`, `mpp_y = None`, `calibration_verified = False`.
  - Metric physical areas (`denominator_area_mm2`, `fibrosis_area_mm2`, `collagen_area_mm2`) are strictly evaluated as `None` / `UNAVAILABLE`.
  - Dimensionless pixel percentages are preserved with explicit `ValueProvenance.SCRATCH_UNCALIBRATED`.
  - Available denominators (`whole_image`, `eligible_tissue`) report `available = True`.
  - Unavailable compartments (`eligible_cortex`, `eligible_interstitium`) report `available = False` across JSON, PDF, and CSV with identical unavailability reasons.

---

## 4. Visual Overlay and Class Mapping Audit

### 4.1 Input Dimensions & Preprocessing
- **Source File:** `media_1795069107831_a39fd53a.jpg`
- **Native Shape:** $596 \times 448$ pixels ($0.27$ MP), 8-bit RGB.
- **Tissue Foreground:** $264,476$ of $267,008$ pixels ($99.05\%$).
- **Tiling Grid:** 2 tiles ($512 \times 512$ with zero overlap, border-padded to 255).
- **Stitching:** `stitch_tile_probabilities()` crops padded margins and reconstructs the probability map at the native array shape ($448 \times 596$).

### 4.2 Spatial Alignment & Class Representation
- **Coordinate Alignment:** Verified 1-to-1 pixel correspondence. No rotation, scaling distortion, or translation offset exists between `rgb_preview` and `fibrosis_mask`.
- **Thresholding:** Sigmoid probability map thresholded at $\tau = 0.50$, yielding $67,451$ positive pixels ($25.50\%$ of tissue).
- **Color & Transparency:**
  - AI Fibrosis: Red/Pink tint (`rgb = (220, 40, 40)`, $\alpha = 0.42$).
  - Collagen Staining: Blue tint (`rgb = (20, 120, 230)`, $\alpha = 0.42$).
  - Uncertainty Heatmap: Amber/Red blended entropy map.
- **Class Semantics:** In the frozen baseline checkpoint (`checkpoint_best.pt`), output channel 0 represents binary renal fibrosis. The pink overlay faithfully and accurately represents the model's fibrosis-positive prediction.

---

## 5. Reliability, Rejection & Report Restructuring

### 5.1 Rejection Status Propagation
In uncalibrated scratch mode, Module F correctly flags:
- `tier`: `ReliabilityTier.UNCERTAIN`
- `rejection_recommended`: `True`
- `reasons`: `["Unverified/out-of-range calibration (UNAVAILABLE)."]`

To prevent rejected outputs from being mistaken for validated diagnostic findings:
1. **PDF Report:** A prominent, high-visibility red alert callout box is rendered at the top of the report:
   > **CAUTION: SAMPLE REJECTED / UNCERTAIN RELIABILITY**  
   > **Rejection Recommended:** TRUE | **Reliability Tier:** UNCERTAIN  
   > **Notice:** This output is strictly experimental research visualization. All quantitative percentages are uncalibrated pixel fractions and must NOT be interpreted as validated clinical findings.
2. **CSV Table:** Added columns `reliability_tier` and `rejection_recommended`. Every denominator row carries `UNCERTAIN` and `True`.
3. **JSON Manifest:** Preserved under `"reliability"` with complete entropy statistics.

### 5.2 Structured Presentation Sections
The PDF report generator was restructured into 6 discrete, non-conflated sections:
- **Section A:** AI Fibrosis Prediction (Deep Learning - Frozen U-Net Baseline)
- **Section B:** Classical Collagen-Staining Estimate (Optical Density)
- **Section C:** Physical Measurements (mm² and Calibration Gate)
- **Section D:** Renal Compartment Measurements (Cortex vs Interstitium)
- **Section E:** Molecular Data & Companion Integration
- **Section F:** Calibration, Limitations & Regulatory Disclaimer

---

## 6. Immutable Provenance and Cryptographic Checksums

### 6.1 Preserved Original Run (`6ff6e69367d641a6`)
- Archived Path: `D:\patent\scratch\user_image_analysis\original_run_6ff6e69367d641a6\`
- Ingestion SHA-256: `a47243de7b263b2291df462a1865675643fc42956804b13639110da6f6ed24d0`
- Model Checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`

### 6.2 Corrected Run (`b24c23798fd649f5`)
- Directory: `D:\patent\scratch\user_image_analysis\corrected_run_stage4a\`
- `analysis_report.json`: `a6bf193ffc454339379f868d6139259ece6ee0cda6ab39bcde28741410fc86bb`
- `measurements_summary.csv`: `dacbeff6097a5afa1fc7901f6c872842dd907958fc0e09c856f5d6e5f12d22d2`
- `analysis_report.pdf`: `b6d34497cdea9ad911a09615976292c1b25025a07e66d70f87e6cf8e2bdce01e`
- `summary_panel.png`: `215089d523a6ea62f97236df4afa43a5abad2c7b6495065d446b2c3445292256`
- `analysis_ledger.db`: `cc61f5ec99d41044ce16208df33e1617db402ba7d53c3ac635bc9a6e871df0b4`

---

## 7. Audit Verdict

| Vector | Finding | Classification |
|---|---|---|
| JSON/PDF/CSV Availability Parity | Resolved: All formats report identical availability and percentages. | **PASS** |
| Missing MPP Metric Suppression | Resolved: Physical areas blocked; pixel percentages preserved. | **PASS** |
| Rejection Status Communication | Resolved: High-visibility caution banner in PDF, columns in CSV, JSON block. | **PASS** |
| Fibrosis Overlay Spatial Alignment | Verified: Pixel-accurate 1-to-1 alignment at native $448 \times 596$ px. | **PASS** |
| Frozen Checkpoint Immutability | Verified: Checkpoint hashes bit-for-bit identical to historical freeze. | **PASS** |
| No Image-Derived Gene Expression | Verified: Molecular block strictly null without companion tabular data. | **PASS** |
| Clinical Validation Claim Boundary | Software contract verification only. No clinical claims introduced. | **PASS WITH LIMITATIONS** |
