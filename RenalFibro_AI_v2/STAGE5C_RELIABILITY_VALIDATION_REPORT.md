# Stage 5C — Reliability Validation Status

**Decision:** Reliability implementation exists in software; scientific calibration is blocked and ACCEPTED must remain disabled.

## What is currently evidenced

Stage 5B implements ACCEPTED / QUALIFIED / REJECTED decisions and suppresses rejected quantitative values. Its report records 124 passing software tests and two warnings. Those tests establish software behavior, not clinical reliability. ACCEPTED is intentionally disabled because calibrated thresholds and independent verification are absent.

The existing Phase C report contains historical RENFAST uncertainty analysis. It reports family-level Spearman correlation between mean ensemble entropy and `1 − Dice` of `0.1515`, with family-bootstrap 95% CI `−0.5472 to 0.6914`; the interval includes zero, so the association was not established. The same report says the RGB OOD flag marked 0/50 test images, leaving no flagged comparison group. It also reports no ensemble Dice improvement over the frozen U-Net.

These are **pre-existing analyses**, not recalculated or independently validated in Stage 5C. Their data-use permission is unresolved, their groups are not verified patients, and their target is segmentation-mask agreement rather than clinically validated measurement error. They cannot calibrate or justify current ACCEPTED decisions.

## Stage 5C validation matrix

| Component | New Stage 5C validation | Why blocked / required evidence |
|---|---|---|
| Entropy | Not run | Authorized patient-level reference data with observed measurement errors required. |
| TTA/ensemble disagreement | Not run | Requires eligible repeated/perturbed inference and reference error outcomes; historical ensemble does not demonstrate gain. |
| Mask/measurement stability | Not run | Requires a locked cohort and reference fibrosis percentage/denominator. |
| Image-quality / RGB OOD | Not run | Requires representative stain/scanner domains, enough failure cases, and held-out verification. |
| Physical scale | Not calibrated | Training MPP and RENFAST patch calibration are absent. |
| Denominator integrity | Software-only | Synthetic/regression tests do not establish biological or anatomical validity. |
| Accepted coverage / error | Not measured | ACCEPTED remains disabled; no eligible test cohort or validated error tolerance. |
| Rejection/qualification rates | Not reported as scientific results | No eligible cohort was processed in Stage 5C. |

## Requirements before enabling ACCEPTED

1. Secure written data-use permission and reference-data provenance.
2. Obtain a patient/slide-disjoint development and sealed test cohort with verified MPP and reference quantitative measurements.
3. Predefine each indicator mathematically, its decision rule, the target error tolerance, and minimum coverage. Do not construct an arbitrary weighted composite.
4. Calibrate thresholds using development patients only; freeze code, thresholds, checkpoint, and analysis before test access.
5. Report component-wise association with error, calibration/uncertainty intervals, qualified/rejected/accepted coverage, error among retained cases, and false acceptance.
6. Require external or independent-cohort confirmation before describing the system as clinically reliable.

No scientific or clinical acceptance threshold is proposed or enabled by this report.
