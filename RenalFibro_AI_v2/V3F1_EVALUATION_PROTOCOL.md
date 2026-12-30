# RENALFIBRO-AI V3-F1 — FROZEN MODEL MULTI-IMAGE EVALUATION PROTOCOL

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_EVALUATION_PROTOCOL.md`  
**Protocol Version:** `3.1.0-v3f1`  
**Status:** IMPLEMENTED AND TESTED (READ-ONLY EVALUATION WORKFLOW)  
**Safety Gate:** STAGE V3-E/F COMPLIANT — ZERO TRAINING, ZERO FINE-TUNING, ZERO MODEL MODIFICATIONS  

---

## 1. OBJECTIVE AND SCOPE

The objective of **Stage V3-F1** is to establish a rigorous, reproducible, and scientifically defensible multi-image independent evaluation workflow for the frozen RenalFibro-AI baseline system.

This evaluation protocol operates exclusively on:
1. The **frozen RENFAST U-Net segmentation baseline** (`checkpoint_best.pt`, SHA-256 `674b0045ab...`).
2. The **classical Ruifrok–Johnston optical density colour deconvolution engine** with Lab-Otsu thresholding.
3. The **Stage 5A physical calibration engine** and multi-denominator measurement infrastructure.
4. The **Stage V3 reliability, OOD screening, and rejection engine**.

### Strict Operating Rules
- **Frozen Baseline Immutability:** No model weights, optimizer states, or hyperparameters may be trained, fine-tuned, or modified.
- **Strict Separation of Estimates:** AI segmentation predictions (`AI_ESTIMATE`), classical dye chromophore measurements (`CLASSICAL_ESTIMATE`), and pathologist ground truth (`REFERENCE_ANNOTATION`) must never be mathematically conflated or forced to agree.
- **Physical Area Gating:** Reporting of physical areas in $\mu\text{m}^2$ or $\text{mm}^2$ is strictly prohibited unless verified physical calibration metadata (MPP) is present in the image container. Uncalibrated samples are restricted to dimensionless pixel fractions.
- **Compartment Restriction:** Without validated multiclass renal compartment models, no cortical, medullary, or interstitial fibrosis fractions may be inferred or reported.
- **Preservation of Rejections:** Rejections, quality warnings, and Out-of-Distribution (OOD) flags must be preserved in all reports and manifests. No sample may be silently discarded.

---

## 2. STAGE 1 — AUDIT OF SAMPLE `7e638a91` (`v3rep_791507eff4e740`)

The ad-hoc scratch run `v3rep_791507eff4e740` (sample `media_1795087389635_7e638a91.jpg`, $583 \times 546$ px) was subjected to a comprehensive forensic audit across five specific questions.

### 2.1 Exact Source of AI-Only Positive Regions
- **Pixel Statistics on Eligible Tissue ($288,813\text{ px}$):**
  - AI Fibrosis Positive: $165,409\text{ px}$ ($57.272\%$)
  - Classical Collagen Positive: $89,327\text{ px}$ ($30.929\%$)
  - Spatial Intersection: $79,701\text{ px}$ ($27.596\%$)
  - **AI-Only Positive:** $85,708\text{ px}$ ($29.676\%$)
  - **Collagen-Only Positive:** $9,626\text{ px}$ ($3.333\%$)
- **Spectral RGB Profiles:**
  - **Intersection (Dense Collagen):** Mean RGB $[88.5, 104.9, 176.9]$, Mean AI probability $= 0.978$. Characterized by deep, saturated aniline-blue dye peaks.
  - **AI-Only Positive Regions:** Mean RGB $[127.8, 133.3, 205.4]$, Mean AI probability $= 0.944$. Characterized by elevated blue values but significant red and green contributions (pale lilac/gray hues).
  - **Negative Tissue:** Mean RGB $[184.6, 156.2, 190.9]$, Mean AI probability $= 0.049$. Characterized by eosinophilic/acidophilic pink cytoplasm.
- **Morphological Origin:** The AI-only positive pixels represent light-blue and pale-staining extracellular matrix, tubular basement membranes, and non-fibrotic structural components that fall below the Otsu threshold for mature dense collagen bundles.

### 2.2 Inclusion of Glomerular, Tubular, and Vascular Structures
- **Glomerular Structures:** **YES, EXTENSIVELY INCLUDED.**
  - Analysis across quadrants demonstrated that in the Top-Right quadrant containing the glomerulus, AI positivity reached **$68.6\%$**, and the AI-only fraction reached **$40.8\%$** (compared to $24.5\%$ in tubular quadrants).
  - Intraglomerular mesangial matrix, glomerular capillary loops, and Bowman's capsule basement membrane were heavily segmented as positive by the U-Net.
- **Tubular and Vascular Structures:** **PARTIALLY INCLUDED.**
  - Tubular basement membranes, peritubular capillary adventitia, and small arteriolar walls were marked positive.
  - Normal tubular epithelial cytoplasm (pink/eosinophilic) was correctly excluded ($p = 0.049$).
- **Root Cause Analysis:** The frozen RENFAST U-Net baseline was trained on whole-slide biopsy tiles downsampled to $\sim 4.1\ \mu\text{m/px}$ under binary supervision (`fibrosis` vs `background`). It was never provided negative masks or multiclass supervision for glomeruli, tubules, or blood vessels. When presented with high-magnification optical fields ($\sim 0.5\text{--}1.0\ \mu\text{m/px}$), the model falsely misinterprets normal intraglomerular matrix and periglomerular basement membranes as interstitial fibrosis.

### 2.3 Single Model vs TTA vs Ensemble Prediction Entropy
- **Evaluation Mechanism:** Binary Shannon entropy is calculated in `src/uncertainty/reliability.py` via:
  $$H(p) = -p \log_2(p) - (1-p) \log_2(1-p)$$
- **Execution Mode Finding:** In `pipeline.py` (lines 667–684), Test-Time Augmentation (`run_tta`) and Ensemble inference (`run_ensemble`) are strictly gated by `mode != ValidationMode.SCRATCH_VISUALIZATION`.
- **Finding:** Because sample `7e638a91` lacked physical MPP metadata, it was processed under `SCRATCH_VISUALIZATION`. Consequently, TTA and deep ensemble inference were **not executed** (`tta_stats = None`, `ens_stats = None`).
- **Conclusion:** Prediction entropy was computed solely from the **single frozen baseline U-Net** probability map. It reflects single-model boundary ambiguity and cannot distinguish epistemic model uncertainty from aleatoric tissue ambiguity.

### 2.4 Documentation and Justification of Safeguard Thresholds
1. **OOD Standardized Threshold ($|z| > 3.0$):**
   - **Documentation:** Defined in `config/quality_control.yaml` (`ood_abs_z_threshold: 3.0`) and implemented in `src/quality_control/qc_engine.py`.
   - **Justification:** Six colour moments ($R_{\text{mean}}, G_{\text{mean}}, B_{\text{mean}}, R_{\text{sd}}, G_{\text{sd}}, B_{\text{sd}}$) on foreground tissue are standardized against the reference RENFAST training cohort ($N=105$). In standard statistical process control, $|z| > 3.0$ corresponds to $p < 0.0027$ ($> 3$ standard deviations from the mean). Sample `7e638a91` exhibited a Blue channel mean z-score of $+3.086$, correctly triggering `OUT_OF_DISTRIBUTION` status.
2. **Algorithmic Disagreement Threshold ($|\text{AI} - \text{Collagen}| > 15.0\text{ pp}$):**
   - **Documentation:** Defined in `config/quality_control.yaml` (`mask_disagreement_pp: 15.0`) and implemented in `src/measurement/engine.py` (line 287).
   - **Justification:** Masson's Trichrome aniline blue staining and deep-learning fibrosis segmentation should broadly co-localize in renal cortex. A divergence greater than $15.0$ percentage points indicates severe domain shift: non-interstitial compartment contamination (e.g. large glomeruli included by AI but not dye), severe stain variation, or optical mismatch. Sample `7e638a91` exhibited a divergence of $26.34\text{ pp}$, correctly triggering an automated rejection recommendation.

### 2.5 Explicit Denominator Definitions
All metrics in report `v3rep_791507eff4e740` enforce explicit denominators:
- `whole_image`: Total raster pixel count ($583 \times 546 = 318,318\text{ px}$).
- `foreground_tissue`: Non-background tissue ($\text{mean RGB} < 245 = 289,832\text{ px}$).
- `artefact_excluded`: Dark smudge and ink artefacts ($\text{mean RGB} < 38 = 1,019\text{ px}$).
- `eligible_tissue`: $\text{foreground} - \text{artefact} = 288,813\text{ px}$ ($90.7310\%$).
- `eligible_cortex`, `eligible_interstitium`, `eligible_medulla`: Explicitly tracked as `available: false`, value `null`.

---

## 3. STAGE 2 — EVALUATION COHORT MANIFEST (20 IMAGES)

To evaluate the frozen system across distinct acquisition protocols without data leakage or invented identifiers, a 20-image cohort was constructed across three tiers:

```
Total Cohort (N = 20)
├── Category 1: User-Uploaded Real Biopsies (N = 4)
│   ├── V3F1_USER_001 (Sample 7e638a91, Glomerulus + Tubules, 546x583)
│   ├── V3F1_USER_002 (Sample 3dedb409, Wide Cortical Field, 575x1024)
│   ├── V3F1_USER_003 (Sample a39fd53a, Intermediate Field, 448x596)
│   └── V3F1_USER_004 (Sample 654f179b, Cortical Biopsy, 832x1024)
├── Category 2: KPMP Whole-Slide Biopsy Regions (N = 8, 8 Distinct Participants)
│   ├── V3F1_KPMP_001 (Participant 34-10730, Slide S-2209-009414, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_002 (Participant 27-10157, Slide S-2105-008148, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_003 (Participant 33-10005, Slide S-1908-009834, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_004 (Participant 27-10262, Slide S-2212-003370, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_005 (Participant 29-10422, Slide S-2010-008321, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_006 (Participant 28-12557, Slide S-2109-005112, 512x512, 4.04 um/px)
│   ├── V3F1_KPMP_007 (Participant 31-10340, Slide S-2104-001290, 512x512, 4.04 um/px)
│   └── V3F1_KPMP_008 (Participant 31-10078, Slide S-2011-006734, 512x512, 4.04 um/px)
└── Category 3: RENFAST Reference Test Set with Pathologist Ground Truth (N = 8, 8 Distinct Families)
    ├── V3F1_RENFAST_001 (Family 1004762, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_002 (Family 1004764, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_003 (Family 1004766, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_004 (Family 1004768, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_005 (Family 1004774, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_006 (Family 1004780, Manual Fibrosis Mask, 512x512)
    ├── V3F1_RENFAST_007 (Family 1004784, Manual Fibrosis Mask, 512x512)
    └── V3F1_RENFAST_008 (Family 1004790, Manual Fibrosis Mask, 512x512)
```

### Strict Identity Governance
1. **KPMP Participants:** Exactly 8 distinct, verified de-identified participant IDs (`KPMP_PARTICIPANT_...`). Multiple regions from one patient are never treated as independent patients.
2. **RENFAST Families:** Clustered strictly by `family_id` (`UNVERIFIED_CLUSTER_FAMILY_...`). No patient IDs are fabricated from Mendeley filenames.
3. **User Uploads:** Explicitly designated as `UNKNOWN_EXTERNAL_PATIENT_01..04`.

---

## 4. STAGE 3 — EVALUATION METRICS ENGINE

The evaluation workflow computes two separate categories of metrics:

### 4.1 Algorithm-to-Algorithm Metrics (All 20 Images)
Evaluates agreement between the frozen deep-learning model and classical optical density thresholding:
- **Eligible Fibrosis Area Fraction:**
  $$f_{\text{AI}} = \frac{|\mathcal{M}_{\text{AI}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{eligible}}|}$$
- **Eligible Classical Collagen Fraction:**
  $$f_{\text{col}} = \frac{|\mathcal{M}_{\text{col}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{eligible}}|}$$
- **Algorithmic Dice Similarity:**
  $$\text{Dice}_{\text{algo}} = \frac{2 \cdot |\mathcal{M}_{\text{AI}} \cap \mathcal{M}_{\text{col}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{AI}} \cap \mathcal{M}_{\text{eligible}}| + |\mathcal{M}_{\text{col}} \cap \mathcal{M}_{\text{eligible}}|}$$
- **Algorithmic IoU (Jaccard):**
  $$\text{IoU}_{\text{algo}} = \frac{|\mathcal{M}_{\text{AI}} \cap \mathcal{M}_{\text{col}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{AI}} \cup \mathcal{M}_{\text{col}}| \cap \mathcal{M}_{\text{eligible}}}$$
- **AI-Only and Collagen-Only Area Fractions:**
  $$\Delta_{\text{AI-only}} = \frac{|\mathcal{M}_{\text{AI}} \setminus \mathcal{M}_{\text{col}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{eligible}}|}, \quad \Delta_{\text{col-only}} = \frac{|\mathcal{M}_{\text{col}} \setminus \mathcal{M}_{\text{AI}} \cap \mathcal{M}_{\text{eligible}}|}{|\mathcal{M}_{\text{eligible}}|}$$
- **Absolute Percentage-Point Disagreement:**
  $$\delta_{\text{pp}} = |100 \cdot f_{\text{AI}} - 100 \cdot f_{\text{col}}|$$

### 4.2 Pathologist-Reference Metrics (8 RENFAST Test Images)
Evaluates AI predictions strictly against manual ground truth:
- **Reference Dice:**
  $$\text{Dice}_{\text{ref}} = \frac{2 \cdot \text{TP}}{2 \cdot \text{TP} + \text{FP} + \text{FN}}$$
- **Reference IoU:**
  $$\text{IoU}_{\text{ref}} = \frac{\text{TP}}{\text{TP} + \text{FP} + \text{FN}}$$
- **Reference Precision:**
  $$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}$$
- **Reference Recall (Sensitivity):**
  $$\text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}}$$

---

## 5. STAGE 4 — SCIENTIFIC SAFEGUARDS AND GATING

1. **No Clinical Grading:** Image-derived pixel fractions are never mapped to Banff interstitial fibrosis scores (ci0–ci3) or clinical prognostic categories.
2. **Physical Measurement Gating:** `fibrosis_area_mm2` is strictly suppressed unless verified physical micrometer calibration is present.
3. **No Unvalidated Compartment Claims:** Total image fractions are never claimed to represent "interstitial" fibrosis when non-interstitial compartments are present.
4. **No Multimodal Inferences:** Image features are never used to predict molecular gene expression (Stage V3-G blocked).
5. **Preservation of OOD/Rejected Data:** All 20 samples, including 8 OOD KPMP samples and 2 high-disagreement user samples, remain fully documented in `V3F1_SAMPLE_MANIFEST.csv`.

---

## 6. EXECUTION AND VERIFICATION

The evaluation workflow is implemented as an automated, reproducible script:
```powershell
python D:\patent\RenalFibro_AI_v2\scripts\run_v3f1_evaluation.py
```
Outputs are written to:
- Manifest: `D:\patent\RenalFibro_AI_v2\V3F1_SAMPLE_MANIFEST.csv`
- Summary JSON: `D:\patent\RenalFibro_AI_v2\outputs\v3f1_evaluation_summary.json`
