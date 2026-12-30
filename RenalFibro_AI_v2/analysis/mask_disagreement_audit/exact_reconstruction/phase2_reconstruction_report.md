# RenalFibro-AI Exact Image Reconstruction - Phase 2

**Status:** Reconstructed counts match the persisted inference.
**Reproduction label:** Controlled reconstruction, **not** an exact replay of the original runtime. The exact input and checkpoint were hash-verified; the database does not preserve the full runtime/config snapshot or original pixel masks.

## Integrity and configuration

- Input SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf` (verified against the required hash).
- Checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (verified against the required hash).
- Dimensions and decoded pixels: 1024 x 695 RGB; pipeline decode equals source decode.
- Stain: Masson's Trichrome; validation mode: `SCRATCH_VISUALIZATION`; scratch permission enabled; standard-image/preview path.
- Threshold: 0.5; device: CPU; TTA/ensemble disabled (inferred from current V3 call path/defaults).
- No MPP was supplied or recovered; physical areas are suppressed.
- Not fully recovered: complete runtime/package and dirty-worktree snapshot, plus non-measurement UI metadata. See JSON for details.

## Persisted count reconciliation

| Quantity | Persisted | Reconstructed | Delta | Match |
|---|---:|---:|---:|:---:|
| Whole-image pixels | 711,680 | 711,680 | +0 | yes |
| Eligible-tissue pixels | 635,108 | 635,108 | +0 | yes |
| U-Net positives, whole image | 453,378 | 453,378 | +0 | yes |
| U-Net positives, eligible tissue | 453,025 | 453,025 | +0 | yes |
| Collagen positives, whole image | 321,176 | 321,176 | +0 | yes |
| Collagen positives, eligible tissue | 321,176 | 321,176 | +0 | yes |

## Eligible-tissue pixel comparison

The collagen mask is the comparison reference solely to define the confusion-matrix labels. It is not ground truth; sensitivity/specificity here are inter-method agreement measures, not diagnostic accuracy.

| Metric | Value |
|---|---:|
| TP (shared positive) | 319,619 |
| TN (shared negative) | 180,526 |
| FP (U-Net only) | 133,406 |
| FN (collagen only) | 1,557 |
| Dice | 0.825674 |
| IoU / Jaccard | 0.703105 |
| Sensitivity (U-Net vs collagen comparator) | 0.995152 |
| Specificity (U-Net vs collagen comparator) | 0.575048 |
| Pixel agreement | 78.7496% |
| Eligible pixels | 635,108 |
| Shared positive | 319,619 |
| U-Net-only positive | 133,406 |
| Collagen-only positive | 1,557 |

## Outputs

- `original_image.png` - SHA-256 `81748f70893afc583119c2b668985abba87568e4f2d25afd4fc9ba0b5b6cb582`
- `eligible_tissue_mask.png` - SHA-256 `7fe9c74dbe07ab6292380ed7a57b1521cfc71ac8612b4aa6dc959b7e0ce99598`
- `unet_probability_map.png` - SHA-256 `88e257a9e2e4d527d390cb6ef6b664c9ed66413f5b817a236af1f4e0e0d4fded`
- `unet_probability_map.npy` - SHA-256 `297ef5c95e03d7aefdeb127d811425ce05f43fb6ef5cdace61f8a35c9086b079`
- `unet_fibrosis_mask.png` - SHA-256 `fdbbd27c3ac0e4e7a43cf362222796f1570b9b848510682b0246a9c94209ddc0`
- `unet_fibrosis_mask.npy` - SHA-256 `439ce7c4280d5e2a3077f54ba72fe1912e57a20b073b2bb8165f739080d1d663`
- `classical_collagen_mask.png` - SHA-256 `9284114fbd24c436df410ee31df4dc837bdbee44d7f91199eedcca50e684d1db`
- `classical_collagen_mask.npy` - SHA-256 `988f9bc8f081659a1b9f565c02c0e2ee0a261871429c91e7d5286dc9a250ae85`
- `agreement_disagreement_map.png` - SHA-256 `24cb3d794e96f608d73b739864760d5e7831ba7502ed68b63e6e90dd0da44a77`
- `combined_colour_overlay.png` - SHA-256 `7cb0ec2f7a9c10967a28369377fc7da7e88f0c16b3b846ffa3fda8009bb47ae2`
- `pixel_comparison_metrics.csv` - SHA-256 `f1b79150bce8770af33e40c2f910b7251e3788b7b82bb70cd2c44a6f2cae0cb8`

The float32 probability map is preserved in `.npy`; its 16-bit PNG is a visualization export scaled from [0,1] to [0,65535]. Binary masks and overlay PNGs are full-resolution and aligned to the verified RGB input.

## Interpretation and limitations

The masks are separate computational estimates. The confusion matrix is an inter-method comparison with the classical collagen mask used only as a designated reference for labels. No method is treated as ground truth. The original per-pixel masks/probability map were not stored, so comparison to the persisted record is limited to positive-pixel counts; even matching counts do not prove bit-for-bit identity with the original masks.

No production source, model weights, threshold, or prior database record was modified. The pipeline was invoked directly without a database path, preserving the original inference record.
