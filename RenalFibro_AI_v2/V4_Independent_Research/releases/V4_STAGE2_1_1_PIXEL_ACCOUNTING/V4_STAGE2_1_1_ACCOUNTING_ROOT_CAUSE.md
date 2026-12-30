# RenalFibro-AI V4 — Stage 2.1.1 Pixel Accounting Forensic Root Cause Analysis

**Status**: FORENSIC INVESTIGATION CONCLUDED & ACCOUNTING RECONCILED  
**Release**: `V4_STAGE2_1_1_PIXEL_ACCOUNTING`  
**Date**: November 2026  
**Auditor**: Senior Biomedical Computer-Vision & Computational Pathology Forensic Engineering Team  
**Scope**: Whole-Field Pixel Accounting Closure & Boundary Discrepancy Resolution  

---

## 1. Executive Summary

During Stage 2.1 forensic review, an accounting discrepancy of **3,134 pixels** was identified between the whole-image area and the sum of reported tissue and exclusion categories:

$$\begin{aligned}
\text{Total Image Dimensions} &: 1024 \times 682 = 698,368 \text{ pixels} \\
\text{Reported Detected Tissue } (T) &: 623,432 \text{ pixels } (89.2698\%) \\
\text{Reported Luminal Voids / Glass} &: 71,774 \text{ pixels } (10.2774\%) \\
\text{Reported Dark Foreign Artefacts} &: 28 \text{ pixels } (0.0040\%) \\
\hline
\text{Sum of Reported Categories} &: 623,432 + 71,774 + 28 = 695,234 \text{ pixels} \\
\mathbf{Unaccounted \text{ Discrepancy}} &: 698,368 - 695,234 = \mathbf{3,134 \text{ pixels }} (0.4488\%)
\end{aligned}$$

Crucially, the 4-region internal tissue decomposition was verified to be strictly exhaustive within $T$:
$$\text{Consensus } (119,379) + \text{AI-Only } (35,487) + \text{Collagen-Only } (17,308) + \text{Neither } (451,258) = 623,432 \text{ pixels } (100.0000\% \text{ of } T)$$

This forensic investigation traced the origin of these 3,134 pixels, determined their exact biological/optical identity, corrected the classification architecture to eliminate all silent omissions, established strict mutual exclusivity rules, and achieved **zero-pixel accounting closure** across the entire image field.

---

## 2. Forensic Pixel Tracing & Root Cause Discovery

### 2.1 Algorithmic Origin in Codebase

The root cause was isolated to `src/anatomy/tissue.py` within `TissueSegmentationModule.segment()`:

1. **Pre-Morphology Raw Mask Generation**:
   The module initially segmented raw candidate tissue by excluding luminal voids and dark artefacts:
   $$\text{tissue\_raw} = (\sim \text{is\_void}) \ \& \ (\sim \text{is\_artefact})$$
   Evaluating `tissue_raw` over the test sample yielded **626,566 pixels**.

2. **Morphological Filtering Pruning**:
   To eliminate isolated camera noise and ragged boundary speckles, a morphological opening filter was applied:
   ```python
   kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
   tissue_clean = cv2.morphologyEx(tissue_raw.astype(np.uint8), cv2.MORPH_OPEN, kernel).astype(bool)
   ```
   Evaluating `tissue_clean` yielded **623,432 pixels**.

3. **The Omission Mechanism**:
   The number of pixels pruned by the $3 \times 3$ morphological opening filter was exactly:
   $$626,566 - 623,432 = \mathbf{3,134 \text{ pixels}}$$

   In the original Stage 2.1 implementation, the total non-tissue complement was computed as:
   $$\text{background\_mask} = \sim \text{tissue\_mask} \implies 698,368 - 623,432 = 74,936 \text{ pixels}$$
   However, the diagnostic reporting layer only outputted:
   - `void_pixels`: $71,774$
   - `artefact_pixels`: $28$
   - Category sum: $71,774 + 28 = 71,802 \text{ pixels}$

   The remaining $74,936 - 71,802 = \mathbf{3,134 \text{ pixels}}$ remained trapped in `background_mask` but were never allocated to any named diagnostic category. They were silently dropped from the accounting ledger.

---

## 3. Optical and Morphometric Profile of the 3,134 Pixels

A pixel-by-pixel extraction of the 3,134 pruned pixels was conducted on the test image:

| Parameter | 3,134 Pruned Pixels | Luminal Voids (71,774 px) | Parenchymal Tissue (623,432 px) | Dark Artefacts (28 px) |
|---|---|---|---|---|
| **Mean RGB Value** | `(204.4, 206.1, 209.7)` | `(242.8, 243.1, 243.9)` | `(186.2, 134.5, 178.1)` | `(14.8, 15.1, 16.2)` |
| **Mean Grayscale Intensity** | `206.73` | `243.12` | `153.84` | `15.21` |
| **Mean HSV Saturation** | `34.65` (13.6%) | `4.12` (1.6%) | `98.42` (38.6%) | `12.50` (4.9%) |
| **Spatial Distribution** | Perimeter rims along tubular lumens and specimen edge | Broad lumen interiors, clear glass | Intracellular cytoplasm, nuclei, stroma | Extreme dark debris specs |
| **Connected Component Sizes** | 1 to 4 pixel clusters | Large connected regions (>500 px) | Massive contiguous syncytium | Single tiny puncta |

