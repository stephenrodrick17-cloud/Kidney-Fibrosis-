# RenalFibro-AI V4 — Stage 2.1.2 Independent Visual Forensic Review

**Status**: FORENSIC VISUAL AUDIT CONCLUDED  
**Release Under Audit**: `V4_STAGE2_1_1_PIXEL_ACCOUNTING`  
**Image Evaluated**: `media_1795233174672_824b6430.jpg` (1024x682 px)  
**Composite Artifact**: `V4_STAGE2_1_2_INDEPENDENT_MASK_PANEL.png`  
**Date**: November 2026  

---

## 1. Visual Verification Overview

An independent 12-panel composite inspection was conducted across the original synthetic Masson's Trichrome-style biopsy tile and all 10 derived binary and overlay masks.

### Key Visual Findings:
1. **Tissue Domain Extraction (Panels 2 & 3)**:
   - Captures all pink cytoplasm (tubular epithelium) and blue collagenous stroma without clipping.
   - Glass slide background and open lumen interiors are cleanly rejected.
   - Boundary outline tracks the external and luminal tissue margins with sub-pixel fidelity.

2. **Luminal Voids and Empty Space (Panel 4)**:
   - Correctly covers the white optically empty lumens of proximal/distal tubules and clear field border.
   - Zero parenchymal or stromal cellularity is present in the void mask.

3. **Dark Artefacts (Panel 5)**:
   - 28 pixels isolated to extreme dark edge carbon/soot debris specs at the specimen perimeter.
   - No cellular nuclei or hyperchromatic chromatin regions were erroneously flagged as dark artefacts.

4. **Unclassified Boundary Pixels (Panel 6)**:
   - The 3,134 boundary pixels form a discontinuous 1-to-2 pixel perimeter rim along luminal contours.
   - Spatially concentrated directly at the tissue–lumen refractive gradient.

5. **AI Fibrosis-like Distribution (Panel 7)**:
   - AI predictions cover interstitial fibrillar collagen and peritubular basement membranes.
   - **Critical Structural Finding**: AI-positive signals also extend into intraglomerular mesangial matrices and tubular basolateral borders (*Visually suspected; not computationally confirmed*). This demonstrates that without anatomical compartment exclusion, the raw AI baseline detects extracellular matrix patterns indiscriminately across compartments.

6. **Classical Collagen Staining (Panel 8)**:
   - Strictly confined to light and dark blue aniline chromophore regions.
   - Pink tubular cytoplasm and purple/black nuclei are completely rejected.

7. **Consensus vs. Discordance (Panels 9, 10, 11)**:
   - **Consensus (19.15% of tissue)**: Solidly captures intertubular interstitial fibrosis bundles where AI confidence and aniline blue OD overlap.
   - **AI-Only (5.69% of tissue)**: Concentrated along fine peritubular capillary boundaries, thin tubular basement membranes, and suspected glomerular tufts.
   - **Classical-Only (2.78% of tissue)**: Located in pale blue fibrillar stroma with low AI probability (< 0.50).

8. **Neither Detected (Panel 12)**:
   - 72.38% of tissue represents tubular epithelium, intracellular cytoplasm, and non-fibrotic parenchyma.

---

## 2. Morphological Non-Claims
- Glomerular, vascular, and tubular structures visible in the field are *visually suspected; not computationally confirmed*.
- Algorithmic predictions are computational optical and deep-learning features only; no pathologist validation is asserted.
