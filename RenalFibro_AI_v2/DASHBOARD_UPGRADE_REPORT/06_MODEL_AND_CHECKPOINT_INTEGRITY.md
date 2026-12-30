# 06 - Model and Checkpoint Integrity

## Baseline checkpoint

- Original Git commit: `ff138220944f596dedc21846b76ae1547a790660`
- Baseline/final checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- Checkpoint path: configured outside this repository under the stage-2 audit assets.
- Dashboard integrity check: reads the checkpoint and compares SHA-256 without loading or modifying model weights.

## Architecture

- Architecture: `UNetBaseline`
- Parameter count: `7,760,097`
- Runtime for dashboard analyses: CPU, as explicitly passed by the dashboard.
- Frozen-loader verification remains enforced by `load_verified_baseline_unet`.

## Final state

No retraining, checkpoint rewriting, model configuration change, or weight replacement was performed.
