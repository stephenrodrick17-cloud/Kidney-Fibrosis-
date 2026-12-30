# Stage 5A — Preflight, Baseline Verification & Defect Reproduction

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Preflight Timestamp (UTC):** `2026-11-19T09:07:01Z`  
**Audit Baseline Read:**
- `CODEBASE_DISCOVERY_AUDIT/12_FINAL_CODEBASE_DISCOVERY_REPORT.md`
- `CODEBASE_DISCOVERY_AUDIT/09_THREE_FEATURE_GAP_ANALYSIS.md`
- `CODEBASE_DISCOVERY_AUDIT/04_PHYSICAL_CALIBRATION_READINESS.md`
- `CODEBASE_DISCOVERY_AUDIT/03_EXISTING_MODEL_CHECKPOINT_AUDIT.md`
- `CODEBASE_DISCOVERY_AUDIT/08_TEST_AND_VALIDATION_AUDIT.md`

---

## 1. Git Baseline & Timestamped Backup

| Field | Verified Value |
| :--- | :--- |
| **Git Repository Root** | `D:\patent` |
| **Git Branch** | `main` |
| **Baseline Commit SHA** | `d8300e92511fcc1f627d82bc0795e543b3b66eab` |
| **Pre-Stage-5A Dirty/Untracked State** | `M prototype/PROTO_QUANTIFY.py`; untracked `RenalFibro_AI_v2/`, `scratch/`, `NRM2_KidneyFibro_AI/`, and historical Stage 2–4 audit directories |
| **Source-Code Backup Archive** | `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\scratch\RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip` |
| **Files Archived** | `68` source, config, and test files (`140,804` bytes) |
| **Backup Archive SHA-256** | `7fc0a9caf1d61a6e3462d7fb1f40e602edb7579a423b370720dedc0bee64363f` |

---

## 2. Pre-Implementation SHA-256 Hashes (Frozen Checkpoints & Baseline Scripts)

All frozen weights, OOD reference statistics, and legacy prototype verification scripts were hashed before any code edits:

