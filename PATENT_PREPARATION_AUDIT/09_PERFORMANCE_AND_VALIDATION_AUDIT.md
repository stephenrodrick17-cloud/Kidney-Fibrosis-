# 09 — Performance and Validation Audit

## Interpretation rules

Metrics below are transcribed from repository records, not newly reproduced in this audit. No tests, model predictions, training or archive decoding were run. The records variously evaluate mask agreement, synthetic software behavior, model uncertainty and domain shift; these are not interchangeable. No metric is clinical diagnostic accuracy.

## Fibrosis segmentation results

### Historical frozen baseline on 50 RENFAST test pairs

The 2026-11-16 `stage2A_audit/RENFAST_VALIDATION_REPORT.md` reports per-image macro scores:

| Metric | Mean | 95% filename-family bootstrap interval |
|---|---:|---:|
| Dice | 0.9153 | 0.8830-0.9351 |
| IoU | 0.8484 | 0.7976-0.8798 |
| Sensitivity/recall | 0.9139 | 0.8423-0.9568 |
| Specificity | 0.9462 | 0.9239-0.9737 |
| ASSD | 0.6127 pixels | 0.4612-0.7578 |
| HD95 | 2.7640 pixels | 1.9696-3.4155 |

The Phase-C report distinguishes image-macro from family-macro values: for the frozen U-Net, precision is 0.9298 image-macro and 0.9460 family-macro; recall is 0.9139 image-macro and 0.8911 family-macro. Physical boundary distances cannot be reported because training/test patch MPP is unknown. The reference masks are not proven expert-adjudicated; 10 filename groups are not verified patients. This is internal reference-mask agreement, not diagnostic accuracy or external generalization.

The repository does not report an independently summarized binary F1 or a cohort-level confusion matrix for this baseline in the cited benchmark tables. Although Dice and binary F1 are algebraically equivalent under common aggregation conventions, no unreported aggregate has been inferred here. This audit did not calculate additional metrics.

The audit record reports the 50-image test split was held out from fitting after family overlap was addressed; no patient-level independence can be established. Stage 3B's later archive reconciliation clarified that the archive has 500 raw training pairs, 250 unique training pairs after exact duplicate removal, 50 test pairs and 127 train-family-overlap pairs excluded; active train/validation/test is 105/18/50. That audit reports no test tile below 25.24% fibrosis, limiting severity coverage. The checkpoint hash remains unchanged.

### Phase-C ensemble and robustness

| Model | Family-macro Dice | Family-macro IoU | Precision | Recall |
|---|---:|---:|---:|---:|
| Frozen U-Net | 0.9119 | 0.8426 | 0.9460 | 0.8911 |
| Colour threshold | 0.8249 | 0.7095 | 0.8291 | 0.8389 |
| Three-U-Net ensemble | 0.9098 | 0.8401 | 0.9418 | 0.8935 |

The ensemble-minus-baseline family Dice difference was -0.0021 (95% CI -0.0062 to 0.0015); improvement was not demonstrated. Extreme brightness and saturation perturbations exposed failures; one paired-mean extreme brightness condition failed the preregistered robustness bound, as did two individual directions. This is a limited single-dataset robustness study, not stain/scanner generalization.

### Eight-patch V3-F1 subset

The later V3-F1.2 closeout reports eight RENFAST filename-family clusters, apparently a subset of the same official test family set, with whole-canvas macro Dice 0.9191 and IoU 0.8531; eligible-tissue macro Dice 0.9255 and IoU 0.8641. Whole-canvas precision was 0.8854 and recall 0.9634. This is a secondary subset and should not be pooled with or treated as an independent cohort from the 50-pair baseline.

## V3-F1 mixed-cohort results (keep categories separate)

V3-F1.1/V3-F1.2 forensic reports describe 20 image-level samples: eight verified KPMP participants, eight RENFAST filename-family clusters (not verified patients), and four user-supplied scratch images of unknown identity.

**Category B — agreement between two algorithms, not ground-truth accuracy:**

| Subcohort | N | U-Net vs OD/Lab/Otsu macro Dice | Macro IoU | Mean absolute area-fraction disagreement |
|---|---:|---:|---:|---:|
| RENFAST | 8 | 0.9073 (population SD 0.0189) | 0.8309 (0.0320) | 4.24 pp (2.61) |
| KPMP | 8 | 0.3568 (0.3622) | 0.2808 (0.2898) | 1.37 pp (0.70) |
| User scratch | 4 | 0.4777 (0.1746) | 0.3294 (0.1370) | 16.64 pp (10.71) |
| All image-level samples | 20 | 0.6012 (0.3509) | 0.5106 (0.2741) | 5.57 pp (7.63) |

