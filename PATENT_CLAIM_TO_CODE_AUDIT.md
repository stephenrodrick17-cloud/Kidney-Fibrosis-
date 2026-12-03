# RenalFibro-AI — Patent Claim-to-Code Verification Audit

**Audit date:** 2026-12-03
**Scope:** Read-only technical verification of the repository
**Method:** Source, test, checkpoint, configuration, evidence-report and archived-result cross-check
**Overall recommendation:** **CONDITIONAL GO for confidential patent-claim drafting; NO-GO for filing or public disclosure as currently supported.**

This report distinguishes (a) implemented source code, (b) reproducible synthetic/software evidence, (c) RENFAST mask-overlap evidence, and (d) real-biological or clinical evidence. It does not perform a legal prior-art search, claim drafting or patentability opinion.

---

## 1. Executive summary

RenalFibro-AI contains a substantial implementation of an integrated renal-histology analysis pipeline. It is not primarily a novel U-Net implementation. The strongest technical combination is:

1. stain and image eligibility checks;
2. physical pixel-spacing and WSI-level handling;
3. calibrated tiling and probability reconstruction;
4. fibrosis and collagen masks;
5. separated whole-tissue/cortex/interstitial denominators;
6. uncertainty and reliability gating;
7. explicit unavailable and rejected states;
8. SHA-256 and provenance reporting.

### Verified strengths

- The frozen fibrosis U-Net can be loaded, SHA-256 verified and executed as a tiled 512×512 inference pipeline.
- The architecture and fixed 0.5 threshold are present in source and checkpoint metadata.
- MPP and tissue measurements are blocked when calibration is missing.
- A non-WSI pipeline, synthetic WSI pipeline and streaming tiled WSI pipeline are implemented.
- Cortex and interstitium are correctly unavailable unless reference or validated compartment data are supplied.
- JSON, CSV, PDF, PNG and SQLite outputs are implemented.
- Molecular integration refuses unpaired or absent data.
- The repository contains synthetic tests for many pipeline invariants.

### Principal limitations

- The U-Net was evaluated mainly against RENFAST manual masks.
- The test units are filename families, not verified patients or slides.
- External, real-biopsy, pathologist-adjudicated and clinical accuracy is not established.
- Cortex/interstitium models have no trained weights.
- Collagen is a classical stain-colour/OD method, not a validated collagen-measurement model.
- TTA and ensemble uncertainty have not been demonstrated to predict real segmentation error.
- Fixed OOD/rejection thresholds are not biologically calibrated.
- The experimental molecular module is not a model that predicts genes from histology.
- Real whole-slide validation is absent.
- Data-use and patent-reuse rights remain unresolved for the RENFAST and KPMP sources.

---

## 2. Feature-by-feature implementation matrix

### Status labels

- **Operational:** Source and at least software/synthetic tests demonstrate the implementation.
- **Scientific validation:** Confirmed against real biological labels or expert reference standard.
- **Disclosure ready:** Enough implementation detail exists for a technical patent disclosure, without claiming unverified effects.

