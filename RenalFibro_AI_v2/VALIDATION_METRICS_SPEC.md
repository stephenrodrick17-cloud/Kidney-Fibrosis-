# VALIDATION METRICS AND STATISTICAL EVALUATION SPECIFICATION
## RenalFibro-AI (v2) Expert-versus-AI Validation Engine

**Module Location:** `src/validation/comparison.py`  
**Compliance Standards:** CLSI EP09-A3 (Measurement Procedure Comparison), STARD-AI, DECIDE-AI  
**Package Version:** 1.0  
**Status:** Implemented & Verified  

---

## 1. Scope and Objective

This specification establishes the statistical, mathematical, and algorithmic requirements for validating `RenalFibro-AI` predictions against board-certified pathologist reference annotations.

It details:
1. Pixel-level spatial overlap metrics (Dice, IoU, Precision, Recall, Specificity).
2. Area fraction concordance and error quantification (Bias, MAE, RMSE).
3. Statistical correlation, agreement, and limits of agreement (Pearson $r$, Spearman $\rho$, Lin's CCC, Bland-Altman LoA).
4. Multi-level cohort aggregation rules (Image-Macro vs. Patient-Macro).
5. Non-assumption policies for missing reference annotations.

---

## 2. Pixel-Level Segmentation Overlap Metrics

All pixel evaluations are constrained to the valid eligible tissue mask $T$. Non-tissue background and excluded artefacts are strictly omitted from both numerator and denominator.

### 2.1 Confusion Matrix Elements
- **True Positives ($\text{TP}$):** Number of pixels where both AI prediction ($P$) and expert reference ($R$) are positive within eligible tissue ($T$):
  $$\text{TP} = \sum_{i \in T} (P_i \land R_i)$$
- **False Positives ($\text{FP}$):**
  $$\text{FP} = \sum_{i \in T} (P_i \land \neg R_i)$$
- **False Negatives ($\text{FN}$):**
  $$\text{FN} = \sum_{i \in T} (\neg P_i \land R_i)$$
- **True Negatives ($\text{TN}$):**
  $$\text{TN} = \sum_{i \in T} (\neg P_i \land \neg R_i) = |T| - (\text{TP} + \text{FP} + \text{FN})$$

### 2.2 Dice Similarity Coefficient (DSC / F1-Score)
$$\text{Dice} = \frac{2 \times \text{TP}}{2 \times \text{TP} + \text{FP} + \text{FN}}$$
*Edge Case Handling:*
- If $\text{TP} + \text{FN} = 0$ and $\text{TP} + \text{FP} = 0$ (mutual absence of the lesion/structure in tissue): $\text{Dice} = 1.0$.
- If one source is positive while the other is completely zero: $\text{Dice} = 0.0$.

### 2.3 Intersection over Union (IoU / Jaccard Index)
$$\text{IoU} = \frac{\text{TP}}{\text{TP} + \text{FP} + \text{FN}}$$
- If mutual absence: $\text{IoU} = 1.0$.

### 2.4 Diagnostic Sensitivity, Specificity, and Precision
$$\text{Sensitivity (Recall)} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \quad \text{Specificity} = \frac{\text{TN}}{\text{TN} + \text{FP}}, \quad \text{Precision (PPV)} = \frac{\text{TP}}{\text{TP} + \text{FP}}$$

---

## 3. Area Fraction Concordance Metrics

The primary clinical surrogate reported by RenalFibro-AI is the **interstitial fibrosis area fraction (%)**:

### 3.1 Area Fractions
$$\text{Area}_{\text{ref}} = \frac{\text{TP} + \text{FN}}{|T|} \times 100, \quad \text{Area}_{\text{pred}} = \frac{\text{TP} + \text{FP}}{|T|} \times 100$$

### 3.2 Error Metrics (in Percentage Points, pp)
- **Error / Bias:**
  $$\Delta_i = \text{Area}_{\text{pred}, i} - \text{Area}_{\text{ref}, i}$$
- **Mean Bias:**
  $$\text{Mean Bias} = \frac{1}{N} \sum_{i=1}^N \Delta_i$$
- **Mean Absolute Error (MAE):**
  $$\text{MAE} = \frac{1}{N} \sum_{i=1}^N |\Delta_i|$$
- **Root Mean Square Error (RMSE):**
  $$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{i=1}^N \Delta_i^2}$$

---

## 4. Statistical Agreement and Correlation

### 4.1 Pearson Linear Correlation ($r$)
$$r = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sqrt{\sum (x_i - \bar{x})^2 \sum (y_i - \bar{y})^2}}$$

### 4.2 Spearman Rank Correlation ($\rho$)
Calculated as the Pearson correlation between rank-transformed values of reference and predicted area fractions:
$$\rho = 1 - \frac{6 \sum d_i^2}{N(N^2 - 1)}$$

### 4.3 Lin's Concordance Correlation Coefficient (CCC / $\rho_c$)
Evaluates both precision (closeness to the best-fit line) and accuracy (closeness of the best-fit line to the $45^\circ$ line of identity):
$$\rho_c = \frac{2 \rho \sigma_x \sigma_y}{\sigma_x^2 + \sigma_y^2 + (\mu_x - \mu_y)^2}$$
where $\mu_x, \mu_y$ are means and $\sigma_x^2, \sigma_y^2$ are sample variances.

### 4.4 Bland-Altman Limits of Agreement (LoA)
Evaluates agreement and detects systematic proportional or fixed bias between expert and AI measurements:
$$\text{Bias} = \bar{\Delta} = \frac{1}{N} \sum_{i=1}^N (y_i - x_i)$$
$$\text{SD}_{\text{diff}} = \sqrt{\frac{1}{N-1} \sum_{i=1}^N (\Delta_i - \bar{\Delta})^2}$$
$$\text{LoA}_{\text{lower}} = \bar{\Delta} - 1.96 \times \text{SD}_{\text{diff}}, \quad \text{LoA}_{\text{upper}} = \bar{\Delta} + 1.96 \times \text{SD}_{\text{diff}}$$

---

## 5. Cohort Aggregation Hierarchies

### 5.1 Image-Macro Aggregation
Treats every image/tile as an independent observation:
$$\text{Metric}_{\text{image-macro}} = \frac{1}{N_{\text{evaluated}}} \sum_{i=1}^{N_{\text{evaluated}}} \text{Metric}_i$$

### 5.2 Patient-Macro Aggregation
Treats the patient as the primary statistical unit. When patients have multiple slide levels or multiple field crops, intra-patient measurements are averaged first:
$$\text{Metric}_{\text{patient}, p} = \frac{1}{K_p} \sum_{j=1}^{K_p} \text{Metric}_{p, j}$$
$$\text{Metric}_{\text{patient-macro}} = \frac{1}{P} \sum_{p=1}^P \text{Metric}_{\text{patient}, p}$$
This prevents over-represented patients from skewing the reported cohort performance.

---

## 6. Missing Annotation Policy (Strict Non-Assumption)

1. If an expert reference mask for a specific class is not provided (`ref_mask is None`), the engine sets:
   - `available = False`
   - `status = "UNAVAILABLE_NO_REFERENCE"`
   - `dice = None`, `iou = None`, `precision = None`, `recall = None`
   - `reference_area_fraction = None`, `predicted_area_fraction = None`
2. Missing samples are **excluded from the cohort numerator and denominator**.
3. Under no circumstances does the engine substitute a zero (`0%`) for a missing annotation.