The two outputs are not independent reference truth. The all-sample row is image-level only and must not be interpreted as pooled model accuracy. The report's later correction gives mean disagreement 5.57 pp (population SD 7.63), superseding the earlier V3-F1.1 hand-estimate.

**Category C — exploratory OOD cohort, not validation:** All 8/8 KPMP participants exceeded canonical RGB OOD `|z| > 3.0` (range approximately 3.713-5.135); their AI fibrosis measurements are exploratory and rejected for clinical reporting. KPMP AI fibrosis percentage was mean 4.47%, median 0.49%, population SD 6.72%; after correcting the 519-to-512 crop resize, physical area mean was 0.1953 mm2, range 0-0.8693 mm2. These are exploratory predictions without pathologist reference masks and not accuracy or validated physical measurements. Header MPP is not traceably calibrated.

Across the 20 image-level rows, the closeout reports 0/20 passing all combined clinical/calibrated acceptance gates. Under historical foreground-masked OOD, 10/20 were eligible only for dimensionless pixel exploration; using canonical whole-canvas OOD, 9/20. This measures the gate on the audited convenience cohort, not the general rejection rate, error reduction or clinical acceptance performance.

## Uncertainty/reliability evidence

Phase C reports on 13,107,200 held-out pixels:

* mean predictive entropy 0.09346; pixel median 0.00648 and 95th percentile 0.59438;
* mean ensemble probability variance 0.002728;
* Brier score 0.04663; fixed 10-bin ECE 0.02591;
* image-level Spearman between mean entropy and `1-Dice`: 0.1881; family-level Spearman 0.1515, bootstrap 95% CI -0.5472 to 0.6914 (includes zero);
* six-feature RGB screen flagged 0/50 RENFAST test images, so there was no flagged test subset for error comparison. In the separate V3-F1 cohort, canonical whole-canvas OOD flagged 11/20 (all 8 KPMP plus 3 scratch); the historical foreground-only calculation flagged 8/20. The difference is a domain-definition inconsistency in the old evaluation script, not a calibrated detector comparison.

These indicate uncertainty/error association is **not established**. Brier/ECE in one dataset do not calibrate the current composite reliability decision for other stains/scanners. The current UI does not enable TTA or ensemble by default; Phase-C evaluations are not evidence of active-default uncertainty behavior.

## Molecular/image-to-gene results

The separate Stage-1 expression-only experiment records 28 participants, 29 libraries and 25,104 spots and an explicit Gate A **FAIL**. Its learned image-embedding models did not consistently outperform colour/depth baselines under participant-grouped validation. A later Stage-1d image-to-gene probe is documented as failing cross-participant validation (primary Spearman 0.1154) and was disabled. These are not fibrosis segmentation metrics and do not support the V3 molecular association feature as prediction.

## WSI engineering validation

Stage 5A reports a synthetic WSI streaming benchmark at 1024x1024, 2048x2048 and 4096x4096 pixels. Peak Python heap by `tracemalloc` was 33.61, 33.62 and 33.68 MB; at 64 tiles, streaming tile iterator peak was 2.26 MB versus 48.79 MB for a legacy `list(...)` materialization. A deterministic test model isolated I/O/QC/aggregation; native library allocations were not included and no multi-gigabyte clinical scanner WSI was benchmarked. This supports a bounded tile-buffer engineering behavior on synthetic data only.

## Software tests and historical suite counts

The current checked-in suite contains 19 test modules plus `conftest.py`. Most use synthetic images, masks, calibration fixtures, fake models, temporary files or monkeypatched QC. Historical reports record evolving suite snapshots: Stage 4A reconciled 86 unique tests; V3-F1 115 pytest + 14 prototype + 2 scratch = 131; V3-F1.2 at its then-current disk state 114 + 14 + 2 = 130 after a six-test file truncation; V3-F1.3 restored that file and reports 120 pytest + 14 prototype + 2 scratch = 136 passing; Stage 5B reported 124 passing and two warnings at a different snapshot. These counts have different source states/scopes and must not be described as one current audit run. Stage 5C and this patent audit did not execute tests.

## Validation ladder

| Evidence type | Available? | What it establishes |
|---|---|---|
| Software correctness / synthetic tests | Yes, historical | Selected code paths and arithmetic on test fixtures. |
| Agreement with supplied RENFAST masks | Yes, historical | Overlap with dataset masks on filename-family split. |
| Patient-independent model generalization | No | Patient IDs/source slides unavailable for RENFAST. |
| Independent expert/reference-mask quality | No | Annotator credentials/protocol/adjudication unavailable. |
| Reliability calibration and selective error/coverage | No | Uncertainty-error correlation not established; ACCEPTED disabled. |
| Real-scanner multi-vendor WSI validation | No | Synthetic geometry/memory only. |
| Clinical/diagnostic validation | No | No clinical claims supported. |

