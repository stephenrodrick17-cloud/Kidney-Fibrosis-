# METRIC AND EDGE-CASE VALIDATION AUDIT
## RenalFibro-AI (v2) Expert-versus-AI Validation Engine

**Document Version:** 1.0  
**Status:** Audited, Specified & Verified  
**Date:** 2026-11-19  
**System Location:** `src/validation/comparison.py`, `src/validation/provenance_tracker.py`  
**Compliance Standards:** CLSI EP09-A3, STARD-AI, DECIDE-AI  

---

## 1. Executive Summary

Evaluation metrics in digital pathology are highly vulnerable to boundary edge cases, including sparse pathological lesions, complete absence of pathology in normal tissue sections, missing expert annotations, and resolution discrepancies.

This audit details the mathematical handling and unit test verification for **8 critical validation edge cases** in `RenalFibro-AI`:
1. Both masks empty (mutual absence of lesion in normal tissue).
2. AI mask empty, reference nonempty (false negative omission).
3. Reference mask empty, AI nonempty (false positive over-segmentation).
4. Missing patient identifiers (safe independent fallback).
5. Multiple images from the same patient (patient-macro hierarchical aggregation).
6. Missing reference annotations (strict non-assumption, `available=False`).
7. Multi-resolution alignment between AI prediction and expert reference.
8. Invalid or mismatched mask dimensions.

---

## 2. Mathematical Definition of Boundary Edge Cases

### 2.1 Case 1: Mutual Absence (Both Masks Empty in Tissue)
When an expert reviews a normal renal cortex section and marks 0 pixels of interstitial fibrosis, and the AI correctly predicts 0 pixels:
- **Confusion Matrix:** $\text{TP} = 0, \text{FP} = 0, \text{FN} = 0, \text{TN} = |T|$.
- **Mathematical Handling:**
  $$\text{Dice} = 1.0, \quad \text{IoU} = 1.0, \quad \text{Precision} = 1.0, \quad \text{Recall} = 1.0, \quad \text{Specificity} = 1.0$$
  $$\text{Area}_{\text{ref}} = 0.0\%, \quad \text{Area}_{\text{pred}} = 0.0\%, \quad \text{Bias} = 0.0\ \text{pp}, \quad \text{MAE} = 0.0\ \text{pp}$$
- **Rationale:** A naive $\frac{2\text{TP}}{2\text{TP}+\text{FP}+\text{FN}}$ formula yields $\frac{0}{0}$. Assigning 1.0 correctly rewards the system for perfect diagnostic specificity on healthy normal tissue.

### 2.2 Case 2: Complete False Negative Omission (AI Empty, Reference Nonempty)
When the expert marks a positive lesion ($R > 0$) but the AI fails to detect any positive pixels ($P = 0$):
- **Confusion Matrix:** $\text{TP} = 0, \text{FP} = 0, \text{FN} = R, \text{TN} = |T| - R$.
- **Mathematical Handling:**
  $$\text{Dice} = 0.0, \quad \text{IoU} = 0.0, \quad \text{Recall} = 0.0, \quad \text{Precision} = 0.0$$
  $$\text{Area}_{\text{ref}} = \frac{R}{|T|} \times 100, \quad \text{Area}_{\text{pred}} = 0.0\%, \quad \text{Bias} = -\text{Area}_{\text{ref}}$$
- **Rationale:** Fails to recover any lesion area; sensitivity is zero.

### 2.3 Case 3: Complete False Positive Over-Segmentation (Reference Empty, AI Nonempty)
When the reference is normal ($R = 0$) but the AI hallucinates or predicts positive pixels ($P > 0$):
- **Confusion Matrix:** $\text{TP} = 0, \text{FP} = P, \text{FN} = 0, \text{TN} = |T| - P$.
- **Mathematical Handling:**
  $$\text{Dice} = 0.0, \quad \text{IoU} = 0.0, \quad \text{Precision} = 0.0, \quad \text{Recall} = 0.0$$
  $$\text{Area}_{\text{ref}} = 0.0\%, \quad \text{Area}_{\text{pred}} = \frac{P}{|T|} \times 100, \quad \text{Bias} = +\text{Area}_{\text{pred}}$$
- **Rationale:** Zero precision; penalizes false alarm over-segmentation.

### 2.4 Case 4: Missing Patient Identifiers
In retrospective open cohorts, `patient_id` may be omitted or empty:
- **Flawed Approach:** Collapsing all samples with `patient_id=None` into a single bucket `"unspecified"`, giving one patient infinite weight in patient-macro statistics.
- **Implemented Fix:** Safe fallback: `pid = r.patient_id or r.slide_id or f"unspecified_sample_{idx}"`. If both patient and slide IDs are absent, each sample is treated as its own independent observational unit.

### 2.5 Case 5: Multi-Slide Patient Clustering (Patient-Macro vs. Image-Macro)
When patients have multiple biopsy sections (e.g. Patient 1 has 10 biopsy tiles, Patient 2 has 1 biopsy tile):
- **Image-Macro:** Averages over all 11 tiles (giving Patient 1 91% of the weight).
- **Patient-Macro:** Averages within Patient 1 ($N=10$) first, then takes the unweighted average between Patient 1 and Patient 2 (50% weight each).
- **Formula:**
  $$\text{Metric}_{\text{patient-macro}} = \frac{1}{P} \sum_{p=1}^P \left( \frac{1}{K_p} \sum_{j=1}^{K_p} \text{Metric}_{p, j} \right)$$

### 2.6 Case 6: Missing Reference Annotations (Strict Non-Assumption)
If an expert does not annotate a specific compartment (e.g. only glomeruli are traced, tubules are left unannotated):
- **Strict Rule:**
  `available = False`, `status = "UNAVAILABLE_NO_REFERENCE"`.
  All overlap metrics and area fractions are set to `None`.
- **Cohort Impact:** Missing samples are completely excluded from the cohort average. They are **never substituted with 0%**.

### 2.7 Case 7: Multi-Resolution Alignment (`align_and_compare_expert_vs_ai`)
When expert annotations are provided at Level 0 ($1000 \times 1000$) but AI inference was computed at downsampled resolution ($500 \times 500$):
- If `allow_resampling=False`: Refuses cleanly with `status = "REFUSED_SHAPE_MISMATCH"`.
- If `allow_resampling=True`: Nearest-neighbor interpolates (`cv2.INTER_NEAREST`) the reference mask to the AI prediction grid, logging the exact source and target resolutions in `res.notes`.

---

## 3. Automated Test Evidence

| Test Function | Location | Verifies | Result |
| :--- | :--- | :--- | :---: |
| `test_metric_edge_cases_empty_and_one_sided` | `test_stage3d_edge_cases_and_coordinates.py` | Mutual absence, AI-empty, Ref-empty | PASSED |
| `test_metric_missing_patient_identifiers` | `test_stage3d_edge_cases_and_coordinates.py` | Patient-macro grouping with `None` IDs | PASSED |
| `test_multi_resolution_alignment_and_refusal` | `test_stage3d_edge_cases_and_coordinates.py` | Nearest-neighbor resize & shape refusal | PASSED |
| `test_compare_expert_vs_ai_missing_annotation`| `test_expert_validation_metrics.py` | Strict non-assumption (`available=False`) | PASSED |
| `test_cohort_summary_and_patient_macro_aggregation`| `test_expert_validation_metrics.py` | Multi-slide patient aggregation & CCC | PASSED |
