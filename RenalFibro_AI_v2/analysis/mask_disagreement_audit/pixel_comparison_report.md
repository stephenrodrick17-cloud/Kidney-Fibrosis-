# Pixel-Level Fibrosis vs Collagen Mask Comparison

## Verdict

**The two positive-area estimates differ substantially, and the persisted marginal counts prove a minimum of 131,849 disagreements among 635,108 eligible-tissue pixels (20.7601%). Exact spatial concordance cannot be determined from the artifacts currently available.**

The reported `20.7601 percentage points` is the difference between the two masks' positive rates on the eligible-tissue denominator. It is **not** the exact pixelwise disagreement rate. The true pixelwise disagreement could be from 131,849 to 496,015 eligible pixels (20.7601%–78.0993%) given the persisted marginals.

No conclusion can be made about where those pixels lie, whether they cluster around anatomy or tissue edges, or which method is closer to actual fibrosis. These are two different computational estimates, not ground truth and prediction.

## Recovery and integrity findings

### Persisted inference metadata

Read-only inspection of `outputs/renalfibro_v3.db` links:

- Inference: `inf_4c9a3c08b22d4501`
- Image: `img_4c9a3c08b22d4501`
- Report record: `v3rep_c031fd3a160e41`
- Dimensions: 1024 × 695 (711,680 pixels)
- Stain label: Masson's Trichrome
- Persisted input SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf`
- Inference threshold: 0.5
- Mode: `SCRATCH_VISUALIZATION`
- Calibration: unavailable; no MPP recorded

The frozen checkpoint at `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` was hashed read-only. Its observed SHA-256 exactly matches the inference record:

`674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`

### Original image and masks

The database stores image metadata and aggregate counts, but the available `physical_measurements` record has no mask, intersection, or per-pixel confusion fields. The linked report row has no JSON/CSV/PDF export paths, and no mask artifacts keyed to this inference were found in the inspected project outputs.

A prior conversation attachment is available at `C:\Users\asus\AppData\Roaming\Code\User\workspaceStorage\vscode-chat-images\image-1796363311508.png`. Its dimensions match, but its SHA-256 is `6875b6776d58f2730394e32fd82a8e0a8f53a25d5f60ea07eae8c739ca629f11`, **not** the persisted inference hash. It was not used for regeneration or image outputs. Matching dimensions do not prove that the image bytes or decoded pixels are the exact inference input.

A SHA-256 search over 28,014 local image files under `D:\patent`, the Copilot session-state directory, and VS Code workspace storage found no file matching the persisted input hash.

Accordingly:

- Exact original image recovery: **not verified**.
- Exact mask recovery: **not available**.
- Regeneration: **not performed**, because it would not be defensible without the exact input file.
- Regenerated-versus-persisted count reconciliation: **not possible**.
- Checkpoint hash: **verified**.

## Persisted marginal counts and arithmetic

| Mask and scope | Positive pixels | Denominator pixels | Recomputed positive rate |
|---|---:|---:|---:|
| U-Net fibrosis, whole image | 453,378 | 711,680 | 63.7053% |
| U-Net fibrosis, eligible tissue | 453,025 | 635,108 | 71.3304% |
| Classical collagen, whole image | 321,176 | 711,680 | 45.1293% |
| Classical collagen, eligible tissue | 321,176 | 635,108 | 50.5703% |

Eligible-tissue positive-rate difference:

```text
100 × (453,025 - 321,176) / 635,108 = 20.7600911971 percentage points
```

Since AI positives (453,025) plus collagen positives (321,176) exceed the eligible denominator (635,108), the inclusion-exclusion principle guarantees at least:

```text
shared positives >= 453,025 + 321,176 - 635,108 = 139,093
```

But the exact intersection is unknown. Its possible range is 139,093–321,176. For any intersection `I`, the confusion matrix would be:

|  | Collagen positive | Collagen negative |
|---|---:|---:|
| AI positive | `I` (139,093–321,176) | `453,025 - I` (131,849–313,932) |
| AI negative | `321,176 - I` (0–182,083) | `I - 139,093` (0–182,083) |

The counts reconcile for every feasible `I`; the marginal totals alone do not identify which feasible matrix is the actual one.

## Pixel-level metrics: what can and cannot be reported

**Exact values cannot be computed without the mask intersection.** The following ranges are mathematical bounds from the stored eligible-tissue marginals, not measured agreement results:

| Metric | Feasible range | Exact value |
|---|---:|---|
| Shared-positive pixels | 139,093–321,176 | unavailable |
| AI-only positive pixels | 131,849–313,932 | unavailable |
| Collagen-only positive pixels | 0–182,083 | unavailable |
| Shared-negative pixels | 0–182,083 | unavailable |
| Total pixelwise disagreement | 131,849–496,015 (20.7601%–78.0993%) | unavailable |
| Pixel agreement | 21.9007%–79.2399% | unavailable |
| Dice | 0.3593–0.8297 | unavailable |
| IoU / Jaccard | 0.2190–0.7090 | unavailable |
| Cohen's kappa | -0.5696–0.5828 | unavailable |

Positive-class precision/recall are also not exact without the intersection and a declared reference. Conditional bounds:

- If the **collagen mask is treated as a comparison reference** (not ground truth), AI precision is 0.3070–0.7090 and AI recall is 0.4331–1.0000.
- If the **AI mask is treated as a comparison reference** (not ground truth), collagen precision is 0.4331–1.0000 and collagen recall is 0.3070–0.7090.

These are inter-method bounds only. The system's reported 20.8 pp disagreement is based on the absolute difference in positive rates; it does not disclose the pixelwise intersection. The implementation has a `compute_mask_spatial_agreement` function that could calculate exact Dice, IoU, and one-sided disagreement when both masks are available, but this run's queried database record does not persist the overlap value.

## Source trace

The source path for the two outputs is:

1. `src/ingestion/loader.py`, `_to_rgb_uint8` (lines 169–182), normalizes ordinary uploaded images to RGB; OpenSlide preview/tile reads also convert to RGB.
2. `src/application/pipeline.py`, `run_analysis_pipeline` (lines 530 onward), creates the eligible tissue mask from the ingested RGB image (lines 611–612).
3. The U-Net binary mask comes from `predict_probability_map` (`fib_res.binary_mask_preview`, line 667).
4. The classical collagen mask comes from `quantify_collagen_staining` (lines 703–709). For Masson's Trichrome, `src/collagen_quantification/quantifier.py` uses OD deconvolution, RGB-to-Lab, blue dominance, and masked Otsu; the final mask is intersected with eligible tissue (lines 174–200).
5. Both masks are passed to `compute_quantitative_measurements` (pipeline lines 741–746).
6. `src/measurement/engine.py`, `_measure_one_denominator` (lines 143–255), intersects each mask with a whole-image or eligible-tissue denominator and computes its percentage. `compute_mask_spatial_agreement` (lines 282–333) calculates exact overlap metrics if masks are present.
7. `src/data_model/database.py` persists per-denominator positive pixel counts and rates (table definition around lines 168–184); it does not persist per-pixel masks or their intersection in that measurement table.

The persisted counts imply 353 U-Net positives outside eligible tissue (`453,378 - 453,025`). The collagen counts are equal across whole-image and eligible-tissue scopes, consistent with the classical mask being restricted to eligible tissue. This does not substitute for inspecting the exact masks.

## Spatial/anatomical interpretation

Not possible from the persisted data. There is no exact original/mask pair available here to produce a pixel overlay or localize disagreement. No compartment-level analysis is justified; the inference record reports compartments unavailable, and no valid glomerulus/tubule/vessel/interstitium masks are linked to this run.

No region is labeled a false positive or false negative. Determining which method better reflects fibrosis requires an independently annotated reference, ideally blinded expert annotations with a declared tissue/compartment scope, and suitable validation across stain/scanner/acquisition variability.

## Requested visual files

The following requested outputs were **not created**, because no exact input-and-mask pair was available. Creating substitute, blank, resized, or mismatched images under these filenames would falsely imply that they came from the specified inference:

- `original_image.png`
- `unet_fibrosis_mask.png`
- `classical_collagen_mask.png`
- `agreement_disagreement_map.png`
- `overlay_on_original.png`

The machine-readable counts and bounded metrics are in `pixel_comparison_metrics.json`. No source code, checkpoint, thresholds, or prior records were modified.

## Conclusion

The positive-area estimates are materially different: 71.3304% AI fibrosis versus 50.5703% classical collagen-associated staining on the same eligible-tissue denominator. The marginals alone prove at least 20.7601% pixelwise disagreement, so these methods cannot be described as fully concordant. However, exact Dice/IoU, actual pixelwise disagreement, spatial distribution, and anatomical localization remain unverified. The exact original image and masks must be restored before producing the requested visual comparison or claiming a precise pixel-level concordance result.
