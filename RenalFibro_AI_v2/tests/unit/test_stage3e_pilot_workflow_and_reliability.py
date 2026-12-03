"""Stage 3E unit tests for controlled pilot workflow, inter-rater reliability, and governance."""

from pathlib import Path
import tempfile
import numpy as np
import pytest

from annotation.manifest import PilotCaseManifest, PilotCohortManifest
from annotation.models import (
    AnnotationClass,
    AnnotationGeometryType,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)
from annotation.workflow import (
    AdjudicationRecord,
    BlindingMode,
    CaseAnnotationSession,
    WorkflowState,
)
from annotation.wsi_format import (
    WSI_IMAGE_FORMAT_VERSION,
    export_to_wsi_image_format,
    import_from_wsi_image_format,
)
from reporting.pilot_dashboard import build_pilot_dashboard
from validation.execution_record import (
    ValidationExecutionRecord,
    ValidationRecordLedger,
)
from validation.inter_rater import (
    InterRaterComparisonResult,
    compare_inter_rater_annotations,
    compute_pixel_cohens_kappa,
    summarize_cohort_inter_rater_agreement,
)


def test_wsi_cartesian_format_roundtrip(tmp_path: Path):
    file_path = tmp_path / "test_wsi_cartesian.json"
    pkg = SlideAnnotationPackage(
        study_id="STUDY_PILOT_01",
        patient_id="PAT_P001",
        slide_id="SLIDE_P001",
        image_id="IMG_P001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.28,
        slide_width_level0=20000,
        slide_height_level0=15000,
    )
    poly = [(100.0, 100.0), (300.0, 100.0), (300.0, 300.0), (100.0, 300.0), (100.0, 100.0)]
    ann = PathologistAnnotation(
        annotation_id="ann_glom_01",
        study_id=pkg.study_id,
        patient_id=pkg.patient_id,
        slide_id=pkg.slide_id,
        image_id=pkg.image_id,
        annotator_id="PATH_PILOT_A",
        annotation_timestamp="2026-11-19T10:00:00Z",
        stain=pkg.stain,
        native_mpp_x=pkg.native_mpp_x,
        native_mpp_y=pkg.native_mpp_y,
        annotation_class=AnnotationClass.GLOMERULI,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[poly],
        review_status=ReviewStatus.REVIEWED,
        confidence_score=0.95,
        quality_notes="Normal glomerulus.",
    )
    pkg.add_annotation(ann)

    # Export to explicit image format
    export_to_wsi_image_format(pkg, file_path)
    assert file_path.exists()

    # Import back and verify
    loaded = import_from_wsi_image_format(file_path)
    assert loaded.slide_id == "SLIDE_P001"
    assert loaded.native_mpp_x == 0.25
    assert loaded.native_mpp_y == 0.28
    assert len(loaded.annotations) == 1
    assert loaded.annotations[0].annotation_class == AnnotationClass.GLOMERULI
    assert loaded.annotations[0].coordinates == [poly]


def test_controlled_annotation_workflow_lifecycle_and_blinding():
    session = CaseAnnotationSession(
        case_id="CASE_001",
        slide_id="SLIDE_001",
        study_id="STUDY_PILOT_01",
        blinding_mode=BlindingMode.DOUBLE_BLINDED,
    )
    assert session.workflow_state == WorkflowState.AWAITING_RATERS

    # Check blinding view for Rater 1 before any submission
    v1 = session.get_view_for_rater("PATH_A")
    assert v1["ai_predictions_exposed"] is False
    assert v1["peer_annotations_visible"] is False
    assert v1["my_submission_present"] is False

    # Package for Rater 1
    pkg1 = SlideAnnotationPackage(
        study_id="STUDY_PILOT_01",
        patient_id="PAT_001",
        slide_id="SLIDE_001",
        image_id="IMG_001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.25,
        slide_width_level0=1000,
        slide_height_level0=1000,
    )
    session.submit_rater_package(pkg1, rater_id="PATH_A", is_rater_1=True)
    assert session.workflow_state == WorkflowState.AWAITING_RATER_2

    # Package for Rater 2
    pkg2 = SlideAnnotationPackage(
        study_id="STUDY_PILOT_01",
        patient_id="PAT_001",
        slide_id="SLIDE_001",
        image_id="IMG_001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.25,
        slide_width_level0=1000,
        slide_height_level0=1000,
    )
    session.submit_rater_package(pkg2, rater_id="PATH_B", is_rater_1=False)
    assert session.workflow_state == WorkflowState.RATERS_COMPLETE

    # Adjudication
    adj_record = AdjudicationRecord(
        adjudication_id="ADJ_001",
        case_id=session.case_id,
        slide_id=session.slide_id,
        adjudicator_id="PATH_EXPERT_SENIOR",
        adjudicated_timestamp="2026-11-19T10:30:00Z",
        discrepant_classes=["fibrosis_positive"],
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        resolution_method="accepted_rater_1",
        clinical_rationale="Rater 1 correctly excluded peritubular capillary baseline collagen.",
    )
    session.record_adjudication(adj_record, consensus_package=pkg1)
    assert session.workflow_state == WorkflowState.CONSENSUS_REACHED
    assert session.adjudication_record is not None
    assert session.consensus_package is not None


