# 13 — Unresolved Questions and Evidence Gaps

## Filing and technical blockers

### 1. Data-use and derivative-model rights

* Archive the exact applicable RENFAST licence/permission version and written scope for training, derivative weights, patent filing, publication, commercial use and distribution.
* Resolve the discrepancy between the live Mendeley listing reported as CC BY 4.0, blank local registers/zero licence files in the ZIP, and non-redistribution owner wording in a preregistration. Obtain counsel review; this report makes no legal determination.
* Document rights for KPMP, ImageNet/ResNet and every other external dataset/weight used in experiments.
* Stage 3B's broader audit concluded that 0/15 examined dataset groups were both rights-cleared and scientifically eligible for commercial/patent-supported clinical validation or training. Keep the registry and weights frozen until this is formally resolved.

### 2. Training source and scale

Obtain source-slide IDs, patient grouping, scanner/objective, native MPP, scan settings, patch extraction, resizing/resampling, stain handling and training input provenance. If unavailable, keep training MPP unknown. Do not state that the frozen checkpoint was trained at 4.1 or 0.50 um/px.

### 3. Annotation/reference quality

Obtain mask-author identities/credentials, annotation instructions, software, version, reader blinding, adjudication and inter-rater agreement. If no such records exist, retain `REFERENCE_MASK` terminology and acquire an independent expert reference cohort.

### 4. Independent evaluation

Establish verified patient and slide IDs; build patient-disjoint train/validation/sealed-test splits. RENFAST archive pairing is now reconciled (105/18/50 family-disjoint pairs), but this does not supply patient IDs or independent patients. Obtain an authorized independent reference cohort and preregister metrics, thresholds, analysis, sample sizes and error/coverage goals. Keep the final test sealed until model and reliability policy are frozen.

### 5. Reliability calibration and complete withholding

Measure each indicator against actual quantification error and repeatability. Report error among qualified cases, coverage, rejection rate, false acceptance, false rejection and subgroup performance. Fix/test the WSI per-tile `collagen_pixels` retention before asserting that rejected quantitative values are wholly withheld. Do not enable ACCEPTED until a calibrated policy is tested independently.

### 6. MPP/WSI metrology and operational validation

Use traceable calibration targets or documented scanner calibration, verify all axes/levels/resampling operations, and benchmark real authorized multi-vendor WSIs. Include memory outside Python allocator, runtime, tile boundaries, output reconstruction and failure modes.

## Code and disclosure questions for the team

1. What exact pathology endpoint is the intended output: global collagen-stained fraction, AI-positive fibrosis fraction, or interstitial fibrosis specifically?
2. Should the model ever produce a numeric result when training scale is unknown, even if file-header MPP is present?
3. Is the >15 percentage-point AI/classical disagreement threshold intended as a warning or hard rejection? It currently adds a reason but is not independently a hard rejection.
4. Which QC features should be hard gates versus warnings, and how are those thresholds empirically established?
5. Should tiled WSI per-tile collagen counts be removed on rejected runs? Current code does not remove them.
6. Are status labels and exported JSON/PDF/CSV/database semantics identical for preview and streaming WSI?
7. Which versioned config, stain matrices, OOD stats and software dependencies are required to reproduce one result? Current provenance records do not hash all of them.
8. Is the absolute Windows-path model configuration acceptable for the intended deployment environment?
9. What public disclosure, publication, demonstration or confidentiality event has occurred, and on what dates? Provide the agent with the complete existing patent/report file set.
10. Who conceived each potentially inventive mechanism and when? Preserve notebooks, design history and contribution records.

## Features not supported for patent assertions on current evidence

* A novel U-Net or improved segmentation accuracy.
* Training at a specified physical MPP.
* Clinically validated renal fibrosis/IFTA/Banff grading.
* Validated cortex/interstitium/glomerulus/tubule/vessel segmentation.
* Calibrated uncertainty or confidence.
* Error reduction caused by rejection or an optimal threshold.
* Absolute collagen mass or biochemical collagen content.
* Patient-independent generalization from RENFAST filename-family splits.
* Molecular prediction from histology images.
* Fully bounded total memory for arbitrary WSI sizes.
* Complete suppression of every rejected WSI quantitative value.
* Patent novelty/inventive step based only on technical complexity or component combination.

## Practical recovery order

1. Rights/permission and source-traceability package.
2. Source-slide/patient mapping, MPP and preprocessing evidence.
3. Expert reference annotation protocol and cohort.
4. Patient-disjoint split and sealed test.
5. Frozen baseline benchmark and preregistered reliability study.
6. WSI real-slide engineering benchmark and rejected-output regression.
7. Prior-art search and invention disclosure with the registered patent agent.