| Feature | Exact implementation | Tests | Experimental evidence | Operational | Scientifically validated | Patent disclosure |
|---|---|---|---|---|---|---|
| Stain compatibility and validation | [qc_engine.py:65-67, 167-182](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py) and [stain_config.yaml](/D:/patent/RenalFibro_AI_v2/config/stain_config.yaml) | [test_ingestion...:85-112](/D:/patent/RenalFibro_AI_v2/tests/unit/test_ingestion_qc_and_tiling.py); [test_compartments...:43-63](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py) | Synthetic stain matrix and H&E refusal tests | Yes | No stain-protocol or dye-batch validation | Conditional; limited to rule-based compatibility gating |
| Tissue eligibility and denominator construction | [stain_deconv.py:34-57](/D:/patent/RenalFibro_AI_v2/src/preprocessing/stain_deconv.py); [qc_engine.py:276-299](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py); [measurement/engine.py:342-408](/D:/patent/RenalFibro_AI_v2/src/measurement/engine.py) | [test_compartments...:66-83](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py); [test_v3f1...:101-126](/D:/patent/RenalFibro_AI_v2/tests/unit/test_v3f1_evaluation_workflow.py) | Synthetic denominators and frozen RENFAST aggregate areas | Yes | No pathologist-approved eligible-tissue denominator | Yes for the software/mechanism; avoid validated clinical denominator claims |
| RGB OOD screening | [qc_engine.py:188-200](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py); [model_config.yaml:18-21](/D:/patent/RenalFibro_AI_v2/config/model_config.yaml) | [test_v3f1...:128-135](/D:/patent/RenalFibro_AI_v2/tests/unit/test_v3f1_evaluation_workflow.py) | [PHASEC_REPORT.md](/D:/patent/stage2A_audit/PHASEC_REPORT.md): 0/50 flagged; no flagged subset | Yes | No | Conditional; describe only as an empirical screening flag |
| Physical resolution and MPP handling | [calibration.py:307-386](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py); [calibration.py:392-410](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py); [loader.py:218-305](/D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py) | [test_wsi_calibration.py](/D:/patent/RenalFibro_AI_v2/tests/regression/test_wsi_calibration.py); [test_stage5a...:558-708](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py) | Synthetic isotropic/anisotropic pyramid TIFF tests | Yes | No real-scanner calibration study | Yes as a physical-calibration and measurement safeguard |
| WSI pyramid-level processing | [loader.py:413-470](/D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py); [loader.py:494-550](/D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py); [tiling.py:28-43](/D:/patent/RenalFibro_AI_v2/src/preprocessing/tiling.py) | [WSI_CALIBRATION_TESTS.py:77-260](/D:/patent/RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py) | Synthetic three-level pyramids and synthetic area consistency | Yes | No real WSI validation | Yes for source/coordinate hierarchy; real-WSI limits must be disclosed |
| Tiling, padding and mask reconstruction | [tiling.py:104-181](/D:/patent/RenalFibro_AI_v2/src/preprocessing/tiling.py); [baseline_loader.py:163-194](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py) | [test_ingestion...:62-82](/D:/patent/RenalFibro_AI_v2/tests/unit/test_ingestion_qc_and_tiling.py); [test_stage5a...:741-790](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py) | Synthetic exact reconstruction and partial-edge tests | Yes | No biological reconstruction study | Yes, but combine with calibrated reconstruction and not as an isolated U-Net step |
| Fibrosis segmentation | [architectures.py:31-92](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/architectures.py); [baseline_loader.py:46-83, 105-202](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py) | [test_legacy_parity...:21-44](/D:/patent/RenalFibro_AI_v2/tests/regression/test_legacy_parity_and_baseline_immutability.py) | [PHASEA_RESULTS.md](/D:/patent/stage2A_audit/PHASEA_RESULTS.md): 0.9153 image-macro Dice, 0.9119 family-macro Dice | Yes | Limited to RENFAST overlap | Yes for frozen model deployment; not as a new U-Net architecture |
| Collagen quantification | [stain_deconv.py:74-126](/D:/patent/RenalFibro_AI_v2/src/preprocessing/stain_deconv.py); [quantifier.py:77-233](/D:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py) | [test_compartments...:43-63](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py); [test_collagen_od...](/D:/patent/RenalFibro_AI_v2/tests/unit/test_collagen_od_consistency.py) | Synthetic Trichrome/Sirius Red dynamic-range tests | Yes | No | Conditional, technical stain-area method only |
| Cortex and interstitium segmentation | [compartments.py:61-178, 189-275](/D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/compartments.py) | [test_compartments...:21-41](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py) | Synthetic reference masks and unavailable gate | Reference-mask and gate operational | No trained real compartment model | Yes only for explicit unavailable gating and reference-mask embodiment |
| Multiple measurement denominators | [measurement/engine.py:342-408](/D:/patent/RenalFibro_AI_v2/src/measurement/engine.py) | [test_compartments...:66-83](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py); [test_stage_v3f0...](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage_v3f0_audit_corrections.py) | Synthetic four-denominator arithmetic and real output consistency checks | Yes | Partially for denominator arithmetic, not biological validity | Yes |
| Physical-area calculation | [engine.py:235-278](/D:/patent/RenalFibro_AI_v2/src/measurement/engine.py); [calibration.py:392-410](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py) | [test_compartments...:66-83](/D:/patent/RenalFibro_AI_v2/tests/unit/test_compartments_collagen_measurements.py); [test_stage5a...:708-738](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage5a_stabilisation_and_calibration.py) | Synthetic anisotropic area and pyramid area invariance | Yes | No real slide/truth validation | Yes for pixel-to-physical-area calculation |
| TTA uncertainty | [reliability.py:52-106](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py) | [test_pipeline...:22-54](/D:/patent/RenalFibro_AI_v2/tests/integration/test_pipeline_and_exports.py) | Synthetic pipeline run; Phase C did not evaluate TTA separately | Yes as source | No | Conditional; not sufficient alone |
| Ensemble uncertainty | [baseline_loader.py:86-106](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py); [reliability.py:109-153](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py) | Checkpoint/load tests and reliability unit tests | [PHASEC_REPORT.md](/D:/patent/stage2A_audit/PHASEC_REPORT.md): ensemble did not improve Dice | Yes as source | No error-predictive validation | Conditional and weak as an independent claim |
| Entropy and reliability scoring | [reliability.py:156-236](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py) | [test_dataset...:84-125](/D:/patent/RenalFibro_AI_v2/tests/unit/test_dataset_registry_reports_uncertainty_molecular.py) | [PHASEC_REPORT.md](/D:/patent/stage2A_audit/PHASEC_REPORT.md): entropy/1-Dice association CI includes zero | Yes | No | Conditional; thresholds are not patent-defining results |
| Acceptance/downgrade/rejection | [qc_engine.py:222-232](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py); [reliability.py:220-236](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py) | [test_dataset...:84-125](/D:/patent/RenalFibro_AI_v2/tests/unit/test_dataset_registry_reports_uncertainty_molecular.py); [test_pipeline...:57-100](/D:/patent/RenalFibro_AI_v2/tests/integration/test_pipeline_and_exports.py) | Synthetic refusal and scratch modes | Yes | No | Stronger in combination with calibration and denominator gating |
| Provenance and SHA-256 tracking | [baseline_loader.py:46-83](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py); [provenance.py:14-67](/D:/patent/RenalFibro_AI_v2/src/provenance.py); [exporter.py:76-130](/D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py) | [test_stage4a...:225-245](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage4a_output_consistency.py); [test_legacy_parity...](/D:/patent/RenalFibro_AI_v2/tests/regression/test_legacy_parity_and_baseline_immutability.py) | Bit-for-bit checkpoint hash verification | Yes | Not a biological effect | Yes as an integrity/audit mechanism; weak without the gated measurement combination |
| JSON, CSV and PDF generation | [exporter.py:153-222, 345-430](/D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py); [v3_integrated_report.py:121-516](/D:/patent/RenalFibro_AI_v2/src/reporting/v3_integrated_report.py) | [test_pipeline...:22-54](/D:/patent/RenalFibro_AI_v2/tests/integration/test_pipeline_and_exports.py); [test_stage4a_output_consistency.py](/D:/patent/RenalFibro_AI_v2/tests/unit/test_stage4a_output_consistency.py) | Synthetic smoke exports and live PDF/CSV/JSON artifacts | Yes | No | Supporting, not primary invention |
| Molecular integration | [matcher.py:77-151](/D:/patent/RenalFibro_AI_v2/src/molecular_integration/matcher.py); [association.py:126-240](/D:/patent/RenalFibro_AI_v2/src/molecular_integration/association.py) | [test_dataset...:84-125](/D:/patent/RenalFibro_AI_v2/tests/unit/test_dataset_registry_reports_uncertainty_molecular.py) | Synthetic matched-table correlation | Yes as a guarded companion analysis | No real predictive or cross-cohort result | No independent claim based on current evidence |

