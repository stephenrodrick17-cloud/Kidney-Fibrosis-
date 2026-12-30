# RENALFIBRO-AI V3-F1.3 — REGISTER OF KNOWN SCIENTIFIC & TECHNICAL LIMITATIONS

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Document ID:** `V3F1_3_KNOWN_LIMITATIONS.md`  
**Release Freeze State:** `RELEASE_FREEZE_APPROVED_WITH_LIMITATIONS`  
**Classification:** Research Use Only (RUO). Strictly Non-Diagnostic.

---

## 1. INTENDED USE & CLINICAL BOUNDARIES

1. **Not a Medical Device:** RenalFibro-AI is an engineering and computational research prototype. It has not received regulatory clearance (FDA 510(k), PMA, or CE-IVD) and must **never** be used for patient diagnosis, staging, grading, treatment selection, or clinical prognosis.
2. **Denial of Pathologist Agreement Claim:** Stored masks in the public RENFAST dataset cannot be claimed as verified board-certified pathologist annotations due to lack of verifiable annotator identity, credential, and adjudication records. They are classified solely as `REFERENCE_MASK`.
3. **Zero Clinical Gate Clearance ($0 / 20$ Images):** Across the 20-image evaluation manifest, **zero** images satisfy all combined clinical deployment criteria (verified physical calibration, in-range RGB distribution, validated compartment segmentations, and $<15\ \text{pp}$ algorithmic discordance).

---

## 2. BIOLOGICAL & MOLECULAR LIMITATIONS

1. **No Image-to-Transcriptomics Prediction:** Morphological histology features cannot predict gene expression levels. Legacy multi-layer perceptron (MLP) probes attempting to predict spatial transcriptomics or marker levels from image tiles failed biological validation and have been completely retired.
2. **Association vs. Causation:** Any statistical associations observed between collagen optical density or U-Net positive areas and spatial gene expression represent purely correlational research observations on specific discovery cohorts. They do not demonstrate causal mechanisms or cross-cohort diagnostic generalization.

---

## 3. HISTOPATHOLOGICAL & ANATOMICAL COMPARTMENT LIMITATIONS

1. **Absence of Compartment Segmentation:** The current frozen U-Net operates globally on tissue tiles without anatomical sub-compartment isolation. It does not segment glomerular tufts, tubular epithelial cells, vascular walls, or medullary rays.
2. **False Fibrosis Risk in Sclerotic Structures:** In advanced glomerulosclerosis or vascular intimal fibroelastosis, collagen and extracellular matrix within glomeruli or arteries are marked positive by the U-Net and collagen OD engines. Without a validated glomerulus/vessel stripper mask, these structures contribute to the total fibrosis fraction, violating interstitial-specific scoring protocols.
3. **Stain Specificity:** The frozen U-Net was trained exclusively on Masson's Trichrome stain at nominal $\sim 4.1\ \mu\text{m/px}$. Performance on Periodic Acid–Schiff (PAS), Hematoxylin & Eosin (H&E), or Jones Methenamine Silver (JMS) is undefined and invalid.

---

## 4. MATHEMATICAL & CALIBRATION SENSITIVITIES

1. **Physical Area Withholding:** Physical area ($\text{mm}^2$) calculations strictly require verified micron-per-pixel (MPP) metadata. If MPP is missing or unverified, physical area fields must remain `null` / `NaN`. Dimensionless pixel fractions may still be evaluated for research exploration.
2. **Crop Rescaling Correction:** When tiles are resized from $519 \times 519$ to $512 \times 512$, the effective pixel spacing is $\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times 519/512$. Omitting this factor causes a systematic $-2.679\%$ to $-2.716\%$ physical area underestimation.
3. **Out-of-Distribution Sensitivity:**
   - Evaluated Aperio ScanScope whole-slide images (KPMP) exhibit substantial RGB color distribution divergence from the RENFAST training distribution ($|z|_{\max} > 3.7$), failing OOD gating.
   - Canonical whole-canvas calculation (Case A) and foreground-only extraction (Case B) differ by up to $0.7\ z$-score units on images with variable white margins, demonstrating sensitivity to background thresholding.
4. **Algorithmic Disagreement ($>15\ \text{pp}$):** On densely cellular or heavily sclerotic biopsy fields, the AI U-Net and classical collagen color-deconvolution engines disagree by up to $27.02\ \text{pp}$, requiring mandatory human review and automated rejection.

---

## 5. COHORT INDEPENDENCE & SAMPLE IDENTIFIERS

1. **Non-Equivalence of Filename Families to Patients:** Filename clusters (e.g. `1004762_xx` in RENFAST) must never be treated as independent human patients. Patient-level statistics are valid only for cohorts with authenticated de-identified clinical records (e.g. KPMP participants).
2. **Sample Size:** Evaluation on $N=20$ exploratory images across 3 disparate sources does not constitute clinical trial evidence.
