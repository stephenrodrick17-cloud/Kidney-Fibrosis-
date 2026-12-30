# STAGE 3C — PATHOLOGIST ANNOTATION AND VALIDATION ARCHITECTURE
## RenalFibro-AI (v2) Software Infrastructure Specification

**Document Version:** 1.0  
**Status:** Implemented & Verified  
**Date:** 2026-11-19  
**System Location:** `D:\patent\RenalFibro_AI_v2\`  
**Compliance Standard:** RFC 7946 GeoJSON, OGC Simple Feature Access, ISO 20462  

---

## 1. Executive Summary and Design Purpose

Prior to Stage 3C, the `RenalFibro-AI` system lacked a standardized mechanism for ingesting, representing, and evaluating ground-truth pathologist annotations across whole-slide images (WSI) and regional biopsy fields. Furthermore, an internal inconsistency existed between the optical density (OD) saturation histogram ($[0.0, 2.0]$) and observed high-density collagen staining peaks ($> 2.0$), creating distributional truncation.

Stage 3C establishes a **research-grade pathologist annotation, geometric validation, and expert-versus-AI comparison infrastructure**. It prepares the platform for future clinical and biological validation when legally approved, pathologist-annotated cohorts become available, without altering frozen baseline model weights, without making unauthorized clinical claims, and without assuming unannotated tissue compartments are negative.

```
       [ Whole Slide Image / Biopsy Tile ]
                       │
         ┌─────────────┴─────────────┐
         ▼                           ▼
[ Automated AI Pipeline ]    [ Pathologist Annotations ]
 (Segmentation & Collagen)    (GeoJSON RFC 7946 / TIFF)
         │                           │
         │ (AI_ESTIMATE)             │ (EXPERT_REFERENCE)
         │                           │
         └─────────────┬─────────────┘
                       ▼
       [ Stage 3C Validation Engine ]
  ┌──────────────────────────────────────────┐
  │ • Class-by-Class Mask Alignment         │
  │ • Spatial Coordinate Transformations     │
  │ • Dice, IoU, Precision, Recall           │
  │ • Area % Bias & Absolute Errors          │
  │ • Patient-Macro & Image-Macro Metrics    │
  │ • Lin's CCC & Bland-Altman LoA           │
  │ • Strict Missing-Class Non-Zero Gates    │
  └──────────────────────────────────────────┘
