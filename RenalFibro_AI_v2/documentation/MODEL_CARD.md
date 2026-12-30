# Model Card — RenalFibro-AI v2 (Baseline Frozen U-Net + Modular Pipeline)

**Status:** Research-Use Software Only (`NOT CLINICALLY VALIDATED`)  
**Version:** 2.0.0-research (`D:\patent\RenalFibro_AI_v2\`)  
**Audit Date:** 2026-11-19  

---

## 1. Model Identity & Integrity
- **Frozen Baseline Segmentation Model (Module C):** 4-stage 2D U-Net (`UNetBaseline`, `7,760,097` trainable parameters, no BatchNorm, `DoubleConv` channel progression `3 -> 32 -> 64 -> 128 -> 256 -> 512`).
- **Frozen Checkpoint Path:** `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (`29.6 MB`).
- **Verified SHA-256:** `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.
- **Ensemble Sibling Checkpoints:**
  - `PHASEC_UNET_seed_20261122_checkpoint.pt` (SHA-256 `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`)
  - `PHASEC_UNET_seed_20261123_checkpoint.pt` (SHA-256 `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38`)
- **Additional Modular Architectures Implemented (`src/fibrosis_segmentation/architectures.py`):** `AttentionUNet`, `UNetPlusPlus`, `DeepLabV3Wrapper` (implemented for comparative experimentation once licensed, pathologist-annotated multi-centre datasets are acquired; not trained on external/unlicensed data).
- **Compartment Segmentation Model (Module B):** `CompartmentUNet` architecture defined, **no validated checkpoint deployed** (`CompartmentAvailabilityStatus.UNAVAILABLE` by default).

---

## 2. Intended Use vs. Prohibited Uses
### Intended Research Use
1. Reproducible benchmarking of renal fibrosis segmentation on calibrated, stain-verified research images (`4.1 µm/px` target spacing, Masson's Trichrome).
2. Independent chromophore-specific collagen-associated staining quantification (Module D: Masson's Trichrome aniline blue or Picrosirius Red Ruifrok–Johnston optical density + Lab/Otsu).
3. Transparent multi-denominator area separation (`whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`), withholding unavailable compartments cleanly.
4. Pre-inference QC gating, TTA/ensemble uncertainty estimation, and automated rejection of OOD/low-quality predictions.
5. Verbatim-grounded biopsy report comparison (Module G) and strictly matched spatial transcriptomics association research (Module I).

### Out-of-Scope & Prohibited Uses
- Clinical diagnosis, prognosis, Banff grading, transplant accept/reject decisions, or treatment planning.
- Quantitative inference on H&E, PAS, Toluidine Blue, or IF/SHG stains under the frozen Trichrome U-Net.
- Treating `SCRATCH_VISUALIZATION` overlays as quantitative measurements.
- Predicting gene expression from histology images alone (explicitly refused in Module I).

---

## 3. Training & Evaluation Data Scope
- **Training Split (`RENFAST` `m2t49zf6xr-1.zip`):** Leak-checked `105` unique pairs (`6` filename families); validation `18` pairs (`1` family `1004770`); official test `50` pairs (`10` families, `250` raw duplicates removed prior to split).
- **Known Benchmark Metrics (`RENFAST` official test `n=50`):**
  - Image-macro Dice: `0.91533`
  - Family-macro Dice: `0.91192` (95% family-bootstrap CI `0.88724–0.93405`)
  - Area % MAE vs. RENFAST reference masks: `4.154 pp` (RMSE `5.836 pp`, Lin CCC `0.861`, Bland–Altman `[-11.324, +11.769] pp`)
  - Threshold sensitivity gap: `0` test patches fall in the `0–5%` or `5–15%` low-fibrosis bands (min `25.24%`).
- **External Validation Status:** Failed/unestablished. KPMP local TRI slides have unconfirmed staining (`stain_confirmed: false`), missing pathologist masks, and unresolved commercial/patent reuse terms; external Phase B slides flagged `27/40` empty/extreme and `25/40` low-focus.

---

## 4. Safety & Provenance Guarantees
Every numeric output is wrapped in `TrackedValue` (`MEASURED`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `REFERENCE_ANNOTATION`, `USER_CLINICAL_REPORT`, `UNAVAILABLE`, `EXPERIMENTAL`, `SCRATCH_UNCALIBRATED`). Unavailable denominators remain `None` rather than substituting `eligible_tissue`.
