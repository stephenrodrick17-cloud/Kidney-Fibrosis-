# RenalFibro-AI V4 — Stage 2.1 Implementation Changes

**Release**: `V4_STAGE2_1_FORENSIC_CORRECTION`  
**Date**: 2026-11-21  
**Project**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`

---

## 1. Summary of Changes

| Component / Module | File Path | Old Behavior | New Behavior | Rationale / Bug Addressed |
|---|---|---|---|---|
| **Tissue Segmentation** | `src/anatomy/tissue.py` | `gray < 242 \| sat > 12` + 5x5 morphological closing | Dual-channel lumen void detection (`gray >= 220 & sat <= 25` and white RGB $\ge 215$) + 3x3 gentle opening | Closed all tubular and vascular lumina, reporting 99.98% (100.0%) tissue |
| **Measurement Engine** | `src/anatomy/reconciliation.py` | Fragmented calculations across scripts | Centralized `reconcile_biopsy_measurements` engine | Enforces 4-region mutual exclusivity, exhaustiveness, and dual denominators |
| **PDF Reporting** | `src/anatomy/v4_pdf_report.py` | None in V4 | ReportLab PDF generator (`build_v4_pdf_report`) | Guarantees exact numerical parity between PDF, JSON, and CSV |
| **Evaluation Pipeline** | `scripts/run_v4_evaluation_corrected.py` | Legacy evaluation script | Corrected pipeline saving masks (`.npy`/`.png`), CSV, JSON, and PDF | Restores reproducible, verifiable execution for biopsy samples |
| **Regression Tests** | `tests/test_stage2_1_forensic_reconciliation.py` | None | 10 new rigorous automated tests (26 total in V4) | Verifies tissue edge cases, OD direction, Dice identity, and invariants |

---

## 2. Detailed Code Modifications

### 2.1 `src/anatomy/tissue.py`
- **Location**: `TissueSegmentationModule.segment()` lines 48–135.
- **Old Implementation**:
  ```python
  tissue_mask = (gray < intensity_thresh) | (sat > sat_thresh)
  kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
  tissue_mask = cv2.morphologyEx(tissue_mask.astype(np.uint8), cv2.MORPH_CLOSE, kernel).astype(bool)
  ```
- **New Implementation**:
  ```python
  is_lumen_glass = (gray >= lumen_intensity_thresh) & (sat <= lumen_sat_thresh)
  is_lumen_rgb = (r >= rgb_white_thresh) & (g >= rgb_white_thresh) & (b >= rgb_white_thresh)
  is_void = is_lumen_glass | is_lumen_rgb
  artefact_mask = (gray < dark_artefact_thresh)
  tissue_raw = (~is_void) & (~artefact_mask)
  kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
  tissue_mask = cv2.morphologyEx(tissue_raw.astype(np.uint8), cv2.MORPH_OPEN, kernel_open).astype(bool)
  background_mask = ~tissue_mask
  ```
- **Diagnostics Added**:
  `processing_parameters` now explicitly returns `void_pixel_count`, `artefact_pixel_count`, `detected_tissue_pixel_count`, and `void_fraction_whole_image`.

### 2.2 `src/anatomy/reconciliation.py`
- **New File**: Centralized measurement reconciler.
- **Key Functions**:
  - `reconcile_biopsy_measurements(...)`: Restricts all signals to detected tissue $T$, builds the 4 mutually exclusive masks (`consensus`, `ai_only`, `collagen_only`, `neither`), independently calculates Dice and IoU, and verifies all 6 pairwise non-overlap conditions and denominator reconciliation.

### 2.3 `src/anatomy/v4_pdf_report.py`
- **New File**: Generates multi-page PDF evaluation report containing full tabular measurements, 4-region spatial decomposition, embedded multi-panel visual figure, and explicit scientific governance notices.

### 2.4 `scripts/run_v4_evaluation_corrected.py`
- **New File**: End-to-end corrected evaluation runner saving individual `.npy` and `.png` masks to `outputs/V4_STAGE2_1_CORRECTED/masks/`, along with `v4_summary_panel.png`, `v4_analysis_report.json`, `v4_measurements_summary.csv`, and `v4_evaluation_report.pdf`.