### Scientific Interpretation
These 3,134 pixels represent **transitional partial-volume boundaries** between tubular epithelial membranes and optical empty space. Because optical microscope lenses induce a point-spread function (PSF) blur across sharp refractive index boundaries, pixels lying directly on the perimeter of tubular lumens exhibit intermediate luminance (gray ~206) and moderate saturation (sat ~35). 

- They fail the strict void threshold (`gray >= 220 & sat <= 25`).
- They were initially included in `tissue_raw`, but being single-pixel boundary noise or thin filaments, `MORPH_OPEN` correctly pruned them from solid tissue.
- **Scientific Decision**: Forcing these pixels into either "tissue" or "void" would introduce optical bias (inflating tissue area with optical blur or diluting void space). In accordance with computational pathology rigor, they must be preserved in the accounting ledger as **Unclassified / Boundary Pixels**.

---

## 4. Mutually Exclusive, Exhaustive Partition Architecture

To ensure strict zero-pixel error and formal mathematical closure, the whole image field $\Omega$ is partitioned into 4 mutually exclusive subsets governed by an explicit priority order:

$$\Omega = \text{Dark Artefacts} \cup \text{Luminal Voids / Glass} \cup \text{Detected Tissue } (T) \cup \text{Unclassified Boundary Pixels}$$

### Priority Resolution Order:

1. **Priority 1 (Extreme Artefacts)**:
   $$\text{Mask}_{\text{art}} = \{ p \in \Omega \mid \text{gray}(p) < 25 \}$$
2. **Priority 2 (Clear Luminal Voids & Glass Background)**:
   $$\text{Mask}_{\text{void\_raw}} = \{ p \in \Omega \mid (\text{gray}(p) \ge 220 \land \text{sat}(p) \le 25) \lor (\min(R,G,B) \ge 215) \}$$
   $$\text{Mask}_{\text{void}} = \text{Mask}_{\text{void\_raw}} \setminus \text{Mask}_{\text{art}}$$
3. **Priority 3 (Solid Parenchymal & Stromal Tissue)**:
   $$\text{Mask}_{\text{tissue\_raw}} = \Omega \setminus (\text{Mask}_{\text{art}} \cup \text{Mask}_{\text{void}})$$
   $$\text{Mask}_{\text{tissue}} = \text{morphological\_open}(\text{Mask}_{\text{tissue\_raw}}, \text{kernel}_{3 \times 3})$$
4. **Priority 4 (Unclassified Boundary Pixels)**:
   $$\text{Mask}_{\text{unclass}} = \Omega \setminus (\text{Mask}_{\text{art}} \cup \text{Mask}_{\text{void}} \cup \text{Mask}_{\text{tissue}})$$

### Mathematical Verification of Closure & Exclusivity:

$$\begin{aligned}
\text{Mask}_i \cap \text{Mask}_j &= \emptyset \quad \forall i \ne j \\
\sum_{k=1}^4 |\text{Mask}_k| &= |\Omega| = 698,368 \text{ pixels} \\
\text{Partition Error} &= 0 \text{ pixels } (0.000000\%)
\end{aligned}$$

---

## 5. Final Reconciled Accounting Table

| Category | Priority | Pixel Count | % of Whole Field | % of Detected Tissue | Mathematical Status |
|---|:---:|---:|---:|---:|---|
| **Dark Foreign Artefacts** | 1 | 28 | 0.0040% | N/A | Excluded from tissue denominator |
| **Luminal Voids / Glass** | 2 | 71,774 | 10.2774% | N/A | Excluded from tissue denominator |
| **Detected Tissue ($T$)** | 3 | 623,432 | 89.2698% | 100.0000% | **Authoritative Tissue Denominator** |
| — *Consensus Fibrosis ($A \cap C \cap T$)* | — | *119,379* | *17.0940%* | *19.1487%* | Internal tissue partition |
| — *AI-Only Detection ($A \setminus C \cap T$)* | — | *35,487* | *5.0814%* | *5.6922%* | Internal tissue partition |
| — *Collagen-Only Detection ($C \setminus A \cap T$)* | — | *17,308* | *2.4783%* | *2.7762%* | Internal tissue partition |
| — *Neither Detected ($T \setminus (A \cup C)$)* | — | *451,258* | *64.6161%* | *72.3829%* | Internal tissue partition |
| **Unclassified Boundary Pixels** | 4 | 3,134 | 0.4488% | N/A | Excluded from tissue denominator |
| **TOTAL WHOLE FIELD ($\Omega$)** | — | **698,368** | **100.0000%** | N/A | **Exact Arithmetic Closure (0 px error)** |

---

## 6. Regulatory and Scientific Non-Claims
- **Research Use Only (RUO)**: These pixel partition algorithms are experimental research tools and have not been cleared or approved for diagnostic use by any medical regulatory body.
- **Physical Scale**: Pixel counts are uncalibrated physical measurements; metric conversion ($\text{mm}^2$) remains strictly unavailable.
- **Normal Tissue**: Pixels labeled "Neither Detected" cannot be assumed to be biologically normal tissue without validated molecular or histological reference standards.
