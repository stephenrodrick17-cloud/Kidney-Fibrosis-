# 03 — Existing Model & Checkpoint Audit

Every PyTorch checkpoint file across `D:\patent\` and every model architecture defined in `D:\patent\RenalFibro_AI_v2\src\` was inspected strictly read-only on CPU (state-dict keys, tensor shapes, parameter counts, and SHA-256 checksums). Zero checkpoints were modified.

Machine-readable summary: [`model_checkpoint_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/model_checkpoint_inventory.csv).

---

## 1. Local Checkpoints Verified on Disk (`5` PyTorch Model Files)

### 1.1 Frozen RENFAST Binary Fibrosis U-Net (`checkpoint_best.pt`)
- **Checkpoint Path:** `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (`31,058,489` bytes)
- **SHA-256:** `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (matches `config/model_config.yaml` bit-for-bit)
- **Architecture:** `UNetBaseline` (`src/fibrosis_segmentation/architectures.py`) — 4-stage encoder/decoder `Conv2d(3×3) + ReLU` U-Net (`3 -> 32 -> 64 -> 128 -> 256 -> 512 -> 256 -> 128 -> 64 -> 32 -> 1`), **no BatchNorm**.
- **Exact Parameters:** `7,760,097` across `46` tensors (`29.60 MB` FP32).
- **Input / Output:** `3` RGB channels, `512 × 512` tiled input (`float32` scaled `[0, 1]`, white-canvas padded); `1`-channel binary logit → `sigmoid` → binary mask at threshold `0.50`.
- **Training Dataset & Script:** `RENFAST FIBROSIS_TRAIN` (`105` train / `18` val / `50` test leak-free active pairs; train families `['1004772', '1004776', '1004778', '1004786', '1004792', '1004794']`, val family `['1004770']`); script `D:\patent\stage2A_audit\run_renfast_baseline.py` (trained `2026-11-16`, seed `20261116`, best epoch `78`, val Dice `0.942853`).
- **Inference Entry Point:** `src/fibrosis_segmentation/baseline_loader.py::predict_probability_map()` (single-pass LANCZOS rescale to `4.1 µm/px` when calibrated, `512 × 512` white-padded tiling, bilinear probability remap to preview grid).
- **Validation Status:** Internal RENFAST test Dice `0.9153` (`50` tiles). **NOT externally validated** on independent biopsy cohorts, scanners, or pathologist-annotated clinical WSIs.
- **Known Limitations:** Assumed `4.1 µm/px` MPP (not recorded in RENFAST); `-0.044` Dice drop under `0.5×` brightness darkening; accuracy degradation at half resolution; high fibrosis prevalence bias (`>=25.24%` in test set); **unresolved RENFAST licence** blocks commercial/patent derivative use.
- **Reuse Decision:** **Keep strictly frozen and separate** as an internal regression baseline / legacy comparator. Do not overwrite or fine-tune in place.

### 1.2 Phase C Ensemble Seed U-Nets (`2` Checkpoints)
- **Seed `20261122`:** `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` (`31,059,865` bytes)
  - **SHA-256:** `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`
  - Best epoch `63`, val Dice `0.934900`, `7,760,097` params (`46` tensors).
- **Seed `20261123`:** `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` (`31,059,865` bytes)
  - **SHA-256:** `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38`
  - Best epoch `79`, val Dice `0.937679`, `7,760,097` params (`46` tensors).
- **Training Script & Dataset:** `D:\patent\stage2A_audit\PHASEC_run.py` on the exact same RENFAST 105/18 split (`2026-11-16`).
- **Inference Entry Point:** `src/fibrosis_segmentation/baseline_loader.py::load_ensemble_unets()` → `uncertainty/reliability.py::compute_ensemble_uncertainty()`.
- **Validation Status & Limitations:** 3-seed ensemble slightly *reduced* test Dice (`-0.0021` vs baseline); ensemble standard deviation is **not calibrated against actual segmentation errors**; inherits identical RENFAST domain & licence blockers.
- **Reuse Decision:** Keep frozen for exploratory epistemic-variance comparison only.

