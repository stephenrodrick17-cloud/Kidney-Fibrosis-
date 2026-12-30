# RENALFIBRO-AI V3-F1.3 — PRE-RESTORATION SNAPSHOT MANIFEST

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Document ID:** `V3F1_3_PRE_RESTORATION_SNAPSHOT.md`  
**Execution Timestamp:** `2026-11-20T05:49:51Z` (`11:19:51+05:30`)  
**Operating System:** Windows (PowerShell / Python 3.13.1 / PyTorch 2.7.1+cu118)  
**Operation Scope:** Pre-Restoration Baseline Audit prior to controlled extraction and file recovery.

---

## 1. PRE-RESTORATION ENVIRONMENT & GIT REPOSITORY STATE

- **Repository Root:** `D:\patent\RenalFibro_AI_v2`
- **Active Git Branch:** `main`
- **Latest Commit Hash:** `d8300e92511fcc1f627d82bc0795e543b3b66eab`
- **Working Tree Cleanliness:** Clean working directory for existing tracked code; untracked audit documents from previous forensic stages preserved without modification.
- **Python Environment:** `C:\Users\asus\python.exe` (Python 3.13.1, pytest 9.0.2, pluggy 1.6.0).

---

## 2. PRE-RESTORATION TARGET FILE AUDIT (`test_stage4a_output_consistency.py`)

Prior to restoration, the state of the target unit test file was forensically confirmed:

| Attribute | Recorded State at Baseline (`2026-11-20T05:49:51Z`) |
| :--- | :--- |
| **Path** | `D:\patent\RenalFibro_AI_v2\tests\unit\test_stage4a_output_consistency.py` |
| **Byte Size** | **`0` bytes** (Truncated on disk) |
| **Modification Timestamp** | `2026-11-20T03:57:26.031025Z` (`09:27:26+05:30`) |
| **SHA-256 Checksum** | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (Standard empty-file hash) |
| **Preservation Copy** | Preserved bit-for-bit at `releases\V3F1_3\phaseA_snapshot\test_stage4a_output_consistency.py.pre_restoration_20261120T054951Z.bak` |

---

## 3. PRE-RESTORATION BACKUP ARCHIVE VERIFICATION

The local Stage 5A preflight backup archive was audited before opening:

| Archive Attribute | Verified Value |
| :--- | :--- |
| **Archive File** | `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\scratch\RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip` |
| **File Size** | `137,344` bytes |
| **Archive Integrity** | `zipfile.testzip()` returned `None` (Zero corrupted archive entries) |
| **Total Archived Entries** | 68 files |
| **Archive SHA-256** | `7fc0a9caf1d61a6e3462d7fb1f40e602edb7579a423b370720dedc0bee64363f` |
| **Target Member Inside ZIP** | `RenalFibro_AI_v2/tests/unit/test_stage4a_output_consistency.py` |
| **Target Member Size in ZIP**| `10,465` bytes (CRC32: `cf547e60`) |

---

## 4. PRE-RESTORATION TEST INVENTORY (19 FILES IN `tests/`)

Prior to restoration, pytest collected **`114` items** from 18 files (`test_stage4a_output_consistency.py` yielded 0):

| Test Module Path | Pre-Restoration Byte Size | Items Collected | Status |
| :--- | ---: | ---: | :--- |
| `tests/integration/test_pipeline_and_exports.py` | 5,888 | 3 | Functional |
| `tests/integration/test_synthetic_wsi_annotation_benchmark.py` | 5,595 | 1 | Functional |
| `tests/regression/test_legacy_parity_and_baseline_immutability.py` | 3,185 | 1 | Functional |
| `tests/regression/test_wsi_calibration.py` | 5,431 | 6 | Functional |
| `tests/unit/test_collagen_od_consistency.py` | 2,746 | 1 | Functional |
| `tests/unit/test_compartments_collagen_measurements.py` | 13,382 | 7 | Functional |
| `tests/unit/test_dataset_registry_reports_uncertainty_molecular.py` | 7,651 | 3 | Functional |
| `tests/unit/test_expert_validation_metrics.py` | 6,868 | 5 | Functional |
| `tests/unit/test_ingestion_qc_and_tiling.py` | 7,725 | 11 | Functional |
| `tests/unit/test_pathologist_annotation_io.py` | 5,754 | 3 | Functional |
| `tests/unit/test_stage3d_edge_cases_and_coordinates.py` | 9,926 | 7 | Functional |
| `tests/unit/test_stage3e_pilot_workflow_and_reliability.py` | 10,637 | 8 | Functional |
| `tests/unit/test_stage3f_adversarial_security.py` | 10,958 | 8 | Functional |
| **`tests/unit/test_stage4a_output_consistency.py`** | **0** | **0** | **TRUNCATED TO 0 BYTES** |
| `tests/unit/test_stage5a_stabilisation_and_calibration.py` | 25,699 | 26 | Functional |
| `tests/unit/test_stage_v3f0_audit_corrections.py` | 6,436 | 3 | Functional |
| `tests/unit/test_v3_integrated_platform.py` | 17,998 | 10 | Functional |
| `tests/unit/test_v3f1_evaluation_workflow.py` | 13,101 | 6 | Functional |
| `tests/unit/test_v3f1_1_forensic_reconciliation.py` | 9,737 | 5 | Functional |
| **TOTALS (Pre-Restoration)** | **158,917** | **114** | **18 active, 1 empty** |

---

## 5. PRE-RESTORATION FROZEN ASSET INTEGRITY AUDIT

All 12 frozen model weights, baseline scripts, and metadata archives were confirmed bit-for-bit identical to historical Phase C / V3-F1.2 signatures before proceeding:
- `checkpoint_best.pt`: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (`VERIFIED_ENGINEERING`)
- `PHASEC_UNET_seed_20261122_checkpoint.pt`: `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` (`VERIFIED_ENGINEERING`)
- `PHASEC_UNET_seed_20261123_checkpoint.pt`: `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` (`VERIFIED_ENGINEERING`)
- Full manifest preserved in `V3F1_3_FROZEN_ASSET_INTEGRITY.csv`.
