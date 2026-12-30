# RENALFIBRO-AI V4.0 — STAGE 2: REGISTER OF KNOWN SCIENTIFIC & TECHNICAL LIMITATIONS

**Workspace Root:** `D:\patent\RenalFibro_AI_v2\`  
**Target V4 Workspace:** `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Document ID:** `V4_STAGE2_KNOWN_LIMITATIONS.md`  
**Execution Timestamp:** `2026-11-20T16:15:00Z` (`21:45:00+05:30`)  
**Parent Reference:** `V4_STAGE2_ANATOMY_IMPLEMENTATION.md`  
**Classification:** Research Use Only (RUO). Strictly Non-Diagnostic.

---

## 1. ABSENCE OF TRAINED WEIGHTS & MODEL PROVENANCE

1. **Zero Trained Anatomical Segmentation Weights:** While the interfaces for `GlomerulusSegmentationModule`, `TubuleSegmentationModule`, and `VesselSegmentationModule` are fully implemented and verified in Python, **no trained deep-learning weights or calibrated model checkpoints currently exist in the workspace**.
2. **Mandatory Fail-Safe Returns:** In the absence of an external verified reference mask, these modules return `AnatomyAvailabilityStatus.UNAVAILABLE`. They must **never** be interpreted as functioning deep-learning segmentation models until compatible, permissioned weights are acquired and independently verified.
3. **No Synthetic Training Ground Truth:** Synthetic geometric fixtures used in unit testing serve exclusively to verify software contracts, geometry, and fail-safe logic. They must **never** be cited as evidence of biological accuracy or clinical validity.

---

## 2. CANDIDATE INTERSTITIAL REGION DERIVATION LIMITATIONS

1. **Subtractive Derivation vs. Direct Detection:** The candidate interstitial mask ($\mathcal{M}_{\text{candidate\_interstitium}}$) is constructed mathematically by subtracting segmented glomeruli, tubules, vessels, artefacts, and unclassified pixels from the tissue foreground. It is **not** directly detected by an interstitial-trained neural network.
2. **Candidate Status Only:** The derived mask is designated strictly as `candidate_interstitium`, **never** `confirmed_interstitium`.
3. **Dependency on Segmenter Precision:** The accuracy of the candidate interstitium depends completely on the sensitivity and specificity of the upstream compartment segmenters. If an obsolescent glomerulus or sclerotic vessel is missed by upstream modules, its collagen will falsely leak into the candidate interstitium.
4. **Tubule Boundary Ambiguity:** Tubular basement membranes and peritubular capillaries operate at optical resolution limits ($0.25\text{--}0.50\ \mu\text{m/px}$). Distinguishing peritubular capillary fibrosis from early tubular basement membrane thickening remains unresolved without high-power electron microscopy or validated immunofluorescence.

---

## 3. EXPERIMENTAL CORTEX VS. MEDULLA SEGMENTATION

1. **Experimental & Unavailable:** `CortexMedullaSegmentationModule` is classified as `EXPERIMENTAL` and returns `UNAVAILABLE`.
2. **Macroscopic Context Requirement:** Cortical vs. medullary distinction cannot be resolved reliably on standard high-power $512 \times 512$ tiles ($0.25\text{--}0.50\ \mu\text{m/px}$) without macroscopic low-power whole-biopsy context showing subcapsular depth and medullary ray architecture.

---

## 4. MATHEMATICAL & GEOMETRIC VALIDATION BOUNDARIES

1. **Geometric Validity $\ne$ Biological Correctness:** Passing `perform_full_mask_validation` and `check_anatomical_consistency` proves that masks share identical dimensions, lack NaNs, satisfy probability bounds $[0.0, 1.0]$, and do not exhibit gross spatial overlaps. **It does not prove that segmented structures are biologically or histopathologically correct.**
2. **Threshold Sensitivities:** Tissue detection in `TissueSegmentationModule` utilizes fixed HSV saturation and intensity thresholds. While verified on typical Masson's Trichrome and PAS biopsies, extreme lighting variations, thick sections ($>4\ \mu\text{m}$), or severe fade can affect boundary delineation.

---

## 5. REGULATORY & CLINICAL BOUNDARIES

1. **Not a Medical Device:** RenalFibro-AI V4.0 Stage 2 is an exploratory engineering framework. It has not received regulatory clearance (FDA 510(k), PMA, or CE-IVD).
2. **Prohibition of Clinical Reliance:** Outputs must **never** be used for patient diagnosis, Banff IFTA staging, treatment planning, or clinical prognostication.
3. **Research Use Only:** All generated files, reports, and code are classified strictly as `FOR_RESEARCH_USE_ONLY`.
