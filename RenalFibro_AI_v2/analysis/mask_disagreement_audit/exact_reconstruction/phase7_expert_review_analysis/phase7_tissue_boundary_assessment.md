# Phase 7 - Tissue-Boundary Handling Assessment

## Verdict

**PARTIALLY SUPPORTED** that boundary handling deserves a targeted validation experiment. The evidence does **not** establish that the eligibility mask is incorrect or that erosion/exclusion should be implemented.

**Confidence:** Moderate that collagen-only disagreement is strongly boundary-associated in this image; low that the association is morphological, staining-related, or artifactual.

## Recomputed Phase 3 distances

The saved Phase 2 U-Net, collagen, and eligible-tissue masks were read without inference. Euclidean distances were recomputed from eligible pixels to the nearest excluded pixel, treating the image frame as excluded, matching the Phase 3 definition.

| Population | Within 5 px | Denominator | Pixel-weighted rate |
|---|---:|---:|---:|
| U-Net-only pixels | 19,200 | 133,406 | 14.3922% |
| All eligible-tissue pixels (baseline) | 120,412 | 635,108 | 18.9593% |
| Collagen-only pixels | 1,440 | 1,557 | 92.4855% |

The U-Net-only class is **not enriched** within 5 px: 14.3922% versus 18.9593% of all eligible tissue, a difference of -4.5671 percentage points. The collagen-only class is strongly boundary-proximal: +73.5263 percentage points versus the eligible-tissue baseline, approximately 4.88 times the baseline rate. These are descriptive pixel-weighted comparisons from one image, not population estimates.

## What the boundary association can and cannot show

- The boundary is the computed edge of the eligible-tissue mask, with the image frame treated as excluded. It is not a capsule, tissue section, or anatomical compartment annotation.
- The Phase 6 worksheet has no expert observations, categories, confidence, reviewer IDs, or adjudications. No boundary-associated region can be assigned to morphology, stain variation, fold/debris, or background.
- The selected ten collagen-only components are all small (10-20 pixels each); the largest ten are a size-ranked subset, not a random review sample.
- No MPP is available for this image; the distance values are pixels, not micrometres.
- Boundary proximity alone cannot establish that the eligibility mask requires correction. Erosion could remove genuine peripheral tissue or stain-associated morphology.

## Recommendation

Do not implement boundary exclusion, erosion, an uncertainty band, or threshold changes based on this evidence. Run a preregistered boundary study:

1. Obtain independent, blinded tissue-eligibility and artifact outlines on multiple slides; separately annotate morphology relevant to the intended measurement.
2. Select both boundary and interior regions by a prespecified sampling plan, including random regions rather than only the largest connected components.
3. Have reviewers classify original RGB before seeing U-Net/collagen masks; record independent labels and consensus separately.
4. Compare boundary-mask agreement and each method's disagreement rate across distance bands, with slide-level summaries and uncertainty intervals.
5. Treat 0/5/10/20-px exclusions only as sensitivity-analysis arms, not as tuned operational thresholds. Compare lost eligible tissue and retained annotated morphology on held-out slides.

Only after independent evidence shows a reproducible failure mode should a mask-handling change be considered.