def test_inter_rater_agreement_metrics():
    # 100x100 tissue space
    tissue = np.ones((100, 100), dtype=bool)

    # Rater 1: 400 pixels in [10:30, 10:30]
    r1 = np.zeros((100, 100), dtype=bool)
    r1[10:30, 10:30] = True

    # Rater 2: 400 pixels in [20:40, 10:30] (200 pixels overlap)
    r2 = np.zeros((100, 100), dtype=bool)
    r2[20:40, 10:30] = True

    res = compare_inter_rater_annotations(
        mask_rater_1=r1,
        mask_rater_2=r2,
        class_name="fibrosis_positive",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        tissue_mask=tissue,
        patient_id="PAT_01",
        slide_id="SLIDE_01",
    )
    assert res.available is True
    assert res.status == "EVALUATED"
    assert res.rater_1_positive_pixels == 400
    assert res.rater_2_positive_pixels == 400
    assert res.concordant_positive_pixels == 200
    assert res.rater_1_area_fraction == pytest.approx(4.0)
    assert res.rater_2_area_fraction == pytest.approx(4.0)
    assert res.absolute_area_difference == pytest.approx(0.0)
    assert res.dice == pytest.approx(0.50)
    assert res.iou == pytest.approx(1.0 / 3.0, rel=1e-4)
    assert res.cohens_kappa is not None
    assert res.cohens_kappa > 0.0


def test_inter_rater_missing_annotations():
    r1 = np.ones((50, 50), dtype=bool)
    # Rater 2 omitted this class
    res = compare_inter_rater_annotations(
        mask_rater_1=r1,
        mask_rater_2=None,
        class_name="vessels",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
    )
    assert res.available is False
    assert res.status == "UNAVAILABLE_MISSING_RATER"
    assert res.dice is None
    assert res.rater_2_area_fraction is None


def test_inter_rater_cohort_patient_level_aggregation():
    # Patient 1 has 2 slides: Dice 0.90 and 0.70 -> Pat 1 mean 0.80
    # Patient 2 has 1 slide: Dice 0.50 -> Pat 2 mean 0.50
    # Patient 3 has 1 slide: Missing Rater 2
    r1 = InterRaterComparisonResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        patient_id="Pat_1",
        slide_id="S1_1",
        dice=0.90,
        iou=0.818,
        rater_1_area_fraction=10.0,
        rater_2_area_fraction=9.0,
    )
    r2 = InterRaterComparisonResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        patient_id="Pat_1",
        slide_id="S1_2",
        dice=0.70,
        iou=0.538,
        rater_1_area_fraction=20.0,
        rater_2_area_fraction=22.0,
    )
    r3 = InterRaterComparisonResult(
        class_name="fibrosis_positive",
        available=True,
        status="EVALUATED",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        patient_id="Pat_2",
        slide_id="S2_1",
        dice=0.50,
        iou=0.333,
        rater_1_area_fraction=5.0,
        rater_2_area_fraction=7.0,
    )
    r4_miss = InterRaterComparisonResult(
        class_name="fibrosis_positive",
        available=False,
        status="UNAVAILABLE_MISSING_RATER",
        rater_1_id="PATH_A",
        rater_2_id="PATH_B",
        patient_id="Pat_3",
        slide_id="S3_1",
    )

    cohort = summarize_cohort_inter_rater_agreement(
        [r1, r2, r3, r4_miss], class_name="fibrosis_positive"
    )
    assert cohort.n_total_samples == 4
    assert cohort.n_evaluated_samples == 3
    assert cohort.n_missing_samples == 1
    # Image macro: (0.90 + 0.70 + 0.50) / 3 = 0.70
    assert cohort.image_macro_dice == pytest.approx(0.70, rel=1e-4)
    # Patient macro: (0.80 + 0.50) / 2 = 0.65
    assert cohort.patient_macro_dice == pytest.approx(0.65, rel=1e-4)
    # Mean bias (R1 - R2): ((10-9) + (20-22) + (5-7)) / 3 = (1 - 2 - 2) / 3 = -1.0
    assert cohort.mean_bias == pytest.approx(-1.0, rel=1e-3)


