# RenalFibro-AI V4 — Stage 2.1.2 Full Regression Test Summary

**Status**: REGRESSION TESTING COMPLETE  
**Suites Executed**: 26 (26 PASSED, 0 FAILED)  
**Total Individual Tests**: 154  
- **Passed**: 154  
- **Failed**: 0  
- **Skipped**: 0  
- **Errors**: 0  
**Environment**: Python 3.13.1, Windows OS  
**Date**: November 2026  

---

## 1. Test Suite Results Overview

| Suite Name | Target Path | Total | Passed | Failed | Skipped | Duration | Status |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `stage2_1_2_independent_audit` | `V4_Independent_Research/tests/test_stage2_1_2_independent_audit.py` | 7 | 7 | 0 | 0 | 10.35s | **PASS** |
| `v4_forensic_reconciliation` | `V4_Independent_Research/tests/test_stage2_1_forensic_reconciliation.py` | 11 | 11 | 0 | 0 | 24.19s | **PASS** |
| `v4_anatomy_consistency` | `V4_Independent_Research/tests/test_anatomy_consistency_and_interstitium.py` | 3 | 3 | 0 | 0 | 7.14s | **PASS** |
| `v4_anatomy_contracts` | `V4_Independent_Research/tests/test_anatomy_contracts_and_modules.py` | 4 | 4 | 0 | 0 | 6.80s | **PASS** |
| `v4_anatomy_geometry` | `V4_Independent_Research/tests/test_anatomy_geometry_and_calibration.py` | 4 | 4 | 0 | 0 | 7.51s | **PASS** |
| `v4_anatomy_registry` | `V4_Independent_Research/tests/test_anatomy_model_registry.py` | 3 | 3 | 0 | 0 | 8.00s | **PASS** |
| `v4_preserves_v3` | `V4_Independent_Research/tests/test_v4_regression_preserves_v3.py` | 2 | 2 | 0 | 0 | 9.04s | **PASS** |
| `v3_legacy_parity` | `tests/regression/test_legacy_parity_and_baseline_immutability.py` | 1 | 1 | 0 | 0 | 19.09s | **PASS** |
| `v3_wsi_calibration` | `tests/regression/test_wsi_calibration.py` | 6 | 6 | 0 | 0 | 45.19s | **PASS** |
| `v3_collagen_od` | `tests/unit/test_collagen_od_consistency.py` | 1 | 1 | 0 | 0 | 7.63s | **PASS** |
| `v3_compartments` | `tests/unit/test_compartments_collagen_measurements.py` | 7 | 7 | 0 | 0 | 18.84s | **PASS** |
| `v3_dataset_registry` | `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | 3 | 3 | 0 | 0 | 19.85s | **PASS** |
| `v3_expert_validation` | `tests/unit/test_expert_validation_metrics.py` | 5 | 5 | 0 | 0 | 7.10s | **PASS** |
| `v3_ingestion_qc` | `tests/unit/test_ingestion_qc_and_tiling.py` | 11 | 11 | 0 | 0 | 9.57s | **PASS** |
| `v3_pathologist_annotations` | `tests/unit/test_pathologist_annotation_io.py` | 3 | 3 | 0 | 0 | 7.62s | **PASS** |
| `v3_stage3d_coordinates` | `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | 7 | 7 | 0 | 0 | 7.74s | **PASS** |
| `v3_stage3e_pilot` | `tests/unit/test_stage3e_pilot_workflow_and_reliability.py` | 8 | 8 | 0 | 0 | 7.61s | **PASS** |
| `v3_stage3f_adversarial` | `tests/unit/test_stage3f_adversarial_security.py` | 8 | 8 | 0 | 0 | 7.74s | **PASS** |
| `v3_stage4a_output_consistency` | `tests/unit/test_stage4a_output_consistency.py` | 6 | 6 | 0 | 0 | 24.59s | **PASS** |
| `v3_stage5a_stabilisation` | `tests/unit/test_stage5a_stabilisation_and_calibration.py` | 26 | 26 | 0 | 0 | 23.54s | **PASS** |
| `v3_stage_v3f0_corrections` | `tests/unit/test_stage_v3f0_audit_corrections.py` | 3 | 3 | 0 | 0 | 20.73s | **PASS** |
| `v3_v3f1_1_reconciliation` | `tests/unit/test_v3f1_1_forensic_reconciliation.py` | 5 | 5 | 0 | 0 | 7.83s | **PASS** |
| `v3_v3f1_evaluation` | `tests/unit/test_v3f1_evaluation_workflow.py` | 6 | 6 | 0 | 0 | 7.40s | **PASS** |
| `v3_integrated_platform` | `tests/unit/test_v3_integrated_platform.py` | 10 | 10 | 0 | 0 | 89.45s | **PASS** |
| `v3_integration_pipeline` | `tests/integration/test_pipeline_and_exports.py` | 3 | 3 | 0 | 0 | 29.67s | **PASS** |
| `v3_integration_wsi_benchmark` | `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | 1 | 1 | 0 | 0 | 13.65s | **PASS** |

---

## 2. Regression Interpretation & Safety
- **V4 Subsystem Integrity**: All V4 anatomy, geometry, consistency, and Stage 2.1 / 2.1.2 verification suites pass completely.
- **V3 Frozen Release Preservation**: V3 regression tests confirm that V4 development operates without altering or breaking frozen V3 behaviors or checkpoint weights.
- **Log Archival**: Raw stdout/stderr terminal output for every suite is preserved under `V4_STAGE2_1_2_FULL_TEST_LOGS/`.
