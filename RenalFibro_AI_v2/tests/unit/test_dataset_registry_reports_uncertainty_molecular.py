"""Unit tests for DatasetRegistry, split leakage guard, Module G reports, Module F uncertainty & Module I molecular."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dataset_registry import DatasetRecord, DatasetRegistry, make_group_splits, verify_split_leakage
from ingestion.loader import SampleMetadata, ingest_image
from molecular_integration.matcher import analyze_matched_molecular_data
from provenance import ValidationMode, ValueProvenance
from quality_control.qc_engine import evaluate_quality_control
from report_extraction.parser import (
    ComparisonStatus,
    extract_text_from_file,
    parse_biopsy_report_text,
    reconcile_report_with_image,
)
from tissue_segmentation.compartments import CompartmentAvailabilityStatus
from uncertainty.reliability import (
    MeasurementDecisionStatus,
    ReliabilityTier,
    assess_prediction_reliability,
)


def test_dataset_registry_blocks_unresolved_and_detects_leakage() -> None:
    reg = DatasetRegistry()
    # Real workspace datasets MUST currently be blocked from training
    with pytest.raises(PermissionError):
        reg.assert_training_eligible("RENFAST_FIBROSIS_V1")
    with pytest.raises(PermissionError):
        reg.assert_training_eligible("KPMP_LOCAL_TRI_WSI")
    with pytest.raises(PermissionError):
        reg.assert_training_eligible("KPMP_LOCAL_PAS_SEG")

    records = [{"sample_id": f"s{i}", "patient_id": f"P{i // 2}"} for i in range(12)]
    splits = make_group_splits(records, group_key="patient_id", seed=42)
    leak = verify_split_leakage(splits, group_key="patient_id")
    assert leak["leakage_free"]

    # Inject leakage intentionally and ensure detection catches it
    leaking_splits = {
        "train": [{"patient_id": "P0"}],
        "val": [{"patient_id": "P0"}],
        "test": [{"patient_id": "P1"}],
    }
    leak2 = verify_split_leakage(leaking_splits, group_key="patient_id")
    assert not leak2["leakage_free"]
    assert any(g[0] == "P0" for g in leak2["cross_split_group_leaks"])


def test_biopsy_report_docx_pdf_extraction_and_denominator_honesty(
    synthetic_docx_report_path: Path,
    synthetic_pdf_report_path: Path,
) -> None:
    txt_docx, m_docx, s_docx = extract_text_from_file(synthetic_docx_report_path)
    assert s_docx == "OK" and "BX-2026-0419" in txt_docx
    parsed_docx = parse_biopsy_report_text(txt_docx, source_name="rep.docx", extraction_method=m_docx)
    assert parsed_docx.specimen_id.value == "BX-2026-0419"
    assert parsed_docx.interstitial_fibrosis_pct_reported.value == pytest.approx(30.0)
    assert parsed_docx.interstitial_fibrosis_pct_reported.quote is not None
    assert parsed_docx.interstitial_fibrosis_pct_reported.start_char is not None

    txt_pdf, _, s_pdf = extract_text_from_file(synthetic_pdf_report_path)
    assert s_pdf == "OK" and "BX-PDF-9001" in txt_pdf

    # Missing fields must remain None (never fabricated)
    sparse = parse_biopsy_report_text("Specimen ID: SP-1\nGlomeruli: unremarkable.")
    assert sparse.interstitial_fibrosis_pct_reported.value is None
    assert sparse.reported_diagnosis.value is None

    # Reconcile when compartment status is UNAVAILABLE -> must NOT pretend cortical IFTA agrees cleanly
    cmp = reconcile_report_with_image(
        parsed_docx,
        measurements=None,
        image_stain_type="massons_trichrome",
        compartment_status=CompartmentAvailabilityStatus.UNAVAILABLE,
    )
    statuses = {r.domain: r.status for r in cmp.rows}
    assert statuses["Stain Protocol"] == ComparisonStatus.AGREE
    assert statuses["Clinical Diagnosis & Tubular Atrophy"] == ComparisonStatus.UNAVAILABLE_IN_AI


def test_uncertainty_rejection_and_molecular_companion_guards(
    synthetic_trichrome_rgb: np.ndarray,
    synthetic_molecular_df: pd.DataFrame,
    encode_rgba_png,
) -> None:
    meta = SampleMetadata(stain_type="pas", user_mpp_x=4.1, user_mpp_y=4.1)
    ing = ingest_image(encode_rgba_png(synthetic_trichrome_rgb), metadata=meta, source_name="pas.png")
    qc_ref = evaluate_quality_control(ing, meta, allow_scratch_mode=False)
    rel_ref = assess_prediction_reliability(qc_ref, probability_map=None)
    assert rel_ref.tier == ReliabilityTier.REFUSED
    assert rel_ref.rejection_recommended

    # Molecular integration MUST refuse when no matched molecular data is supplied
    mol_none = analyze_matched_molecular_data(image_sample_id="IMG_1", molecular_df=None)
    assert mol_none.status == "REFUSED_NO_MATCHED_DATA"

    mol_mismatch = analyze_matched_molecular_data(
        image_sample_id="IMG_1", molecular_df=synthetic_molecular_df, molecular_sample_id="OTHER_SAMPLE"
    )
    assert mol_mismatch.status == "REFUSED_UNPAIRED_SAMPLE"

    mol_ok = analyze_matched_molecular_data(
        image_sample_id="IMG_1", molecular_df=synthetic_molecular_df, molecular_sample_id="IMG_1"
    )
    assert mol_ok.status == "COMPLETED_EXPERIMENTAL"
    assert mol_ok.provenance == ValueProvenance.EXPERIMENTAL
    col1a1 = next(c for c in mol_ok.correlations if c.gene == "COL1A1")
    assert col1a1.spearman_rho_vs_fibrosis is not None and col1a1.spearman_rho_vs_fibrosis > 0.7


def test_reliability_never_accepts_without_validation_calibration(
    synthetic_trichrome_rgb: np.ndarray,
    encode_rgba_png,
) -> None:
    meta = SampleMetadata(stain_type="massons_trichrome", user_mpp_x=4.1, user_mpp_y=4.1)
    ing = ingest_image(encode_rgba_png(synthetic_trichrome_rgb), metadata=meta, source_name="trichrome.png")
    qc = evaluate_quality_control(ing, meta)
    qc = replace(
        qc,
        processing_eligibility=ValidationMode.STRICT,
        image_quality_score=90.0,
        stain_compatibility_status="COMPATIBLE",
        calibration_status="VERIFIED",
        tissue_suitability="SUITABLE",
        rgb_ood_status="IN_RANGE",
        refusal_reasons=(),
        artefact_warnings=(),
    )

    assessment = assess_prediction_reliability(
        qc,
        probability_map=np.full((16, 16), 0.2, dtype=np.float32),
    )

    assert assessment.decision_status == MeasurementDecisionStatus.QUALIFIED
    assert assessment.rejection_recommended is False
    assert assessment.uncertainty_score_0_to_1 is None
    assert assessment.components["acceptance_policy"].status == "UNAVAILABLE"
    assert assessment.components["model_training_scale"].status == "UNAVAILABLE"
    assert any("validation-calibrated" in reason for reason in assessment.reasons)

    ood_assessment = assess_prediction_reliability(
        replace(qc, rgb_ood_status="UNUSUAL"),
        probability_map=np.full((16, 16), 0.2, dtype=np.float32),
    )
    assert ood_assessment.decision_status == MeasurementDecisionStatus.REJECTED

    invalid_map_assessment = assess_prediction_reliability(
        qc,
        probability_map=np.full((16, 16), np.nan, dtype=np.float32),
    )
    assert invalid_map_assessment.decision_status == MeasurementDecisionStatus.REJECTED

    invalid_tta_assessment = assess_prediction_reliability(
        qc,
        probability_map=np.full((16, 16), 0.2, dtype=np.float32),
        tta_stats={
            "mean_std": float("nan"),
            "mask_iou_stability": 1.2,
            "std_map": np.zeros((2, 2), dtype=np.float32),
        },
    )
    assert invalid_tta_assessment.decision_status == MeasurementDecisionStatus.QUALIFIED
    assert invalid_tta_assessment.mean_tta_std is None
    assert invalid_tta_assessment.uncertainty_heatmap.shape == (16, 16)
    assert any("TTA mean standard deviation is invalid" in reason for reason in invalid_tta_assessment.reasons)
