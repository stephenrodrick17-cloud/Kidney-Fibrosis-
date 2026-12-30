# RenalFibro-AI V4 — Anatomical Label Taxonomy & Multi-Compartment Specification

**Document Version**: 4.0.0-DRAFT  
**Status**: APPROVED DESIGN BLUEPRINT (PRE-IMPLEMENTATION)  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Scope**: Pixel-Level Mutually Exclusive Label Definitions for Renal Histopathology  

---

## 1. Objective & Design Philosophy

Accurate computational estimation of interstitial fibrosis (ci / IFTA) requires rigorous separation of renal parenchymal and vascular structures from the intertubular interstitium. Under standard optical microscopy, extracellular matrix (collagen, reticulin, laminin) is present not only in fibrotic interstitial stroma, but also within normal anatomical structures:
- Glomerular mesangial matrix and Bowman's basement membrane.
- Tubular basement membranes (TBM).
- Arteriolar and arterial tunica media and adventitia.

Without precise anatomical compartment segmentation, deep-learning models trained on whole fields inevitably detect these structural extracellular matrices as "fibrosis," producing severe false-positive over-estimation.

This taxonomy defines a **strictly mutually exclusive, exhaustive 9-class pixel-level schema** ($\mathcal{C}_0$ through $\mathcal{C}_8$) for renal biopsy whole-slide images and tiles.

---

## 2. Anatomical Class Definitions & Priority Resolution

To eliminate ambiguous multi-label assignments, pixel classification follows an explicit hierarchical priority order:

| Class ID | Semantic Class Name | Anatomical Definition & Inclusion Criteria | Exclusion Criteria | Priority |
|:---:|---|---|---|:---:|
| $\mathcal{C}_0$ | **Background / Clear Lumina** | Optically empty slide glass, blank resin, and wide tubular/vascular lumen voids (high luminance, low chroma). | Any cellular elements, cilia, proteinaceous casts, debris. | 9 (Lowest) |
| $\mathcal{C}_1$ | **Glomerular Compartment** | Glomerular tuft (capillary loops, podocytes, endothelial cells, mesangium), urinary (Bowman's) space, and parietal epithelial layer of Bowman's capsule. | Periglomerular interstitial stroma; adjacent proximal tubules. | 1 (Highest) |
| $\mathcal{C}_2$ | **Tubular Epithelium** | Proximal convoluted, distal convoluted, collecting duct, and loop of Henle epithelial cells (cytoplasm, brush borders, nuclei). | Tubular lumens, intraluminal casts, tubular basement membranes $>1.5\,\mu\text{m}$ into stroma. | 3 |
| $\mathcal{C}_3$ | **Tubular Lumina & Casts** | Luminal space enclosed within tubular epithelial rings; includes hyaline casts, cellular debris, and red blood cell casts. | Unenclosed background glass voids, interstitial spaces. | 4 |
| $\mathcal{C}_4$ | **Blood Vessels & Endothelium** | Arcuate, interlobular arteries, afferent/efferent arterioles, and venules: endothelial lining, internal elastic lamina, vascular smooth muscle media, and adventitia. | Capillary lumens completely within the interstitium; peritubular capillary sheaths. | 2 |
| $\mathcal{C}_5$ | **Candidate Interstitium** | Extracellular matrix, fibroblasts, mononuclear inflammatory infiltrates, and peritubular capillaries situated *between* tubular basement membranes and outside glomeruli/vessels. | Intraglomerular mesangium, intact tubular cells, vascular muscularis. | 5 |
| $\mathcal{C}_6$ | **Renal Capsule & Perirenal Fat** | Fibrous renal capsule connective tissue and adipose tissue border (when present at specimen margin). | Deep cortical or corticomedullary interstitium. | 6 |
| $\mathcal{C}_7$ | **Foreign Artefacts & Debris** | Edge carbon/soot, dark surgical marker ink, tissue folding wrinkles, crush tears, air bubbles. | Normal hyperchromatic nuclei, microcalcifications. | 0 (Absolute Priority) |
| $\mathcal{C}_8$ | **Unclassified / Boundary Zone** | 1-to-2 pixel optical point-spread gradient transitions along lumen–cell and tissue–glass margins. | Definitively resolved cellular parenchyma or empty glass. | 8 |

---

## 3. Pixel-Level Overlap Resolution Rules

1. **Rule 1 (Artefact Supremacy)**: Any pixel meeting the artefact criteria (extreme dark soot $\text{gray} < 25$, or bright highlighter ink) is assigned to $\mathcal{C}_7$ regardless of underlying morphology.
2. **Rule 2 (Glomerulus Encapsulation)**: The glomerular boundary is drawn along the *outer margin of Bowman's basement membrane*. All internal structures (tuft, mesangial matrix, Bowman's urinary space) belong to $\mathcal{C}_1$ and are excluded from candidate interstitium.
3. **Rule 3 (Tubular Boundary Margin)**: The tubular epithelial boundary extends to the basolateral cell membrane. Thin basement membranes directly adjacent to epithelium are classified as part of the tubular unit $\mathcal{C}_2$ rather than interstitium, preventing false-positive peritubular fibrosis inflation.
4. **Rule 4 (Vascular Adventitial Margin)**: Blood vessels are traced along the outer adventitial border. The muscular wall and lumen belong to $\mathcal{C}_4$.
5. **Rule 5 (Candidate Interstitium Deduction)**: Candidate interstitium $\mathcal{C}_5$ is strictly defined as the residual cortical tissue foreground:
   $$\mathcal{C}_5 = \mathcal{T}_{\text{solid}} \setminus (\mathcal{C}_1 \cup \mathcal{C}_2 \cup \mathcal{C}_3 \cup \mathcal{C}_4 \cup \mathcal{C}_6 \cup \mathcal{C}_7 \cup \mathcal{C}_8)$$

---

## 4. Minimum Quality Requirements & Rejection Gates

Biopsy fields must satisfy strict technical criteria before inclusion in annotation datasets:
- **Optical Focus**: Laplacian variance $\sigma^2_{\text{Lap}} \ge 120.0$. Blurred tiles ($\sigma^2_{\text{Lap}} < 80.0$) are rejected.
- **Tissue Coverage**: Minimum solid tissue area $\ge 20.0\%$ of field.
- **Artefact Threshold**: Maximum foreign artefact area $< 5.0\%$ of field.
- **Section Integrity**: Folds or mechanical tears obscuring $> 10.0\%$ of cortical area trigger tile rejection.

---

## 5. Regulatory and Scientific Non-Claims
- This taxonomy defines computational segmentation boundaries for research engineering.
- "Candidate Interstitium" is an operational computational compartment; it is **NOT** asserted to represent pathologist-certified histopathology truth without expert ground-truth validation.
