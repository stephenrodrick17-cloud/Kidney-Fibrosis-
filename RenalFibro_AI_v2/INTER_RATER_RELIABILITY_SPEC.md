# INTER-RATER RELIABILITY SPECIFICATION
## RenalFibro-AI (v2) Concordance and Observer Variability Engine

**Document Version:** 1.0  
**Status:** Specified & Implemented  
**Date:** 2026-11-19  
**System Location:** `src/validation/inter_rater.py`  
**Reference Standards:** Fleiss et al. (Statistical Methods for Rates and Proportions), Bland & Altman (Lancet 1986)  

---

## 1. Overview and Scope

Pathologist interpretation of renal interstitial fibrosis exhibits well-documented inter-observer variability. This specification defines the mathematical indices and aggregation methods used to measure **inter-rater concordance between two independent pathologists** before adjudicating clinical ground truth.

---

## 2. Mathematical Formulations

### 2.1 Spatial Overlap Metrics
For masks $M_1$ (Rater 1) and $M_2$ (Rater 2) evaluated within eligible tissue mask $T$:
- **True Positive Concordance ($\text{TP}$):** $M_1 \land M_2 \land T$
- **Rater 1 Positive Area ($A_1$):** $\frac{\sum (M_1 \land T)}{|T|} \times 100$
- **Rater 2 Positive Area ($A_2$):** $\frac{\sum (M_2 \land T)}{|T|} \times 100$

$$\text{Dice} = \frac{2 \times \sum (M_1 \land M_2 \land T)}{\sum (M_1 \land T) + \sum (M_2 \land T)}$$
$$\text{IoU} = \frac{\sum (M_1 \land M_2 \land T)}{\sum ((M_1 \lor M_2) \land T)}$$

*Edge Case Handling:* If $A_1 = 0$ and $A_2 = 0$ (mutual absence), $\text{Dice} = 1.0, \text{IoU} = 1.0$. If one is zero and the other positive, $\text{Dice} = 0.0, \text{IoU} = 0.0$.

### 2.2 Area Fraction Discrepancy
- **Absolute Area Difference:** $|\Delta A| = |A_1 - A_2|$ (in percentage points, pp).
- **Relative Difference:**
  $$\text{RelDiff} = \frac{|A_1 - A_2|}{\max(A_1, A_2, 10^{-6})} \times 100\quad (\%)$$

### 2.3 Pixel-Level Cohen's Kappa ($\kappa$)
Evaluates chance-corrected categorical agreement across all evaluated pixels:
$$\kappa = \frac{p_o - p_e}{1 - p_e}$$
where:
$$p_o = \frac{\text{Concordant Positives} + \text{Concordant Negatives}}{|T|}$$
$$p_e = (p_{r1, \text{pos}} \times p_{r2, \text{pos}}) + (p_{r1, \text{neg}} \times p_{r2, \text{neg}})$$

### 2.4 Bland-Altman Limits of Agreement (LoA)
Evaluates systematic bias and dispersion between the two observers:
$$\text{Bias} = \bar{d} = \frac{1}{N} \sum_{i=1}^N (A_{1, i} - A_{2, i})$$
$$\text{SD}_{\text{diff}} = \sqrt{\frac{1}{N-1} \sum_{i=1}^N (d_i - \bar{d})^2}$$
$$\text{LoA}_{\text{lower}} = \bar{d} - 1.96 \times \text{SD}_{\text{diff}}, \quad \text{LoA}_{\text{upper}} = \bar{d} + 1.96 \times \text{SD}_{\text{diff}}$$

---

## 3. Hierarchical Cohort Aggregation (Patient-Macro vs. Image-Macro)

When individual patients contribute multiple biopsy sections or fields:
- **Image-Macro:** Simple mean over all evaluated images:
  $$\text{Dice}_{\text{image}} = \frac{1}{N_{\text{images}}} \sum_{i=1}^{N_{\text{images}}} \text{Dice}_i$$
- **Patient-Macro:** Two-stage hierarchical mean preventing patient clustering:
  $$\text{Dice}_{\text{patient}} = \frac{1}{N_{\text{patients}}} \sum_{p=1}^{N_{\text{patients}}} \left( \frac{1}{N_p} \sum_{j=1}^{N_p} \text{Dice}_{p, j} \right)$$

---

## 4. Verification Evidence

- `test_inter_rater_agreement_metrics`: Confirms exact calculation of Dice (0.50), IoU (0.333), and Cohen's kappa on known partial overlap.
- `test_inter_rater_missing_annotations`: Confirms strict non-assumption when a rater omits a class (`available=False`, `status="UNAVAILABLE_MISSING_RATER"`).
- `test_inter_rater_cohort_patient_level_aggregation`: Confirms independent patient grouping ($0.65$ patient macro vs $0.70$ image macro).