---

## 3. Detailed feature verification

### 3.1 Stain compatibility and validation

**Implementation status:** Operational.

The stain policy normalizes names and maps them to Masson's Trichrome, Picrosirius Red, PAS, H&E, Toluidine Blue, fluorescence and unknown classes in [qc_engine.py:65-73](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py). It refuses unsupported stains unless scratch visualization is explicitly enabled at [qc_engine.py:167-182](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py).

The stain matrix and supported-task flags are declared in [stain_config.yaml](/D:/patent/RenalFibro_AI_v2/config/stain_config.yaml).

**Evidence:** Parameterized synthetic tests check the stain matrix and refusal behavior. There is no test proving that a pathologist-confirmed stain protocol, scanner or lab dye preparation was correctly identified.

**Patent conclusion:** Support a stain-policy gate or stain-specific processing mode, but do not claim a generic stain detector or validated stain identification.

### 3.2 Tissue eligibility and denominator construction

**Implementation status:** Operational in software.

The code identifies background, dark pixels and artefacts in [stain_deconv.py:34-57](/D:/patent/RenalFibro_AI_v2/src/preprocessing/stain_deconv.py). The eligible-tissue mask is used to generate separated tissue, cortex and interstitial measurements in [measurement/engine.py:342-408](/D:/patent/RenalFibro_AI_v2/src/measurement/engine.py).

