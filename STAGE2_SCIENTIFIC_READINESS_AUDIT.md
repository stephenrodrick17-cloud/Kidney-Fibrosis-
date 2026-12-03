# RenalFibro-AI v2 — Stage 2 Scientific Readiness Audit

**Audited Directory:** `D:\patent\RenalFibro_AI_v2\` (with read-only hash verification of baseline `D:\patent\`)  
**Audit Date:** 2026-11-19  
**Audit Policy:** Strictly read-only inspection. Zero files modified, retrained, overwritten, or deleted during audit. Clinical readiness, diagnostic utility, and external generalization are **NOT claimed**.

---

## Executive Verdict

`RenalFibro_AI_v2` is a **well-structured, reproducible research software engineering architecture** (`25/25` synthetic/parity pytest passes; legacy `14/14` `PROTO_TESTS.py` and `2/2` `SCRATCH_TESTS.py` unaffected; bit-identical `checkpoint_best.pt` preservation verified). Its **provenance locking, `DatasetRegistry` training refusals, multi-denominator separation (`whole_image`, `eligible_tissue`, blocked `eligible_cortex`/`eligible_interstitium`), and `SCRATCH_VISUALIZATION` safety banners** work reliably in software.

**However, from a biological and medical imaging standpoint, the system is NOT scientifically or clinically validated:**
1. All quantitative biological outputs (`fibrosis %`, `collagen %`) outside RENFAST's single `512 × 512` high-fibrosis patch test split (`n=50`, `>=25.24%` fibrosis) lack pathologist-confirmed external validation.
2. **Module B** (renal cortex/glomeruli/tubules/interstitium segmentation) has **zero trained weights** (`BLOCKED_BY_DATA`), leaving Banff cortical interstitial fibrosis completely unavailable.
3. **Module D** (collagen) is purely a classical uncalibrated Ruifrok–Johnston + Lab + Otsu pipeline with zero wet-lab or multi-scanner validation.
4. **Module F** (uncertainty/rejection) uses **uncalibrated heuristic thresholds** (`0.08` TTA std, `0.30` entropy), failed to raise high internal entropy on an OOD synthetic sample (`0.0223` score on `R_mean z=+3.30`), and lists **MC Dropout** in documentation while **omitting it from runtime code**.
5. **Critical WSI Engineering Defect Found:** In `src/ingestion/loader.py`, `.svs` whole-slide ingestion extracts a downsampled pyramid preview (`~4.04 µm/px`) while writing level-0 native MPP (`0.2527 µm/px`) into `IngestedImage.mpp_x/mpp_y` and skipping scale checks (`qc_engine.py` L154), which would double-downsample WSIs (`~0.06×`) and distort physical `mm²` area calculations if a compatible WSI were ever passed into `run_analysis_pipeline`.
6. Live artifacts in `outputs/` (`smoke_calibrated_trichrome`, `smoke_scratch_uncalibrated`) are **synthetic geometric phantom demonstrations**, not real biopsy results.

---

## Detailed Findings for Audit Questions 1–10

### 1. Fibrosis Model: Checkpoint Usage, Inference Preprocessing, Thresholds & Limitations
- **Does it use the frozen RENFAST checkpoint?** **Yes.** By default (`fibrosis_model=None`), [pipeline.py](file:///D:/patent/RenalFibro_AI_v2/src/application/pipeline.py#L111-L136) calls [load_verified_baseline_unet](file:///D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py#L36-L74), reading `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`, verifying its SHA-256 checksum (`674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`), and loading `payload["model_state"]` strictly into the exact `7,760,097`-parameter `UNetBaseline` (`3→32→64→128→256→512`, ReLU without BatchNorm). *(Note: Two unit/integration CI tests in `test_pipeline_and_exports.py` pass an untrained in-memory `UNetBaseline()` for speed, whereas `test_frozen_baseline_checksum_and_architecture_parity` and `scripts/run_smoke_demo.py` execute the real frozen checkpoint.)*
- **Exact Inference Preprocessing (`loader.py`, `tiling.py`, `baseline_loader.py`):**
  1. EXIF transposition; `RGBA` composited onto white `(255, 255, 255)` background; converted to `uint8 RGB`.
  2. **No stain normalization:** `normalize_reinhard` exists in `stain_deconv.py` but is **never called** by `baseline_loader.py` or `pipeline.py`.
  3. Anisotropic spatial rescaling (`rescale_to_target_mpp`, `PIL.Image.Resampling.LANCZOS`) to `target_mpp = 4.1 µm/px` (`scale_x = mpp_x / 4.1`, `scale_y = mpp_y / 4.1`), suppressed in `SCRATCH_VISUALIZATION`.
  4. Partitioned into non-overlapping `512 × 512` tiles (`overlap=0`), bottom/right **white-padded (`pad_value=255`)**, normalized by `/ 255.0` to `[0.0, 1.0]`.
  5. Forward pass -> `torch.sigmoid(logits)` -> probability stitching -> bilinear resize (`Image.Resampling.BILINEAR`) back to preview grid -> binary thresholding at **`0.5`** (`payload["threshold"]`, verified in `checkpoint_best.pt`).
- **Discrepancies & Limitations Identified:**
  - **WSI Preview-MPP Mismatch Defect:** `loader.py` L155–170 reads downsampled `rgb_preview` from pyramid level `best_level` (`~4.04 µm/px`) yet sets `IngestedImage.mpp_x/mpp_y` to level-0 `0.2527 µm/px`, and `qc_engine.py` L154 bypasses scale bounds for `is_wsi=True`. Calling `predict_probability_map(rgb, source_mpp_x=qc.mpp_x)` in `pipeline.py` L126–133 would erroneously shrink an already ~`4.04 µm/px` image by another `0.2527 / 4.1 ≈ 0.0616×` (~`256×` areal shrinkage). Although `iter_wsi_tiles` is defined at `loader.py` L254, `pipeline.py` never calls it.
  - **Legacy Baseline Divergence:** `PROTO_QUANTIFY.py` computes area percentages on `scaled_rgb` and maps binary masks back via `NEAREST`, whereas `RenalFibro_AI_v2` computes `eligible_tissue` and collagen maps on the preview grid and resizes U-Net probabilities via `BILINEAR`.
  - **Benchmark Scope Limitations:** Validated strictly on `50` `512 × 512` RENFAST tiles (`10` filename families) all showing `>= 25.24%` fibrosis (`0` tiles in `0–5%` or `5–15%`); Phase C documented `-0.0440` Dice degradation under `(0.5, 1.5)` brightness shifts.

### 2. Collagen Quantification Module: Architecture, Stain Assumptions & Validation Evidence
- **Implementation Type:** **100% classical optical-density & colour-thresholding method** ([quantifier.py](file:///D:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py), [stain_deconv.py](file:///D:/patent/RenalFibro_AI_v2/src/preprocessing/stain_deconv.py)). Despite README/plan wording mentioning an *"optional learned mask comparator"*, Module D contains **no trained collagen segmentation model**.
- **Mechanism:**
  - Applies hardcoded 3×3 Ruifrok–Johnston OD matrices from [stain_config.yaml](file:///D:/patent/RenalFibro_AI_v2/config/stain_config.yaml) strictly limited to **`massons_trichrome`** (channel index `1`, aniline blue) and **`sirius_red`** (channel index `0`, Sirius Red). Unsupported stains (`pas`, `he`, `toluidine_blue`, `if_fluorescence`, `unknown`) are refused unless `allow_exploratory_proxy=True` in `SCRATCH_VISUALIZATION`, which emits a `SCRATCH_UNCALIBRATED` proxy (`B - R >= 2`).
  - Blends `0.65 * clip(OD, 0, 1) + 0.35 * CIE Lab chromophore prominence` (`128 - b*` or `a* - 128`), intersected with RGB channel dominance filters (`B - R >= 2 & B >= G - 12` for Trichrome; `R - B >= 12 & R - G >= 8` for Sirius Red) and tissue-masked Otsu (`min_thresh = 0.14`) on non-artefact pixels (`mean RGB < 245`, excluding `mean RGB < 38` and green marker ink).
- **Stain Assumptions & Validation Evidence:**
  - Assumes ideal Beer–Lambert absorbance, standard dye spectra, uniform section thickness, and presence of bimodal collagen foreground inside `eligible_tissue` (`Otsu` + `0.14` floor risks false-positive salt-and-pepper noise on healthy `0–2%` tissue!).
  - **Validation Evidence:** Zero biological/biochemical/pathologist validation exists locally for either Trichrome OD or Sirius Red (`sirius_red` was checked exclusively on a synthetic `256 × 256` green/red array). Additionally, live smoke JSON shows `mean_collagen_od_in_positive = 2.8715` while `od_histogram` bins clip values to `[0.0, 2.0]`, compressing dense staining into the top bin (`33,555 px`).

### 3. Tissue Compartment Module (`Module B`): Weights & Denominator Integrity
- **Trained Weights Status:** **NONE (`0` trained checkpoints exist).** [compartments.py](file:///D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/compartments.py) defines `CompartmentUNet` (`7` classes) as an untrained PyTorch architectural scaffold only.
- **Cortical & Interstitial Unavailability Verified:** Direct code inspection (`compartments.py` L133–209) and live smoke outputs (`smoke_calibrated_trichrome/analysis_report.json` L58–64 & L168–221) confirm that unless a caller manually injects a `reference_compartment_mask` or external checkpoint, Module B unconditionally returns `status = "UNAVAILABLE"` and `None` masks, locking both **`eligible_cortex`** and **`eligible_interstitium`** to `available: false`, `value: null`, `provenance: "UNAVAILABLE"`. KPMP's `11` local `Seg_Masks_Features` packages cannot bridge this gap because they are automated PAS compartment masks with different slide IDs (`S-*`) and geometry than `_TRI_` slides.

### 4. Calculable Measurements on Real Biopsies vs. Synthetic Demonstration Outputs
- **Calculable today ONLY if a real single field/patch passes all strict QC checks** (RGB/RGBA input, confirmed `massons_trichrome` or `sirius_red`, true `mpp_x/y` in `2.05–6.15 µm/px`, `>= 20%` tissue):
  - Image & eligible non-artefact tissue pixel counts + `mm²` geometry (`MEASURED` on non-WSI TIFF/user-calibrated images only; **unreliable for `.svs` WSIs** until preview-MPP bug is fixed).
  - Unvalidated exploratory `AI_ESTIMATE` (`checkpoint_best.pt`) and `CLASSICAL_ESTIMATE` (Ruifrok OD) % values over `whole_image` and `eligible_tissue` (for `massons_trichrome`), or Ruifrok OD % alone (for `sirius_red`).
- **Strictly NOT calculable on real images today:** `eligible_cortex` %, `eligible_interstitium` % (Banff IFTA), glomerular/tubular/vascular sub-scores, collagen mass, disease diagnosis, or image-derived gene abundance.
- **Synthetic vs. Real Output Separation Verified:** The files under `D:\patent\RenalFibro_AI_v2\outputs\smoke_calibrated_trichrome\` and `smoke_scratch_uncalibrated\` (`17.7088%` AI fibrosis vs `17.6754%` Ruifrok OD on `synthetic_trichrome_4_1um.tif`) are synthetic RGB phantom demonstrations created by `scripts/run_smoke_demo.py`, **not real patient biopsies**.

### 5. Uncertainty Calibration Against Actual Segmentation Errors
- **Calibration Status:** **UNCALIBRATED HEURISTIC.**
- `src/uncertainty/reliability.py` computes predictive binary entropy, 4-fold symmetry TTA std (`compute_tta_uncertainty`), 3-seed U-Net ensemble variance (`compute_ensemble_uncertainty`), `>15 pp` mask disagreement, and RENFAST 6-feature RGB Z-score OOD status.
- Thresholds (`uncertain_std_threshold = 0.08`, `uncertain_entropy_threshold = 0.30`, QC deductions `-40/-20/-15/-10`) have **never been calibrated** against pixel errors or slide MAE (no ECE, no selective risk-coverage AUROC). Live evidence from `smoke_calibrated_trichrome/analysis_report.json` L235–244 proves the uncalibrated gap: on a clearly synthetic OOD phantom (`R_mean z = +3.30`), predictive entropy was just `0.0168` (`uncertainty_score_0_to_1 = 0.0223`, `mean_tta_std = 0.0041`) — dangerously confident mathematically and only caught by the RGB Z-score rule. Moreover, **MC Dropout execution is `NOT_IMPLEMENTED`** (`checkpoint_best.pt` has `dropout_p=0.0` and `reliability.py` has no MC Dropout pass), and `run_tta`/`run_ensemble` default to `False` in `pipeline.py`.

### 6. Measurements Lacking Pathologist-Confirmed Reference Annotations
- **Every clinical/biological target metric outside RENFAST's unverified internal test tiles:**
  - All `34` KPMP `_TRI_` WSIs (`0` completed expert outlines: `PHASEB_REVIEW_FORM.csv` 40/40 blank; `PHASEB2` `0/20` returned).
  - All `41` KPMP Visium spatial slides (`0` expert masks; `PLAUS CONCERN`).
  - All `16` `_PAS_`, `6` `_HE_`, `2` `_TOL_` WSIs and multimodal `AF/SHG`, `IF`, `IMC`, `CODEX` collections (`0` aligned interstitial fibrosis ground truth).
  - All `Sirius Red` collagen estimates, `Module B` compartments, `0–15%` minimal-to-mild fibrosis biopsy cases (`0/50` in RENFAST test split), `Module G` real clinical EHR biopsy report parsing accuracy (`tested on 2 synthetic files only`), and `Module I` spatial transcriptomics correlations.

### 7. Dataset Permissions & Split Inconsistencies Verification
Verified directly across `DATA_INVENTORY.md`, `DATA_PERMISSION_REGISTER.md`, and `registry.json`:
- **RENFAST Count & Split Reconciliation Exact:** `550` raw train/test entries - `250` byte-identical train duplicates = `300` unique (`250` train + `50` test); subtracting `127` unique train pairs sharing filename-family prefixes with the `10` official test families leaves `173` active (`105` train [`6` families] / `18` val [`1` family `1004770`] / `50` test [`10` families]). Grouping units are **filename families, not verified patient/slide IDs**; physical pixel spacing is absent (`4.1 µm/px` assumed); Mendeley licence field and `PHASEA_PERMISSION_RECORD.md` remain **blank** (`UNRESOLVED`).
- **Checkpoint Dates Reconciled:** `PHASEC_UNET_seed_20261122/20261123_checkpoint.pt` carry future-looking substrings (`20261122`, `20261123`) that are actually 8-digit PRNG seeds (`PHASEC_run.py` L38); true creation timestamps are `2026-11-16`.
- **KPMP & External Restrictions:** KPMP `Access=open` lacks commercial/patent reuse clearance (`8` Stage 1d files lack DOIs); external public dataset scan (`Stage EXT`) yielded **`0` eligible datasets**; `OpenSlide` dependency carries `LGPL-2.1-only`/`GPL-2.0` licensing review obligations.

### 8. Honesty, Disclaimers & Mode Separation Audit
- **Verified Safeguards:** Mandatory `RESEARCH_DISCLAIMER` appears on every Streamlit page (`st.error`), JSON report (`disclaimer`), and ReportLab PDF; `ReliabilityTier` tops out at `HIGH_CONFIDENCE_EXPLORATORY`; `SCRATCH_VISUALIZATION` forces `measurements = None` (`0c94711b8fb6404e/analysis_report.json` L95) and burns unmistakable dark-red `"RESEARCH VISUALIZATION ONLY - UNCALIBRATED SCRATCH - NOT VALIDATED"` banners into PNGs.
- **Residual Communication / Bypass Risks:**
  1. `ValidationMode.STRICT` (`"STRICT_CALIBRATED"`) reflects *strict input QC/scale compliance*, not clinical accuracy, which could be misunderstood without reading disclaimers.
  2. Streamlit Page 1 (`streamlit_app.py` L76–84) permits any user to type manual `user_mpp_x/y` and select `massons_trichrome`, elevating an unverified image cleanly into `STRICT`/`EXPLORATORY` quantification with no calibration certificate verification.
  3. Unused legacy `D:\patent\NRM2_KidneyFibro_AI\` remains on disk with `52` zero-byte `.py` files (strictly excluded from `RenalFibro_AI_v2`).

### 9. Streamlit Application Inspection (`src/application/streamlit_app.py`)
- **Precondition Check:** **NOT satisfied.** Because **zero local real datasets** possess both verified data-use permission AND compatible stain/annotation processing eligibility, **no KPMP or RENFAST real sample was run through the Streamlit UI**, in strict compliance with Audit Rule 9.
- **Static Code Audit (`streamlit_app.py` L1–238):** All 6 pages (`Upload Sample`, `Quality Assessment`, `Image Analysis`, `Quantitative Results`, `Biopsy Report Comparison`, `Export`) cleanly wrap `run_analysis_pipeline`, `export_analysis_outputs`, `ProvenanceLedger`, and `DatasetRegistry`. Two minor UX observations noted: manual `user_mpp`/`stain_type` UI overrides are accepted unverified (`L79–84`), and molecular CSV upload uses image `specimen_id` without a dedicated `molecular_sample_id` text box (`L94–105`).

### 10. Legacy Baseline Integrity & Checkpoint Hash Verification
Live cryptographic SHA-256 verification executed on `2026-11-19` confirms **bit-for-bit immutability** of the entire frozen baseline:
- `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (`31,058,489` B): **`674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`** (exact match)
- `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` (`31,059,865` B): **`df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`** (exact match)
- `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` (`31,059,865` B): **`0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38`** (exact match)
- `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json` (`586` B): **`b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29`** (exact match)
- `D:\patent\prototype\PROTO_VALIDATE.py` (`10,809` B): **`0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73`** (exact match)
- `D:\patent\m2t49zf6xr-1.zip` (`518,896,940` B): **`f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`** (exact match)

