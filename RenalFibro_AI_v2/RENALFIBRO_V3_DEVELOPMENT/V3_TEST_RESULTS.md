# RenalFibro-AI v3 — Comprehensive Software Verification & Test Results

**Execution Date (UTC):** `2026-11-19`  
**Environment:** `C:\Users\asus\python.exe` (Python `3.13.1`, pytest `9.0.2`, PyTorch `2.7.1+cu118`, MONAI `1.5.2`, Scanpy `1.12.4`, AnnData `0.13.4`)  
**Scope Notice:** All new Stage 5A and V3 test fixtures are **SYNTHETIC SOFTWARE TESTS ONLY** and do **not** constitute biological or clinical validation.

---

## 1. Exact Test Suite Execution Matrix

| Test Suite | Command Executed | Attempted | Passed | Failed | Skipped | Runtime | Overlap Note |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **New Stage V3 Platform Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_v3_integrated_platform.py -v` | 10 | **10** | 0 | 0 | 39.54 s | Included inside full `tests/` run below |
| **Stage 5A Stabilisation & Calibration Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\unit\test_stage5a_stabilisation_and_calibration.py -v` | 26 | **26** | 0 | 0 | 12.21 s | Included inside full `tests/` run below |
| **Full `RenalFibro_AI_v2/tests/` Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests\ -q` | 106 | **106** | 0 | 0 | 70.93 s | Contains all 70 pre-5A (incl. 6 WSI calibration) + 26 Stage 5A + 10 V3 tests |
| **Legacy Prototype Suite** | `C:\Users\asus\python.exe D:\patent\prototype\PROTO_TESTS.py` | 14 | **14** | 0 | 0 | 9.80 s | Independent (`D:\patent\prototype\`) |
| **Scratch Visualization Suite** | `C:\Users\asus\python.exe D:\patent\scratch\SCRATCH_TESTS.py` | 2 | **2** | 0 | 0 | 2.43 s | Independent (`D:\patent\scratch\`) |
| **Streamlit v3 Compile Check** | `v3_post_verify.py` (`py_compile` on `streamlit_app.py`) | 1 | **1** | 0 | 0 | <1 s | Syntax & import check |

### Exact Deduplicated Accounting
- **Unique Automated Software Tests Executed:** `106 + 14 + 2 = 122` unique tests (**`122 / 122 PASSED`**, `0` failed, `0` skipped).
- **Overlapping Re-Executions:** `36` (`10` V3 + `26` Stage 5A run both standalone and inside `tests/`).
- **Warnings Observed (Non-Blocking):** `scipy.io.mmread` future deprecation warning (`spmatrix` → `sparray` in SciPy 1.20) in `src/molecular_integration/ingestion.py:310`; `requests` `urllib3`/`chardet` environment warning during `monai` import.

---

## 2. Stage V3 New Test Cases (`10 / 10 PASSED`)

1. `test_v3a_database_15_tables_and_hash_chain_tamper_detection` — **PASSED**
2. `test_v3a_pii_guard_and_explicit_sample_pairing_guard` — **PASSED**
3. `test_v3a_extended_compartment_and_structural_measurements` — **PASSED**
4. `test_v3b_hierarchical_taxonomy_and_overlapping_rasterization` — **PASSED**
5. `test_v3b_adjudicator_dual_package_blinding_and_tiled_unavailable` — **PASSED**
6. `test_v3b_compartment_trainer_gates_architectures_and_synthetic_smoke` — **PASSED**
7. `test_v3c_bulk_mapping_normalization_batch_and_bh_fdr_de` — **PASSED**
8. `test_v3c_visium_h5_mtx_and_h5ad_loaders_plus_spatial_mapping` — **PASSED**
9. `test_v3c_patient_level_association_spatial_blocks_and_disabled_multimodal` — **PASSED**
10. `test_v3d_all_four_independent_modes_and_synchronized_exports` — **PASSED**

---

## 3. Frozen Checkpoint & Baseline Script SHA-256 Verification (`8 / 8 MATCH`)

All 8 protected artifacts matched bit-for-bit before and after Stages V3-A through V3-D (`all_frozen_hashes_match = true` in `v3_post_verify.json`):
- `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (**MATCH**)
- `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt`: `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` (**MATCH**)
- `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt`: `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` (**MATCH**)
- `D:\patent\stage1d_freeze\frozen_model_state.pt`: `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` (**MATCH**)
- `D:\patent\stage1_expression\model_cache\checkpoints\resnet50-11ad3fa6.pth`: `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` (**MATCH**)
- `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json`: `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` (**MATCH**)
- `D:\patent\prototype\PROTO_VALIDATE.py`: `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` (**MATCH**)
- `D:\patent\prototype\PROTO_TESTS.py`: `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` (**MATCH**)
