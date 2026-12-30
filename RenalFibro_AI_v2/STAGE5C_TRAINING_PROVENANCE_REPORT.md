# Stage 5C — Frozen Baseline Training Provenance

**Status:** Training code and frozen-run metadata reviewed; source-slide provenance and training MPP remain unavailable.  
**Checkpoint:** SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`.  
**Stage 5C action:** Hash and safe checkpoint metadata inspection only. No training, inference on images, or checkpoint modification.

## Reconstructed training procedure

| Item | Evidence-based finding |
|---|---|
| Data source | RENFAST fibrosis image/mask pairs, according to existing audit and run records. Original source slides and scanner are not identified. |
| Input dimensions | Training records use 512×512 pairs. `TileDataset` pads dimensions to a multiple of 16; the baseline predictor requires exactly 512×512 and does not resize a WSI. |
| Image conversion | RGB uint8 converted to float and divided by 255, giving `[0,1]`. No stain normalization or channel standardization is present in this training path. |
| Mask conversion | Grayscale mask pixels equal to 255 are positive; other values are negative. |
| Augmentation | Random horizontal and vertical flips and 90-degree rotations. |
| Architecture | Four-level 2D U-Net, 7,760,097 parameters in the frozen state dictionary; no pretrained encoder is recorded. |
| Loss | `0.5 × BCE-with-logits + 0.5 × soft Dice loss`. |
| Optimizer/configuration | AdamW, learning rate `1e-3`, weight decay `1e-4`, batch size 1, maximum 100 epochs, early-stopping patience 12. |
| Selection | Validation Dice at fixed threshold 0.5; best epoch 78. |
| Run record | Seed `20261116`; 90 epochs completed; 105 training pairs from six filename groups; 18 validation pairs from one filename group; validation Dice `0.9428534`. |
| Test separation | Historical code held the 50 test pairs out of training and excluded 127 training pairs whose filename families overlapped the official test families. Families are not verified patients/slides. |
| Reproducibility | Run metadata records code-level run settings and checkpoint hash, but not the physical MPP or source archive hash. The checkpoint itself stores model state, seed, threshold, best epoch, validation score, and filename-family labels—not source-slide or physical-scale metadata. |

## MPP discrepancy: resolved only as a provenance finding

`RenalFibro_AI_v2/config/model_config.yaml` specifies an inference `target_mpp` of **4.1 µm/px**. The baseline training script and `run_metadata.json` do not record the physical spacing of training patches. The inference target is therefore not proof of training MPP.

The **0.50 µm/px** value appears in other project material as an acquisition/pilot criterion or a high-magnification input context; no reviewed training record ties it to these weights. The V3-F1 protocol's statement that the model was trained at approximately 4.1 µm/px is unsupported by the underlying training artifacts. Thus the original physical scale cannot be recovered, and it is not scientifically justified to choose either 4.1 or 0.50 µm/px as the proven training scale.

This distinction also matters operationally: the legacy `predict_patch` path accepts a 512×512 patch without physical resampling, whereas the V2 configuration declares a 4.1 µm/px inference target. Equivalence between these input paths has not been established by a scale-controlled experiment.

## Verification performed in Stage 5C

- Recomputed the checkpoint SHA-256; it matches the frozen run record.
- Loaded the checkpoint using PyTorch `weights_only=True`; inspected metadata and tensor shapes only.
- Confirmed 7,760,097 parameters in the stored state dictionary.
- Did not open the RENFAST archive, read patches/masks, train, or run predictions.

## Source references

- `stage2A_audit/run_renfast_baseline.py`: seed/threshold/epoch constants at lines 29–33; `UNet` at line 337; `TileDataset` and input conversion at approximately lines 365–418; optimizer/training/loss/checkpoint metadata at lines 469–574; held-out evaluation at lines 626–735; fixed-size prediction at lines 916–965.
- `stage2A_audit/renfast_baseline_run/run_metadata.json`: saved run values and checkpoint hash.
- `stage2A_audit/renfast_baseline_run/audit_summary.json`: historical source archive hash and split summary; not independently revalidated in Stage 5C.
- `RenalFibro_AI_v2/config/model_config.yaml:4-5`: threshold and inference target MPP.
- `RenalFibro_AI_v2/STAGE5B_RELIABILITY_IMPLEMENTATION_REPORT.md`: prior audit's explicit conclusion that model training scale is unavailable.

## Recovery path

Request the source dataset authors' exact scan and preprocessing protocol, source-slide/patch mapping, and MPP metadata. If these cannot be supplied, retain training scale as unknown, prohibit physically calibrated claims for this checkpoint, and use only dimensionless pixel-level comparisons under explicitly documented input conditions.
