# 05 — Fibrosis and Collagen Quantification

## Fibrosis segmentation

The frozen baseline emits a sigmoid probability map; the default binary mask is `p >= 0.5` (`fibrosis_segmentation/baseline_loader.py:104-200`). The application performs this on 512x512 RGB tiles at configured 4.1 um/px when it has physical MPP; without MPP the scratch route leaves the input unscaled and tags outputs as uncalibrated. White padding is added at tile boundaries and discarded during reconstruction. Overlapping probabilities are averaged by `stitch_tile_probabilities`; overlap defaults to zero.

## Denominators and exact equations

Let `M_f` be the binary U-Net mask, `M_c` the classical collagen-stain mask, and `D_j` the boolean mask for denominator `j`. Let `N_j = sum(D_j)` and `F_j = sum(M_f AND D_j)`, `C_j = sum(M_c AND D_j)`.

For nonempty denominator:

```text
FibrosisPixels(j) = sum_i 1[M_f(i) = 1 and D_j(i) = 1]
CollagenPixels(j) = sum_i 1[M_c(i) = 1 and D_j(i) = 1]
FibrosisPercent(j) = 100 * FibrosisPixels(j) / N_j
CollagenStainedPercent(j) = 100 * CollagenPixels(j) / N_j
```

These are **pixel-area fractions**, not physical areas. `measurement/engine.py:143-281` handles unavailable/zero denominators; `:336-493` builds whole-image, eligible-tissue, eligible-cortex and eligible-interstitium measurements. Whole image is all pixels. Eligible tissue is the foreground threshold mask after excluding configured dark/green artefact heuristics. Cortex and interstitium masks are unavailable unless caller-provided compartment labels or a supplied checkpoint are used. Medulla and structural outputs are likewise unavailable in ordinary runs.

When verified calibration is present:

```text
PixelArea_um2 = MPPx * MPPy
Area_um2       = PositivePixelCount * MPPx * MPPy
Area_mm2       = Area_um2 / 1,000,000
AreaUncertainty_mm2 = Area_mm2 * RelativeAreaUncertainty
```

The code supports anisotropic X/Y MPP. A missing, invalid or unverified MPP makes physical area `None`/`UNAVAILABLE`; dimensionless pixel fractions may remain in scratch mode with `SCRATCH_UNCALIBRATED` provenance. Zero denominators are unavailable rather than replaced with zero percentage. A rejected reliability decision sets the overall measurement payload to unavailable.

## Tissue eligibility versus anatomy

The default denominator mask (`preprocessing/stain_deconv.py:33-65`) uses mean RGB `<245` for foreground; excludes very dark mean RGB `<38` and bright green/yellow marker-like pixels. This is deterministic and auditable, but is not an anatomical tissue model, does not identify cortex or interstitium, and is not validated against pathologist tissue labels. QC's separate artefact metrics use grayscale and saturation conditions, so the QC and measurement masks differ by design.

## Classical collagen-associated colour analysis

The classical estimator is independent of the U-Net output:

1. Clip RGB values to [1,255], divide by 255 and calculate optical density:

```text
OD = -log10(RGB / 255)
```

2. Normalize the configured 3x3 stain matrix, invert it and multiply the OD vector by that inverse to obtain nonnegative stain concentrations (`preprocessing/stain_deconv.py:74-130`).
3. For Masson's trichrome, combine normalized aniline-blue OD and Lab blueness, select blue-dominant pixels, and use masked Otsu thresholding. For Sirius Red, combine red-channel OD and Lab redness and threshold the red-dominant pixels (`collagen_quantification/quantifier.py:77-221`).
4. Count positive pixels against the eligible tissue mask.

Supported collagen-associated stains are Masson's trichrome and Sirius Red. PAS, H&E, toluidine blue, fluorescence and unknown stain are not supported for these quantitative paths. Unknown/unsupported stain may be shown only under an explicit scratch/exploratory policy; it must not be described as validated collagen quantification.

The output is an **area estimate of stain-associated chromophore pixels**. It is not total collagen mass, concentration, hydroxyproline, biochemical assay, or a clinical IFTA/Banff score.

## U-Net versus stain estimator comparison

The engine computes spatial Dice, IoU and percentage-point difference between the U-Net fibrosis mask and the classical stain mask, within eligible tissue (`measurement/engine.py:282-334`). A difference above 15 percentage points adds a disagreement warning/reason. This is method-to-method consistency, not accuracy against ground truth: neither estimator is a reference standard for the other.

## Availability matrix

| Measurement | Current ordinary-run status | Evidence limit |
|---|---|---|
| Whole-image fibrosis pixel percentage | Computable if U-Net is allowed and measurement is not rejected | Whole image includes non-tissue/background. |
| Eligible-tissue fibrosis percentage | Computable if mask/denominator exists and measurement is not rejected | Foreground/artefact heuristic; biological specificity unvalidated. |
| Physical fibrosis area in um2/mm2 | Computable only with verified MPP and non-rejected run | Training MPP unknown; header values not externally calibrated. |
| Whole/eligible collagen-stained area fraction | Computable for supported stain | Classical proxy; no external reference validation. |
| Cortex/interstitium/medulla percentages | Normally `UNAVAILABLE` | No trained validated anatomical segmentation weights. |
| Absolute collagen mass or clinical grade | Not implemented | Must not be claimed. |