| Artifact Path | Size (Bytes) | Pre-Change SHA-256 |
| :--- | ---: | :--- |
| `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` | 31,058,489 | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` |
| `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` | 31,059,865 | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` |
| `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` | 31,059,865 | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` |
| `D:\patent\stage1d_freeze\frozen_model_state.pt` | 1,057,739 | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` |
| `D:\patent\stage1_expression\model_cache\checkpoints\resnet50-11ad3fa6.pth` | 102,540,417 | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` |
| `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json` | 586 | `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` |
| `D:\patent\prototype\PROTO_VALIDATE.py` | 10,809 | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` |
| `D:\patent\prototype\PROTO_TESTS.py` | 18,935 | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` |

---

## 3. Reconciliation of Stage 5 Audit Defect Count ("9 Bugs" vs. 11 Confirmed Code Defects)

The Stage 5 final discovery report (`12_FINAL_CODEBASE_DISCOVERY_REPORT.md`) summarized engineering defects into **9 numbered headline items**, whereas granular inspection across source files surfaced **11 distinct, independently reproducible code defects** plus **5 non-bug architecture/documentation gaps** (deferred to Stage 5B/5C):

| Stage 5 Report Bullet | Mapped Stage 5A Defect ID(s) | Reconciliation Note |
| :--- | :--- | :--- |
| Bullet 1 — `exporter.py` missing `ValueProvenance` | `BUG-01` | 1-to-1 |
| Bullet 2 — Tiled `SCRATCH_VISUALIZATION` drops measurements | `BUG-02` | 1-to-1 |
| Bullet 3 — Tiled WSI RAM materialization & large-WSI false `REFUSED` | `BUG-03`, `BUG-04` | Split into 2 distinct defects: `list(iter_wsi_tile_records(...))` RAM loading (`BUG-03`) and `fib_prob_canvas=None` causing false `ReliabilityTier.REFUSED` (`BUG-04`) |
| Bullet 4 — Duplicate QC definition & missing `.scn`/`.bif` config/UI | `BUG-05`, `BUG-06` | Split into 2 distinct defects: shadowed duplicate `evaluate_quality_control` in `qc_engine.py` (`BUG-05`) and missing `.scn`/`.bif` entries in YAML/UI (`BUG-06`) |
| Bullet 5 — Compartment medullary tubule/vessel conflation | `BUG-07` | 1-to-1 |
| Bullet 6 — `wsi_format.py` `MULTIPOLYGON` import crash | `BUG-08` | 1-to-1 |
| Bullet 7 — `io.py` rasterizer ignores `CoordinateSpace` | `BUG-09` | 1-to-1 |
| Bullet 8 — `coordinates.py` missing `Optional` import | `BUG-10` | 1-to-1 |
| Bullet 9 — Statistical & low-severity parity issues | `BUG-11` (+ 5 deferred non-bug items) | `BUG-11` covers tie-unaware double-`argsort` Spearman and `ddof=1` vs `ddof=0` Lin's CCC mismatch in `validation/comparison.py`; the 5 remaining items (missing `MEDULLA`/`CAPSULE` enum classes, `workflow.py` in-memory store, `TIMP1` molecular panel extension, ledger external anchoring caveat, real multi-scanner slide coverage) are non-bug Stage 5B/5C feature or data gaps. |

---

## 4. Pre-Fix Reproduction Evidence (All 11 Defects Confirmed)

Executed via isolated preflight verification script (`stage5a_preflight.py`, persisted in `stage5a_preflight_repro.json`) **before any source modifications**:

| Defect ID | File & Pre-Fix Location | Pre-Fix Reproduction Result |
| :--- | :--- | :--- |
| **BUG-01** | `src/reporting/exporter.py:355` | **REPRODUCED:** `export_analysis_outputs(..., payload={"measurements": None, ...})` raised `NameError: name 'ValueProvenance' is not defined`. |
| **BUG-02** | `src/application/pipeline.py:296` | **REPRODUCED:** Running `_run_wsi_tiled_branch` on an uncalibrated pyramidal TIFF with `allow_scratch_mode=True` yielded `mode=SCRATCH_VISUALIZATION` with `measurements=None` (inconsistent with preview mode). |
| **BUG-03** | `src/application/pipeline.py:139` | **REPRODUCED:** Verified source line `tiles: list[WsiTile] = list(iter_wsi_tile_records(...))` eagerly loaded every decoded RGB tile into a single Python `list` in RAM. |
| **BUG-04** | `src/application/pipeline.py:189, 319` | **REPRODUCED:** Running tiled WSI with `max_canvas_pixels` smaller than level area produced `measurements_present=True`, `mode=EXPLORATORY`, yet `reliability.tier='REFUSED'` with reason `["No fibrosis probability map was produced."]`. |
| **BUG-05** | `src/quality_control/qc_engine.py:84, 273` | **REPRODUCED:** AST inspection confirmed two top-level definitions of `def evaluate_quality_control` (line 84 shadowed by line 273). |
| **BUG-06** | `config/quality_control.yaml`, `src/application/streamlit_app.py` | **REPRODUCED:** `.scn` and `.bif` were absent from `allowed_extensions` in `quality_control.yaml` and absent from Streamlit `file_uploader` type list despite being listed in `loader.py` `WSI_EXTS`. |
| **BUG-07** | `src/tissue_segmentation/compartments.py:128` | **REPRODUCED:** A synthetic compartment map placing `tubules` inside an isolated `medulla` region resulted in `medullary_tubule_pixel_in_eligible_cortex=True`. |
| **BUG-08** | `src/annotation/wsi_format.py:128` | **REPRODUCED:** Importing a `MULTIPOLYGON` WSI annotation raised `TypeError: float() argument must be a string or a real number, not 'list'`. |
| **BUG-09** | `src/annotation/io.py:250` | **REPRODUCED:** Rasterizing a `CoordinateSpace.TILE` polygon with `tile_origin_xy=(200, 200)` painted pixel `(25, 25)` (`True`) instead of Level-0 `(225, 225)` (`False`). |
| **BUG-10** | `src/annotation/coordinates.py:44` | **REPRODUCED:** `typing.get_type_hints(tile_to_slide_level0)` raised `NameError: name 'Optional' is not defined`. |
| **BUG-11** | `src/validation/comparison.py:255, 323` | **REPRODUCED:** On tied arrays `[1, 2, 2, 4]` vs `[1, 2, 3, 4]`, double-`argsort` Spearman returned `1.0` instead of true tie-adjusted `0.948683`; Lin's CCC used `ddof=1` (`0.9811`) vs `measurement/engine.py` `ddof=0` (`0.981087`). |
