# RenalFibro-AI V4 — Stage 2.1 Scientific Limitations & Boundary Conditions

**Date**: 2026-11-21  
**Project**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Validation Classification**: `RESEARCH_USE_ONLY` (Strictly Non-Diagnostic)

---

## 1. Explicit Scientific Limitations

The following scientific, clinical, and engineering boundaries are strictly maintained across RenalFibro-AI V4.0:

### 1.1 Strictly Non-Diagnostic (Research Use Only)
- RenalFibro-AI V4.0 is an independent computational research tool and is **NOT a medical or diagnostic device**.
- It has not been approved or cleared by any regulatory agency (e.g., US FDA, CE-IVD, PMDA).
- Under no circumstances should outputs, percentages, or segmentation masks be used for clinical decision-making, patient prognosis, therapy guidance, or transplant eligibility.

### 1.2 Unresolved Anatomical Contamination in Baseline AI Model
- The frozen baseline U-Net (`checkpoint_best.pt`) was trained on whole biopsy patches without compartment exclusion masks.
- Empirical testing confirms that the model predicts fibrosis-like probabilities inside glomerular tufts (16–18% of glomerular area) and along tubular basement membranes.
- Because dedicated deep-learning segmentation weights for glomeruli, tubules, and vessels have not yet been trained or released, anatomical exclusion cannot be performed automatically.
- AI predictions must be reported as **AI-predicted fibrosis-like regions**, NOT validated interstitial fibrosis.

### 1.3 Optical Density vs. Biochemical Collagen Mass
- The classical collagen quantification engine measures the optical density (Beer-Lambert absorbance) of aniline blue chromophore staining.
- Optical density area does not equate to absolute biochemical collagen content, dry-weight hydroxyproline mass, or collagen cross-linking state.

### 1.4 Algorithmic Spatial Concordance vs. Clinical Validation
- The Dice similarity coefficient of **0.8189** (IoU: **0.6934**) represents algorithmic spatial agreement between two computational methods (deep learning and color thresholding) on the same image.
- It is **NOT** a sensitivity, specificity, or accuracy score against pathologist ground truth.

### 1.5 Missing Physical Scale Calibration
- Because the user-provided sample is an uncalibrated JPEG image without embedded microns-per-pixel ($\mu\text{m/px}$) metadata or stage micrometer verification, physical measurements in square millimetres ($\text{mm}^2$) are strictly marked `UNAVAILABLE`.
- Reporting physical dimensions without verified calibration is prohibited.

### 1.6 Single-Image Research Probe
- The sample evaluated (`media_1795233174672_824b6430.jpg`) is a single synthetic biopsy field.
- Successful execution demonstrates code reliability, mathematical consistency, and diagnostic transparency. It does NOT constitute scientific validation of the platform across human biopsy cohorts.
