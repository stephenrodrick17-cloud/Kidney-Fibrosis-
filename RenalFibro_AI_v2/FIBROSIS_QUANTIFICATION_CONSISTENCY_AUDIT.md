# RenalFibro-AI Fibrosis Quantification Consistency Audit

## Executive finding

**The stored values are mathematically consistent; the pair 71.3304% and 50.570% is not a same-mask comparison.** In the matching persisted run, both percentages use the same eligible-tissue denominator (635,108 pixels), but their numerators come from different outputs:

- **71.3304%** is the frozen U-Net AI fibrosis mask: 453,025 / 635,108 eligible-tissue pixels.
- **50.5703%** (displayed as **50.570%**) is the classical collagen-associated chromophore mask: 321,176 / 635,108 eligible-tissue pixels.

The resulting **20.7601 percentage-point difference** is a cross-method disagreement, not a denominator mismatch. The run record itself flags approximately 20.8 pp disagreement. The values are estimates from distinct masks and must not be presented as interchangeable measurements or as validated ground truth.

The same persisted inference also contains the whole-image values. The recorded image hash, image ID, inference ID, and linked report record establish that these values belong to the same uploaded image and run. No source code, checkpoint, threshold, or existing result was modified during this audit; this file is the only audit deliverable added.

## Four-value reconciliation

The values below were read from the local read-only SQLite record for inference `inf_4c9a3c08b22d4501`, linked to image `img_4c9a3c08b22d4501` and report `v3rep_c031fd3a160e41`. The image record is 1024 × 695 pixels (711,680 total), labelled Masson's Trichrome, with input SHA-256 beginning `f185f15817e23cff` and ending `...882f8b6bf`. The image has no valid MPP calibration.

| Output | Numerator | Denominator | Recomputed percentage | What it measures |
|---|---:|---:|---:|---|
| Whole-image fibrosis | 453,378 | 711,680 whole-image pixels | 63.7053% | AI mask over all pixels |
| Eligible-tissue fibrosis | 453,025 | 635,108 eligible-tissue pixels | 71.3304% | AI mask intersected with eligible tissue |
| Whole-image collagen-associated staining | 321,176 | 711,680 whole-image pixels | 45.1293% | Classical stain mask over all pixels |
| Eligible-tissue collagen-associated staining | 321,176 | 635,108 eligible-tissue pixels | 50.5703% | Classical stain mask intersected with eligible tissue |

Independent arithmetic:

```text
453378 / 711680 × 100 = 63.7053169964% → 63.7053%
453025 / 635108 × 100 = 71.3303879025% → 71.3304%
321176 / 711680 × 100 = 45.1292715827% → 45.1293%
321176 / 635108 × 100 = 50.5702967054% → 50.5703%
(453025 - 321176) / 635108 × 100 = 20.7600911971 percentage points
```

The collagen page formats percentages to three decimal places; therefore 50.5703% appears as 50.570%. The fibrosis table retains four decimal places. That display precision difference is formatting, not a changed calculation.

## Source-code trace

### Input colour and same-run path

- Standard image ingestion converts Pillow images to RGB in [`src/ingestion/loader.py`](src/ingestion/loader.py), `_to_rgb_uint8` (lines 169–182). OpenSlide previews and tiles are also converted with `.convert("RGB")` (lines 276–277 and 526–527).
- The standard pipeline ingests once, passes the resulting `rgb` array through QC and analysis, and constructs both the fibrosis and collagen outputs in [`src/application/pipeline.py`](src/application/pipeline.py) (lines 530–612, 667–746).
- The V3 report maps both whole-image and eligible-tissue results from the same `measurements["denominators"]` object in [`src/application/v3_orchestrator.py`](src/application/v3_orchestrator.py) (lines 495–522). It records the input SHA-256 in section 1 (line 426).
- The dashboard fibrosis table consumes the denominator rows through `measurement_display_rows` at [`src/application/streamlit_dashboard.py`](src/application/streamlit_dashboard.py) (lines 728–769). The collagen page reads the V3 collagen section at lines 787–812. It displays “Whole-image stained area” and “Eligible-tissue stained area” separately.
- For the exact values audited here, the read-only database shows both denominator rows under the same inference ID and image ID. The linked report row points to that inference. Thus the four recorded percentages are not assembled from different persisted runs. The live browser session itself was not inspected; this conclusion is based on the exact matching persisted values and provenance.

### Denominator and numerator construction

In [`src/measurement/engine.py`](src/measurement/engine.py):

- `_measure_one_denominator` counts positive pixels as `mask AND denominator_mask` (lines 143–218 for fibrosis; lines 240–241 for collagen), then calculates `100 × positive_pixels / denominator_pixels`.
- `compute_quantitative_measurements` creates the whole-image denominator as an all-true mask and uses the eligible-tissue mask as the second denominator (lines 336–386).
- It passes the same fibrosis and collagen masks to both denominator calculations. The masks are distinct from each other; the denominator changes between whole image and eligible tissue.

For the audited run:

- **Fibrosis mask:** 453,378 positives over the full image; 453,025 remain after intersection with eligible tissue. Therefore 353 AI-positive pixels are outside the eligible-tissue mask.
- **Collagen-associated mask:** 321,176 positives over the full image and the same 321,176 inside eligible tissue. This follows from the collagen-mask construction being restricted to eligible tissue.

### Mask production, tissue eligibility, RGB/BGR and thresholds

