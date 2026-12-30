# 12 — Prior-Art Differentiation Framework

**No prior-art search or legal novelty conclusion is performed here.** This framework identifies the technical features a patent agent should compare against patent and non-patent literature in the relevant jurisdictions.

| Comparison category | Established baseline to search | RenalFibro-AI feature requiring differentiation | Evidence needed |
|---|---|---|---|
| Conventional U-Net fibrosis segmentation | U-Net and related semantic segmentation on histology | Any feature beyond frozen U-Net inference, 512 tiling and thresholding | Exact algorithmic change; controlled comparison; no current architecture novelty identified. |
| Kidney histopathology quantification | Renal fibrosis/collagen segmentation, IFTA and compartment measurement workflows | Distinct denominator construction, anatomy-aware exclusions and reporting decision | Verified renal labels, reference protocol and patient-disjoint test data. |
| Image-quality-controlled segmentation | Blur, brightness, tissue, stain and scanner QC before inference | Specific coupling from QC outputs to measurement availability/status | Rule definitions and evidence of lower error or safer operation at measured coverage. |
| Uncertainty-aware segmentation/selective prediction | Entropy, test-time augmentation, ensembles, abstention/selective classification | Exact decision structure combining indicator outputs with measurement suppression | Calibration, error-versus-coverage, false-accept rate on an independent cohort. |
| Physical-scale-aware quantification | MPP metadata, pyramid calibration, anisotropic pixel-area conversion | Specific propagation of scale through resampling, tiles, denominator counts and rejection | Physical reference standard and invariance tests across real acquisition paths. |
| Reliability-based measurement rejection | Abstention, QC gating, rejected outputs and human-review workflows | A specific interdependent rule/data structure that avoids emitting invalid area values | Fully consistent suppression through aggregate and per-tile reports/database; measured error reduction. |
| WSI quantitative analysis | OpenSlide pyramids, streaming tiles, overlap/stitching, area aggregation | Particular two-pass QC/inference and MPP-aware count aggregation with bounded tile buffering | Real WSI memory/runtime, tile-boundary accuracy and comparative resource measurement. |
| Classical stain quantification | Optical density, stain matrices, Lab/HSV and Otsu thresholding | Any novel stain-specific combination or interaction with AI reliability | Validated stain-specific reference labels and technical comparison. |
| Data provenance and reporting | Input/model hashing, JSON/CSV/PDF and local databases | Any concrete consistency mechanism beyond standard provenance/reporting | Full configuration/output hashing, tamper model and evidence of reproducibility. |

## Search axes for a registered patent agent

1. Kidney fibrosis quantification and histopathology decision-support patent families.
2. Digital pathology selective prediction, abstention and reliability gating.
3. WSI pyramid/MPP-aware area measurement and streaming tile aggregation.
4. Tissue/denominator QC and quality-controlled segmentation.
5. Ensemble/TTA uncertainty and selective measurement output.
6. Independent AI/classical stain comparison and discordance-triggered review.
7. Local provenance hash-chain workflows for quantitative biomedical reports.

Search should include non-patent papers, software publications, clinical workflow descriptions, patents and public code. The key question is not whether the repository combines familiar components, but whether a specific disclosed technical relationship is new over the relevant art and has support/effect.

