# Phase 7 - Recommendations and Next Experiments

## Immediate action: complete the expert review

Phase 6 is a blank template, not a completed review. Do not use the 20 rows as expert evidence until all required fields are populated from genuine human assessment.

1. Recruit two renal pathologists (or document why a second reviewer is unavailable) and assign distinct anonymized reviewer codes.
2. Create separate reviewer copies with one row per component. Preserve source files; do not combine ratings before independent review.
3. Use the staged sequence in the Phase 6 protocol: original RGB first, then each mask separately, then the combined overlay. Record and lock initial observations before revealing overlays.
4. Record confidence, interpretability, provisional category, disagreement, consensus/adjudication, and dates. Preserve an audit record of reviewer independence and any shared discussion.
5. Report missing/indeterminate cases; do not force categories or infer ground truth from the method that generated the region.

Even complete review of these 20 size-selected crops would be a targeted qualitative audit, not a representative estimate of model error.

## Experiment 1: assess possible systematic U-Net overestimation

- Define the reference target with renal pathologists before analysis (what morphology constitutes the intended fibrosis-associated label).
- Use a rights-cleared, multi-slide cohort with patient/slide-level split, independent annotations, blinded adjudication, and no tile leakage across splits.
- Sample U-Net-only components by both area strata and random selection; also include shared-positive, collagen-only, shared-negative, and non-disagreement regions.
- Report slide-level area differences and segmentation overlap against the independent reference, calibration, uncertainty intervals, and performance by stain/site/scanner. Do not report only pixel-pooled estimates.
- Keep the frozen U-Net/checkpoint and its threshold unchanged for this evaluation; clearly label any candidate model or threshold studies as separate preregistered experiments.

## Experiment 2: assess collagen-associated under-detection

- Have reviewers identify collagen-rich/fibrotic-appearing morphology from RGB without first viewing masks.
- Compare classical stain-associated pixels and U-Net outputs against independent pathologist annotations; distinguish stain-color variability, tissue structures, and artifacts.
- Where a claim concerns collagen amount rather than stain-associated area, include a justified orthogonal reference. Do not interpret a U-Net-only pixel as confirmed missed collagen.

## Experiment 3: resolve boundary effects

Use the protocol in [phase7_tissue_boundary_assessment.md](./phase7_tissue_boundary_assessment.md): annotate tissue eligibility independently, sample boundary and interior regions, and compare error/coverage in prespecified distance bands across held-out slides. Evaluate erosion/exclusion only as sensitivity-analysis arms. Do not apply a global boundary exclusion unless it preserves relevant annotated morphology and improves a prespecified endpoint.

## Experiment 4: establish technical and patent evidence

- Validate MPP against traceable calibration on real scanner systems; establish training scale provenance before claims about physical scale.
- Validate WSI tiling, coordinate transforms, edge behavior, and area invariance on real multiformat slides with independent references.
- Calibrate reliability/rejection thresholds on development data, measure error-versus-coverage and false acceptance, then confirm on a sealed external cohort. Keep `ACCEPTED` unavailable until validation supports it.
- Obtain written RENFAST and KPMP data/model/commercial-use permissions and trace ownership/inventorship.
- Have a registered patent professional verify publication/disclosure dates, search full patent families and claims (including the unverified Chinese documents identified in the project search), assess Section 3(k) and any Section 3(i) issues, and map each proposed claim element to prior art. No technical result here establishes novelty or freedom to operate.

## Evidence reporting rules

- Keep software-test outcomes, synthetic test results, experimental cohort metrics, independent expert results, and clinical validation in separate evidence categories.
- Do not infer patient-level performance from this single reconstructed image or from the 20 deliberately selected disagreement crops.
- Do not call either mask ground truth or use false-positive/false-negative language before comparison with an independent reference.
- Preserve the current checkpoint hash and all Phase 2-6 artifacts for the next preregistered evaluation.
