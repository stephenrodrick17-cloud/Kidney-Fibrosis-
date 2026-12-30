# PATHOLOGIST PILOT CLINICAL PROTOCOL
## RenalFibro-AI (v2) Controlled Histopathology Annotation Study Protocol

**Document Version:** 1.0  
**Study Identifier:** `RF-AI-PILOT-2026-01`  
**Status:** Protocol Template (Operational Readiness)  
**Governance Framework:** STARD-AI, DECIDE-AI, Declaration of Helsinki, GCP  

---

## 1. Study Objective and Scientific Rationale

The primary objective of this controlled clinical pilot is to establish the **inter-rater reliability, ground-truth consensus, and automated measurement agreement** of quantitative interstitial fibrosis and collagen staining in human renal biopsy histopathology.

### Key Hypotheses
1. Independent board-certified renal pathologists will exhibit measurable inter-rater variability in manual boundary delineations of fine interstitial fibrosis and cortical compartments.
2. A formalized consensus and adjudication workflow will produce reproducible, traceable ground-truth masks suitable for quantitative AI validation.
3. Automated AI segmentation will be evaluated against adjudicated consensus masks without exposing AI estimates to raters during initial blinded scoring.

---

## 2. Observer Roles and Blinding Rules

### 2.1 Participating Pathologist Roles
- **Rater 1 (Primary Pathologist A):** Independent, board-certified renal pathologist. Controlled pseudonym: `PATH_PILOT_A`.
- **Rater 2 (Primary Pathologist B):** Independent, board-certified renal pathologist. Controlled pseudonym: `PATH_PILOT_B`.
- **Adjudicator (Referee Pathologist):** Senior consultant renal pathologist. Controlled pseudonym: `ADJ_PILOT_SENIOR`.

### 2.2 Strict Blinding Rules
1. **Double Blinding (Standard Arm):**
   - Rater 1 and Rater 2 independently review the digital biopsy slides.
   - Neither rater can see the other rater's markings, notes, or scores.
   - Neither rater is exposed to AI predictions, segmentation overlays, or numerical scores.
2. **Adjudication Phase (Unblinded):**
   - If inter-rater agreement for a slide falls below prespecified concordance thresholds ($\text{Dice} < 0.70$ or $|\Delta \text{Area}| > 5.0$ percentage points), the case is flagged as `DISCORDANT_NEEDS_ADJUDICATION`.
   - The Adjudicator receives both sets of markings and resolves discrepancies, generating a signed `AdjudicationRecord` and a final consensus mask (`CONSENSUS_REACHED`).

---

## 3. Case Inclusion and Exclusion Criteria

### 3.1 Inclusion Criteria
1. Formalin-fixed paraffin-embedded (FFPE) needle core renal biopsy sections.
2. Stained with Masson's Trichrome (or Picrosirius Red where specified).
3. Scanned at $\ge 20\times$ optical magnification with native pixel spacing $\text{MPP} \le 0.50\ \mu\text{m/px}$.
4. Verified Institutional Review Board (IRB) approval and documented Data Use Agreement (DUA).

### 3.2 Exclusion Criteria
1. Biopsies containing $< 5$ viable glomeruli (insufficient cortical representation).
2. Biopsies consisting predominantly ($> 80\%$) of renal medulla.
3. Severe processing artefacts covering $> 30\%$ of total tissue area (crush artefact, tissue folding, severe chatter, or extensive cautery).
4. Uncalibrated scans lacking physical sensor metadata ($\text{MPP} = \text{UNAVAILABLE}$).

---

## 4. Annotation Classes and Scoring Instructions

Pathologists annotate using the 9 standardized classes ([models.py](file:///D:/patent/RenalFibro_AI_v2/src/annotation/models.py)):
1. `cortex`: Outer boundary delineating renal cortex from medulla and capsule.
2. `glomeruli`: Complete boundary around Bowman's capsule (including tuft and urinary space).
3. `tubules`: Tubular epithelial cross-sections and lumina.
4. `vessels`: Interlobular arteries, arterioles, and veins.
5. `fibrosis_positive`: Interstitial expansion with pathological extracellular matrix.
6. `excluded_or_artefactual`: Folds, blur, tear, capsule, and subcapsular zone.

---

## 5. Statistical Endpoints

1. **Inter-Rater Concordance:** Dice Similarity Coefficient (DSC), Intersection over Union (IoU), Cohen's kappa ($\kappa$), absolute and relative area difference.
2. **AI-versus-Expert Concordance:** Dice, IoU, Precision, Recall, Area % Bias, Mean Absolute Error (MAE), Lin's Concordance Correlation Coefficient (CCC), and Bland-Altman Limits of Agreement (LoA).
3. **Statistical Aggregation:** All endpoints reported as **Image-Macro** and **Patient-Macro** (two-stage hierarchical mean preventing patient clustering bias).
