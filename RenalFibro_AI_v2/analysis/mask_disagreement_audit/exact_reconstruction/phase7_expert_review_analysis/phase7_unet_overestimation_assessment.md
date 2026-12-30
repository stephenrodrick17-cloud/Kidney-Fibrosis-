# Phase 7 - U-Net Overestimation Assessment

## Verdict

**INSUFFICIENT EVIDENCE** to conclude that the U-Net systematically overestimates fibrosis. The eligible-tissue U-Net positive fraction is higher than the classical collagen-associated fraction on the one reconstructed image, but neither mask is ground truth and the expert worksheet is unreviewed.

**Confidence:** High that the available evidence is insufficient; no defensible confidence in a biological overestimation conclusion.

## Quantitative observations

The saved masks and Phase 3 report reconcile to 635,108 eligible pixels:

- U-Net-positive pixels: 453,025 (71.3304% of eligible tissue).
- Classical collagen-associated positives: 321,176 (50.5703%).
- Marginal positive-count difference: 131,849 pixels, 20.7601 percentage points of eligible tissue.
- U-Net-only: 133,406 pixels (21.0052% of eligible tissue).
- Collagen-only: 1,557 pixels (0.2452%).
- Shared-positive: 319,619 pixels; shared-negative: 180,526 pixels.

The 20.7601 percentage-point marginal difference is not total disagreement. Pixelwise disagreement is 133,406 + 1,557 = 134,963 pixels (21.2504% of eligible tissue). These are method-comparison quantities, not accuracy/error metrics.

## Review data and selection limitations

The Phase 6 worksheet contains ten U-Net-only candidates, chosen as the ten largest components from 3,332 (0.30% of components). They total 69,631 pixels (52.1948% of U-Net-only pixels), but this is a size-biased selection, not a random sample. It cannot represent the morphology of all 3,332 components.

For all ten U-Net-only entries:

- Reviewer observations: 0/10 entered.
- Morphological category: 0/10 entered.
- Confidence: 0/10 entered.
- Reviewer IDs, independent ratings, disagreement, and consensus: 0/10 entered.

There are no reviewed components or reviewed pixels assignable to any provisional category. Category percentages and category-weighted pixel percentages are therefore **not estimable**, not zero. No reviewer agreement or consensus-supported non-fibrotic/fibrosis-associated count can be calculated.

| Provisional category | Reviewed U-Net-only components | Reviewed U-Net-only pixels | Percentages |
|---|---:|---:|---|
| Fibrotic-appearing / collagen-rich | Missing | Missing | Not estimable |
| Tubular or other tissue structure | Missing | Missing | Not estimable |
| Tissue boundary | Missing | Missing | Not estimable |
| Staining variation | Missing | Missing | Not estimable |
| Fold, debris or artefact | Missing | Missing | Not estimable |
| Background / non-tissue | Missing | Missing | Not estimable |
| Indeterminate | Missing | Missing | Not estimable |

## Interpretation

The large U-Net-only fraction indicates substantial divergence from the classical stain-associated mask in this image. It does not show that the extra U-Net-positive pixels are non-fibrotic: they could include relevant morphology, staining differences, tissue structures, artifacts, or segmentation differences. The classical mask is not an expert reference. The Phase 2 outputs are a controlled reconstruction with matching persisted counts, not a pixel-identical replay of the original run.

### Recommended next action

Complete independent, staged pathology review of all 20 selected regions and preserve each reviewer's pre-overlay observations. For a systematic overestimation assessment, use a prespecified, representative set of whole slides/patients with independent fibrosis annotations, blinded adjudication, patient/slide-level separation, and area-level error analysis. Include size-stratified and random U-Net-only regions; do not generalize the top ten to all components.
