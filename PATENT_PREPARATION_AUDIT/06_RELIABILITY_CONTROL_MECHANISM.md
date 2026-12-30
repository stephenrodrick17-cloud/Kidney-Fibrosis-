# 06 — Reliability-Control Mechanism

## What is implemented

The current policy is a selective reporting layer around prediction and measurement, not a calibrated probability that a result is correct. Its inputs are image/QC eligibility, calibration status, RGB OOD flag, predicted probability map or streaming mean entropy, optional TTA/ensemble statistics, AI-versus-collagen disagreement and eligible-tissue denominator integrity (`src/uncertainty/reliability.py:196-430`).

Binary predictive entropy is:

```text
H(p_i) = -(p_i * log2(p_i) + (1-p_i) * log2(1-p_i))
MeanEntropy = mean_i H(p_i)
```

For four-fold TTA, the code computes identity, horizontal flip, vertical flip and 90-degree rotation predictions, inverse-maps them, calculates per-pixel probability standard deviation and mask IoU stability (`reliability.py:103-159`). The optional ensemble computes per-pixel standard deviation across the frozen baseline plus two Phase-C seeds (`:160-194`). The heat map may combine entropy and standard deviation, but that visualization is not a calibrated uncertainty probability.

## Exact decision distinction

### Hard rejection conditions

1. QC mode is `REFUSED`, invalid/missing prediction or invalid probability map.
2. Tissue/quality fails (including score `<50` or non-suitable tissue).
3. RGB OOD status is `UNUSUAL`.
4. Calibration is not verified in non-scratch mode.
5. Eligible-tissue denominator is missing, unavailable, zero or internally inconsistent.

These conditions add rejection reasons and set decision `REJECTED`. In preview mode, `pipeline.py` sets `measurements=None` (`:772`-ish decision path); in tiled mode it does the same (`:387-393`) and removes some per-tile counts.

### Warning/tier conditions that do not independently reject

* Mean entropy above 0.30.
* Mean TTA or ensemble standard deviation above 0.08.
* AI-versus-classical disagreement above 15 percentage points.
* Other QC warnings.

These contribute reasons and can set a qualitative tier such as `UNCERTAIN`, but do not by themselves form a validated accept/reject threshold. The status named `HIGH_CONFIDENCE_EXPLORATORY` is still not clinical confidence and the decision remains `QUALIFIED`.

### ACCEPTED is disabled

The enum contains `ACCEPTED`, `QUALIFIED` and `REJECTED`, but current `assess_prediction_reliability` returns only `REJECTED` or `QUALIFIED`. A qualified result means no implemented hard rejection condition fired; it does **not** mean calibrated confidence, clinical reliability, or demonstrated low error. The summary exports `uncertainty_score_status = NOT_CALIBRATED`; composite score is `None`.

## Output behavior and discovered WSI retention gap

When a run is rejected, aggregate measurement objects are suppressed. QC, reasons, model outputs/masks and visual diagnostics may remain so that failure can be inspected. Reports separate calculation status from validation/reliability status.

**WSI-specific disclosure gap:** `pipeline.py:331-333` writes per-tile eligible-tissue, fibrosis and collagen pixel counts into the tile manifest. On rejection, `pipeline.py:387-393` filters only `eligible_tissue_pixels` and `fibrosis_pixels`; it does not filter `collagen_pixels`. V3 then passes this manifest to `database.py:385-411`, which persists `collagen_pixels` in `wsi_tiles`. Thus rejected aggregate measurements are suppressed, but rejected-run per-tile collagen counts may remain in the JSON manifest and V3 database. This must be resolved or explicitly constrained before claiming complete withholding of all rejected quantitative values. No source patch was made in this audit.

## Calibration and scientific evidence

No experiment demonstrates correlation of entropy/TTA/ensemble indicators with reference measurement error in an independent cohort. Phase-C family-level entropy versus `1 - Dice` was Spearman 0.1515 with 95% family-bootstrap CI -0.5472 to 0.6914, which includes zero. Three-member ensemble Dice was slightly below the frozen baseline and not a demonstrated improvement. Therefore:

* do not call any indicator calibrated confidence;
* do not claim reliability thresholds reduce measurement error;
* do not enable or describe ACCEPTED;
* do not treat rejection rate alone as success;
* evaluate selective coverage and error among qualified cases on a separate sealed cohort before asserting technical effect.

## Evidence status

| Mechanism | Software status | Scientific status |
|---|---|---|
| Deterministic QC/stain/scale gate | Implemented and exercised by synthetic tests | Threshold validity across scanners/stains not established. |
| RGB OOD screen | Implemented as six z-scores and absolute threshold | OOD detection performance unvalidated; reference-stat file hash is configured but QC does not enforce it. |
| Denominator integrity | Implemented for eligible tissue count bounds | No evidence it predicts clinical measurement error. |
| Entropy/TTA/ensemble | Implemented; TTA/ensemble opt-in | Error calibration not established; not enabled by default UI. |
| Rejection and measurement suppression | Implemented and regression tested | No independent false-rejection/false-acceptance or coverage/error study. |
| Provenance/report propagation | Implemented | Not immutable, and per-tile collagen-count retention gap remains. |