**Evidence:** Synthetic four-denominator tests verify whole-image, eligible-tissue and unavailable compartment behavior.

**Scientific status:** The tissue threshold and tissue eligibility rule are not pathologist calibrated.

**Patent conclusion:** The denominator separation and unavailable-state handling are suitable technical claim elements.

### 3.3 RGB OOD screening

**Implementation status:** Operational.

Six RGB mean/standard-deviation features are fitted to RENFAST, normalized against stored means/SDs and flagged at absolute z greater than 3 in [qc_engine.py:188-200](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py).

**Evidence:** The flag did not detect any of the 50 RENFAST test images. It flagged external KPMP examples, but no corresponding expert error ground truth establishes that the flag predicts model failure.

**Patent conclusion:** The OOD score may be an embodiment or dependent claim. It should not be described as a validated OOD detector.

### 3.4 Physical resolution and MPP handling

**Implementation status:** Operational for standard TIFF, OpenSlide and user metadata.

MPP resolution is resolved with strict positivity and plausible bounds in [calibration.py:307-386](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py). Missing or invalid MPP produces unavailable physical areas rather than a default substitute in [calibration.py:392-410](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py).

**Evidence:** Synthetic anisotropic, invalid and missing MPP tests.

**Scientific status:** Stage-micrometer uncertainty and real scanner calibration remain unvalidated.

**Patent conclusion:** Suitable as a strict physical-measurement and safety mechanism.

### 3.5 WSI pyramid-level processing

**Implementation status:** Operational on synthetic pyramids.

The preview ingest function keeps native level-zero MPP separate from preview MPP in [loader.py:218-305](/D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py). The tiled extractor returns level, level-zero coordinates and exact tile MPP in [loader.py:494-550](/D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py).

The guard that rejects native-MPP/selected-level mismatch is in [tiling.py:28-43](/D:/patent/RenalFibro_AI_v2/src/preprocessing/tiling.py).

**Known defect status:** The earlier preview-versus-level-zero MPP defect is addressed in the current source through separate `native_mpp_*`, `preview_mpp_*`, `mpp_*`, downsample fields and a mismatch guard. [WSI_CALIBRATION_TESTS.py](/D:/patent/RenalFibro_AI_v2/WSI_CALIBRATION_TESTS.py) exercises this logic only on synthetic TIFF pyramids.

**Remaining risk:** No real multiformat WSI, such as MRXS/SCN/NDPI/BIF, end-to-end success has been recorded.

**Patent conclusion:** There is support for a specific WSI metadata and coordinate implementation; real-format validation remains needed for broad claims.

### 3.6 Tiling, padding and reconstruction

**Implementation status:** Operational.

The tile generator bottom/right pads with 255 and the stitcher averages overlap in [tiling.py:104-181](/D:/patent/RenalFibro_AI_v2/src/preprocessing/tiling.py). The baseline inference resamples once, executes each tile and returns probabilities/masks in [baseline_loader.py:105-202](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py).

**Evidence:** Synthetic exact-reconstruction tests and partial-edge tests.

**Patent conclusion:** Suitable in combination, but ordinary 512×512 tiling, zero overlap and white padding are not independently novel claims.

### 3.7 Fibrosis segmentation

**Implementation status:** Operational and reproducible in the locked test environment.

The 7,760,097-parameter baseline is implemented in [architectures.py:31-92](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/architectures.py). The loader verifies the checkpoint SHA-256 and loads a fixed 0.5 threshold in [baseline_loader.py:46-83](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py).

The frozen training procedure exists in [run_renfast_baseline.py:323-366, 430-555](/D:/patent/stage2A_audit/run_renfast_baseline.py). The test procedure is in [run_renfast_baseline.py:626-720](/D:/patent/stage2A_audit/run_renfast_baseline.py).

**Evidence:** [run_metadata.json](/D:/patent/stage2A_audit/renfast_baseline_run/run_metadata.json) records seed 20261116, 90 epochs, best epoch 78 and checkpoint hash. [test_metrics.json](/D:/patent/stage2A_audit/renfast_baseline_run/test_metrics.json) records image-macro Dice 0.91533.

