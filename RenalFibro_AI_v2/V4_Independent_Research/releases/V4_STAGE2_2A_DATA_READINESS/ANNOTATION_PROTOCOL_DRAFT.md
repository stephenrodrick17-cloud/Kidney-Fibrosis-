# RenalFibro-AI V4 — Annotation Protocol Draft & Pathologist Review Workflow

**Document Version**: 4.0.0-DRAFT  
**Status**: APPROVED PROTOCOL SPECIFICATION  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Target Roles**: Annotating Biomedical Engineers, Quality Assurance Reviewers, Consulting Pathologists  

---

## 1. Scope & Purpose

This protocol specifies the operational workflow, annotation tools, inter-rater reliability standards, and quality-assurance sign-off gates required to generate gold-standard ground-truth masks for renal compartment segmentation (Glomeruli, Tubules, Blood Vessels).

---

## 2. Annotator Roles & Hierarchy

To ensure scientific defensibility and avoid single-annotator bias:
1. **Primary Annotator (Level 1)**: Trained digital histopathology engineer or junior pathology researcher. Traces polygonal boundaries using standardized software (QuPath / CVAT / DSA) at $\ge 20\times$ optical magnification.
2. **Quality Auditor (Level 2)**: Senior biomedical engineer. Evaluates topology (no self-intersections, no holes in solid tissue, correct class IDs, zero cross-class overlap).
3. **Adjudicating Nephropathologist (Level 3)**: Board-certified renal pathologist. Inspects ambiguous structures (atrophic vs sclerosed glomeruli, severely damaged tubules, oblique tangential vessel sections), adjudicates discordances, and signs off on the dataset split.

---

## 3. Step-by-Step Annotation Procedures

### 3.1 Glomerulus Outlining ($\mathcal{C}_1$)
- **Magnification**: Annotate at $20\times$ or $40\times$ zoom ($0.25\text{--}0.50\,\mu\text{m/px}$).
- **Boundary Placement**: Place polygon vertices along the outer contour of Bowman's basement membrane.
- **Vascular Pole Handling**: Terminate the glomerular boundary across the neck where the afferent/efferent arteriole enters. Do not follow arterioles outward.
- **Sclerotic Glomeruli (Glomerulosclerosis)**: Completely sclerosed (obsoletin) glomeruli are included in $\mathcal{C}_1$ with attribute tag `sclerotic=True`.

### 3.2 Blood Vessel Outlining ($\mathcal{C}_4$)
- **Structures Included**: Arcuate arteries, interlobular arteries, afferent/efferent arterioles, interlobular veins.
- **Boundary Placement**: Outline the outer boundary of the adventitial connective tissue sheath.
- **Capillaries**: Peritubular capillaries ($< 10\,\mu\text{m}$ diameter) embedded in the interstitium are NOT individually traced; they are absorbed into candidate interstitium.

### 3.3 Tubular Structure Outlining ($\mathcal{C}_2$ & $\mathcal{C}_3$)
- **Epithelial Unit**: Outline each individual tubule ring along the basolateral membrane.
- **Lumen Separation**: If lumen diameter exceeds $5\,\mu\text{m}$, trace inner apical border as $\mathcal{C}_3$ (Tubular Lumen); otherwise label entire tubule profile as $\mathcal{C}_2$.
- **Tubular Atrophy**: Tubules with thickened, wrinkled basement membranes and flattened epithelium are retained in $\mathcal{C}_2$ with attribute tag `atrophic=True`.

---

## 4. Annotator Agreement Strategy & Acceptance Thresholds

For every training/validation cohort, a random subset of $\ge 20\%$ of tiles must be independently annotated by at least two blinded annotators:
1. **Spatial Concordance Metric**:
   $$\text{Dice}(A_1, A_2) = \frac{2 |A_1 \cap A_2|}{|A_1| + |A_2|}$$
2. **Minimum Acceptance Thresholds**:
   - **Glomeruli**: Pairwise Dice $\ge 0.90$; Object Detection F1-score $\ge 0.95$.
   - **Tubules**: Pairwise Dice $\ge 0.85$; IoU $\ge 0.75$.
   - **Blood Vessels**: Pairwise Dice $\ge 0.82$.
   - **Candidate Interstitium**: Spatial agreement $\ge 0.80$.
3. **Discordance Resolution**: If pairwise Dice falls below threshold, the adjudicating pathologist inspects the overlay in a live consensus session. The consensus boundary is frozen and recorded with provenance `PATHOLOGIST_ADJUDICATED`.

---

## 5. Data Governance & Review Workflow

```
[Raw WSI Tile] 
      │
      ▼
[Automated QC Check] ──(Fail: Blur / Fold / Blank)──> [REJECTED TILE]
      │ (Pass)
      ▼
[Primary Annotation (L1)]
      │
      ▼
[Topology & Overlap Script (L2)] ──(Fail: Overlaps / Holes)──> [CORRECTION LOOP]
      │ (Pass)
      ▼
[Blind Double-Annotation (20% Split)] ──(Dice < Threshold)──> [PATHOLOGIST ADJUDICATION (L3)]
      │ (Dice >= Threshold)
      ▼
[Certified Golden Dataset]
```

---

## 6. Prohibited Practices
- **No Hallucinated Polygons**: Annotators must not guess contours through obscured folds or severe out-of-focus blurs.
- **No Inferred Sclerosis**: Structures must not be marked as fibrotic without explicit chromophore staining or collagen expansion.
