# Stage 5C — Leakage-Free Evaluation Protocol

**Status:** Protocol defined; benchmark execution blocked pending rights and reference-data gates.  
**Data rule:** No RENFAST image/mask contents or other patient-derived assets were used in creating this protocol.

## 1. Eligibility gates before evaluation

Evaluation starts only when all are true:

1. Written, archived permission covers the proposed internal evaluation and model use.
2. A stable data manifest records source/version, file hashes, de-identified patient/slide IDs, stain, scanner, MPP, and annotation provenance.
3. Each reference mask has documented semantics and a valid image-to-mask geometry. Dataset-supplied RENFAST masks must be called `REFERENCE_MASK`; they are not established as expert ground truth.
4. Corrupt/missing inputs and exact duplicates are identified before splitting. Duplicate copies cannot cross partitions.
5. No patient or slide is represented in more than one partition.

If patient identity is unavailable, the evaluation may at most be described as filename-family-separated technical benchmark agreement. It must not be described as patient-independent or clinically generalizable.

## 2. Partition plan

### RENFAST as currently documented

The historical active split is 105 training / 18 validation / 50 test pairs across six / one / ten filename families. It is family-disjoint in the later audit record, but family-to-patient and family-to-slide links are unknown. This is not a patient-level split. Do not tune against, re-split, or treat the historical test as a new independent test set.

### Future rights-cleared, identifiable cohort

Create a frozen group assignment before any training or tuning:

- **Training:** patient groups used for fitting.
- **Validation:** disjoint patient groups used for model selection, calibration, and threshold selection.
- **Sealed test:** disjoint patient groups, preferably from a separate acquisition site, held by an independent custodian until model, threshold, and analysis code are frozen.

All slides, regions, serial sections, crops, tiles, and derived masks from a patient stay in that patient's partition. Stratify assignment by site, stain/scanner, and fibrosis severity when those values are verified. Determine cohort size and split percentages by a prespecified precision/power plan; do not fabricate patient-level identifiers from filenames.

## 3. Frozen-baseline benchmark

After gates pass, run the frozen checkpoint once on the locked test set with the predeclared RGB conversion and threshold 0.5. Record model/checkpoint hash, input hash, source MPP and input resizing, software/runtime versions, and all exclusions. Do not tune on test results.

For each slide/patient and aggregate, report:

- Confusion counts and Dice/F1, IoU, precision, recall/sensitivity, specificity.
- Boundary metrics (ASSD and HD95) in pixels; report physical distances only with verified scale.
- Per-slide values and patient-clustered uncertainty intervals, not only pooled pixels.
- Results stratified by stain/scanner/quality only where sample size permits.
- Explicitly label comparisons as agreement with the supplied reference-mask process.

Do not infer negative-case coverage from pixel-negative regions. Report the number of fibrosis-negative **cases** only when defined by the reference protocol.

## 4. Measurement and reliability evaluation

Measurement evaluation requires a suitable reference for the intended fibrosis percentage and denominator. For each eligible patient/slide, predefine target region and denominator before looking at model outputs. Compare absolute and relative percentage-point error; measure repeatability across repeated scans or prespecified perturbations; assess threshold, stain/brightness, and tile-boundary sensitivity.

For each reliability indicator separately (entropy, TTA disagreement, mask stability, image-quality/OOD indicators, scale validity, denominator integrity):

1. Fit/calibrate any decision threshold using training/validation patients only.
2. Freeze the thresholds and decision logic before sealed-test evaluation.
3. Report its association with observed measurement error, uncertainty intervals, rejection/qualification rates, coverage, and error among retained measurements.
4. Report accepted-measurement false acceptance only if acceptance has a validated reference definition and prespecified error tolerance.

Do not combine indicators into an arbitrary weighted score. Do not call a score clinical confidence. Do not enable ACCEPTED until a preregistered calibration succeeds on development data and a separate test cohort confirms the error/coverage trade-off.

## 5. Current decision

**Blocked.** Rights are unresolved; patient/slide identity is not verified; MPP is absent; supplied masks lack expert provenance; and no rights-cleared eligible cohort with measurement-level ground truth is currently identified in the existing Stage 3B audit. No Stage 5C benchmark, calibration, ablation, or model comparison was run.
