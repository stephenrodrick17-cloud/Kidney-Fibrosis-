"""Unit tests for expert reference versus AI validation comparison metrics."""

import numpy as np
import pytest

from validation.comparison import (
    ClassValidationResult,
    CohortValidationSummary,
    compare_expert_vs_ai,
    compute_lin_ccc,
    summarize_cohort_validation,
)


def test_compare_expert_vs_ai_perfect_match():
    # 100x100 mask, 20x20 positive square
    pred = np.zeros((100, 100), dtype=bool)
    pred[10:30, 10:30] = True
    ref = pred.copy()
    tissue = np.ones((100, 100), dtype=bool)

    res = compare_expert_vs_ai(pred, ref, "fibrosis_positive", tissue_mask=tissue, patient_id="P1", slide_id="S1")
    assert res.available is True
    assert res.status == "EVALUATED"
    assert res.tp_pixels == 400
    assert res.fp_pixels == 0
    assert res.fn_pixels == 0
    assert res.dice == 1.0
    assert res.iou == 1.0
    assert res.precision == 1.0
    assert res.recall == 1.0
    assert res.reference_area_fraction == pytest.approx(4.0)
    assert res.predicted_area_fraction == pytest.approx(4.0)
    assert res.area_fraction_bias == pytest.approx(0.0)
    assert res.absolute_area_error == pytest.approx(0.0)


def test_compare_expert_vs_ai_partial_overlap():
    # 100x100, ref has 400 pixels (10:30, 10:30)
    # pred has 400 pixels (20:40, 10:30) -> 200 overlap pixels
    ref = np.zeros((100, 100), dtype=bool)
    ref[10:30, 10:30] = True
    pred = np.zeros((100, 100), dtype=bool)
    pred[20:40, 10:30] = True
    tissue = np.ones((100, 100), dtype=bool)

    res = compare_expert_vs_ai(pred, ref, "fibrosis_positive", tissue_mask=tissue)
    assert res.tp_pixels == 200
    assert res.fp_pixels == 200
    assert res.fn_pixels == 200
    # Dice = 2 * 200 / (2 * 200 + 200 + 200) = 400 / 800 = 0.5
    assert res.dice == pytest.approx(0.5)
    # IoU = 200 / (200 + 200 + 200) = 1/3
    assert res.iou == pytest.approx(1.0 / 3.0, rel=1e-4)
    assert res.precision == pytest.approx(0.5)
    assert res.recall == pytest.approx(0.5)
    assert res.area_fraction_bias == pytest.approx(0.0)  # Both are 4%


def test_compare_expert_vs_ai_mutual_absence():
    # Both pred and ref are completely negative in tissue
    ref = np.zeros((50, 50), dtype=bool)
    pred = np.zeros((50, 50), dtype=bool)
    tissue = np.ones((50, 50), dtype=bool)

    res = compare_expert_vs_ai(pred, ref, "glomeruli", tissue_mask=tissue)
    assert res.tp_pixels == 0
    assert res.fp_pixels == 0
    assert res.fn_pixels == 0
    assert res.dice == 1.0
    assert res.iou == 1.0
    assert res.reference_area_fraction == 0.0
    assert res.predicted_area_fraction == 0.0


def test_compare_expert_vs_ai_missing_annotation():
    # Expert reference was not provided (ref_mask is None)
    pred = np.ones((50, 50), dtype=bool)
    res = compare_expert_vs_ai(pred, None, "vessels", patient_id="P1", slide_id="S1")
    assert res.available is False
    assert res.status == "UNAVAILABLE_NO_REFERENCE"
    assert res.dice is None
    assert res.reference_area_fraction is None
    assert res.predicted_area_fraction is None


def test_cohort_summary_and_patient_macro_aggregation():
    # Patient 1 has 2 slides: Dice 0.90 and 0.70 -> Pat mean 0.80
    # Patient 2 has 1 slide: Dice 0.50 -> Pat mean 0.50
    # Patient 3 has 1 slide with MISSING annotation
    # Total evaluated: 3 slides. Image macro dice: (0.9 + 0.7 + 0.5)/3 = 0.70
    # Patient macro dice: (0.80 + 0.50)/2 = 0.65
    res1 = ClassValidationResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        patient_id="Pat1",
        slide_id="S1_1",
        dice=0.90,
        iou=0.818,
        precision=0.95,
        recall=0.85,
        reference_area_fraction=10.0,
        predicted_area_fraction=9.0,
    )
    res2 = ClassValidationResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        patient_id="Pat1",
        slide_id="S1_2",
        dice=0.70,
        iou=0.538,
        precision=0.70,
        recall=0.70,
        reference_area_fraction=20.0,
        predicted_area_fraction=22.0,
    )
    res3 = ClassValidationResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        patient_id="Pat2",
        slide_id="S2_1",
        dice=0.50,
        iou=0.333,
        precision=0.50,
        recall=0.50,
        reference_area_fraction=5.0,
        predicted_area_fraction=7.0,
    )
    res4_missing = ClassValidationResult(
        class_name="fibrosis_positive",
        available=False,
        status="UNAVAILABLE_NO_REFERENCE",
        patient_id="Pat3",
        slide_id="S3_1",
    )

    cohort = summarize_cohort_validation([res1, res2, res3, res4_missing], class_name="fibrosis_positive")
    assert cohort.n_total_samples == 4
    assert cohort.n_evaluated_samples == 3
    assert cohort.n_missing_samples == 1
    assert cohort.image_macro_dice == pytest.approx(0.70, rel=1e-4)
    assert cohort.patient_macro_dice == pytest.approx(0.65, rel=1e-4)
    # Area errors:
    # S1_1: pred 9.0, ref 10.0 -> diff -1.0, abs 1.0
    # S1_2: pred 22.0, ref 20.0 -> diff +2.0, abs 2.0
    # S2_1: pred 7.0, ref 5.0 -> diff +2.0, abs 2.0
    # Mean bias = (-1 + 2 + 2) / 3 = 1.0
    # MAE = (1 + 2 + 2) / 3 = 5/3 = 1.6667
    assert cohort.mean_bias_area == pytest.approx(1.0, rel=1e-3)
    assert cohort.mean_absolute_error_area == pytest.approx(5.0 / 3.0, rel=1e-3)
    assert cohort.bland_altman_bias == pytest.approx(1.0, rel=1e-3)
    assert cohort.lin_ccc is not None
    assert cohort.pearson_r is not None
