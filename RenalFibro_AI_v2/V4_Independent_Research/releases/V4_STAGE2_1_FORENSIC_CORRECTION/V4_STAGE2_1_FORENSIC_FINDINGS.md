# RenalFibro-AI V4 — Stage 2.1 Forensic Root-Cause Findings

**Date**: 2026-11-21  
**Project**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Sample Audited**: `media_1795233174672_824b6430.jpg` (SHA-256: `3f2ce0452a51ae3ce010be32264fdc4cd4145f6b72c79fddc34213a93dc52530`)  
**Audit Objective**: Identify root causes for suspicious 100.0% tissue foreground, 26.0% classical collagen, 0.825 Dice, U-Net anatomical inclusion, and four-region area decomposition discrepancies.

---

## 1. Discrepancy 1: Reported 100.0% Tissue Foreground

### Original Value
- **Reported**: `99.98%` (698,207 out of 698,368 px), rounded to `100.0%` in summary dashboards.

### Root Cause
1. **Flawed Color Thresholding Logic**:
   In `src/anatomy/tissue.py`, the foreground decision rule was:
   ```python
   tissue_mask = (gray < intensity_thresh) | (sat > sat_thresh)
   ```
   with `intensity_thresh = 242.0` and `sat_thresh = 12.0`.
   In a microscopic high-power field (HPF), open tubular lumina and glomerular urinary spaces (Bowman's space) are not pure white (#FFFFFF, 255); they often exhibit slight off-white illumination (gray values 220–240) and minor optical chromophore flare (saturation 12–25). Under `gray < 242 | sat > 12`, almost all lumina fell inside the foreground criteria.
2. **Aggressive Morphological Closing**:
   The code executed:
   ```python
   kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
   tissue_mask = cv2.morphologyEx(tissue_mask.astype(np.uint8), cv2.MORPH_CLOSE, kernel).astype(bool)
   ```
   Closing with a $5\times 5$ elliptical kernel bridges and fills all internal background voids smaller than the kernel. The 4,518 pixels that initially satisfied `gray >= 242 & sat <= 12` were tiny isolated luminal patches that were completely closed and converted into tissue, leaving only 161 pixels as background.
3. **Parenchyma vs. Lumen Conflation**:
   The algorithm failed to distinguish true cellular/stromal parenchyma from empty anatomical luminal voids.
4. **Corrected Value**:
   - **Detected Tissue**: **623,432 pixels (89.27% of image)**
   - **Luminal Void / Glass**: **71,774 pixels (10.28% of image)**
   - **Dark Artefacts**: **28 pixels (0.004%)**

---

## 2. Discrepancy 2: Classical Collagen-Associated Staining at 26.0%

### Original Value
- **Reported**: `25.97%` of tissue (181,349 px).

### Root Cause
1. **Ill-Conditioned Stain Deconvolution Matrix in Configuration**:
   In `config/stain_config.yaml`, the Masson's Trichrome matrix was defined as:
   ```yaml
   stain_matrix:
     - [0.7995107, 0.5913521, 0.1052867]   # True Methyl Blue vector from Ruifrok & Johnston (2001)
     - [0.5998900, 0.7077800, 0.3730300]   # Unverified vector
     - [0.6500286, 0.7040310, 0.2860126]   # Almost linearly dependent with row 1
   ```
   This matrix had a condition number of **74.61** and determinant **-0.0101**. Row 1 and Row 2 were nearly collinear.
2. **Channel Index Misattribution**:
   The comments incorrectly labelled Row 0 as Red/Ponceau and Row 1 as Blue/Aniline Blue. In `stain_deconv.py`, `collagen_idx` was set to `1`. Consequently, channel 1 concentration was extracted. Because of the inverted sign in the inverse matrix, blue pixels produced negative numbers for channel 1 that clipped to `0.0` across 90% of the tissue.
3. **Heuristic Salvage Logic**:
   Because deconvolution OD channel 1 was largely zeroed out, `quantifier.py` used:
   ```python
   blueness_lab = np.clip((128.0 - lab[:, :, 2]) / 45.0, 0.0, 1.0)
   blue_dom = (rgb_i[:, :, 2] - rgb_i[:, :, 0] >= 2) & (rgb_i[:, :, 2] >= rgb_i[:, :, 1] - 12)
   combined_score = np.clip(0.65 * np.clip(od_map / 1.0, 0.0, 1.0) + 0.35 * blueness_lab, 0.0, 1.0)
   ```
   The measurement was effectively driven by CIE $L^*a^*b^*$ blueness and RGB channel dominance rather than optical density.
4. **Lumen Contamination in Denominator**:
   When the previous tissue mask included the 71,774 luminal void pixels, slight bluish chromatic aberration in tubular lumina was swept into the Otsu threshold, inflating positive collagen pixels by 44,460 px.
5. **Corrected Value**:
   - Restricting collagen detection strictly to **genuine detected tissue** eliminates luminal false positives.
   - **Corrected Collagen Area**: **136,687 pixels (21.92% of detected tissue, 19.57% of image)**.

---

## 3. Discrepancy 3: AI Fibrosis Output Includes Multiple Tissue Structures

### Original Observation
- AI fibrosis output appears to include glomerular structures, tubular basement membranes, and periglomerular matrix.

### Root Cause
1. **Model Architecture and Training Data Limitations**:
   The baseline U-Net (`checkpoint_best.pt`, SHA-256 `674b0045...`) was trained on biopsy patches without multi-compartment ground-truth annotations (no explicit glomerulus, tubule, or vessel masks).
2. **Empirical Measurement of Anatomical Contamination**:
   - Investigating the crop around Glomerulus 1 ($[y: 120-520, x: 100-400]$) revealed a mean AI probability of **0.1628**, with **16.16%** of glomerular tuft/Bowman's capsule pixels predicting $\text{probability} \ge 0.5$.
   - Glomerulus 2 ($[y: 440-680, x: 600-860]$) showed a mean AI probability of **0.1767**, with **17.57%** of glomerular pixels predicting $\text{probability} \ge 0.5$.
   - The U-Net detects extracellular matrix and basement membrane collagens (type IV and mesangial matrix) which visually share blue staining characteristics with interstitial fibrosis.
3. **Mandatory Governance Requirement**:
   Because validated anatomical segmentation models for glomeruli, tubules, and vessels remain unreleased (`UNAVAILABLE`), the system cannot subtract these compartments without fabricating masks.
   **Corrected Label**: AI predictions are strictly classified as `AI-predicted fibrosis-like region` and must carry the explicit warning:  
   *"AI fibrosis-like mask includes non-interstitial structures (glomeruli, tubular basement membranes). It cannot be interpreted as compartment-specific interstitial fibrosis."*

---

## 4. Discrepancy 4: Dice Concordance (0.825)

### Root Cause & Verification
1. **Mask Pair Traced**:
   The original Dice calculation compared:
   - Mask A: `col_mask` from `quantify_collagen_staining` (181,349 px)
   - Mask B: `fib_mask` from `predict_probability_map >= 0.5` restricted to tissue (155,038 px)
   - Intersection: 138,712 px
   - Calculation: $2 \times 138,712 / (181,349 + 155,038) = 277,424 / 336,387 = \mathbf{0.8247167...}$ (rounded to 0.825).
2. **Nature of Concordance**:
   The high overlap occurred because both algorithms detected the blue fibrillar collagen network in this Masson's Trichrome field.
   However, Dice is an **algorithm-to-algorithm spatial overlap metric**, NOT a clinical accuracy or biological ground-truth score.
3. **Corrected Recalculation on Reconciled Tissue Domain**:
   - Corrected Tissue $T$: 623,432 px
   - Collagen in $T$: 136,687 px
   - AI in $T$: 154,866 px
   - Reconciled Intersection (Consensus): 119,379 px
   - **Corrected Dice**: $2 \times 119,379 / (154,866 + 136,687) = \mathbf{0.8189}$
   - **Corrected IoU (Jaccard)**: $119,379 / (154,866 + 136,687 - 119,379) = \mathbf{0.6934}$
   - Analytical identity verified: $2 \times 0.6933625 / (1 + 0.6933625) = 0.818918...$

---

## 5. Discrepancy 5: Four-Region Area Decomposition Discrepancies

### Original Values
- Consensus: 19.9%
- AI-only: 2.3%
- Collagen-only: 6.1%
- Neither detected: 71.7%

### Root Cause
While the previous four regions mathematically summed to $698,207\text{ px}$ (which was 99.98% of the image), the denominator used ($698,207$) included $71,774\text{ px}$ of empty luminal space and $44,460\text{ px}$ of false-positive lumen collagen.
Once empty voids are correctly partitioned out:
- **Consensus**: **119,379 px (19.15% of tissue, 17.09% of image)**
- **AI-Only**: **35,487 px (5.69% of tissue, 5.08% of image)**
- **Collagen-Only**: **17,308 px (2.78% of tissue, 2.48% of image)**
- **Neither Detected**: **451,258 px (72.38% of tissue, 64.62% of image)**
- **Strict Invariant**:
  $119,379 + 35,487 + 17,308 + 451,258 = 623,432 = T$ (Exact match).
  $19.15\% + 5.69\% + 2.78\% + 72.38\% = 100.00\%$ (Exact match).