**Reproducibility caveat:** The source and record support rerunning the training/evaluation. Exact deterministic reproducibility across hardware, versions and future library changes is not documented. Patient/slide groups are not verified and the test licence remains unresolved.

**Patent conclusion:** The U-Net architecture, threshold and training recipe can be disclosed. The novelty cannot be presented as a new U-Net by itself.

### 3.8 Collagen quantification

**Implementation status:** Operational as a classical optical-density and colour method.

[stain_deconv.py:74-126](/D:/patent/RenalFibro_AI_v2/src/preprocessing/stain_deconv.py) implements stain OD maps. [quantifier.py:77-233](/D:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py) adds Lab, dominance, tissue and Otsu operations.

**Evidence:** Synthetic Trichrome and Sirius Red tests.

**Scientific status:** No pathologist collagen outlines, polarized microscopy, biochemical collagen mass or multi-scanner validation.

**Patent conclusion:** Disclosure is limited to the specific combination and explicitly unvalidated stain-associated area.

### 3.9 Cortex and interstitium segmentation

**Implementation status:** Partially operational.

Reference masks and a caller-provided compartment checkpoint are implemented in [compartments.py:189-257](/D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/compartments.py). If neither is available, the feature returns `UNAVAILABLE` at [compartments.py:266-275](/D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/compartments.py).

**Evidence:** Synthetic label-map tests verify denominator derivation and unavailable state.

**Scientific status:** No trained compartment checkpoint or real expert annotation validation exists.

**Patent conclusion:** The unavailable gate and reference-mask embodiment are disclosable. A trained cortical/interstitial segmentation claim is missing technical and scientific support.

### 3.10 Multiple measurement denominators

**Implementation status:** Operational.

Whole image, eligible tissue, cortex and interstitium are created in [measurement/engine.py:342-408](/D:/patent/RenalFibro_AI_v2/src/measurement/engine.py).

**Evidence:** Synthetic tests confirm separate percentages and unavailable cortex/interstitium.

**Patent conclusion:** A credible claim element is the explicit prevention of denominator conflation.

### 3.11 Physical-area calculation

**Implementation status:** Operational with verified MPP.

Pixel counts are converted using `pixel_count × mpp_x × mpp_y` in [calibration.py:392-410](/D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py).

**Evidence:** Synthetic anisotropic and pyramid tests.

**Patent conclusion:** Suitable for a physical measurement method. It does not establish an accurate clinical fibrosis area.

### 3.12 TTA and ensemble uncertainty

**Implementation status:** Operational in source.

TTA is implemented in [reliability.py:52-106](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py). Ensemble loading is in [baseline_loader.py:86-106](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py) and ensemble variance in [reliability.py:109-153](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py).

**Evidence:** The 3-member ensemble has a family-macro Dice of 0.9098, below the frozen model's 0.9119.

**Patent conclusion:** The orchestration can be disclosed, but ensemble uncertainty alone is weak and TTA is not shown to improve or predict error.

### 3.13 Entropy and reliability scoring

**Implementation status:** Operational.

The code calculates binary entropy and combines mean entropy, TTA variance and ensemble variance in [reliability.py:156-236](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py).

**Evidence:** Phase C fixed 10-bin ECE was 0.02591. Family-level entropy versus `1-Dice` Spearman was 0.1515 with CI [-0.5472, 0.6914], which includes zero.

**Patent conclusion:** Do not claim calibrated uncertainty or accurate error prediction. A combined gating system can be described only as an embodiment requiring external calibration.

### 3.14 Acceptance, downgrade and rejection

**Implementation status:** Operational.

QC produces STRICT, EXPLORATORY, SCRATCH or REFUSED modes in [qc_engine.py:222-232](/D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py). Reliability assigns HIGH CONFIDENCE, UNCERTAIN, OUT_OF_DISTRIBUTION, LOW QUALITY or REFUSED in [reliability.py:220-236](/D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py).

**Evidence:** Synthetic and REFUSED/H&E/uncalibrated tests.

**Patent conclusion:** This is one of the strongest specification elements because it supports controlled publication of numerical measurements.

### 3.15 Provenance and SHA-256

**Implementation status:** Operational.

The frozen loader verifies the model hash in [baseline_loader.py:46-83](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py). Input hash, run metadata and provenance state are represented in [provenance.py](/D:/patent/RenalFibro_AI_v2/src/provenance.py) and [exporter.py:76-130](/D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py).

