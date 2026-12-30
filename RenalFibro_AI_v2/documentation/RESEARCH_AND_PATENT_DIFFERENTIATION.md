# RenalFibro-AI v2 — Research and Patent Differentiation Strategy

**Date:** 2026-11-19  
**Disclaimer:** Internal technical research document for review by a qualified patent professional (including assessment under Indian Patents Act Sections 3(k) and 3(i)). **Not legal advice; no claims of novelty or patentability are made without a formal patent search.**

---

## 1. Non-Novel / Generic Elements (Do Not Rely On)

- Generic application of U-Net / DeepLabV3+ / SegFormer to histopathology tiles.
- Simple blue-minus-red thresholding (`B - R >= 2`) or generic PDF report generation.
- Unvalidated image-to-gene prediction (`Stage 1d` and `GENE2` failed).

---

## 2. Candidate Differentiating Technical Architecture (To Evaluate via Prior-Art Search)

Rather than claiming generic CNN segmentation, `RenalFibro_AI_v2` explores whether the **integrated, calibration- and stain-gated dual-branch architecture** offers measurable technical differentiation:

1. **Pre-Inference Calibration, Stain-Policy & Multi-Factor QC Gate (Modules A + F):**
   - Enforces non-guessing physical pixel spacing (`µm/px`, supporting anisotropic `mpp_x != mpp_y`), stain-specific supported-use policy (refusing quantitative collagen on `H&E`/`PAS`/`TOL`/`Unknown` instead of silently running), focus/blur (`Laplacian`), brightness/saturation limits (mitigating Phase C's `-0.0719` dark-brightness failure mode), and 6-feature RGB OOD screening — gating downstream quantification and routing non-calibrated inputs exclusively to `SCRATCH_VISUALIZATION`.
2. **Decoupled Dual-Branch Fibrosis vs. Stain-Specific Collagen Integration (Modules C + D + E):**
   - Separates structural/morphological **fibrosis-associated segmentation** (Module C) from **stain-specific collagen deconvolution / chromophore area quantification** (Module D, e.g., Masson's Trichrome vs. Sirius Red stain vectors), and computes spatial correspondence, overlap, divergence maps, and discordant-region uncertainty flags (Module E) without merging distinct biological constructs into one mask.
3. **Explicit Multi-Denominator Renal Compartment Gating (Modules B + E):**
   - Enforces strict denominator separation (`Whole Image`, `Eligible Tissue`, `Eligible Cortex`, `Eligible Interstitium`), mathematically blocking cortical or interstitial percentages whenever verified glomerular/vascular/tubular/cortical exclusion masks are absent (preventing the invalid denominator conflation identified in Phase B/SHOWCASE).
4. **Uncertainty-Guided Region Rejection & Quality-Coupled Reliability Tiers (Module F):**
   - Combines TTA/MC/ensemble spatial disagreement, boundary uncertainty, OOD distance, and tile focus quality to flag or reject low-reliability regions rather than presenting raw sigmoid probabilities as calibrated confidence.
5. **Evidence-Linked Biopsy Report Extraction & Discrepancy Reconciliation (Module G):**
   - Extracts exact verbatim pathology report wording and character/line offsets alongside structured AI estimates, flagging agreement, disagreement, and missing fields without artificially forcing agreement or replacing clinical diagnosis.
6. **Strict Provenance-Isolated Molecular Verification Hook (Module I):**
   - Accepts only genuine matched spatial/bulk RNA measurements (never predicted from histology) to report descriptive compartment-aligned marker distributions independently of validated image area outputs.
