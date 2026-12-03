"""Stage 3F Adversarial Security, Blinding, and Ledger Tamper-Detection Test Suite.

Verifies:
1. Cross-rater data leakage prevention and role-based access control.
2. Premature adjudicator inspection prevention while raters are active.
3. Manifest PII/PHI pattern detection and unallowlisted free-text rejection.
4. Cryptographic ledger integrity: detection of in-place row edits, deletions, insertions,
   and row reordering.
5. Duplicate execution ID prevention and checkpoint hash mismatch rejection.
6. Statistical patient-macro vs image-macro independence (preventing multi-slide patient bias).
"""

from pathlib import Path
import json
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
from validation.execution_record import (
    GENESIS_HASH,
    ValidationExecutionRecord,
    ValidationRecordLedger,
)
from validation.inter_rater import (
    InterRaterComparisonResult,
    compare_inter_rater_annotations,
    summarize_cohort_inter_rater_agreement,
)


# =====================================================================
# 1. Cross-Rater Data Leakage & Workflow Security
# =====================================================================

def test_cross_rater_data_leakage_and_role_access():
    session = CaseAnnotationSession(
        case_id="CASE_SEC_001",
        slide_id="SLIDE_SEC_001",
        study_id="STUDY_SECURITY",
        blinding_mode=BlindingMode.DOUBLE_BLINDED,
    )

    pkg1 = SlideAnnotationPackage(
        study_id="STUDY_SECURITY",
        patient_id="PAT_001",
        slide_id="SLIDE_SEC_001",
        image_id="IMG_001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.25,
        slide_width_level0=1000,
        slide_height_level0=1000,
    )
    session.submit_rater_package(pkg1, rater_id="PATH_RATER_A", is_rater_1=True)

    # 1. Rater A can retrieve their own package
    assert session.get_package_for_user("PATH_RATER_A", role="rater") == pkg1

    # 2. Rater A cannot impersonate Rater B or retrieve Rater B's package
    with pytest.raises(PermissionError, match="not an authorized rater"):
        session.get_package_for_user("PATH_RATER_B", role="rater")

    # 3. Same individual cannot score both blinded arms
    with pytest.raises(PermissionError, match="One individual cannot score both blinded arms"):
        session.submit_rater_package(pkg1, rater_id="PATH_RATER_A", is_rater_1=False)

    # 4. Adjudicator CANNOT inspect packages while session is awaiting Rater 2
    with pytest.raises(PermissionError, match="Adjudicator cannot inspect incomplete blinded sessions"):
        session.get_package_for_user("ADJUDICATOR_SENIOR", role="adjudicator")

    # Submit Rater B
    pkg2 = SlideAnnotationPackage(
        study_id="STUDY_SECURITY",
        patient_id="PAT_001",
        slide_id="SLIDE_SEC_001",
        image_id="IMG_001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.25,
        slide_width_level0=1000,
        slide_height_level0=1000,
    )
    session.submit_rater_package(pkg2, rater_id="PATH_RATER_B", is_rater_1=False)
    assert session.workflow_state == WorkflowState.RATERS_COMPLETE

    # Now adjudicator CAN inspect
    adj_view = session.get_package_for_user("ADJUDICATOR_SENIOR", role="adjudicator")
    assert adj_view is not None

    # Record adjudication and consensus
    adj_record = AdjudicationRecord(
        adjudication_id="ADJ_001",
        case_id=session.case_id,
        slide_id=session.slide_id,
        adjudicator_id="ADJUDICATOR_SENIOR",
        adjudicated_timestamp="2026-11-19T10:30:00Z",
        discrepant_classes=[],
        rater_1_id="PATH_RATER_A",
        rater_2_id="PATH_RATER_B",
        resolution_method="consensus_accepted",
        clinical_rationale="Concordant annotations.",
    )
    session.record_adjudication(adj_record, consensus_package=pkg1)
    assert session.workflow_state == WorkflowState.CONSENSUS_REACHED

    # 5. Subsequent attempts to overwrite annotations in locked session MUST be rejected
    with pytest.raises(PermissionError, match="Cannot modify locked session"):
        session.submit_rater_package(pkg2, rater_id="PATH_RATER_A", is_rater_1=True)


# =====================================================================
# 2. Privacy, PII Rejection & Unallowlisted Free-Text Defense
# =====================================================================

def test_manifest_unallowlisted_metadata_rejection():
    # Attempting to add arbitrary free-text keys must be rejected
    with pytest.raises(ValueError, match="Unallowlisted metadata key 'arbitrary_clinical_notes'"):
        PilotCaseManifest(
            pseudonymous_case_id="CASE_001",
            slide_id="SLIDE_001",
            tissue_type="kidney_biopsy_native",
            stain_type="massons_trichrome",
            scanner_manufacturer_model="Hamamatsu",
            native_mpp_x=0.25,
            native_mpp_y=0.25,
            pyramid_dimensions_hw=[(1000, 1000)],
            target_tissue_compartment="cortex",
            annotation_status="PENDING_RATERS",
            rater_1_pseudonym="PATH_A",
            rater_2_pseudonym="PATH_B",
            adjudicator_pseudonym="ADJ_1",
            ethics_approval_reference="IRB_2026",
            data_use_permission_reference="DUA_2026",
            custom_metadata={"arbitrary_clinical_notes": "Patient was admitted with hypertension."},
        )


