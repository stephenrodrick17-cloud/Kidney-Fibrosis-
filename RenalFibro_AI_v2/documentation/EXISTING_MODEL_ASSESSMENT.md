# RenalFibro-AI v2 — Existing Model Assessment

**Date:** 2026-11-19  
**Frozen Reference Model:** `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`  
**SHA-256:** `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`

---

## 1. Architecture & Training Specification (`run_renfast_baseline.py`)

- **Model Class:** 4-stage 2D `UNet` (`DoubleConv` with `3×3` conv + `ReLU`, no BatchNorm/InstanceNorm, `MaxPool2d(2)`, `ConvTranspose2d(2)`, `1×1` output logit).
- **Channels:** `3 → 32 → 64 → 128 → 256 → 512 → 256 → 128 → 64 → 32 → 1`.
- **Parameter Count:** `7,760,097` (verified directly).
- **Training Configuration:** `105` train / `18` val `512 × 512` RGB pairs (`[0, 1]` normalization, flips + 90° rotations), `AdamW(lr=1e-3, weight_decay=1e-4)`, `0.5 * BCEWithLogits + 0.5 * SoftDice`, batch size `1`, early stopping `PATIENCE=12`, best epoch `78` (`val_dice = 0.942853`), threshold `0.5`.
- **Phase C Ensemble Siblings:** `PHASEC_UNET_seed_20261122_checkpoint.pt` (`val_dice = 0.9349`, best epoch `63`, created `2026-11-16T21:34:14`) and `PHASEC_UNET_seed_20261123_checkpoint.pt` (`val_dice = 0.9377`, best epoch `79`, created `2026-11-16T21:53:12`).

---

## 2. Quantitative Benchmark Performance (RENFAST `n=50` Official Test Split)

| Metric | Frozen U-Net (`t=0.5`) | Colour Rule (`B - R >= 2`) | 3-Member Ensemble | Notes |
|---|---:|---:|---:|---|
| Image-macro Dice | **`0.91533`** | `0.84171` | `0.9122` | Difference vs. colour: `+0.08700` family-macro (CI `[0.0732, 0.0996]`). |
| Equal-family Dice (`10` families) | **`0.91192`** (CI `[0.8872, 0.9341]`) | `0.82492` (CI `[0.7927, 0.8551]`) | `0.9098` (CI `[0.8827, 0.9345]`) | Ensemble did **not** improve (`-0.0021`, CI `[-0.0062, +0.0015]`). |
| Image-macro IoU | `0.84842` | `0.73469` | `0.8440` | |
| Image-macro Precision / Recall | `0.92984` / `0.91390` | `0.82454` / `0.87936` | `0.9220` / `0.9181` | |
| Tissue-area Bias / MAE / RMSE | `+0.223 pp` / `4.154 pp` / `5.836 pp` | `+3.660 pp` / `7.151 pp` / `9.281 pp` | — | Worst U-Net errors: `1004780` (`18.481 pp`), `1004790_3` (`14.036 pp`). |
| Lin's Concordance / Bland-Altman | `0.861` (`[-11.324, +11.769] pp`) | `0.741` (`[-13.227, +20.546] pp`) | — | Signed-error slope `+0.240` (positive bias on higher-fibrosis patches). |

---

## 3. Documented Failure Modes & Limitations

1. **Brightness & Contrast Fragility (`PHASEC_REPORT.md`):** Paired brightness `(0.5, 1.5)` **FAILED** robustness (`-0.0440` family Dice drop, CI `[-0.0568, -0.0319]`); `0.50×` dark brightness dropped Dice by **`-0.0719`** (`1004762_18` fell to `0.6673`). Saturation `0.40×` also failed (`-0.0291`, CI `[-0.0571, -0.0048]`).
2. **Resolution Sensitivity:** Downscaling `0.50×` dropped Dice by **`-0.0386`**.
3. **Lack of Low-Fibrosis & Normal Calibration:** `0` RENFAST test images lie in `0–5%` or `5–15%` fibrosis (lowest `25.24%`); no detection floor is verified.
4. **External Generalization Failure on KPMP:**
   - Phase B (`40` regions): **`27/40`** empty or extreme predicted area (`<1%` or `>80%`); **`25/40`** low-focus heuristic; up to `34.30 pp` disagreement vs. colour rule; `0` expert reviews.
   - Stage FA / SHOWCASE (`41` Visium libraries): **`9/41` (`22.5%`)** sparse `<1%`; **`36/41` (`87.8%`)** `UNUSUAL` RGB colour screen; `24/41` `>15 pp` disagreement vs. colour rule; cross-participant correlation with collagen genes `p = 1.0`; within-slide `collagen_module` effect failed PLAUS negative-control rule (`CONCERN`, 40th percentile of 20 housekeeping genes).
5. **No Anatomical Exclusion:** Model cannot distinguish interstitial fibrosis from normal Bowman's capsule, vascular adventitia, or large collagenous structures (`SHOW_REPORT.md`).
6. **Uncertainty Not Validated:** 3-member ensemble predictive entropy correlation with `1 - Dice` had family-level Spearman `0.1515` (95% CI `[-0.5472, +0.6914]`, crossing zero).
7. **Image-to-Gene Prediction Failed Twice:** Stage 1d (`n=12`) and GENE2 (`n=40`) both failed preregistered criteria and are permanently retired from v2.

---

## 4. Role in `RenalFibro_AI_v2`

- **Preserved Read-Only:** Loaded strictly with SHA-256 verification (`674b0045...`) as an **experimental baseline fibrosis comparator** inside Module C (`BaselineRenfastModel`), never as a clinically validated diagnostic predictor.
- **No Unfounded Retraining:** Alternative architectures (`U-Net++`, `Attention U-Net`, `DeepLabV3+`/`SegFormer` via MONAI/torchvision) will be cleanly implemented, unit-tested, and benchmarked in `src/fibrosis_segmentation/`, with training locked behind explicit dataset-eligibility and licence gates.
