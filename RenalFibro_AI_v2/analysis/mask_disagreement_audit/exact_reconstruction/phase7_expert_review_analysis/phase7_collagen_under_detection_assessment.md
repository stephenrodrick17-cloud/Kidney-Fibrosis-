# Phase 7 - Classical Collagen Under-Detection Assessment

## Verdict

**INSUFFICIENT EVIDENCE** to conclude that classical collagen quantification is missing relevant fibrosis-associated regions. The available masks demonstrate disagreement, not biological relevance or method error.

**Confidence:** High that the evidence is insufficient; no defensible confidence in an under-detection conclusion.

## Observed mask differences

Within 635,108 eligible pixels:

- Shared-positive: 319,619.
- U-Net-only: 133,406 (21.0052%).
- Collagen-only: 1,557 (0.2452%).
- Shared-negative: 180,526.

The Phase 4 review set includes the ten largest collagen-only components from 734 components. Their combined area is 135 pixels, 8.6705% of all collagen-only pixels. The remaining 1,422 collagen-only pixels are outside these ten selected crops. The ten largest U-Net-only regions are not evidence of collagen-method error; they are simply discordant regions.

The reviewed-region inputs do not contain review outcomes:

- Reviewer observations: 0/10 collagen-only and 0/10 U-Net-only entries.
- Morphology categories and confidence: 0/20 entered.
- Reviewer identity, independent ratings, disagreement, or adjudication: 0/20 entered.

Therefore counts of potentially relevant collagen-rich morphology, staining-related differences, tissue-boundary effects, artifacts, or indeterminate findings are **not estimable**. Pixel-weighted reviewer-category proportions and inter-reviewer agreement are also not estimable.

## Boundary and image-artifact context

The saved-mask analysis places 1,440/1,557 collagen-only pixels (92.4855%) within 5 px of the eligible-mask boundary. This makes boundary proximity a reasonable hypothesis to investigate. It does not establish that the pixels are artifacts, that they are outside real tissue, or that the collagen algorithm missed additional relevant tissue. The boundary distances are in pixels; the image has no recovered MPP.

The Phase 2 controlled reconstruction's counts match persisted aggregate counts, but the original masks were not stored. Neither method is an independent reference standard, and no reviewer classified the disagreement crops.

## Conclusion and next action

Do not claim classical collagen underestimation or U-Net recovery of true fibrosis. Complete blinded human assessment first, and compare both masks to an independent, prespecified reference on full tissue regions. Include boundary and interior strata and record staining variation and artifacts separately. If a biological claim is intended, establish the reference definition and, where appropriate, use an orthogonal collagen measurement; do not treat stain-color positivity alone as collagen mass.
