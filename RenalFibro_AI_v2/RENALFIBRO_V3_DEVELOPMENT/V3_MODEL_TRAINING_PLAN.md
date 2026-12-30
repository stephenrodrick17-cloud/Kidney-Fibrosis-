# RenalFibro-AI v3 — Stage V3-F Model Training Plan (Hardware-Matched)

**Status:** **PREPARED & TESTED ON SYNTHETIC SMOKE DATA ONLY — BIOLOGICAL TRAINING BLOCKED AT STAGE V3-E**  
**Training Module:** [`src/tissue_segmentation/trainer.py`](file:///D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/trainer.py)

---

## 1. Verified Hardware Constraints

- **GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM, CUDA `11.8`, Compute Capability `8.6`)
- **System RAM:** `15.82 GB` (16 logical CPU threads)
- **Memory Budget Decisions:**
  - Tile dimensions: `512×512` RGB patches sampled from calibrated WSI pyramid levels
  - Micro-batch size: `batch_size = 2` with `grad_accum_steps = 4` (effective batch size `= 8`)
  - Mixed precision: `torch.amp.autocast("cuda")` FP16 + `GradScaler`
  - All frozen v2 checkpoints (`checkpoint_best.pt`, Phase C seeds, `frozen_model_state.pt`) remain strictly untouched in separate directories

## 2. Pre-Training Mandatory Gates (Enforced in Code)

1. **`DatasetRegistry.assert_training_eligible(dataset_id)`:** Verifies commercial/patent licence clearance, `AnnotationTier <= 3`, confirmed stain protocol, verified physical MPP, and eligibility class `A`/`B`/`C`.
2. **`verify_split_leakage(split_metadata, group_key="patient_id")`:** Guarantees zero patient, slide, or image-SHA-256 overlap across `train`, `val`, and `locked_test` splits. Random tile-level splitting is strictly prohibited.

## 3. Two-Head / Hierarchical Training Strategy

1. **Macro-Zone Head (4 mutually exclusive classes: background, cortex, medulla, capsule/artefact):** Trained at lower magnification (~`2.0–4.0 µm/px`) using `MultiClassDiceCELoss` with inverse-frequency class weights.
2. **Micro-Structure Head (overlapping multi-label channels: glomeruli, tubules, blood vessels, interstitium):** Trained at higher magnification (~`0.5–1.0 µm/px`) using `MultiLabelBCEDiceLoss` so overlapping anatomical/pathological layers are never distorted.
3. **Architecture Benchmark Order:** `attention_unet` (primary) vs. `monai_unet` vs. `compartment_unet` vs. `unet_plus_plus`, all evaluated on the same locked patient-level split with identical fixed seed (`20261119`), per-class Dice/IoU/precision/recall, confusion matrices, patient-macro metrics, and SHA-256 checkpoint hashing.
