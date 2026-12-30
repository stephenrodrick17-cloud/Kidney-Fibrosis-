# RenalFibro-AI V4 — Candidate Interstitium Specification & Mathematical Framework

**Document Version**: 4.0.0-DRAFT  
**Status**: APPROVED MATHEMATICAL SPECIFICATION  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Scope**: Transparent Mathematical Deduction of Interstitial Denominator  

---

## 1. Scientific Objective

The primary diagnostic metric for renal chronic kidney disease staging is **interstitial fibrosis and tubular atrophy (ci / ct / IFTA)**. In computational pathology, fibrosis must be normalized against the **true interstitial compartment**, not the whole biopsy tissue or whole image canvas.

Normalizing against whole tissue artificially dilutes fibrosis percentage by including tubular epithelial volume and glomeruli. Conversely, omitting non-interstitial structures causes false-positive fibrosis attribution when stain deconvolution picks up normal basement membranes.

This document establishes the **Candidate Interstitium Framework** ($\mathcal{I}$): an objective, deterministic mathematical deduction for isolating interstitial stroma.

---

## 2. Mathematical Formulation

Let the entire digital biopsy field be $\Omega \subset \mathbb{R}^2$.

### 2.1 Component Definitions:
1. **Detected Solid Tissue ($\mathcal{T}_{\text{solid}}$)**:
   $$\mathcal{T}_{\text{solid}} = \text{TissueSegmentationModule}(\Omega)$$
   Excludes clear glass, open lumens, and foreign soot artefacts.

2. **Glomerular Exclusion Zone ($\mathcal{G}_{\text{ex}}$)**:
   $$\mathcal{G}_{\text{ex}} = \mathcal{G} \oplus \mathcal{K}_{\text{glom\_margin}}$$
   where $\mathcal{G}$ is the segmented glomerular compartment (tuft + Bowman's space + capsule), and $\oplus \mathcal{K}_{\text{glom\_margin}}$ represents a morphological dilation with a radius $r = 1.5\,\mu\text{m}$ (6 pixels at $40\times$) to prevent periglomerular capsular collagen from leaking into the interstitial denominator.

3. **Tubular Parenchymal Exclusion Zone ($\mathcal{T}_{\text{ex}}$)**:
   $$\mathcal{T}_{\text{ex}} = \mathcal{T}_{\text{epithelium}} \cup \mathcal{T}_{\text{lumen}}$$
   Encompasses all segmented tubular epithelial cytoplasm, nuclei, and enclosed luminal spaces.

4. **Vascular Exclusion Zone ($\mathcal{V}_{\text{ex}}$)**:
   $$\mathcal{V}_{\text{ex}} = \mathcal{V}_{\text{wall}} \cup \mathcal{V}_{\text{lumen}} \oplus \mathcal{K}_{\text{vessel\_margin}}$$
   where $\mathcal{K}_{\text{vessel\_margin}}$ represents a $1.25\,\mu\text{m}$ adventitial safety dilation buffer.

5. **Unclassified & Ambiguous Boundaries ($\mathcal{U}$)**:
   $$\mathcal{U} = \text{BoundaryZone}(\Omega)$$
   Optical point-spread partial-volume pixels pruned during morphological opening.

6. **Artefacts and Folds ($\mathcal{A}$)**:
   Dark carbon soot, marker ink, and tissue folds.

---

### 2.2 Formal Candidate Interstitium Equation:

$$\mathcal{I}_{\text{candidate}} = \mathcal{T}_{\text{solid}} \setminus \left( \mathcal{G}_{\text{ex}} \cup \mathcal{T}_{\text{ex}} \cup \mathcal{V}_{\text{ex}} \cup \mathcal{U} \cup \mathcal{A} \right)$$

### 2.3 Mathematical Properties & Guarantees:
1. **Sub-Domain Boundedness**: $\mathcal{I}_{\text{candidate}} \subseteq \mathcal{T}_{\text{solid}} \subset \Omega$.
2. **Strict Mutual Exclusivity**:
   $$\mathcal{I}_{\text{candidate}} \cap \mathcal{G}_{\text{ex}} = \emptyset, \quad \mathcal{I}_{\text{candidate}} \cap \mathcal{T}_{\text{ex}} = \emptyset, \quad \mathcal{I}_{\text{candidate}} \cap \mathcal{V}_{\text{ex}} = \emptyset, \quad \mathcal{I}_{\text{candidate}} \cap \mathcal{U} = \emptyset$$
3. **No Silent Reclassification**: Unclassified boundary pixels ($\mathcal{U}$) are **never** absorbed into candidate interstitium; they remain explicitly excluded to prevent optical blur bias.

---

## 3. Denominator Governance & Clinical Metric Reporting

When anatomical segmentation modules are available, the platform computes two distinct, unambiguous fibrosis indices:

### Metric 1: True Interstitial Fibrosis Fraction (ci-Index)
$$\text{ci-Index} = \frac{|\text{Fibrosis} \cap \mathcal{I}_{\text{candidate}}|}{|\mathcal{I}_{\text{candidate}}|} \times 100\%$$
- **Numerator**: Fibrosis detected strictly within the candidate interstitium.
- **Denominator**: Total candidate interstitium area $|\mathcal{I}_{\text{candidate}}|$.
- **Clinical Meaning**: Direct computational analogue to pathologist Banff ci scoring.

### Metric 2: Whole-Cortical Fibrosis Burden
$$\text{Cortical-Burden} = \frac{|\text{Fibrosis} \cap \mathcal{T}_{\text{cortex}}|}{|\mathcal{T}_{\text{cortex}}|} \times 100\%$$
- **Numerator**: Total fibrosis detected within cortical tissue.
- **Denominator**: Total cortical tissue area $|\mathcal{T}_{\text{cortex}}|$.

---

## 4. Current Operational Status & Non-Claims

- **Current Status**: **SPECIFICATION COMPLETE / DOWNSTREAM BLOCKED**.
  Because validated, permissioned segmentation models for $\mathcal{G}$, $\mathcal{T}$, and $\mathcal{V}$ are not yet resident in the workspace, the production engine must continue to return:
  $$\text{eligible\_interstitium\_mask} = \mathbf{None}$$
  $$\text{availability\_status} = \mathbf{UNAVAILABLE}$$
- **Non-Claims**: The candidate interstitium is an operational computational compartment. It must **never** be presented as pathologist-validated interstitial tissue until verified against gold-standard annotated cohorts.
