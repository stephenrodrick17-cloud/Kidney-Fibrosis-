# RenalFibro-AI V4 — Stage 2.1.2 Known Scientific & Technical Limitations

**Release Under Audit**: `V4_STAGE2_1_1_PIXEL_ACCOUNTING`  
**Audit Release**: `V4_STAGE2_1_2_INDEPENDENT_AUDIT`  
**Date**: November 2026  
**Auditor**: Independent Forensic Verification Team  

---

## 1. Computational Limitations

1. **Uncalibrated Spatial Metric (MPP Absent)**:
   - The test sample image (`media_1795233174672_824b6430.jpg`) lacks embedded whole-slide imaging hardware metadata (microns per pixel, MPP).
   - All physical area measurements ($\text{mm}^2$) remain strictly marked as `UNAVAILABLE`.
   - Pixel counts must not be converted to physical units without empirical optical micrometer calibration.

2. **Absence of Anatomical Compartment Masks**:
   - Validated semantic masks for glomeruli, tubules, interstitium, and vasculature were not available for this sample.
   - Consequently, compartment exclusion was NOT performed (`anatomical_exclusion_performed = False`).
   - The AI fibrosis-like prediction ($154,866\text{ px}$, $24.84\%$ of tissue) contains extracellular matrix patterns across multiple tissue structures (including suspected intraglomerular mesangial matrix and tubular basolateral borders).
   - This output **CANNOT** be interpreted as compartment-specific interstitial fibrosis (ci).

3. **Chromophore Area vs. Biochemical Collagen Mass**:
   - Classical quantification measures aniline blue chromophore optical density deposition area.
   - It is an optical density surrogate and does NOT measure absolute hydroxyproline biochemical concentration or tissue collagen dry weight.
   - Variations in histological stain bath timing, reagent concentration, and tissue section thickness ($3\text{--}5\,\mu\text{m}$) induce inter-run optical density variations.

4. **Synthetic Sample Constraint**:
   - The test sample is an artificial/synthetic histopathology-style image.
   - Algorithmic concordance (Dice $0.8189$, IoU $0.6934$) represents algorithm-to-algorithm spatial intersection only.
   - It does NOT establish clinical sensitivity, clinical specificity, or diagnostic accuracy against board-certified nephropathologists.

5. **Unclassified Boundary Pixels (3,134 px)**:
   - These 3,134 pixels ($0.45\%$ of image field) were pruned from solid tissue by a $3 \times 3$ morphological opening filter.
   - They exhibit intermediate optical characteristics (mean grayscale $206.73$, mean saturation $34.65$) and form a 1-to-2 pixel border along tubular lumens.
   - They are classified as `Unclassified Boundary Pixels` and excluded from the tissue denominator to avoid introducing optical blur bias.
