# Invention Disclosure — RenalFibro-AI v2 (Confidential Draft for Patent Counsel)

**CONFIDENTIAL — PATENT NOT FILED. DO NOT DISCLOSE PUBLICLY OR UPLOAD TO PUBLIC REPOSITORIES.**  
**Project Directory:** `D:\patent\RenalFibro_AI_v2\`  
**Disclosure Date:** 2026-11-19  

---

## 1. Title of the Proposed Invention Concept
**Calibrated Multi-Denominator Computational Histopathology Pipeline with Stain-Specific Optical Deconvolution, Uncertainty-Coupled Prediction Rejection, and Denominator-Aware Biopsy Report Reconciliation**

---

## 2. Technical Field & Background Problem Solved
Existing automated kidney biopsy fibrosis algorithms typically suffer from four intertwined technical defects in digital pathology workflows:
1. **Unverified Scale & Mode Conflation:** Applying fixed-scale neural models (`4.1 µm/px` patch networks) to uncalibrated images (`PNG`/`JPG` screenshots or anisotropic scanner pyramids) produces distorted physical area measurements without user notice.
2. **Stain & Denominator Hallucination:** Applying trichrome segmentation networks or `B - R` heuristics to non-trichrome stains (e.g., PAS, H&E, Toluidine Blue, IF) or reporting whole-tissue area fractions (`fibrotic / tissue`) as if they were Banff cortical interstitial fibrosis (`fibrotic interstitium / eligible cortex minus glomeruli, tubules, vessels`) misleads downstream analysis.
3. **Lack of Dual-Mechanism Discordance & Selective Abstention:** Monolithic segmentation networks lack an independent biophysical chromophore optical-density check (`Ruifrok–Johnston` deconvolution + `CIE Lab` gating on eligible tissue) coupled with spatial TTA/ensemble uncertainty estimation to automatically trigger abstention (`REFUSED` / `OUT_OF_DISTRIBUTION` / `LOW_QUALITY` / `UNCERTAIN`).
4. **Disconnected Narrative Reports:** Quantitative image pipelines rarely verify textual pathology assertions while explicitly catching **cross-modal denominator mismatches** (`DENOMINATOR_MISMATCH_EXPLORATORY`).

---

## 3. System Architecture (Implemented Modules A–I)
1. **Calibrated Anisotropic Ingestion & 15-Check Pre-Inference Gate (Module A):** Extracts OpenSlide/TIFF resolution metadata (`mpp_x`, `mpp_y`), computes independent anisotropic scale factors relative to reference spacing, executes Laplacian blur / overexposure / artefact / 6-feature RGB Z-score OOD screening, and enforces a strict 3-way validation state machine (`STRICT_CALIBRATED`, `EXPLORATORY`, `SCRATCH_VISUALIZATION`, or `REFUSED`).
2. **Hard-Gated Compartment Eligibility Mapper (Module B):** Explicitly blocks cortical (`eligible_cortex`) and interstitial (`eligible_interstitium`) denominators as `UNAVAILABLE` unless verified reference annotations or SHA-256 verified validated compartment weights exist, preventing silent substitution of `whole_tissue` for renal cortex.
3. **SHA-256 Verified Tiled Fibrosis Engine (Module C):** Performs deterministic checksum validation before loading neural weights (`UNetBaseline`, `AttentionUNet`, `UNetPlusPlus`, `DeepLabV3Wrapper`), applies white-padded anisotropic `512 × 512` tiling (`LANCZOS`), and stitches continuous probability maps.
4. **Decoupled Chromophore Collagen Quantification (Module D):** Executes stain-indexed optical density vector inversion (`massons_trichrome` vs `sirius_red`) combined with perceptual `Lab` chromophore prominence and tissue-restricted Otsu thresholding, refusing non-collagen stains unless explicitly sandboxed in `SCRATCH_VISUALIZATION` proxy mode.
5. **Tracked-Provenance Multi-Denominator Measurement & Reliability Engine (Modules E & F):** Outputs strictly separated `TrackedValue` metrics per denominator alongside 4-fold symmetry TTA / ensemble predictive entropy uncertainty maps, mask-vs-chromophore disagreement (`> 15 pp`), and automated selective abstention (`ReliabilityTier`).
6. **Verbatim-Grounded Biopsy Report & Molecular Companions (Modules G, H & I):** Extracts clinical entities from `.txt`, `.docx`, and digital `.pdf` reports with verbatim quotes and character offsets; flags `DENOMINATOR_MISMATCH_EXPLORATORY` rather than coercive forcing; persists local SHA-256 provenance records in SQLite + ReportLab PDFs; and strictly restricts molecular gene analysis (`COL1A1`, `ACTA2`, etc.) to paired transcriptomics data (`EXPERIMENTAL`).

---

## 4. Verification State Summary (Honest Disclosure)
At disclosure date (`2026-11-19`), the software platform, eligibility guards, anisotropic calibration, deconvolution, PDF/SQLite reporting, and synthetic end-to-end test suite are implemented and executed on synthetic/checksum-verified fixtures. **No external clinical cohorts, KPMP licensed data, or pathologist multi-class compartment annotations have yet been used to train Module B or externally validate clinical performance.**
