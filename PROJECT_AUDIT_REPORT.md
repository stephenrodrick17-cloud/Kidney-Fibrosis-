# RenalFibro-AI — Stage 0 Complete Project Audit Report

**Project Directory:** `D:\patent\`  
**Project Name:** RenalFibro-AI  
**Audit Date:** 2026-11-18  
**Patent Status:** NOT FILED — Internal confidential audit only. Do not publicly disclose or upload new implementation details to public repositories.  
**Scope:** Read-only inspection of all existing files, models, scripts, datasets, annotations, and reports across `D:\patent\`. No weights, validation thresholds, or existing files were modified or deleted.

---

## Executive Summary

The `D:\patent\` workspace contains one working, reproducible, hash-verified **2D U-Net binary segmentation prototype** trained on the public **RENFAST** renal fibrosis tile benchmark (`m2t49zf6xr-1.zip`, test image-macro Dice `0.9153`), a strict validation wrapper (`prototype/PROTO_VALIDATE.py`), an off-scale visualization mode (`scratch/SCRATCH_VISUALIZE.py`), and extensive multi-stage audit/association pipelines (`stage0_audit`, `stage1*`, `stage2A_audit`, `stage2C_redesign`, `stage_G2`, `stage_FA`, `stage_PLAUS`, `stage_PCT`, `stage_PXY`, `stage_EXT`, `stage_NRM2`, `stage_REFSCORE`, `stage_PNL`, `stage_SHOWCASE`, `stage_DEMO`, `stage_DISC`).

**Critical finding:** While the frozen U-Net reproduces its benchmark overlap on RENFAST `512 × 512` test tiles (`Dice = 0.9153`), **every external validation, clinical/pathology calibration, compartment-specificity check, and image-to-gene transfer attempt has either failed, raised a `CONCERN`, or remains blocked due to missing expert annotations, missing physical pixel-spacing/stain verification, and unresolved data permissions.**

---

## 1. RENFAST Dataset and Original Labels

- **Source:** Mendeley Data record `m2t49zf6xr` v1 (DOI: `10.17632/m2t49zf6xr.1`), local archive `D:\patent\m2t49zf6xr-1.zip` (`518,896,940` bytes; SHA-256 `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`).
- **Contents (`2,350` archive entries):**
  - Fibrosis split (`FIBROSIS_TRAIN` / `FIBROSIS_TEST`): `500` raw train PNG/TIF pairs and `50` official test PNG/TIF pairs (`550` entries total).
  - Vessel split: `350` unique pairs (`300` train, `50` test) — not used by the fibrosis baseline.
- **Duplicate and Family Overlap Findings (`stage2A_audit/PHASEA_RESULTS.md`, `renfast_baseline_run/audit_summary.json`):**
  - Within the `500` raw `FIBROSIS_TRAIN` entries, **`250` are byte-identical duplicates**, leaving `250` unique pairs (`17` filename families).
  - Of those `250` unique train pairs, **`127` share filename-family prefixes with the `50` official test pairs** (`10` test families) and were excluded by `run_renfast_baseline.py` to prevent family leakage.
  - Active leak-checked split: **`105` training pairs (`6` filename families)**, **`18` validation pairs (`1` filename family: `1004770`)**, **`50` official test pairs (`10` filename families)** (`300` unique pairs total).
- **Label Characteristics:**
  - Binary `MANUAL_FIBROSIS` `.tif` masks with exact pixel values `{0, 255}` (`512 × 512` pixels).
  - Foreground fibrosis fraction across active training pairs: **min `0.2028` (`20.28%`), median `0.3712` (`37.12%`), max `0.6314` (`63.14%`)**.
  - Across the `50` official test images (`stage_PCT/PCT_REPORT.md`): **`0` images in the `0–5%` or `5–15%` low-fibrosis bands**; `8` images in `15–30%` (minimum `25.24%` in `1004788`); `42` images `> 30%`.
- **Provenance & Permission Gaps:**
  - Filename families (`1004762`, etc.) are **not verified patient or slide IDs**.
  - Physical pixel spacing (`µm/px`) and magnification are **absent** from both the archive and Mendeley record (`4.1 µm/px` is an undocumented working assumption).
  - Exact annotator identity, pathologist adjudication, and numeric clinical fibrosis grades (e.g., IFTA/Banff) are **unverified**.
  - Dataset licence field on Mendeley is **blank** and no licence file exists in the ZIP; user-reported written permission wording remains **UNRESOLVED** (`PHASEA_LICENCE_REGISTER.md`, blank `PHASEA_PERMISSION_RECORD.md`).

---

## 2. Frozen U-Net Architecture and Weights

- **Source Definition:** `D:\patent\stage2A_audit\run_renfast_baseline.py` (lines 323–366).
- **Architecture (`UNet`):**
  - 4-stage encoder-decoder 2D CNN with skip connections (`DoubleConv` blocks: two `3×3` `Conv2d(padding=1)` + `ReLU(inplace=True)` layers, no BatchNorm).
  - Channel progression: `3 → 32 → 64 → 128 → 256 → 512` (bottleneck) → `256 → 128 → 64 → 32 → 1` (`1×1` output logit map).
  - Downsampling: `MaxPool2d(kernel_size=2, stride=2)`. Upsampling: `ConvTranspose2d(kernel_size=2, stride=2)`.
  - **Total trainable parameters:** **`7,760,097`** (verified directly from `UNet()`).
  - No pretrained backbone weights (trained from random initialization).
- **Frozen Weights (`checkpoint_best.pt`):**
  - Path: `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (`29.6 MB`).
  - Verified SHA-256: **`674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`**.
  - Fixed binarization threshold: `0.5` applied to `sigmoid(logits)`.
