# RenalFibro-AI v2 — Initial Project Audit (`D:\patent\`)

**Audit Date:** 2026-11-19  
**Source Workspace:** `D:\patent\` (preserved untouched)  
**Isolated v2 Workspace:** `D:\patent\RenalFibro_AI_v2\`  
**Patent Status:** NOT FILED — Confidential internal audit.

---

## 1. Workspace Overview & Preservation Guarantee

The root workspace `D:\patent\` (~`31.4 GB` raw footprint across `28,982+` baseline files plus subsequent stages) contains the complete history of prior exploratory, confirmation, and audit phases (`stage0_audit`, `stage1*`, `stage2A_audit`, `stage2C_redesign`, `stage_G2`, `stage_FA`, `stage_PLAUS`, `stage_PCT`, `stage_PXY`, `stage_EXT`, `stage_NRM`, `stage_NRM2`, `stage_REFSCORE`, `stage_PNL`, `stage_SHOWCASE`, `stage_DEMO`, `stage_DISC`, `prototype`, `scratch`, `patent_prep`, `qc_collagen`, `housekeeping`, and `NRM2_KidneyFibro_AI`).

Per Section 3.1 of the Master Development Plan:
- All original checkpoints (`checkpoint_best.pt` SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`), datasets, validation thresholds (`PROTO_VALIDATE.py`), and historical audit outputs remain completely unchanged.
- All new engineering and research artifacts are developed strictly inside `D:\patent\RenalFibro_AI_v2\`.

---

## 2. Inventory of Previously Established Components

| Component | Location | Status | Reuse Assessment |
|---|---|---|---|
| **RENFAST Fibrosis Dataset** | `D:\patent\m2t49zf6xr-1.zip` | `300` unique pairs (`105/18/50` active + `127` test-family excluded + `250` duplicates); blank licence | **BLOCKED for commercial/patent training** until Mendeley/author licence resolved; internal reproducibility reference only. |
| **4-Stage U-Net Baseline** | `stage2A_audit\run_renfast_baseline.py` & `checkpoint_best.pt` | Frozen `7,760,097` params; RENFAST test Dice `0.9153` (`10` filename families) | **Reusable read-only** as baseline comparison model (Module C baseline) with strict off-scale/unvalidated disclaimers. |
| **Strict Prototype Validation** | `prototype\PROTO_VALIDATE.py` | Verified SHA-256 `0690093a...`; `14/14` `PROTO_TESTS.py` passing | **Reusable design pattern** (strict `RGB`, `µm/px` scale guard, tissue `>=20%`, 6-feature RGB OOD screen). Note: `PROTO_QUANTIFY.py` has a pre-existing line-369 text edit from `2026-11-18 14:51:38`. |
| **Scratch Visualization Mode** | `scratch\SCRATCH_VISUALIZE.py` | Isolated; `2/2` `SCRATCH_TESTS.py` passing; handles RGBA & missing `µm/px` with `ASSUMED — UNCALIBRATED` | **Reusable visualization safeguard pattern** ensuring uncalibrated overlays cannot be confused with validated results. |
| **RGB Quality Screening** | `stage2A_audit\PHASEC_ood_feature_stats.json` | Training-only 6-feature RGB stats (`|z| > 3` flags `UNUSUAL`); flagged `0/50` RENFAST test, `36/41` KPMP Visium | **Reusable as screening heuristic**, must be upgraded to stain-specific + blur/focus/exposure QC (Module A). |
| **KPMP Whole-Slide & Visium Data** | `data\`, `data_confirm\`, root `.svs`/`.tif` | `58` `.svs` (`34 TRI`, `16 PAS`, `6 HE`, `2 TOL`), `41` Visium libraries, `11` PAS `Seg_Masks_Features` | **Unusable as ground truth** (`0` expert fibrosis outlines; `Masson_Confirmed = No`; permissions unresolved). |
| **Image-to-Gene Prediction** | `stage1_expression`, `stage1d_confirm`, `stage_G2` | **FAILED** twice (`Stage 1d` delta `0.1013` CI `[-0.012, 0.219]`; `GENE2` Spearman `0.1154 < 0.30`) | **DISCARDED** — Must NOT predict gene expression from histology images. |
| **Within-Slide & Cohort Gene Association** | `stage_FA`, `stage_PLAUS`, `stage_SHOWCASE` | **PLAUS CONCERN** (`collagen_module` `0.1249` at 40th pct of housekeeping controls; cross-slide `p=1.0`) | **Historical evidence only** — Genuine matched molecular input kept strictly in experimental Module I. |
| **Empty Scaffold (`NRM2_KidneyFibro_AI`)** | `D:\patent\NRM2_KidneyFibro_AI\` | **BROKEN/EMPTY** (`52/52` `.py` files are `0` bytes; only `.pyc` & demo JSON/PNG exist) | **Do not reuse**; build clean verified source modules in `RenalFibro_AI_v2\`. |

---

## 3. Explicit List of Unresolved Issues & Discrepancies

1. **RENFAST Licence & Commercial/Patent Terms:** Mendeley licence field is blank; ZIP contains no licence file; `PHASEA_PERMISSION_RECORD.md` is blank.
2. **RENFAST Split Arithmetic (`300` vs. `105 + 18 + 50`):** Resolved arithmetically (`105 train + 18 val + 50 test + 127 test-family overlap exclusions = 300 unique pairs`, plus `250` byte-identical duplicate copies = `550` raw entries), but **not** resolved scientifically as patient-level generalization.
3. **Future-Dated Checkpoint Filenames (`20261122`, `20261123`):** Reconciled via filesystem timestamps (`2026-11-16T21:34` / `21:53`) and `PHASEC_run.py` line 38 (`TRAIN_SEEDS = (20261122, 20261123)`) as sequential PRNG seeds, not calendar dates.
4. **Filename-Family ≠ Patient Separation:** `10` RENFAST test families (`1004762`–`1004798`) are unverified filename prefixes, not confirmed patient or slide IDs.
5. **Missing Physical Pixel Calibration:** RENFAST (`m2t49zf6xr-1.zip`), user uploads, and `V13U21-399` fullres Visium TIFF lack `µm/px` headers (`4.1 µm/px` is an undocumented assumption).
6. **Unconfirmed KPMP Stain Protocol:** `34` local `_TRI_` `.svs` slides lack Masson's Trichrome confirmation (`Masson_Confirmed = No`); `41` Visium images span `hue 14–177` with unspecified stain protocol.
7. **Zero Expert Interstitial Fibrosis Ground Truth:** `0` completed reviews in `PHASEB_REVIEW_FORM.csv`, `0` returned masks in `PHASEB2_ANNOTATOR_PACKAGE`, and `0` downloaded KPMP descriptor workbook pathology scores.
8. **No Independent External Validation Dataset:** `Stage EXT` found `0` eligible public external kidney interstitial fibrosis datasets (`Zenodo 4299694` is glomeruli-only `HE/PAS` at `~10 µm/px`).
9. **Empty Python Dependencies / Missing Binaries for Optional Features:** `pypdf`, `PyMuPDF (fitz)`, `python-docx`, and external `tesseract` OCR binary are absent in the current Python `3.13.1` environment (addressed via pure-Python DOCX/PDF parsing where uncompressed/FlateDecode streams exist, plus explicit graceful refusal when OCR binary is missing).