```

---

## 2. Anatomical and Pathological Annotation Classes

To prevent conflation between overall tissue, specific cortical compartments, and pathological lesions, the data model defines **9 distinct annotation classes** via `AnnotationClass` (`src/annotation/models.py`):

| Class Identifier | Anatomical / Pathological Definition | Clinical Role in RenalFibro-AI |
| :--- | :--- | :--- |
| `renal_tissue` | All non-background, viable renal parenchymal tissue | Primary evaluation mask & denominator bounding |
| `fibrosis_positive` | Interstitial expansion with pathological extracellular matrix | Target lesion for U-Net fibrosis segmentation |
| `collagen_positive` | Chromophore-positive collagen fibers (Trichrome blue / Sirius red) | Target for optical density spectrophotometric index |
| `cortex` | Renal cortical zone containing glomeruli and convoluted tubules | Denominator boundary for cortical interstitial fibrosis (ci score) |
| `interstitium` | Extratubular, extraglomerular, extravascular parenchymal space | True histological interstitial denominator |
| `glomeruli` | Glomerular tufts, Bowman's space, and Bowman's capsule | Non-interstitial compartment (exclusion mask) |
| `tubules` | Tubular epithelial cells and tubular lumina | Non-interstitial compartment (exclusion mask) |
| `vessels` | Interlobular arteries, arterioles, and veins | Non-interstitial compartment (exclusion mask) |
| `excluded_or_artefactual` | Folds, tears, cautery, crush artefacts, subcapsular cortex, medulla | Mandatory exclusion from all quantitative denominators |

### Strict Non-Assumption Rule
The platform **never assumes all 9 classes are present or annotated**. If an expert annotator provides only `glomeruli` and `fibrosis_positive`, the remaining classes (e.g. `cortex`, `tubules`, `vessels`) are flagged as `available=False` and excluded from cohort evaluations. They are **never set to false zero percentage**.

---

## 3. Spatial Coordinate Engine & Physical Calibration

The coordinate engine (`src/annotation/coordinates.py`) guarantees that coordinates annotated on different magnification levels, tiles, or software viewports are mapped unambiguously to the native Level 0 slide reference space without losing physical calibration:

### 3.1 Tile-to-Slide and Slide-to-Tile Transformations
For a tile extracted at Level 0 origin $(X_{\text{origin}}, Y_{\text{origin}})$ with downsample factor $S_{\text{down}}$:
$$\begin{aligned}
X_{\text{slide}} &= X_{\text{origin}} + (X_{\text{tile}} \times S_{\text{down}}) \\
Y_{\text{slide}} &= Y_{\text{origin}} + (Y_{\text{tile}} \times S_{\text{down}})
\end{aligned}$$
$$\begin{aligned}
X_{\text{tile}} &= \frac{X_{\text{slide}} - X_{\text{origin}}}{S_{\text{down}}} \\
Y_{\text{tile}} &= \frac{Y_{\text{slide}} - Y_{\text{origin}}}{S_{\text{down}}}
\end{aligned}$$

### 3.2 Physical Coordinate Mapping
Physical dimensions in micrometers ($\mu\text{m}$) are mapped strictly via measured microns-per-pixel ($\text{MPP}_x, \text{MPP}_y$):
$$X_{\mu\text{m}} = X_{\text{pixels}} \times \text{MPP}_x, \quad Y_{\mu\text{m}} = Y_{\text{pixels}} \times \text{MPP}_y$$

### 3.3 Geometric Integrity Constraints
Before any annotation is ingested or rasterized, `validate_polygon_geometry` enforces:
1. **Coordinate Non-negativity:** All vertices must satisfy $X \ge 0, Y \ge 0$.
2. **Boundary Bounds:** Vertices must reside within defined slide or tile dimensions.
3. **Ring Closure:** The first vertex must equal the last vertex (auto-closed if omitted).
4. **Degeneracy Check:** Outer rings must contain at least 4 coordinates (3 distinct vertices + closing point) and strictly positive area.
5. **Non-Self-Intersection:** Polygon edges must not self-intersect (e.g. figure-8 loops are rejected via Shapely OGC validity checks).

---

## 4. Optical Density Consistency Engine

In prior versions, `quantifier.py` evaluated collagen optical density with an unclipped positive mean (`mean_collagen_od_in_positive` up to 2.87), but constrained the histogram to $[0.0, 2.0]$ across 8 bins, truncating the top tail of the distribution.

### 4.1 Implemented OD Range Policy
The quantifier now provides explicit OD measurement policies:
1. **`standard_4_0` (Default Research Standard):**
   - Dynamic range: $[0.0, 4.0]$
   - 16 histogram bins (uniform bin width of $0.25$ OD units)
   - Dynamic upper saturation tracking: records `max_collagen_od_in_tissue` and `od_saturation_cap = 4.0`.
   - Prevents artificial clipping of intense aniline blue or Sirius red deposits.
2. **`legacy_2_0` (Backward Compatibility Mode):**
   - Dynamic range: $[0.0, 2.0]$
   - 8 histogram bins (uniform bin width of $0.25$ OD units)
   - Preserves exact legacy numerical output when comparing against historical audits.

---

## 5. Expert-versus-AI Validation Comparison Engine

The validation engine (`src/validation/comparison.py`) provides rigorous statistical alignment:

### 5.1 Pixel-Level Overlap Metrics
For each evaluated class within eligible tissue mask $T$:
- **True Positives (TP):** $P \cap R \cap T$
- **False Positives (FP):** $P \cap \neg R \cap T$
- **False Negatives (FN):** $\neg P \cap R \cap T$
- **True Negatives (TN):** $\neg P \cap \neg R \cap T$

$$\text{Dice} = \frac{2 \times \text{TP}}{2 \times \text{TP} + \text{FP} + \text{FN}}, \quad \text{IoU} = \frac{\text{TP}}{\text{TP} + \text{FP} + \text{FN}}$$
$$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \quad \text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \quad \text{Specificity} = \frac{\text{TN}}{\text{TN} + \text{FP}}$$

*Mutual Absence Handling:* If both reference and AI masks contain zero positive pixels in tissue ($\text{TP} = \text{FP} = \text{FN} = 0$), the engine assigns $\text{Dice} = 1.0, \text{IoU} = 1.0$, accurately reflecting perfect agreement on absence.

### 5.2 Area Fraction Agreement & Bias
Area fractions are calculated as:
$$\text{Area}_{\text{ref}} (\%) = \frac{\text{TP} + \text{FN}}{|T|} \times 100, \quad \text{Area}_{\text{pred}} (\%) = \frac{\text{TP} + \text{FP}}{|T|} \times 100$$
$$\text{Bias} = \text{Area}_{\text{pred}} - \text{Area}_{\text{ref}}, \quad \text{MAE} = |\text{Bias}|$$

### 5.3 Cohort Aggregation: Image-Macro vs. Patient-Macro
When patients contribute multiple biopsy sections or WSI levels:
- **Image-Macro:** Arithmetic mean across all evaluated images:
  $$\text{Dice}_{\text{image}} = \frac{1}{N_{\text{images}}} \sum_{i=1}^{N_{\text{images}}} \text{Dice}_i$$
- **Patient-Macro:** Two-stage hierarchical mean, preventing over-represented patients from biasing cohort statistics:
  $$\text{Dice}_{\text{patient}} = \frac{1}{N_{\text{patients}}} \sum_{p=1}^{N_{\text{patients}}} \left( \frac{1}{N_{p}} \sum_{j=1}^{N_p} \text{Dice}_{p, j} \right)$$

### 5.4 Correlation, Concordance & Bland-Altman Limits
- **Pearson $r$ & Spearman $\rho$:** Linear and rank correlation of area fractions.
- **Lin's Concordance Correlation Coefficient (CCC):**
  $$\rho_c = \frac{2 \rho \sigma_x \sigma_y}{\sigma_x^2 + \sigma_y^2 + (\mu_x - \mu_y)^2}$$
- **Bland-Altman Limits of Agreement (LoA):**
  $$\text{LoA} = \text{Mean Bias} \pm 1.96 \times \text{SD}_{\text{diff}}$$

---

## 6. Verification and Immutability Guarantee

All Stage 3C components have been verified through automated regression testing:
1. Frozen baseline model weights (`checkpoint_best.pt`, `PHASEC_UNET_seed_*.pt`, `frozen_model_state.pt`) remain bit-for-bit unchanged.
2. Inference threshold remains fixed at `0.5`.
3. Legacy prototype tests (`PROTO_TESTS.py` and `SCRATCH_TESTS.py`) pass identically.
4. No clinical diagnostic claims are asserted without board-certified pathologist adjudication on authorized cohorts.