### 1.3 Legacy Stage 1d Expression Probe (`frozen_model_state.pt`)
- **Checkpoint Path:** `D:\patent\stage1d_freeze\frozen_model_state.pt` (`1,057,739` bytes)
- **SHA-256:** `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53`
- **Verified Architecture (from raw state dict):** 2-layer MLP (`layers.0: 2048 -> 128`, `layers.2: 128 -> 12`), **`263,820` parameters** (`4` tensors). **NOT a segmentation U-Net.**
- **Training Dataset:** KPMP Local Visium Stage 1 (`28` participants) spot ResNet-50 features → 12 gene expression targets.
- **Inference Entry Point in `RenalFibro_AI_v2`:** **NONE** (not loaded anywhere in v2; hashed only as a regression immutability check).
- **Validation Status:** **FAILED biological validation** (Stage 1d Gate A FAIL; Stage G2 cross-participant Spearman `0.1154` FAIL).
- **Reuse Decision:** **Archive only as negative experimental evidence.** Never deploy or claim image-to-gene prediction from this checkpoint.

### 1.4 Cached Torchvision ResNet-50 (`resnet50-11ad3fa6.pth`)
- **Checkpoint Path:** `D:\patent\stage1_expression\model_cache\checkpoints\resnet50-11ad3fa6.pth` (`102,540,417` bytes)
- **SHA-256:** `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca`
- **Architecture & Params:** Standard ImageNet-1K V2 `ResNet-50`, **`25,610,205` parameters** (`320` tensors, BSD-3-Clause).
- **Status in `RenalFibro_AI_v2`:** Not currently wired into v2 inference or feature extraction.
- **Reuse Decision:** Legally clean (BSD-3-Clause) offline pretrained encoder candidate for future v3 tile embedding or encoder-decoder experiments (subject to 4 GB VRAM budget).

---

## 2. Untrained Architecture Scaffolds & Non-ML Modules in `RenalFibro_AI_v2`

| Component | Source File | Exact Parameters | FP32 Size | Trained Weights | Status & Assessment |
| :--- | :--- | ---: | ---: | :---: | :--- |
| **`CompartmentUNet`** (7 classes, base=32) | `src/tissue_segmentation/compartments.py` | `7,763,239` | `29.61 MB` | **NONE** | Untrained 4-stage BatchNorm U-Net scaffold. Flat 7-class taxonomy has medullary-tubule conflation flaw; inference is single-shot (no tiling). |
| **`AttentionUNet`** (base=32, 1 / 7 classes) | `src/fibrosis_segmentation/architectures.py` | `7,851,285` / `7,851,483` | `29.95 MB` | **NONE** | Untrained BatchNorm Attention U-Net. Fits comfortably on 4 GB RTX 3050 with AMP & batch size 2–4. |
| **`UNetPlusPlus`** (base=32, 1 / 7 classes) | `src/fibrosis_segmentation/architectures.py` | `2,234,497` / `2,234,695` | `8.52 MB` | **NONE** | Untrained 3-stage nested U-Net++. Lightest trainable candidate (`2.23M` params); smaller receptive field (3 pools vs 4). |
| **`DeepLabV3Wrapper`** (ResNet-50, 1 / 7 cls) | `src/fibrosis_segmentation/architectures.py` | `39,633,729` / `39,635,271` | `151.19 MB` | **NONE** | Wraps `torchvision` **DeepLabV3** (NOT DeepLabV3+ despite alias `deeplabv3_plus`). Heavy for 4 GB VRAM; Phase C run previously aborted exceeding `7200 s` budget; ASPP BatchNorm fails at `batch_size=1`. |
| **Classical Collagen OD Engine** | `src/collagen_quantification/quantifier.py` + `stain_deconv.py` | `0` (deterministic) | — | N/A | Operational Ruifrok-Johnston 3×3 OD deconvolution + CIELAB blueness/redness + Otsu thresholding (`massons_trichrome`, `sirius_red`). Unvalidated against pathologist collagen truth or biochemical mass. |
| **Image Embedding / Feature Extractor** | *(Not present in v2)* | — | — | **NONE** | No histology patch/slide embedding extractor exists inside `RenalFibro_AI_v2/src/`. |
| **Molecular / Gene-Expression Module** | `src/molecular_integration/matcher.py` | `0` (statistical) | — | N/A | Minimal paired-DataFrame Pearson/Spearman helper only. Zero ML/multimodal model code exists in v2. |

---

## 3. Reusability & Isolation Conclusions

1. **Frozen RENFAST U-Net & Phase C seeds** MUST remain immutable and separated from v3 models — their binary outputs cannot be reinterpreted as anatomical compartments, and their unresolved RENFAST licence bars them from commercial/patent embodiments.
2. **Untrained architectures (`AttentionUNet`, `UNetPlusPlus`, `CompartmentUNet`)** are clean BSD/in-house PyTorch code that can be extended to multi-class/hierarchical segmentation once legally cleared, pathologist-annotated data is acquired.
3. **Classical Collagen OD** is directly reusable as an orthogonal, deterministic chromophore metric alongside ML segmentation.