def test_manifest_pii_in_metadata_values_rejection():
    # PII in allowed key value (e.g. embedding a name or MRN) must be rejected
    with pytest.raises(ValueError, match="PII/PHI violation detected"):
        PilotCaseManifest(
            pseudonymous_case_id="CASE_001",
            slide_id="SLIDE_001",
            tissue_type="kidney_biopsy_native",
            stain_type="massons_trichrome",
            scanner_manufacturer_model="Hamamatsu",
            native_mpp_x=0.25,
            native_mpp_y=0.25,
            pyramid_dimensions_hw=[(1000, 1000)],
            target_tissue_compartment="cortex",
            annotation_status="PENDING_RATERS",
            rater_1_pseudonym="PATH_A",
            rater_2_pseudonym="PATH_B",
            adjudicator_pseudonym="ADJ_1",
            ethics_approval_reference="IRB_2026",
            data_use_permission_reference="DUA_2026",
            custom_metadata={"staining_batch_id": "BATCH_01_mrn_998231"},
        )


# =====================================================================
# 3. Cryptographic Ledger Tamper-Detection
# =====================================================================

def test_ledger_tamper_detection_on_modified_row(tmp_path: Path):
    ledger = ValidationRecordLedger(tmp_path / "ledger_tamper_test")

    # Record 3 sequential runs
    for i in range(3):
        rec = ValidationExecutionRecord(
            execution_id=f"RUN_{i:03d}",
            timestamp_utc=f"2026-11-19T10:0{i}:00Z",
            software_version="2.0.0",
            git_commit_or_tree="git_commit_abc",
            model_checkpoint_sha256="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
            inference_threshold=0.5,
            preprocessing_config={"target_mpp": 4.1},
            od_measurement_policy="standard_4_0",
            annotation_version="1.0",
            reference_mask_provenance="EXPERT_REFERENCE",
            measurement_denominator="eligible_tissue",
            evaluation_metrics={"dice": 0.90 + (i * 0.01)},
        )
        ledger.record_run(rec)

    # Clean ledger must verify with 0 errors
    valid, errors = ledger.verify_ledger_integrity()
    assert valid is True
    assert len(errors) == 0

    # ADVERSARIAL ATTACK 1: In-place edit of row 1 metrics
    lines = ledger.log_file.read_text(encoding="utf-8").splitlines()
    tampered_row = json.loads(lines[1])
    tampered_row["evaluation_metrics"]["dice"] = 0.9999  # Tamper with recorded Dice score
    lines[1] = json.dumps(tampered_row, sort_keys=True)
    ledger.log_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Ledger verification must FAIL and pinpoint exact row
    valid, errors = ledger.verify_ledger_integrity()
    assert valid is False
    assert any("Record tampering detected" in e and "RUN_001" in e for e in errors)


def test_ledger_tamper_detection_on_deleted_row(tmp_path: Path):
    ledger = ValidationRecordLedger(tmp_path / "ledger_delete_test")
    for i in range(3):
        rec = ValidationExecutionRecord(
            execution_id=f"RUN_{i:03d}",
            timestamp_utc=f"2026-11-19T10:0{i}:00Z",
            software_version="2.0.0",
            git_commit_or_tree="git_commit_abc",
            model_checkpoint_sha256="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
            inference_threshold=0.5,
            preprocessing_config={"target_mpp": 4.1},
            od_measurement_policy="standard_4_0",
            annotation_version="1.0",
            reference_mask_provenance="EXPERT_REFERENCE",
            measurement_denominator="eligible_tissue",
            evaluation_metrics={"dice": 0.90 + (i * 0.01)},
        )
        ledger.record_run(rec)

    # ADVERSARIAL ATTACK 2: Delete row 1 (middle row)
    lines = ledger.log_file.read_text(encoding="utf-8").splitlines()
    del lines[1]  # Delete middle record
    ledger.log_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Ledger verification must FAIL due to broken hash chain
    valid, errors = ledger.verify_ledger_integrity()
    assert valid is False
    assert any("Hash chain broken" in e for e in errors)