Prior test verification recorded: `RenalFibro_AI_v2` pytest (`25/25 passed`), `PROTO_TESTS.py` (`14/14 OK`), and `SCRATCH_TESTS.py` (`2/2 OK`).

---

## Summary Recommendation — Top 3 Priority Experiments
1. **Experiment 1:** Fix WSI preview-MPP bug cleanly, resolve legal reuse terms, and execute a blinded multi-pathologist `Masson's Trichrome` validation study spanning the missing **`0–15%` low-fibrosis band** across $\ge 2$ scanners ([NEXT_EXPERIMENTAL_PLAN.md](file:///D:/patent/NEXT_EXPERIMENTAL_PLAN.md#L16)).
2. **Experiment 2:** Acquire co-registered multi-class anatomical annotations to train & benchmark **Module B** (`UNet`/`UNet++`/`AttentionUNet`/`DeepLabV3+`), unlocking validated `eligible_cortex` and **`eligible_interstitium`** (Banff IFTA) denominators ([NEXT_EXPERIMENTAL_PLAN.md](file:///D:/patent/NEXT_EXPERIMENTAL_PLAN.md#L33)).
3. **Experiment 3:** Empirically calibrate **Module F** uncertainty & rejection thresholds against actual per-tile/case errors via ECE & selective AUROC, and validate **Module D** Trichrome/Sirius Red OD deconvolution across lab stain shifts & serial sections ([NEXT_EXPERIMENTAL_PLAN.md](file:///D:/patent/NEXT_EXPERIMENTAL_PLAN.md#L48)).
