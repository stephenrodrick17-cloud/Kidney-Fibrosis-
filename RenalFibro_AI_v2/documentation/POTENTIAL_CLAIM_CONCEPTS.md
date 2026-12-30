# Potential Claim Concepts (Structured for Patent Counsel & Indian Section 3(k)/3(i) Framing)

**Important Notice:** These are engineering claim *concepts* for legal drafting review — **not filed legal claims** and **not guarantees of patentability**. Framed deliberately as **technical image-processing, calibration-gating, and data-integrity verification methods/systems** to mitigate exclusion risks under Indian Patents Act **Section 3(k)** and **Section 3(i)**.

---

## Concept 1 — Dual-Mode Calibration & Stain-Gated Histopathology Processing System
- **Technical Problem:** Digital pathology servers frequently receive corrupted, uncalibrated (`PNG`/`JPEG` without `µm/px` resolution), anisotropically stretched (`mpp_x != mpp_y`), or mis-stained (`PAS`/`H&E`) microscopy images, causing automated pixel-segmentation pipelines to output invalid physical areas (`mm²`) and overtax downstream storage/reporting pipelines.
- **Technical Steps:**
  1. Receiving an input image file/bitstream and extracting native physical resolution headers (`mpp_x`, `mpp_y`) and pixel format (`RGB`/`RGBA`).
  2. Computing independent anisotropic scaling ratios relative to a calibrated target spatial resolution and evaluating an OOD statistical distance over multi-channel RGB summary moments alongside blur/artefact metrics.
  3. Operating a hardware/software state machine having:
     - a **calibrated quantitative execution state** applying anisotropic `LANCZOS` resampling and generating `512×512` padded tile tensors only when verified scale and stain compatibility hold; and
     - a **non-quantitative exploratory scratch visualization state** that suppresses physical area percentages (`null`/`None` numeric lock) and permanently composites an uncalibrated warning banner directly into rendered raster image pixels.

---

## Concept 2 — Cross-Paradigm Chromophore vs. Neural Segmentation Reliability & Abstention Controller
- **Technical Problem:** Deep convolutional networks applied to histopathology suffer silent failure under stain batch shift, brightness perturbation, or scanner domain drift.
- **Technical Steps:**
  1. Generating a first spatial probability map via deterministic SHA-256 verified weights across symmetry transformations (`TTA`: identity, horizontal/vertical flips, 90° rotated anisotropic axis swap).
  2. Independently executing stain-vector optical density inversion (`Ruifrok–Johnston` matrix constrained by stain metadata) and tissue-restricted perceptual thresholding (`Lab` + `Otsu`) to produce a second chromophore mask excluding background and ink/fold artefacts.
  3. Computing spatial discrepancy (`abs(pct_cnn - pct_od)`), predictive entropy, and TTA spatial variance, and automatically triggering an abstention/rejection state (`REFUSED` / `OUT_OF_DISTRIBUTION` / `LOW_QUALITY` / `UNCERTAIN`) when discrepancy or uncertainty thresholds are exceeded.

---

## Concept 3 — Non-Conflating Multi-Denominator Registry & Report-Reconciliation Integrity Engine
- **Technical Problem:** Automated text-to-image auditing pipelines produce spurious contradictions or false concordance when whole-tissue pixel percentages are compared against compartment-restricted pathology narrative percentages (e.g., cortical IFTA).
- **Technical Steps:**
  1. Maintaining four mutually isolated denominator masks (`whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`) wrapped with source-provenance enums (`MEASURED`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `REFERENCE_ANNOTATION`, `UNAVAILABLE`).
  2. Extracting structured entities alongside verbatim character-offset spans (`start_char`, `end_char`) from pathology document bitstreams (`.docx`, `.pdf`, `.txt`).
  3. Verifying whether the required anatomical denominator (`eligible_interstitium`) holds an active verified mask prior to quantitative comparison, and emitting a `DENOMINATOR_MISMATCH_EXPLORATORY` reconciliation flag when unavailable rather than equating whole-tissue fractions with interstitial percentages.

---

## Concept 4 — Leakage-Guarded & Licence-Gated Biomedical Training Orchestrator
- **Technical Steps:** Pre-flight cryptographic/metadata gating engine (`DatasetRegistry` + `verify_split_leakage`) refusing tensor dataloader construction whenever commercial/patent licence flags, stain confirmation, physical calibration verification, or patient-level split separation fail validation criteria.