def test_ledger_tamper_detection_on_reordered_rows(tmp_path: Path):
    ledger = ValidationRecordLedger(tmp_path / "ledger_reorder_test")
    for i in range(3):
        rec = ValidationExecutionRecord(
            execution_id=f"RUN_{i:03d}",
            timestamp_utc=f"2026-11-19T10:0{i}:00Z",
            software_version="2.0.0",
            git_commit_or_tree="git_commit_abc",
            model_checkpoint_sha256="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
            inference_threshold=0.5,
            preprocessing_config={"target_mpp": 4.1},
            od_measurement_policy="standard_4_0",
            annotation_version="1.0",
            reference_mask_provenance="EXPERT_REFERENCE",
            measurement_denominator="eligible_tissue",
            evaluation_metrics={"dice": 0.90 + (i * 0.01)},
        )
        ledger.record_run(rec)

    # ADVERSARIAL ATTACK 3: Swap row 1 and row 2
    lines = ledger.log_file.read_text(encoding="utf-8").splitlines()
    lines[1], lines[2] = lines[2], lines[1]
    ledger.log_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    valid, errors = ledger.verify_ledger_integrity()
    assert valid is False
    assert any("Hash chain broken" in e for e in errors)


def test_ledger_rejects_duplicate_run_id_and_checkpoint_mismatch(tmp_path: Path):
    ledger = ValidationRecordLedger(tmp_path / "ledger_duplicate_test")
    rec1 = ValidationExecutionRecord(
        execution_id="RUN_DUP_001",
        timestamp_utc="2026-11-19T10:00:00Z",
        software_version="2.0.0",
        git_commit_or_tree="git_commit_abc",
        model_checkpoint_sha256="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        inference_threshold=0.5,
        preprocessing_config={},
        od_measurement_policy="standard_4_0",
        annotation_version="1.0",
        reference_mask_provenance="EXPERT_REFERENCE",
        measurement_denominator="eligible_tissue",
        evaluation_metrics={"dice": 0.91},
    )
    ledger.record_run(rec1)

    # Attempting to record same execution_id must raise ValueError
    with pytest.raises(ValueError, match="Duplicate execution_id 'RUN_DUP_001' rejected"):
        ledger.record_run(rec1)

    # Checkpoint mismatch rejection
    rec_bad_ck = ValidationExecutionRecord(
        execution_id="RUN_BAD_CK",
        timestamp_utc="2026-11-19T10:01:00Z",
        software_version="2.0.0",
        git_commit_or_tree="git_commit_abc",
        model_checkpoint_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        inference_threshold=0.5,
        preprocessing_config={},
        od_measurement_policy="standard_4_0",
        annotation_version="1.0",
        reference_mask_provenance="EXPERT_REFERENCE",
        measurement_denominator="eligible_tissue",
        evaluation_metrics={"dice": 0.91},
    )
    with pytest.raises(ValueError, match="Checkpoint hash mismatch"):
        ledger.record_run(
            rec_bad_ck,
            enforce_checkpoint_hash="674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        )


# =====================================================================
# 4. Statistical Patient Independence vs Multi-Slide Clustering
# =====================================================================

def test_patient_macro_prevents_multi_slide_patient_bias():
    # Patient 1 has 5 slides, all with high agreement (Dice 0.90)
    # Patient 2 has 1 slide with low agreement (Dice 0.50)
    # Total slides: 6.
    # Naive image-macro: (5 * 0.90 + 1 * 0.50) / 6 = 5.0 / 6 = 0.8333
    # True patient-macro: (0.90 + 0.50) / 2 = 0.7000
    results = []
    for s in range(5):
        results.append(
            InterRaterComparisonResult(
                class_name="fibrosis_positive",
                available=True,
                status="EVALUATED",
                rater_1_id="PATH_A",
                rater_2_id="PATH_B",
                patient_id="PAT_OVER_REPRESENTED_1",
                slide_id=f"SLIDE_1_{s}",
                dice=0.90,
                iou=0.818,
                rater_1_area_fraction=10.0,
                rater_2_area_fraction=10.0,
            )
        )
    results.append(
        InterRaterComparisonResult(
            class_name="fibrosis_positive",
            available=True,
            status="EVALUATED",
            rater_1_id="PATH_A",
            rater_2_id="PATH_B",
            patient_id="PAT_SINGLE_SLIDE_2",
            slide_id="SLIDE_2_0",
            dice=0.50,
            iou=0.333,
            rater_1_area_fraction=5.0,
            rater_2_area_fraction=7.0,
        )
    )

    cohort = summarize_cohort_inter_rater_agreement(results, class_name="fibrosis_positive")
    assert cohort.n_evaluated_samples == 6
    assert cohort.n_unique_patients == 2

    # Image macro is heavily biased toward Patient 1 (0.8333)
    assert cohort.image_macro_dice == pytest.approx(5.0 / 6.0, rel=1e-4)
    # Patient macro preserves true independent patient statistics (0.7000)
    assert cohort.patient_macro_dice == pytest.approx(0.70, rel=1e-4)
    assert cohort.bland_altman_bias_ci_lower is not None
    assert cohort.bland_altman_bias_ci_upper is not None
