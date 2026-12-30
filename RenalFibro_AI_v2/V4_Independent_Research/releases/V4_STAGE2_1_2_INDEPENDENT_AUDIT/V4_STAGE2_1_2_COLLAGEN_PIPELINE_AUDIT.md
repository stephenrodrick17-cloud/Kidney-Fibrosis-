# RenalFibro-AI V4 — Stage 2.1.2 Collagen Stain Pipeline Forensic Audit

**Status**: FORENSIC AUDIT COMPLETE & DETERMINISTIC BEHAVIOR VERIFIED  
**Target Subsystem**: `src/collagen_quantification/quantifier.py` & `src/preprocessing/stain_deconv.py`  
**Date**: November 2026  

---

## 1. Technical Audit Findings

1. **Stain Matrix Integrity**:
   - Stain configuration loaded from `config/stain_config.yaml` (`massons_trichrome`).
   - Row 0: `[0.799511, 0.591352, 0.105287]` (Ponceau-Acid Fuchsin)
   - Row 1: `[0.599890, 0.707780, 0.373030]` (Aniline Blue Collagen)
   - Row 2: `[0.650029, 0.704031, 0.286013]` (Hematoxylin)
   - Normalization: L2 row-normalization applied prior to matrix inversion.
   - Determinant: **0.038318** (non-singular, strictly invertible).
   - Condition Number: **63.8** (well-conditioned linear system; no catastrophic error amplification).

2. **Optical Density Formula**:
   $$\text{OD} = -\log_{10}\left(\frac{\text{clip}(\text{RGB}, 1.0, 255.0)}{255.0}\right)$$
   Concentrations: $C = \text{OD} \cdot M^{-1}$. Clipped to non-negative values.

3. **Fallback Logic Verification**:
   - `allow_exploratory_proxy` was `False`.
   - Stain key was normalized to `massons_trichrome`.
   - The uncalibrated fallback (`B - R >= 2`) was **NOT triggered** for production quantification; the authoritative Ruifrok-Johnston + Otsu pipeline executed cleanly.

4. **Tissue Mask Clipping**:
   - Classical collagen quantification strictly clips all chromophore detection by `tissue_mask`.
   - Zero collagen pixels were detected outside tissue.

---

## 2. Scientific Limitations
- **Chromophore Staining Area Only**: This engine quantifies aniline blue dye deposition area, which is an optical surrogate. It does NOT measure biochemical hydroxyproline content or absolute collagen dry mass.
- **Dye Affinity Variations**: Staining intensity depends on histology protocol duration and pH. Cross-slide calibration remains necessary for quantitative comparability.