**Evidence:** Hash tests confirm that model checkpoints remain unchanged.

**Patent conclusion:** Strong supporting integrity mechanism. No hash-chained or tamper-evident transaction ledger has been verified; `INSERT OR REPLACE` in [exporter.py:76-130](/D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py) should not be described as a blockchain or immutable-chain mechanism.

### 3.16 JSON, CSV and PDF reports

**Implementation status:** Operational.

The exporters generate PNG, JSON, CSV, PDF and SQLite rows in [exporter.py:345-430](/D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py).

**Evidence:** Synthetic integration and export tests.

**Patent conclusion:** Supporting implementation; unlikely to be the primary inventive advance.

### 3.17 Molecular integration

**Implementation status:** Operational as guarded statistical companion code.

[matcher.py:77-151](/D:/patent/RenalFibro_AI_v2/src/molecular_integration/matcher.py) refuses missing or mismatched molecular data and computes only genuine matched correlations.

**Evidence:** Synthetic dataframe correlation test.

**Scientific status:** The prior real Stage 1d and GENE2 work was failure/no-go, and molecular prediction is explicitly disabled.

**Patent conclusion:** No supported image-to-gene claim. The module may be disclosed as excluded or future matched-molecular research only.

---

## 4. Frozen checkpoint and training verification

### 4.1 Checkpoint

- Path: [checkpoint_best.pt](/D:/patent/stage2A_audit/renfast_baseline_run/checkpoint_best.pt)
- SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- Threshold: `0.5`
- Parameter count: `7,760,097`

The architecture in [architectures.py:31-92](/D:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/architectures.py) and the legacy U-Net in [run_renfast_baseline.py:323-366](/D:/patent/stage2A_audit/run_renfast_baseline.py) are mutually consistent.

### 4.2 Training record

- Seed: `20261116`
- Batch size: `1`
- AdamW learning rate: `1e-3`
- Weight decay: `1e-4`
- Loss: `0.5×BCE + 0.5×SoftDice`
- Maximum epochs: `100`
- Patience: `12`
- Validation threshold: `0.5`
- Epochs completed: `90`
- Best epoch: `78`
- Validation Dice: `0.942853`

These values are present in source and [run_metadata.json](/D:/patent/stage2A_audit/renfast_baseline_run/run_metadata.json).

### 4.3 Test record

The test procedure enforces:

- one-time test execution;
- checkpoint hash equality;
- test image/mask hash equality;
- binary mask values;
- image/mask geometry;
- fixed 0.5 threshold.

The test split contains 50 images across 10 filename families. It is not a verified patient or slide split.

### 4.4 Reproducibility conclusion

The source, checkpoint and aggregate metrics are sufficient for a technical disclosure. However, rerunning the exact training is not guaranteed to produce a cryptographically identical checkpoint across GPU or library versions. Current files do not establish that original checkpoint weights were retrained independently a second time.

---

## 5. Unsupported or overstated patent claims

### 5.1 Unsupported

- A clinically accurate renal fibrosis detector.
- Cortical or interstitial fibrosis segmentation.
- Accurate Banff/IFTA grade estimation.
- Generalized gene or molecular prediction.
- Validated collagen mass or concentration measurement.
- Validated OOD rejection.
- Calibrated TTA/ensemble uncertainty.
- Real-patient WSI area measurement.
- Clinical diagnosis or prognostic decision.
- Independent novelty of U-Net segmentation.
- A tamper-evident hash-chained ledger.
- Real expert validation of current compartment masks.
- Multi-scanner clinical calibration.

### 5.2 Overstated if used alone

- “AI fibrosis score” for raw output.
- “Automated pathology” or “digital pathology system” if no external validation is claimed.
- “Measured collagen” for Ruifrok OD/cell-colour output.
- “Automatic uncertainty” when thresholds are heuristic.
- “Level-0 WSI accuracy” for synthetic only.
- “Whole-slide fibrosis burden” for preview or incomplete tissue.

### 5.3 Required disclosures

All future claims and specifications should explicitly distinguish:

- `STRICT_CALIBRATED`
- `EXPLORATORY`
- `SCRATCH_UNCALIBRATED`
- `REFUSED`
- `UNAVAILABLE`

They should also state whether a physical area has verified MPP, whether cortex/interstitium masks exist and whether a result is dataset, algorithm or expert-reference agreement.

---

## 6. Missing technical disclosure

The following items are needed before a serious filing package:

1. A complete inventor-contribution statement and invention-conception record.
2. A complete model-card appendix:
   - exact architecture
   - all hyperparameters
   - augmentations
   - hardware and software versions
   - split creation
   - training history
   - locked evaluation record.
3. Exact and reproducible WSI embodiments for NDPI, SCN, BIF, MRXS or OME-TIFF.
4. Real-WSI coordinate/reconstruction examples.
5. A patient-clustered external-validation protocol.
6. Two-reader/pathologist annotation protocol.
7. A real stain-batch and scanner-batch calibration method.
8. A method for training or rejecting compartment results.
9. Empirically fitted uncertainty thresholds.
10. Calibration uncertainty and confidence bounds.
11. Explicit data provenance and rights for RENFAST and any derivative weights.
12. Prior-art matrix from counsel.
13. Claim-to-evidence support for every dependent technical claim.

---

## 7. Recommended claim scope

### Primary claim scope

The first claim should preferably be a **computer-implemented measurement-control system or method**, with the following substantive combination:

- receiving a renal histology image and calibration metadata;
- determining stain and tissue eligibility;
- generating an image-level segmentation;
- identifying a valid measurement denominator;
- preventing unavailable anatomical denominators from being fabricated;
- calculating a physical-area measurement only with verified pixel spacing;
- combining quality, OOD, TTA/ensemble or other uncertainty signals;
- assigning accepted, downgraded or rejected result status;
- preserving hashes and provenance;
- emitting structured measurement and rejection information.

### Strong secondary claim scopes

1. **MPP-preserving WSI reconstruction**
   - native level-zero MPP
   - selected-level preview MPP
   - level and coordinate mapping
   - mismatch guard
   - tile-level aggregation.

2. **Multiple-denominator fibrosis measurement**
   - whole image
   - eligible tissue
   - cortex
   - interstitium
   - explicit unavailable state.

3. **No-invalid-publication measurement gate**
   - quality and calibration state
   - tissue/scale/stain state
   - numerical versus exploratory versus refused output.

4. **Stain-specific companion quantification**
   - OD
   - colour dominance
   - tissue mask
   - separate provenance
   - no biochemical-mass claim.

### Weak or excluded claim scopes

- basic U-Net segmentation alone;
- fixed 0.5 threshold alone;
- entropy or TTA alone;
- classical collagen threshold alone;
- RGB z-score alone;
- report generation alone;
- molecular correlations alone;
- “AI predicts kidney disease” broadly.

---

## 8. Filing blockers

### Legal/data blockers

- RENFAST licence field is blank.
- Exact permission scope is unresolved.
- KPMP open-access status does not prove commercial or patent reuse.
- A clear rights basis for derivative model weights is missing.

### Scientific blockers

- No external independent patient cohort.
- No verified patient or slide-level test split.
- No low-fibrosis `0–15%` validation.
- No real pathologist collagen or compartment ground truth.
- No real WSI accuracy or whole-slide area validation.
- No uncertainty error calibration.
- No clinical utility evidence.

### Technical blockers

- No real compartment checkpoint.
- Collagen validation remains synthetic/classical.
- TTA/ensemble/MPC dropout behavior is not fully disclosed or independently validated.
- Real-format WSI support is only partially demonstrated.
- No external reproduction of the frozen checkpoint result is recorded.

---

## 9. GO / CONDITIONAL GO / NO-GO recommendation

### Filing recommendation

**NO-GO for filing or public disclosure based on a claim that RenalFibro-AI clinically measures kidney fibrosis or predicts clinical outcome.**

### Confidential claim-development recommendation

**CONDITIONAL GO** for:

- system and method claims around the integrated gated measurement pipeline;
- calibrated WSI and coordinate processing claims;
- multi-denominator quantification claims;
- provenance and result-state claims;
- the explicit unavailable/rejected measurement mechanism.

### Conditions for advancing

1. Complete a prior-art search.
2. Record explicit human inventor contributions.
3. Secure data rights and clearly describe the checkpoint as derivative data.
4. Correct or remove unsupported clinical claims.
5. Validate the WSI implementation on real, cleared data.
6. Acquire expert compartment and fibrosis annotations.
7. Reframe the filing around a safe, controllable technical measurement system rather than autonomous clinical diagnosis.

### Final verdict

**RenalFibro-AI is a credible confidential patent-specification engineering project, but not yet a scientifically or legally complete patent-filing candidate.**