- [`src/preprocessing/stain_deconv.py`](src/preprocessing/stain_deconv.py), `compute_tissue_and_artefact_masks` (lines 33–60), treats mean RGB ≥ 245 as background; excludes foreground pixels with mean RGB < 38 and the specified bright green-marker heuristic; the eligible mask is foreground minus those artefacts.
- The pipeline assigns that mask as `eligible_tissue` at [`src/application/pipeline.py`](src/application/pipeline.py) (lines 611–612).
- The fibrosis numerator comes from the U-Net binary prediction (`fib_res.binary_mask_preview`) at pipeline line 667. It is not clipped to eligible tissue before the whole-image count; the measurement engine applies the denominator mask when computing eligible-tissue pixels.
- The classical collagen mask is produced by `quantify_collagen_staining` in [`src/collagen_quantification/quantifier.py`](src/collagen_quantification/quantifier.py) (line 77). The Masson's Trichrome path performs OD deconvolution, uses `cv2.COLOR_RGB2LAB`, applies blue-dominance constraints and a masked Otsu threshold, and explicitly intersects the final collagen mask with `tissue_mask` (lines 174–200). Its eligible-tissue fraction is computed as collagen-mask pixels divided by eligible-tissue pixels.
- `deconvolve_stain_od` in [`src/preprocessing/stain_deconv.py`](src/preprocessing/stain_deconv.py) expects RGB input and applies optical-density conversion to the RGB channel vector (lines 74–101). In the normal ingestion path, the channel order is RGB, not OpenCV BGR. The classical estimator's channel-2 minus channel-0 rule therefore means blue minus red as intended.
- No RGB/BGR swap was found in the audited ingestion-to-measurement path. This is a source-path conclusion; it does not establish that the biological stain classifier or thresholds are scientifically validated.

### WSI tiled pathway

In tiled WSI mode, [`src/application/pipeline.py`](src/application/pipeline.py) separately accumulates whole-tile fibrosis pixels and fibrosis pixels intersecting each tile's eligible mask (lines 296–298), and does the same for collagen pixels (lines 310–320). [`src/measurement/engine.py`](src/measurement/engine.py), `aggregate_tiled_measurements` (lines 553–598), then computes whole-image and eligible-tissue fractions from those aggregate counts. The audited database image is not WSI, so this alternate path did not generate the four values above.

## Specific discrepancy determination

### 71.3304% versus 50.570%

These are both **eligible-tissue percentages**, but they are produced by different masks:

```text
AI fibrosis estimate:              453,025 / 635,108 = 71.3304%
Classical collagen-associated mask: 321,176 / 635,108 = 50.5703%
```

So the numerical difference is **intentional in the current design**: independent U-Net and classical colour/OD estimators are not forced to agree. The reliability record for this inference explicitly reports a high AI-fibrosis-versus-chromophore-collagen disagreement of approximately 20.8 pp. The record's decision is `QUALIFIED`, with scratch/uncalibrated provenance; this is not clinical validation or a calibrated confidence statement.

### Whole-image versus eligible-tissue values

For collagen, the positive numerator is identical across those two denominators because the stain mask is tissue-restricted. The eligible-tissue fraction is consequently higher than the whole-image fraction (50.5703% vs 45.1293%). For AI fibrosis, the whole-image and eligible numerators differ by 353 pixels because the U-Net mask is not pre-clipped to tissue; this contributes to the distinction between 63.7053% and 71.3304%.

Neither relationship indicates stale output or a denominator mismatch in the persisted record. If the intended comparison was between “whole-image stained area” and “eligible-tissue stained area,” those collagen values are **45.1293% and 50.5703%**, not 71.3304% and 50.5703%.

## Physical area and reporting notes

The matched calibration record has `mpp_x = NULL`, `mpp_y = NULL`, source `UNAVAILABLE`, and `verified = 0`. Physical area must therefore remain unavailable; these pixel fractions do not support µm² or mm² claims.

The top-level V3 collagen section assigns `collagen_area_mm2` from the eligible-tissue denominator (`et_d`) in [`src/application/v3_orchestrator.py`](src/application/v3_orchestrator.py) (lines 511–522). The denominator-specific measurement records also carry whole-image and eligible-tissue area fields, but the collagen dashboard labels its top-level value only “Physical stained area” (dashboard lines 808–812). That label does not state its denominator. No physical values exist for this audited run, but the label is potentially ambiguous for calibrated runs.

## Tests and evidentiary limits

The focused validation command was:

```text
python -m pytest tests\unit\test_compartments_collagen_measurements.py tests\unit\test_stage4a_output_consistency.py -q
13 passed in 20.05s
```

- [`tests/unit/test_compartments_collagen_measurements.py`](tests/unit/test_compartments_collagen_measurements.py) checks whole-image versus eligible-tissue denominator calculations and synthetic collagen masks.
- [`tests/unit/test_stage4a_output_consistency.py`](tests/unit/test_stage4a_output_consistency.py) checks JSON/CSV parity and missing-MPP behavior.
- These are synthetic or export-consistency tests. They do not independently validate the U-Net segmentation or collagen mask against pathologist annotations for this uploaded image.
- The exact arithmetic was independently recomputed from persisted pixel counts. The underlying per-pixel masks were not stored in the queried measurement table, so this audit verifies the counts and their denominator arithmetic, not the biological correctness of each classified pixel.

## Minimal proposed correction — not applied

No scientific calculation correction is indicated by the evidence. To prevent users interpreting unlike values as an inconsistent calculation:

1. Label the comparison explicitly as **“AI fibrosis estimate”** versus **“classical collagen-associated staining estimate”** and identify the denominator for each.
2. Show the count equation beside each value (for this run, `453,025 / 635,108` and `321,176 / 635,108`) and the 20.7601 pp cross-method difference as disagreement, not as a correction factor.
3. Rename the collagen page's “Physical stained area” metric to **“Eligible-tissue collagen-associated area”**, or display the denominator in the label; if whole-image physical area is exposed, label it separately.
4. Preserve current masks, thresholds, checkpoint, decision semantics, and calibration gating.

No changes were made to implement these suggestions.
