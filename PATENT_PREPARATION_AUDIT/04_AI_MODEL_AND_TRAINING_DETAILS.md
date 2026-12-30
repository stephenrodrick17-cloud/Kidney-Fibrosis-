# 04 — AI Model and Training Details

## Active model identity and architecture

The active configured fibrosis model is the frozen RENFAST four-level 2D U-Net checkpoint at `stage2A_audit/renfast_baseline_run/checkpoint_best.pt`. The current `config/model_config.yaml` stores SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`; this audit recomputed the file hash read-only and it matched. `load_verified_baseline_unet` checks the digest and uses `torch.load(..., weights_only=True)`, strict state loading and evaluation mode (`src/fibrosis_segmentation/baseline_loader.py:46-83`).

`UNetBaseline` (`architectures.py:31`) uses:

* RGB, 3-channel input;
* four encoder blocks with 32, 64, 128 and 256 feature channels;
* a 512-channel bottleneck;
* two 3x3 convolution + ReLU operations per `DoubleConv`;
* 2x2 max pooling between encoder blocks;
* 2x2 transposed-convolution upsampling, skip concatenations and two-convolution decoder blocks;
* a 1x1 one-channel convolution outputting logits.

The implementation documents **7,760,097 parameters**. There is no softmax across multiple classes. The binary probability is sigmoid(logit), and the default decision threshold is 0.5. The usual patch input is 512x512; arbitrary images are tiled/padded by the inference helper. No training occurs in the application pipeline.

`AttentionUNet`, `UNetPlusPlus` and `DeepLabV3Wrapper` are comparison architecture implementations (`architectures.py:65-207`); they are not the configured active fibrosis checkpoint. The three-member optional ensemble is baseline plus the two Phase-C plain U-Net checkpoints; inference defaults leave it disabled.

## Training procedure recoverable from historical artifacts

The historical `stage2A_audit/run_renfast_baseline.py`, saved `run_metadata.json`, `audit_summary.json` and reports establish a reproducible *code-level* training setup, subject to data/scale gaps:

| Item | Evidence |
|---|---|
| Source | RENFAST dataset archive at Mendeley DOI `10.17632/m2t49zf6xr.1`, according to repository manifests/reports. |
| Data form | Masson's trichrome 512x512 RGB patches with dataset-supplied binary masks. |
| Training mask values | 255 positive, remaining values negative in historical loader. |
| Image normalization | RGB float scaled from uint8 to `[0,1]`; no channel standardization or stain normalization in the recorded baseline path. |
| Augmentation | Horizontal/vertical flips and 90-degree rotations. |
| Loss | 0.5 binary cross entropy with logits + 0.5 soft Dice loss. |
| Optimizer | AdamW, learning rate 0.001, weight decay 0.0001, batch size 1. |
| Run | Seed 20261116; 90 epochs; early-stop patience 12; selected best checkpoint at epoch 78 using validation Dice at threshold 0.5. |
| Data partition | 105 training pairs from six filename families; 18 validation pairs from one family; 50 official test pairs from 10 filename families. 127 additional train pairs sharing test filename families were excluded from fitting. |
| Model origin | Four-level U-Net from random initialization; no pretrained encoder recorded. |

The repository also has a generic `FibrosisTrainer` (`src/fibrosis_segmentation/trainer.py`) with dataset-governance and group-split guards; configurable BCE+Dice/focal+Dice/Tversky losses (`losses.py`); and training defaults in `model_config.yaml`. These generic controls are not proof that the frozen checkpoint was produced with every current safeguard.

## Critical unresolved training-scale provenance

The configured inference target is **4.1 um/px** (`config/model_config.yaml`). Available training source and run metadata do **not** establish RENFAST patch MPP, objective, scan magnification, resampling history, or source-slide linkage. The separate 0.50 um/px value in project material is not tied by source evidence to this checkpoint. Neither value can be represented as the proven training MPP.

Therefore:

* the application may rescale an input to its configured 4.1 um/px target, but physical equivalence to the unknown training pixels is unproven;
* pixel-level historical mask agreement does not prove correct physical-scale inference;
* do not state that this checkpoint was trained at 4.1 or 0.50 um/px;
* recovering the source scan/preprocessing/patch protocol is a filing and scientific disclosure blocker for claims relying on physical scale.

## Training and inference reproducibility limitations

The code/run records and frozen checkpoint make the historical fit substantially more reproducible than a model with no training record, but source-slide identity, patient identities, MPP, verified annotation authorship, current dataset permission and all archive members were not re-established in this patent audit. `model_config.yaml` contains absolute Windows paths to checkpoints/OOD statistics; the default runtime configuration is not portable to another machine without configuration changes. The model loader validates checkpoint hash; QC reads OOD statistics by path but does not enforce the configured OOD-statistics expected hash.

## Training conclusions

The frozen model is operationally integrated for research segmentation. It is not a newly invented architecture; architecture variants are not controlled improvement evidence. A Phase-C three-model ensemble did not show a Dice improvement over the single frozen baseline. No training, fine-tuning, replacement or new prediction was performed in this audit.