- **Additional Phase C Checkpoints:** Two additional scratch-trained U-Nets (`PHASEC_UNET_seed_20261122_checkpoint.pt` and `PHASEC_UNET_seed_20261123_checkpoint.pt`) were trained solely for a 3-member uncertainty ensemble test (`stage2A_audit/PHASEC_REPORT.md`).

---

## 3. Original Training and Testing Methodology

- **Training Setup (`run_renfast_baseline.py`):**
  - Inputs: `512 × 512` RGB patches normalized to `[0, 1]` (`/ 255.0`), bottom/right padded to multiples of `16` if needed; no stain normalization.
  - Augmentations (training only): random horizontal flip (`p=0.5`), vertical flip (`p=0.5`), random `90°` rotations (`0–3` turns).
  - Loss: `0.5 * BCEWithLogitsLoss + 0.5 * SoftDiceLoss` (`eps = 1e-6`).
  - Optimizer: `AdamW(lr=1e-3, weight_decay=1e-4)`, batch size `1`, deterministic CUDA mode (`SEED = 20261116`).
  - Early stopping: `MAX_EPOCHS = 100`, `PATIENCE = 12` on validation Dice at threshold `0.5`. Completed `90` epochs in `1,215.39 s` on NVIDIA GeForce RTX 3050 Laptop GPU; best checkpoint saved at **epoch `78`** (validation Dice `0.942853`).
- **Evaluation Setup (`evaluate_once`, `PHASEA_run_audit.py`):**
  - Single locked evaluation on the `50` official test pairs (`BOOTSTRAP_SEED = 20261117`, `10,000` replicates resampling the `10` test filename families).
  - Compared against a training-tuned colour rule (`uint8 B - R >= 2`) and all-background baseline.
  - Stronger baseline comparison (`DeepLabV3-ResNet50`) was **BLOCKED** after preflight timing projected `8,070.79 s` (`> 7,200 s` cap).

---

## 4. Reported Dice Score of `0.915`

- **Exact Audited Values (`stage2A_audit/PHASEA_RESULTS.md`, `stage_PCT/PCT_REPORT.md`, `stage_PXY/PXY_REPORT.md`):**
  - **Image-macro Dice (`n=50`):** `0.9153306336` (rounded `0.9153` / `0.915`), independently recomputed to `0.0` difference.
  - **Equal-family-macro Dice (`10` families):** `0.91192` (family-bootstrap 95% CI: **`0.88724–0.93405`**; within-family image-bootstrap 95% CI: `0.89980–0.92292`).
  - **Other overlap metrics (image-macro / family-macro):** IoU `0.84842 / 0.84259`, Precision `0.92984 / 0.94596`, Recall `0.91390 / 0.89113`.
  - **Comparison vs. Colour Baseline (`B - R >= 2`):** Colour rule scored `0.84171` image-macro Dice (`0.82492` family-macro). Paired U-Net minus Colour difference: **`+0.08700`** (95% CI `0.07316–0.09962`).
  - **Area Percentage Error (`stage_PCT` / `stage_PXY`):** U-Net tissue-area mean bias `+0.223 pp`, MAE `4.154 pp`, RMSE `5.836 pp`, Pearson `0.905`, Spearman `0.865`, Lin concordance `0.861`, Bland-Altman limits `[-11.324, +11.769] pp`; paired U-Net minus Colour MAE difference `-2.996 pp` (95% CI `[-4.193, -1.429]`, better on `38/50` images). Worst U-Net errors: `1004780` (`18.481 pp`), `1004790_3` (`14.036 pp`), `1004762_18` (`12.465 pp`).
