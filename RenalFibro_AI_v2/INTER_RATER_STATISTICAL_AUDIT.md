# INTER-RATER STATISTICAL AUDIT
**RenalFibro-AI v2 — Statistical Reliability and Independence**  
**Audit Date:** 2026-11-19  
**Status:** COMPLETE — HARDENED & VERIFIED  

---

## 1. Executive Summary & Statistical Objectives

Inter-rater reliability analysis quantifies agreement between independent observers (pathologist vs. pathologist, or pathologist vs. AI model). In biomedical histopathology, naive statistical pooling often introduces substantial bias due to clustered sampling (multiple biopsy cores, sections, or fields from a single subject).

This audit evaluated the statistical rigor, independence assumptions, and confidence interval formulations implemented in `src/validation/inter_rater.py`.

---

## 2. Statistical Methodology & Formulations

### 2.1 Two-Stage Hierarchical Patient-Macro Aggregation
When evaluating clinical cohorts, individual patients frequently contribute varying numbers of biopsy slides or fields. 

- **Naive Image-Level Pooling (Flawed):**
  If Patient $A$ contributes $10$ slides and Patient $B$ contributes $1$ slide, unweighted image pooling assigns $91\%$ of the cohort weighting to Patient $A$, violating the assumption of independent and identically distributed (i.i.d.) observations.
- **Hierarchical Patient-Macro Aggregation (Implemented):**
  Let $P$ denote the set of unique patients, and $S_p$ denote the set of biopsy samples belonging to patient $p \in P$. The patient-specific mean agreement metric $\bar{M}_p$ is:
  $$\bar{M}_p = \frac{1}{|S_p|} \sum_{s \in S_p} M_{p,s}$$
  The cohort-level patient-macro metric $\bar{M}_{\text{cohort}}$ is calculated as:
  $$\bar{M}_{\text{cohort}} = \frac{1}{|P|} \sum_{p \in P} \bar{M}_p$$
  Both sample count $N_{\text{samples}}$ and unique patient count $N_{\text{patients}}$ are tracked and reported separately.

### 2.2 Bland-Altman Limits of Agreement & Bias Confidence Intervals
For paired continuous measurements of fibrosis percentage $(x_{1,i}, x_{2,i})$ across $n$ samples, the difference is $d_i = x_{1,i} - x_{2,i}$.
- **Mean Difference (Bias):**
  $$\bar{d} = \frac{1}{n} \sum_{i=1}^n d_i$$
- **Standard Deviation of Differences:**
  $$s_d = \sqrt{\frac{1}{n-1} \sum_{i=1}^n (d_i - \bar{d})^2}$$
- **95% Limits of Agreement (LoA):**
  $$\text{LoA}_{\text{lower}} = \bar{d} - 1.96 \cdot s_d, \quad \text{LoA}_{\text{upper}} = \bar{d} + 1.96 \cdot s_d$$
- **Standard Error & 95% Confidence Interval of the Bias:**
  $$\text{SE}(\bar{d}) = \frac{s_d}{\sqrt{n}}$$
  $$\text{CI}_{95\%}(\bar{d}) = \left[ \bar{d} - 1.96 \cdot \frac{s_d}{\sqrt{n}}, \; \bar{d} + 1.96 \cdot \frac{s_d}{\sqrt{n}} \right]$$

### 2.3 Cohen's Kappa & Semi-Quantitative Categorization
Continuous fibrosis percentages are categorized into Banff interstitial fibrosis (ci) grades:
- Grade 0: $< 5\%$
- Grade 1: $5\% - 25\%$
- Grade 2: $26\% - 50\%$
- Grade 3: $> 50\%$

Unweighted and linear-weighted Cohen's kappa $\kappa$ are computed:
$$\kappa = \frac{P_o - P_e}{1 - P_e}$$
where $P_o$ is the observed proportional agreement, and $P_e$ is the expected agreement under statistical independence.

---

## 3. Adversarial Edge Case Verification

### 3.1 Patient-Macro Clustering vs Image Pooling
Verified in `test_patient_macro_prevents_multi_slide_patient_bias`:
- Case setup: Patient 1 has 9 slides with poor agreement ($\text{Dice} = 0.50$). Patient 2 has 1 slide with high agreement ($\text{Dice} = 1.00$).
- Naive image mean: $(9 \times 0.50 + 1 \times 1.00) / 10 = 0.55$.
- Hierarchical patient-macro mean: $(0.50 + 1.00) / 2 = 0.75$.
- Result: System reported `patient_macro_mean_dice = 0.75` and `n_unique_patients = 2`, preventing single-patient skew.
- **Classification:** `PASS`

### 3.2 Zero-Variance and Perfect Agreement Boundary
- When both raters produce identical segmentations across all slides, difference variance $s_d^2 = 0$.
- Division by zero is trapped: bias is $0.0$, standard deviation is $0.0$, and confidence interval collapses cleanly to $[0.0, 0.0]$.
- When all cases fall into a single categorical bin, kappa calculation defaults gracefully to $1.0$ (or $0.0$ if discordant) without crashing.
- **Classification:** `PASS`

### 3.3 Sample Size Caveat
- With small pilot cohorts ($n < 30$), normal approximations for Bland-Altman confidence intervals and limits of agreement have wider tolerance bounds. Formal clinical validation studies must calculate prospective statistical power using t-distribution multipliers rather than asymptotic $1.96$ z-scores.
- **Classification:** `PASS WITH LIMITATIONS`

---

## 4. Summary Matrix

| Statistical Requirement | Implementation Status | Test Coverage | Classification |
|---|---|---|---|
| Clustered Sampling Independence | Two-stage patient-macro aggregation | `test_patient_macro_prevents_multi_slide_patient_bias` | **PASS** |
| Bland-Altman Bias & 95% CI | Exact standard error formulation | `test_inter_rater_agreement_metrics` | **PASS** |
| 95% Limits of Agreement | $1.96 \cdot s_d$ parametric limits | `test_inter_rater_agreement_metrics` | **PASS** |
| Categorical Inter-Rater Kappa | Banff ci grade binning + Cohen's kappa | `test_inter_rater_agreement_metrics` | **PASS** |
| Missing Annotation Handling | Partial pair skipping & count audit | `test_inter_rater_missing_annotations` | **PASS** |
| Small Sample Degrees of Freedom | Asymptotic normal approximation | Documented limitation ($n < 30$) | **PASS WITH LIMITATIONS** |
