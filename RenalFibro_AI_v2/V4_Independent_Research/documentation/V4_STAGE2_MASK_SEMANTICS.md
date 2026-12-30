# RENALFIBRO-AI V4.0 — STAGE 2: ANATOMICAL MASK SEMANTICS & SPATIAL POLICIES

**Workspace Root:** `D:\patent\RenalFibro_AI_v2\`  
**Target V4 Workspace:** `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Document ID:** `V4_STAGE2_MASK_SEMANTICS.md`  
**Execution Timestamp:** `2026-11-20T16:12:00Z` (`21:42:00+05:30`)  
**Parent Reference:** `V4_STAGE2_ANATOMY_IMPLEMENTATION.md`  
**Classification:** Technical Data Specification & Metrology Guidelines.

---

## 1. ANATOMICAL SEMANTIC CLASSES

RenalFibro-AI V4.0 establishes 10 mutually exclusive or overlapping semantic entities (`SemanticClass` in `availability.py`). In contrast to legacy binary foreground/background masks, each anatomical structure maintains independent spatial representation:

| Class Identifier | Class Key | Anatomical Definition | Boundary & Exclusion Rules | Typical Area Fraction (Cortical Biopsy) |
| :--- | :--- | :--- | :--- | :---: |
| **Background** | `background` | Clear glass slide, mounting medium, out-of-focus empty canvas | Excluded from all tissue and cellular denominators. | $10\%\text{--}80\%$ |
| **General Tissue** | `general_tissue` | All non-background cellular and extracellular biological tissue | Base numerator for tissue coverage fraction. | $20\%\text{--}90\%$ |
| **Glomerulus** | `glomerulus` | Glomerular tuft, mesangium, capillary loops, urinary space, and Bowman's capsule | **Strictly excluded** from interstitial fibrosis calculations (prevents glomerulosclerosis from inflating IFTA). | $2\%\text{--}8\%$ |
| **Tubule** | `tubule` | Proximal/distal convoluted tubules, collecting ducts, tubular basement membranes, and lumina | Distinguishes tubular atrophy from pure interstitial matrix expansion. | $50\%\text{--}75\%$ |
| **Vessel** | `vessel` | Interlobular arteries, arterioles, veins, internal elastic lamina, and muscular walls | **Strictly excluded** from interstitial fibrosis calculations (prevents fibroelastosis from inflating IFTA). | $1\%\text{--}5\%$ |
| **Candidate Interstitium**| `candidate_interstitium` | True extravascular, extra-tubular, and extra-glomerular renal interstitium | Primary denominator for interstitial fibrosis quantification: $\mathcal{M}_{\text{tissue}} \setminus (\mathcal{M}_{\text{glom}} \cup \mathcal{M}_{\text{tub}} \cup \mathcal{M}_{\text{vess}} \cup \mathcal{M}_{\text{art}} \cup \mathcal{M}_{\text{unk}})$. | $5\%\text{--}30\%$ |
| **Artefact** | `artefact` | Surgical ink, slide glass pen marks, fold folds, carbon dust, air bubbles | **Strictly excluded** from eligible tissue. | $0\%\text{--}5\%$ |
| **Unknown / Ambiguous** | `unknown` | Tissue pixels where anatomical identity is uncertain (e.g. sheared borders, crush injury, borderline staining) | **Never silently absorbed into candidate interstitium.** Isolated in dedicated unknown mask. | Variable |
| **Cortex** | `cortex` | Glomerulus-bearing peripheral renal parenchyma | Standard diagnostic zone for Banff interstitial fibrosis grading. | Biopsy dependent |
| **Medulla** | `medulla` | Parallel tubule/capillary rays devoid of glomeruli | Must be distinguished from cortex; medullary fibrosis follows distinct non-cortical pathophysiology. | Biopsy dependent |

---

## 2. DATA REPRESENTATION & MEMORY LAYOUT

### 2.1 Mask Datatypes
- **Binary Spatial Masks (`binary_mask`):**
  - Stored as standard NumPy boolean arrays: `dtype = np.bool_` (1 byte per pixel in memory).
  - Value `True` indicates positive compartment membership; `False` indicates non-membership.
  - Serialization / HDF5 export format: lossless `uint8` with values $\{0, 1\}$.
- **Continuous Probability Maps (`probability_map`):**
  - Stored as 32-bit floating point arrays: `dtype = np.float32`.
  - Values are strictly bounded in $[0.0, 1.0]$. NaNs, infinities, and values $< -10^{-6}$ or $> 1.0 + 10^{-6}$ trigger immediate structural errors in `mask_validation.py`.

### 2.2 Spatial Dimensions & Alignment
- Masks must match the $(H, W)$ height and width of the corresponding input RGB image tile exactly.
- Spatial orientation: standard image matrix indexing $[y, x]$, where $(0, 0)$ is the top-left pixel.

---

## 3. SPATIAL OVERLAP POLICY

In biological tissue, cellular boundaries can be ambiguous at optical limits ($0.25\text{--}0.50\ \mu\text{m/px}$), and deep-learning segmentation models may produce multi-label predictions on the same pixel (e.g., vascular pole overlapping glomerular boundary).

### 3.1 Strict Non-Deletion Policy:
1. **Raw Predictions are Preserved:** Contradictory predictions are **never** resolved by silently deleting pixels or applying unrecorded morphological erosion.
2. **Overlap Diagnostics:** Every inference run computes pairwise overlap pixel counts and fractions in `AnatomicalConsistencyReport`.
3. **Threshold Rules:**
   - Glomerulus vs. Tubule overlap $> 2\%$ of the smaller compartment is flagged as a biological contradiction.
   - Glomerulus vs. Vessel overlap $> 5\%$ of the smaller compartment is flagged.
   - Candidate Interstitium overlapping any excluded structure ($> 0\ \text{px}$) triggers an immediate structural exclusion leak error.

---

## 4. UNKNOWN REGION PRESERVATION POLICY

A frequent flaw in computational pathology is calculating interstitium as a simple binary negative: $\text{Interstitium} = \text{Tissue} - \text{Glomeruli}$. This invalid approach causes all unclassified artefacts, crush zones, and unsegmented vessels to be misclassified as fibrotic interstitium.

### 4.1 Strict Protection of Unclassified Tissue in V4:
1. Pixels with ambiguous optical properties or unclassified identity are captured in `unknown_mask`.
2. The formula for candidate interstitium strictly subtracts $\mathcal{M}_{\text{unknown}}$:
   $$\mathcal{M}_{\text{candidate\_interstitium}} = \mathcal{M}_{\text{tissue}} \setminus \left(\mathcal{M}_{\text{excluded}} \cup \mathcal{M}_{\text{unknown}}\right)$$
3. Reports must explicitly display both the `candidate_interstitial_pixel_count` and the `unclassified_tissue_pixel_count`.

---

## 5. MASK RESAMPLING & INTERPOLATION POLICY

When whole-slide images or multiscale tiles are downsampled or upsampled:
1. **Binary Masks:** Must **never** use bilinear or bicubic interpolation (which creates non-boolean intermediate grey values). Resampling must use either:
   - Nearest-Neighbor interpolation (`cv2.INTER_NEAREST`), OR
   - Area-based thresholded downsampling (`cv2.INTER_AREA`), applying threshold $\ge 0.5$.
2. **Probability Maps:** Bilinear interpolation (`cv2.INTER_LINEAR`) is permitted, followed by explicit clipping to $[0.0, 1.0]$.
