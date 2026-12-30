# Phase 6 - Evidence Gap Assessment

## Scope and evidence standard

This assessment distinguishes working software, synthetic test behavior, computational measurements on available images, independent biological validation, and unsupported clinical claims. Repository tests and historical reports are not treated as clinical validation. No inference, training, database write, or human-label simulation was performed in Phase 6.

The input image/checkpoint reconstruction and Phase 3-4 spatial analyses are computationally reproducible outputs, but the original per-pixel maps were not persisted. Matching the original persisted pixel counts does not prove that the reconstructed maps are pixel-identical to the original run. The Phase 5 worksheet has 20 entries and no human observations, categories, or confidence assessments.

## Evidence matrix

### 1. U-Net fibrosis segmentation

**Demonstrated in the current prototype:** A frozen baseline can be SHA-256 checked, loaded, and run as a tiled probability-map predictor; the pipeline uses the checkpoint threshold and exposes binary masks. Relevant implementation: [baseline_loader.py](../../../../src/fibrosis_segmentation/baseline_loader.py#L46) (verified loader) and [baseline_loader.py](../../../../src/fibrosis_segmentation/baseline_loader.py#L104) (probability prediction). Phase 2 verified the input and checkpoint hashes and reproduced the persisted whole-image and eligible-tissue positive counts for one image.

**Demonstrated only through synthetic tests:** Architecture/shape tests use random inputs and masks; pipeline tests use generated trichrome-like fixtures. Examples: [test_compartments_collagen_measurements.py](../../../../tests/unit/test_compartments_collagen_measurements.py#L99) and [test_pipeline_and_exports.py](../../../../tests/integration/test_pipeline_and_exports.py#L44).

**Not yet independently validated:** Historical RENFAST reference-mask agreement is recorded in [STAGE5C_BASELINE_BENCHMARK_REPORT.md](../../../../STAGE5C_BASELINE_BENCHMARK_REPORT.md#L1), but masks are not certified pathologist ground truth, filename families are not verified patients, data reuse permission is unresolved, and Stage 5C ran no new benchmark. Training source-slide identity and physical training MPP are unavailable ([STAGE5C_TRAINING_PROVENANCE_REPORT.md](../../../../STAGE5C_TRAINING_PROVENANCE_REPORT.md#L1)).

**Unsupported and must not be claimed:** Clinical accuracy, diagnostic performance, pathologist equivalence, patient-level generalization, calibrated fibrosis severity, or that a U-Net-only component is an error.

### 2. Classical collagen quantification

**Demonstrated in the current prototype:** The code implements stain optical-density deconvolution and a Masson's Trichrome/Sirius Red stain-associated mask using color dominance, Lab features, and Otsu thresholding. See [stain_deconv.py](../../../../src/preprocessing/stain_deconv.py#L74) and [quantifier.py](../../../../src/collagen_quantification/quantifier.py#L77). It explicitly reports a chromophore area index rather than biochemical collagen mass.

**Demonstrated only through synthetic tests:** Synthetic Trichrome and Sirius Red fixtures test supported-stain completion, unsupported-stain refusal, and OD ranges ([test_compartments_collagen_measurements.py](../../../../tests/unit/test_compartments_collagen_measurements.py#L43), [test_collagen_od_consistency.py](../../../../tests/unit/test_collagen_od_consistency.py#L9)).

**Not yet independently validated:** The Phase 2 image and historical image cohorts establish computational outputs and inter-method comparison only. There are no independent pathologist collagen annotations, biochemical reference measurements, or cross-laboratory stain/scanner validation.

**Unsupported and must not be claimed:** Biochemical collagen mass, ground-truth fibrosis, diagnostic sensitivity/specificity, or that a collagen-only component is a false negative.

### 3. Tissue eligibility and denominator evidence

**Demonstrated in the current prototype:** A deterministic RGB rule excludes high-mean background and selected dark/green artefacts ([stain_deconv.py](../../../../src/preprocessing/stain_deconv.py#L33)); the measurement engine keeps whole-image, eligible-tissue, cortex, and interstitium denominators separate ([measurement/engine.py](../../../../src/measurement/engine.py#L336)). The Phase 2 run records 635,108 eligible pixels and count reconciliation on the specified image.

**Demonstrated only through synthetic tests:** A synthetic mask fixture checks that whole-image and eligible-tissue fractions differ as expected and unavailable compartments remain unavailable ([test_compartments_collagen_measurements.py](../../../../tests/unit/test_compartments_collagen_measurements.py#L66)).

**Not yet independently validated:** RGB thresholding and denominator boundaries have not been compared with pathologist-approved tissue/artefact annotations on a representative, blinded cohort. Reconstructed counts demonstrate arithmetic, not anatomical validity.

**Unsupported and must not be claimed:** A clinically or biologically validated eligible-tissue denominator, interstitial-specific measurement for this image, or denominator correctness across stains/scanners.

### 4. Spatial disagreement evidence

**Demonstrated in the current prototype:** The Phase 2 masks have dimension and count checks; Phase 3 computed confusion counts, grid distributions, and connected components; Phase 4 created aligned crops. Phase 5 selected 20 review entries. These demonstrate reproducible computational comparison on one reconstructed image.

**Demonstrated only through synthetic tests:** Software tests exercise rejection propagation and export behavior using synthetic images/masks; they do not supply independent annotations ([test_pipeline_and_exports.py](../../../../tests/integration/test_pipeline_and_exports.py#L132)).

**Not yet independently validated:** No expert has reviewed the 20 selected regions; Phase 5 observations/categories/confidence are blank. The original run's per-pixel masks were unavailable, so count agreement does not prove identical original maps.

**Unsupported and must not be claimed:** False-positive/false-negative status, diagnostic accuracy, biological cause of disagreement, or that either method is correct.

### 5. Boundary-distance evidence

**Demonstrated in the current prototype:** Phase 3 computes Euclidean distance in pixels from disagreement components to the eligible-mask boundary. For this reconstructed image, 14.39% of U-Net-only pixels and 92.49% of collagen-only pixels are within 5 px of that algorithmic boundary.

**Demonstrated only through synthetic tests:** General mask/geometry calculations are exercised with synthetic fixtures; the stated Phase 3 distances are computed from the actual saved Phase 2 reconstruction rather than a synthetic fixture.

**Not yet independently validated:** The eligible-mask edge has not been validated as an anatomical boundary. MPP is unavailable for the image, so distances cannot be converted to physical units.

**Unsupported and must not be claimed:** Distance to capsule, glomerulus, tubule, vessel, or a biological fibrosis boundary; physical distances; or a causal explanation for class proximity.

### 6. Anatomical compartment evidence

**Demonstrated in the current prototype:** The pipeline supports caller-supplied reference labels or a checksum-verified compartment checkpoint and otherwise returns compartments as unavailable ([compartments.py](../../../../src/tissue_segmentation/compartments.py#L181)).

**Demonstrated only through synthetic tests:** Tests verify the unavailable state and derive cortex/interstitium masks from a constructed reference label map; this is not model validation ([test_compartments_collagen_measurements.py](../../../../tests/unit/test_compartments_collagen_measurements.py#L21)).

**Not yet independently validated:** No trained and independently validated renal compartment checkpoint is available for this Phase 2 case; no aligned glomerulus, tubule, vessel, cortex, or interstitium annotations were supplied.

**Unsupported and must not be claimed:** Validated glomerular/tubular/vessel exclusion, compartment-specific fibrosis, cortex/interstitium results for the reviewed image, or a clinically valid Banff/IFTA score. See [V3F1_3_KNOWN_LIMITATIONS.md](../../../../V3F1_3_KNOWN_LIMITATIONS.md#L25).

### 7. Physical-area measurement evidence

**Demonstrated in the current prototype:** Calibration parsing and `pixel_count * MPP_x * MPP_y` area conversion are implemented with missing/invalid MPP producing unavailable physical area ([compute_physical_area in calibration.py](../../../../src/ingestion/calibration.py#L390), [measurement/engine.py](../../../../src/measurement/engine.py#L336)).

**Demonstrated only through synthetic tests:** Tests cover missing/invalid MPP, anisotropic values, stage-micrometer metadata, and pyramid arithmetic on generated fixtures ([test_stage5a_stabilisation_and_calibration.py](../../../../tests/unit/test_stage5a_stabilisation_and_calibration.py#L558)).

**Not yet independently validated:** The Phase 2 input has no recovered MPP; physical area is correctly withheld. Training MPP is also unavailable. Scanner-header metadata is not equivalent to traceable external metrology.

**Unsupported and must not be claimed:** Calibrated mm2 values for the Phase 2 image, a proven physical scale for the frozen U-Net, or metrological accuracy on real scanners.

### 8. Uncertainty calibration

**Demonstrated in the current prototype:** Binary entropy, four-transform TTA spread, ensemble spread, and reliability components are computed in [reliability.py](../../../../src/uncertainty/reliability.py#L103) and [reliability.py](../../../../src/uncertainty/reliability.py#L196). `ACCEPTED` is intentionally unavailable; the uncertainty score is marked uncalibrated.

**Demonstrated only through synthetic tests:** Tests check uncertainty/rejection state behavior and that acceptance is not reached without validation calibration ([test_dataset_registry_reports_uncertainty_molecular.py](../../../../tests/unit/test_dataset_registry_reports_uncertainty_molecular.py#L89)).

**Not yet independently validated:** Stage 5C reports no new calibration. Historical entropy/error association was weak (Spearman 0.1515; 95% CI -0.5472 to 0.6914), and the historical ensemble did not improve Dice; these are not recalculated validation results ([STAGE5C_RELIABILITY_VALIDATION_REPORT.md](../../../../STAGE5C_RELIABILITY_VALIDATION_REPORT.md#L5)).

**Unsupported and must not be claimed:** Calibrated confidence, validated error prediction, optimal cutoffs, or an available ACCEPTED clinical state.

### 9. External validation

**Demonstrated in the current prototype:** Historical reports contain exploratory measurements on eight verified KPMP participants; all eight were flagged OOD and outputs were not clinically accepted ([V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md](../../../../V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md#L1), section 4).

**Demonstrated only through synthetic tests:** Unit/integration tests cover software workflow behavior; synthetic tests are not external validation.

**Not yet independently validated:** No separate, rights-cleared, patient/slide-disjoint external test cohort with pathologist-adjudicated quantitative reference labels is documented. Stage 5C ran no new benchmark ([STAGE5C_FINAL_REPORT.md](../../../../STAGE5C_FINAL_REPORT.md#L5)).

**Unsupported and must not be claimed:** Generalization to external institutions, patient populations, stain protocols, or scanners; clinical validity based on exploratory KPMP measurements.

### 10. Real whole-slide image validation

**Demonstrated in the current prototype:** OpenSlide/pyramidal ingestion, level metadata, and a bounded-memory tiled execution path are present ([loader.py](../../../../src/ingestion/loader.py#L205), [pipeline.py](../../../../src/application/pipeline.py#L114)). Historical reports document exploratory processing of eight real KPMP WSIs.

**Demonstrated only through synthetic tests:** The end-to-end WSI benchmark constructs synthetic pyramidal slides and synthetic annotations ([test_synthetic_wsi_annotation_benchmark.py](../../../../tests/integration/test_synthetic_wsi_annotation_benchmark.py#L47)); calibration/tiling tests also use generated TIFFs.

**Not yet independently validated:** The available real WSI cohort is small and entirely OOD; there is no representative, prospective, multi-scanner WSI performance study with independent references. MPP and crop-rescaling issues remain material limitations.

**Unsupported and must not be claimed:** Clinically robust whole-slide performance, universal WSI-format support, or validated generalization across scanners/sites.

### 11. Clinical applicability

**Demonstrated in the current prototype:** The software has research-use reporting and rejection/unavailable states. The reliability module expressly states that no validation-calibrated acceptance policy exists ([reliability.py](../../../../src/uncertainty/reliability.py#L196)).

**Demonstrated only through synthetic tests:** Software guard and export tests; no clinical outcomes or expert reference cohort.

**Not yet independently validated:** Clinical workflow utility, diagnostic agreement, decision impact, safety, and regulatory performance are untested. The project limitation record states zero of 20 samples clear all clinical gates and identifies the system as research-use only ([V3F1_3_KNOWN_LIMITATIONS.md](../../../../V3F1_3_KNOWN_LIMITATIONS.md#L10)).

**Unsupported and must not be claimed:** Diagnosis, staging, grading, treatment selection, prognosis, Banff/IFTA validity, or medical-device readiness.

## Priority evidence gaps

1. Obtain data-use and commercial/patent-reuse permissions and complete source-slide, patient, scanner, stain, MPP, and training-provenance records.
2. Obtain independently annotated, blinded, adjudicated fibrosis and compartment masks with a documented protocol and inter-rater statistics.
3. Run a preregistered patient/slide-disjoint evaluation with a sealed external cohort, calibrated MPP, error-versus-coverage reporting, and explicit handling of OOD/rejected cases.
4. Obtain independent renal-pathologist observations for the Phase 4 regions; do not treat these 20 selected disagreement crops as a validation cohort.
5. Verify real WSI formats, level/MPP transformations, tile-boundary behavior, and physical area against external calibration references.
6. Calibrate uncertainty and acceptance cutoffs only on a development cohort, then confirm them independently. Keep `ACCEPTED` disabled until this is done.