- **Key Audit Caveat:** This `0.915` metric measures pixel overlap solely against `512 × 512` RENFAST dataset-provided masks across `10` filename families in the `25.2%–59%+` fibrosis range. It does **not** measure patient-level generalization, low-fibrosis (`0–15%`) performance, or clinical accuracy.

---

## 5. `PROTO_VALIDATE.py` (Strict Validation Module)

- **Location:** `D:\patent\prototype\PROTO_VALIDATE.py` (SHA-256 `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73`, verified unchanged against `PROTO_FILE_HASHES.csv`).
- **Enforced Gates & Refusal Conditions:**
  1. **Checkpoint integrity:** Requires `checkpoint_best.pt` SHA-256 == `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.
  2. **Mandatory warnings (`PROTO_WARNINGS.md`):** Loads W1–W5 (`RESEARCH USE ONLY`, stain/scale restriction, RENFAST `0.915` scope, association-only gene note, single-sample limit).
  3. **Input format & mode:** Strictly requires `PNG`, `JPEG`, or `TIFF` in **`RGB` mode** (explicitly refuses `RGBA`, grayscale `L`, or `.svs` directly).
  4. **Size limits:** Rejects files `> 100 MB` or `> 100,000,000` pixels (both original and rescaled).
  5. **Mandatory measured scale (`input_mpp`):** Rejects `None`, `<= 0`, or non-finite values (*"the tool will not guess"*). Requires `scale_factor = input_mpp / 4.1` in **`[0.5, 1.5]`** (`2.05–6.15 µm/px`).
  6. **Tissue fraction:** Rescales via Pillow `LANCZOS`; requires `mean(R, G, B) < 245.0` on at least **`20%` (`0.20`)** of pixels.
- **Test & Integrity Status:** All `14/14` unit/regression tests in `prototype/PROTO_TESTS.py` pass (`OK`). *(Audit note: `prototype/PROTO_QUANTIFY.py` has a pre-existing single-word string edit on line 369 timestamped `2026-11-18 14:51:38` changing `"Stop:"` to `"Sinset-block-start:"`; `PROTO_VALIDATE.py` and `checkpoint_best.pt` remain bit-for-bit unmodified.)*
- **Additional Scaffold Note (`NRM2_KidneyFibro_AI`):** Inspection revealed that all `52` `.py` source files inside `D:\patent\NRM2_KidneyFibro_AI\` are **empty (`0` bytes)**, leaving only `.pyc` bytecode caches and two prior output snapshots (`outputs/demo`, `outputs/real_phaseb_region`). It cannot be used or maintained as active source code.

---

## 6. RGB Colour Screening

- **Definition (`stage2A_audit/PHASEC_run.py` / `PHASEC_ood_feature_stats.json` / `PROTO_VALIDATE.py`):**
  - Extracts 6 full-image RGB statistics on original input pixels: `(R_mean, G_mean, B_mean, R_sd, G_sd, B_sd)`.
  - Compares against RENFAST training-only reference means `(109.89, 102.45, 112.09, 61.28, 66.70, 63.26)` and SDs `(27.37, 27.29, 26.97, 15.04, 14.43, 13.75)`.
  - Flags **`UNUSUAL`** if any `|z| > 3.0`; otherwise `IN RANGE`. This is a non-blocking screening heuristic (not a validated out-of-distribution detector).
- **Empirical Behavior:**
  - Flagged `0/50` RENFAST test images (providing no flagged subset to calibrate failure thresholds).
  - Flagged **`36/41` (`87.8%`) KPMP Visium library images** in `stage_SHOWCASE`.
  - Flagged **`2/2` user-uploaded trichrome images** (`R_mean z = +3.25` on cortex field; `B_mean z = +3.08` on glomerular field).
  - Across KPMP Visium slides (`FA_COLOR_CONFOUND_CHECK_FINAL.csv`), image-colour hue quartiles alone explained more variation (`eta^2 = 0.0757`) than the strongest gene correlation (`MMP2 rho^2 = 0.0331`).

---

## 7. Image Calibration and Scale Verification

- **RENFAST Scale Gap:** RENFAST PNGs contain **no physical pixel-spacing metadata**. The `4.1 µm/px` target resolution is an unverified assumption (`SHOW_PREREG.md`, `DEMO_REPORT.md`).
- **KPMP WSI Headers:** Verified via `openslide` across all `58` local `.svs` files (`Aperio`, `40×` objective): native base-layer spacing is `0.2527 µm/px` (`48` files), `0.262761 µm/px` (`6`), `0.262968 µm/px` (`2`), or `0.262438 µm/px` (`2`). Level 2 downsamples (`~16×`) yield `~4.04–4.21 µm/px`.
- **KPMP Visium Spatial Images:** Derived effective spacing from `55 µm / (spot_diameter_fullres * tissue_hires_scalef)` across `41` libraries ranges from **`3.310` to `3.627 µm/px`**, resampled via `LANCZOS` to `4.1 µm/px`.
- **External & User Images:** `1,315` external KPMP metadata records (`NRM2_STAGE2_MPP_SCANNER_AUDIT.csv`) and user-uploaded microscope JPEGs have **no `µm/px` metadata**.
- **Scale & Brightness Fragility (`PHASEC_REPORT.md`):**
  - Resizing RENFAST test images by `0.50×` reduces U-Net family Dice by **`-0.0386`** (`0.8733`, CI `[0.8511, 0.8942]`).
  - Extreme brightness `(0.5, 1.5)` **FAILED** the robustness criterion (`-0.0440` paired Dice drop; `-0.0719` at `0.50×` brightness, `1004762_18` dropped to `0.6673`).

---

## 8. Existing Scratch Visualization Pipeline

- **Location:** `D:\patent\scratch\SCRATCH_VISUALIZE.py` and `D:\patent\scratch\SCRATCH_TESTS.py` (completely isolated from `D:\patent\prototype\`).
- **Design & Safeguards:**
  - Permits inspection of images lacking `µm/px` metadata and handles `RGBA` (alpha-composited onto white `(255, 255, 255)`) and non-`512` dimensions (bottom/right white-padded `512 × 512` tiling, cropped back to original dimensions).
  - Runs strict validation (`PROTO_VALIDATE.validate_image`) first and logs its exact `REFUSED` message inside `SCRATCH_*_METADATA.json`.
  - Never silently assumes `4.1 µm/px`: explicitly labels missing spacing `ASSUMED — UNCALIBRATED`, burns an auto-fitted `RESEARCH VISUALIZATION ONLY — NOT VALIDATED` banner onto outputs, preserves original input SHA-256, and omits validated fibrosis percentages, gene predictions, and clinical interpretations.
  - Verified (`2/2` tests in `SCRATCH_TESTS.py` including synthetic `1494 × 1215 RGBA`; `14/14` tests in `PROTO_TESTS.py` unchanged).

---

## 9. KPMP Histology Image Availability and Actual Stain Types

**Do NOT assume KPMP images are Masson's Trichrome.** Direct inspection of local files, OpenSlide headers, and `atlas_repository_filelist-20261105.csv` establishes:

- **Local Whole Slide Images (`58` `.svs` files in `D:\patent\`):**
  - `_TRI_`: `34` files (`29` unique participant IDs). Catalog workflow lists `"TRI stain"` only — **exact trichrome protocol (Masson's vs. other) is unspecified and unconfirmed** (`Masson_Confirmed = No` in `NRM2_STAGE2_STAIN_AUDIT.csv`).
  - `_PAS_`: `16` files (`15` unique slides; `14` participant IDs), mostly paired with automated PAS compartment segmentation archives (`Seg_Masks_Features*_extracted`).
  - `_HE_`: `6` files (`5` participant IDs) — H&E stain, incompatible with Masson's trichrome models.
  - `_TOL_`: `2` files (`1` participant ID, `27-10207`) — Toluidine blue stain, incompatible with Masson's trichrome models.
- **Local Visium `tissue_hires_image.png` (`41` libraries / `40` participants):**
  - Catalog strategy `Spatial Transcriptomics Visium` / workflow `Spatial Imaging Data`; exact histologic stain protocol (commonly H&E or IF on Visium) is **not verified as Masson's trichrome** (`median_tissue_hue` spans `14.0` to `177.0`, and `36/41` fail the RENFAST RGB colour screen).
- **Local Multi-modal / Other Microscopy TIFFs:**
  - `AF/SHG` composite max projection (`27-10217`), 8-channel 3D `IF` (`29-10016`), `Keyence` QC light microscopy (`29-10408`), Visium fullres `TIFF` (`27-10207`), `working\Analyses_and_QC` SHG/VTEA files, and `16410\` IMC/CODEX collections (`Sample95`, `25-0277`).
- **Remote KPMP Catalog Metadata (`atlas_repository_filelist-20261105.csv` & `stage_NRM2`):**
  - `1,315` open `TRI` metadata records (`666` unique participants) exist remotely without local files, MPP, scanner, or Masson's confirmation.

---

## 10. Existing External Validation Failures

| Audit / Stage | Scope | Outcome | Specific Failure / Blocker Details |
|---|---|---|---|
| **Phase B** (`stage2A_audit/PHASEB_REPORT.md`) | `40` `512×512` KPMP `TRI` regions (`26` slides / `25` participants) | **Unvalidated / High Flag Rate** | **`27/40`** regions flagged empty/extreme (`<1%` or `>80%`); **`25/40`** low-focus heuristic (`Laplacian < 50`); up to `34.30 pp` disagreement vs. colour rule; `0` pathologist reviews completed (`PHASEB_REVIEW_FORM.csv` blank). |
| **Phase C** (`stage2A_audit/PHASEC_REPORT.md`) | RENFAST robustness, ensemble uncertainty, DeepLab | **FAIL / NOT ESTABLISHED / BLOCKED** | Brightness `(0.5, 1.5)` **FAILED** robustness (`-0.0440` Dice); uncertainty vs. `1 - Dice` correlation **NOT ESTABLISHED** (`rho = 0.1515`, CI `[-0.547, 0.691]`); DeepLab **BLOCKED** (`>7,200 s`). |
| **Stage 1 / 1d / GENE2** (`STAGE1D_REPORT.md`, `GENE2_REPORT.md`) | Image-to-gene prediction (`12` new + `40` combined Visium participants) | **FAIL / NOT MET** | Stage 1 Gate A **FAIL**; Stage 1d ResNet-50 MLP vs. Colour Ridge delta `0.1013` (CI `[-0.0123, 0.2185]`, **FAIL**); GENE2 primary delta `-0.0207` (CI `[-0.1301, 0.0859]`, Spearman `0.1154 < 0.30`, **NOT MET**). |
| **Stage FA & PLAUS** (`FA_REPORT.md`, `PLAUS_REPORT.md`) | Within-slide & cross-slide fibrosis-to-gene association (`40` participants) | **Gate 1 NOT PASSED / PLAUS CONCERN** | Within-slide `collagen_module` (`0.1249`) ranked at **40th percentile** (`0.45` rank fraction) of `20` housekeeping control genes (`95th pct = 0.2887`, **Rule 1 FAIL**); spatial permutation & edge exclusion **NOT AVAILABLE** (**Rule 4 FAIL**); colour `eta^2` (`0.0757`) exceeded max gene `rho^2` (`0.0331`); cross-participant correlation **absent** (all Holm `p = 1.0`). |
| **Stage SHOWCASE** (`stage_SHOWCASE/SHOW_REPORT.md`) | Per-library audit (`41` libraries / `40` participants) | **Exploratory Only** | `9/41` (`22.5%`) sparse U-Net masks (`<1%`); `24/41` `>15 pp` U-Net/colour disagreement; `36/41` `UNUSUAL` RGB colour screen. |
| **Stage EXT & PXY** (`EXT_DATASET_REGISTER.md`, `PXY_REPORT.md`) | External public datasets & proxy models | **0 Eligible / BLOCKED** | `0` public external kidney fibrosis mask datasets passed licence/label/scale criteria (`4299694` is glomeruli only at `~10 µm/px`); `0` external proxy models eligible (`SarderLab` login/no licence; `vkola-lab` no weights). |
| **Stage REFSCORE & PNL** (`REFSCORE_REPORT.md`, `PNL_REPORT.md`) | Healthy reference distribution & biomarker panel | **STOPPED** | `21` candidate reference participants found (`164-10`, `164-22` local), **`0` histologically verified**, `0` workbook pathology scores, unresolved KPMP commercial/patent reuse terms. |