def test_pilot_manifest_and_pii_rejection(tmp_path: Path):
    cohort = PilotCohortManifest(study_id="PILOT_MANIFEST_STUDY", ethics_approval_reference="IRB_2026_09")

    # Valid de-identified case
    valid_case = PilotCaseManifest(
        pseudonymous_case_id="CASE_PILOT_001",
        slide_id="SLIDE_P001",
        tissue_type="kidney_biopsy_native",
        stain_type="massons_trichrome",
        scanner_manufacturer_model="Hamamatsu_NanoZoomer",
        native_mpp_x=0.25,
        native_mpp_y=0.25,
        pyramid_dimensions_hw=[(20000, 15000), (10000, 7500)],
        target_tissue_compartment="cortex",
        annotation_status="PENDING_RATERS",
        rater_1_pseudonym="PATH_A",
        rater_2_pseudonym="PATH_B",
        adjudicator_pseudonym="ADJ_1",
        ethics_approval_reference="IRB_2026_09",
        data_use_permission_reference="DUA_2026_01",
    )
    cohort.add_case(valid_case)
    assert len(cohort.cases) == 1

    # Verify PII detection raises error
    with pytest.raises(ValueError, match="PII/PHI violation detected"):
        PilotCaseManifest(
            pseudonymous_case_id="CASE_002_with_patient_name_JohnDoe",
            slide_id="SLIDE_002",
            tissue_type="kidney_biopsy",
            stain_type="massons_trichrome",
            scanner_manufacturer_model="Aperio",
            native_mpp_x=0.25,
            native_mpp_y=0.25,
            pyramid_dimensions_hw=[(1000, 1000)],
            target_tissue_compartment="cortex",
            annotation_status="PENDING_RATERS",
            rater_1_pseudonym="PATH_A",
            rater_2_pseudonym="PATH_B",
            adjudicator_pseudonym="ADJ_1",
            ethics_approval_reference="IRB_2026_09",
            data_use_permission_reference="DUA_2026_01",
        )

    # Export & import round-trip
    json_path = tmp_path / "manifest.json"
    cohort.export_to_json(json_path)
    loaded_manifest = PilotCohortManifest.import_from_json(json_path)
    assert loaded_manifest.study_id == "PILOT_MANIFEST_STUDY"
    assert len(loaded_manifest.cases) == 1
    assert loaded_manifest.cases[0].pseudonymous_case_id == "CASE_PILOT_001"


def test_validation_execution_record_and_ledger(tmp_path: Path):
    ledger = ValidationRecordLedger(tmp_path / "validation_ledger")

    rec = ValidationExecutionRecord(
        execution_id="EXEC_001",
        timestamp_utc="2026-11-19T10:00:00Z",
        software_version="2.0.0",
        git_commit_or_tree="git_commit_dummy_abc123",
        model_checkpoint_sha256="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        inference_threshold=0.5,
        preprocessing_config={"target_mpp": 4.1, "tile_size": 512},
        od_measurement_policy="standard_4_0",
        annotation_version="1.0",
        reference_mask_provenance="EXPERT_REFERENCE",
        measurement_denominator="eligible_tissue",
        evaluation_metrics={"dice": 0.915, "iou": 0.843, "mae": 1.2},
    )
    assert rec.record_hash != ""

    run_id = ledger.record_run(rec)
    assert run_id == "EXEC_001"

    # Verify ledger retrieval
    runs = ledger.list_runs()
    assert len(runs) == 1
    assert runs[0]["execution_id"] == "EXEC_001"
    assert runs[0]["model_checkpoint_sha256"].startswith("674b0045")


def test_pilot_dashboard_summary():
    cases = [
        {"inclusion_status": "INCLUDED", "annotation_status": "PENDING_RATERS"},
        {"inclusion_status": "INCLUDED", "annotation_status": "BOTH_RATERS_DONE"},
        {"inclusion_status": "INCLUDED", "annotation_status": "CONSENSUS_READY"},
        {"inclusion_status": "EXCLUDED", "exclusion_reason": "Subcapsular artefact exceeds 40%"},
        {"inclusion_status": "EXCLUDED", "exclusion_reason": "Severe cautery artefact"},
    ]
    dash = build_pilot_dashboard(cases, study_id="PILOT_KIDNEY_2026")
    assert dash.total_cases_received == 5
    assert dash.cases_passing_qc == 3
    assert dash.cases_awaiting_annotations == 1
    assert dash.cases_with_two_independent_annotations == 2
    assert dash.cases_adjudicated == 1
    assert dash.cases_eligible_for_ai_comparison == 1
    assert dash.cases_excluded == 2
    assert len(dash.exclusion_reasons) == 2

    md = dash.render_markdown()
    assert "Pathologist Pilot Operational Dashboard" in md
    assert "Subcapsular artefact" in md
    assert "Cases Eligible for AI vs. Expert Comparison" in md
