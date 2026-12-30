# RenalFibro-AI v2 — Stage 3B Data Permission & Provenance Audit

**Project Scope:** `D:\patent\RenalFibro_AI_v2\` (evaluating all workspace and candidate datasets under `D:\patent\`)  
**Audit Date:** 2026-11-19  
**Audit Mode:** Strictly read-only inspection. Zero models trained, fine-tuned, modified, or uploaded; zero checkpoints or dataset files altered.

---

## Executive Legal & Governance Verdict

1. **Zero Existing Datasets Qualify as `CLEARED` for Commercial or Patent-Related Model Training:** Across every local and externally evaluated human/animal biopsy dataset (`DS01`–`DS14`), **0 datasets** currently combine verified written commercial/patent-filing permission with legally archived licence documentation.
2. **Public/Open Access $\neq$ Commercial or Patent Reuse:** Neither KPMP `Access=open` repository flags nor public Mendeley/GEO downloadability automatically authorizes commercial software training, weight redistribution, or patent-filing disclosure without checking binding per-file licences, institutional DUAs, and attribution/ethics obligations.
3. **Critical Documentation Conflict Identified on RENFAST (`DS01`/`DS02`):** Live Mendeley metadata lookup (`10.17632/m2t49zf6xr`) displays a **`CC BY 4.0`** badge, **conflicting directly** with four local audit artifacts showing no archived licence inside `m2t49zf6xr-1.zip`, blank local permission registers, and an unarchived statement in `PREREG_RENFAST_BASELINE.md` claiming restricted owner permission (*"do not redistribute source images or masks"*). Under Stage 3B audit rules, undocumented or conflicted permission remains **`PERMISSION_REQUIRED`**.
4. **Confidentiality / Pre-Filing Guard:** Because patent protection has not been filed, uploading project code, weights, or confidential images to external platforms requiring account upload (e.g., DSA / Digital Slide Archive workflows in `stage_PXY`) or using non-commercial foundation models (`Phikon-v2`) is strictly blocked.

---

## Stage 3B Permission Classification Taxonomy

| Classification | Operational Meaning in RenalFibro-AI v2 |
|---|---|
| **`CLEARED`** | Verified licence text archived locally (or original self-generated project code/synthetic fixtures), covering the specific intended use with attribution/copyleft obligations documented. |
| **`RESTRICTED`** | Usable only under narrow constraints (e.g., non-commercial academic code study only, non-redistributable, or excluded from specific commercial/patent embodiments). |
| **`PERMISSION_REQUIRED`** | Dataset source is known, but commercial reuse, patent prototype use, derivative model weight rights, or DUA/written owner terms lack archived legal verification locally. |
| **`UNKNOWN`** | Incomplete files, unverified third-party provenance, absent licence terms in repository/archive, or unevaluated legal status. |
| **`PROHIBITED`** | Explicitly incompatible licence for commercial/patent embodiments (e.g., `Phikon-v2` non-commercial licence) or controlled-access participant data lacking signed DUA/IRB approval. |

---

## Per-Dataset Permission Audit (`DS01`–`DS15`)

### `DS01` — RENFAST Fibrosis Dataset (`FIBROSIS_TRAIN` / `FIBROSIS_TEST`)
- **Official Source & DOI:** Mendeley Data DOI `10.17632/m2t49zf6xr` (version 1; local archive `D:\patent\m2t49zf6xr-1.zip`, SHA-256 `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`, extracted mirror `working\m2t49zf6xr-1\`).
- **Dataset Owner / Institution:** Massimo Salvi, Alessandro Mogetta, Kristen M. Meiburger, Alessandro Gambella, Luca Molinaro, Antonella Barreca, Mauro Papotti, and Filippo Molinari (Politecnico di Torino & AOU Città della Salute e della Scienza / University of Turin; *Electronics* 2020).
- **Exact Licence / DUA Record:** **Conflicted / Locally Unarchived.** Live Mendeley metadata lookup reports `Creative Commons Attribution 4.0 International (CC BY 4.0)`. However, (i) `m2t49zf6xr-1.zip` contains **0** licence, terms, or README files across `2,350` archive entries; (ii) `stage2A_audit\PHASEA_LICENCE_REGISTER.md` (recorded `2026-11-13` / `2026-11-16`) noted the Mendeley licence field was **blank**; (iii) `PHASEA_PERMISSION_RECORD.md` and `patent_prep\PATENT_PERMISSIONS_REGISTER.md` line 19 remain **blank**; and (iv) `PREREG_RENFAST_BASELINE.md` line 9 records an unarchived assertion of owner permission prohibiting source image/mask redistribution (inconsistent with bare `CC BY 4.0`).
- **Commercial Research Permitted?** Unconfirmed locally (would be permitted under verified `CC BY 4.0` with Salvi et al. attribution, but contradicted by unarchived non-redistribution wording and blank local permission files).
- **Patent-Related Prototype Permitted?** **Not cleared locally** until exact written owner terms or verified DOI `CC BY 4.0` snapshot is archived and reviewed by patent counsel.
- **Redistribution / Derivative Model Training Restricted?** Local `PREREG_RENFAST_BASELINE.md` explicitly prohibits redistributing source images/masks; `PROTO_LICENCE_NOTE.md` treats derivative checkpoint redistribution (`checkpoint_best.pt`) as **UNRESOLVED**.
- **Additional Institutional Approval / DUA Required?** Yes: either archive written owner permission verbatim into `PATENT_PERMISSIONS_REGISTER.md` / `PHASEA_PERMISSION_RECORD.md`, or obtain legal sign-off verifying the Mendeley `CC BY 4.0` notice and publication terms.
- **Evidence Supporting Conclusion:** Live ZIP member inspection (`2,350` entries, `[]` `.txt/.md/lic/readme` files), `DATASET_AUDIT.md`, `PREREG_RENFAST_BASELINE.md`, `PROTO_LICENCE_NOTE.md`, `PATENT_PERMISSIONS_REGISTER.md`, and web metadata search on `10.17632/m2t49zf6xr`.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS02` — RENFAST Vessel Dataset (`VESSEL_TRAIN` / `VESSEL_TEST`)
- **Official Source & DOI:** Inside Mendeley Data DOI `10.17632/m2t49zf6xr` v1 (`D:\patent\m2t49zf6xr-1.zip`, `VESSEL_TRAIN/*` and `VESSEL_TEST/*`).
- **Dataset Owner / Institution:** Salvi et al., Politecnico di Torino / University of Turin.
- **Exact Licence / DUA Record:** Same conflicting/unarchived Mendeley state as `DS01` (live `CC BY 4.0` vs. zero licence files inside archive + blank local permission registers), plus explicit project-level exclusion in `PREREG_RENFAST_BASELINE.md` line 10 (*"Do not use the vessel task"*).
- **Commercial Research / Patent Prototype Permitted?** **No / Unverified.**
- **Redistribution / Derivative Training Restricted?** Blocked both by unresolved local licence archiving and preregistration exclusion (PAS vessel task only).
- **Additional Approval / DUA Required?** Same legal archiving as `DS01`.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS03` — KPMP Local Trichrome WSIs (`_TRI_`, 34 `.svs` Files / Phase B & B2 Crops)
- **Official Source & DOI / Accession:** Kidney Precision Medicine Project (KPMP) Tissue Atlas (`atlas.kpmp.org`), files under `D:\patent\data\*\wsi\` (`33` `.svs`) and `D:\patent\97fe61fb-..._S-2209-009414_TRI_1of2.svs` (`1` `.svs`); catalogued in `atlas_repository_filelist-20261105.csv`. Derived unsubmitted annotation crops in `stage2A_audit\PHASEB_*` (`40` ROIs) and `PHASEB2_ANNOTATOR_PACKAGE` (`20` tiles).
- **Dataset Owner / Institution:** KPMP Consortium (NIDDK-funded multi-site clinical & tissue interrogation network).
- **Exact Licence / DUA Record:** Local catalog rows carry `Access = open`, and `PHASEB_slide_audit.csv` explicitly records `reuse_terms_in_catalog = 'not stated'`. Live inspection of `140` local KPMP files matched in `atlas_repository_filelist-20261105.csv` shows **100/140 files carry empty `DOIs`** (only `40` matched files carry `10.48698/16dd-vj20` or `10.48698/3z31-8924`). External search confirms KPMP Atlas published open datasets typically specify `CC BY 4.0` with consortium attribution while raw clinical/pathology data fall under KPMP Data Use Policy / DUA rules; **no KPMP DUA or per-slide `CC BY 4.0` attestation is archived locally.**
- **Commercial Research / Patent Prototype Permitted?** **Not cleared locally** without verifying per-file DOI/CC-BY applicability or executing KPMP commercial DUA / Ancillary Study approval.
- **Redistribution / Derivative Model Training Restricted?** External annotator transfer or derivative weight release is unverified; `PHASEB2_KEY_DO_NOT_SHARE.csv` strictly isolates blinding keys.
- **Additional Institutional Approval / DUA Required?** Yes — KPMP DUA / Data Access Committee confirmation for commercial/patent development and third-party pathologist annotation export.
- **Evidence Supporting Conclusion:** `atlas_repository_filelist-20261105.csv` (`140` matched `open`, `100` missing DOIs), `PHASEB_slide_audit.csv`, `DATASET_AUDIT.md`, `PATENT_PERMISSIONS_REGISTER.md` line 9 (`[ ]`), `NRM2_pathology_label_audit_v4.md` §4.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS04` — KPMP Local PAS WSIs & `Seg_Masks_Features` Packages (`16` `.svs`, `12` Unique ZIPs)
- **Official Source & DOI / Accession:** KPMP Tissue Atlas (`atlas.kpmp.org`), `2` `.svs` in `data\*\wsi\`, `3` in root `D:\patent\`, `11` `.svs` extracted inside `Seg_Masks_Features` folders across `8` participants (`12` unique packages; `13` `.zip` files on disk counting root duplicate `d15c3e5a..._S-2305-006550_Seg_Masks_Features.zip`).
- **Dataset Owner / Institution:** KPMP Consortium (including Sarder Lab / University of Florida–Indiana University KPMP Tissue Interrogation Site pathomics pipeline).
- **Exact Licence / DUA Record:** Marked `Access = open` in `atlas_repository_filelist-20261105.csv`; packaged `README.md` (`v1`/`v2`) documents OME-TIFF layers and Excel features **without any licence or reuse text**; per-file commercial/patent DUA is unarchived.
- **Commercial / Patent / Redistribution / Derivative Status:** Same KPMP open-access ambiguity (`PERMISSION_REQUIRED`). Cannot establish commercial training rights or patent-disclosure rights without verified DOI `CC BY 4.0` mapping or executed KPMP DUA.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS05` — KPMP Local H&E (`6` `.svs`) & Toluidine Blue (`2` `.svs`) WSIs
- **Official Source & DOI / Accession:** KPMP Tissue Atlas (`2` `_HE_` + `2` `_TOL_` under `data\`; `4` `_HE_` in root `D:\patent\`).
- **Dataset Owner / Institution:** KPMP Consortium.
- **Exact Licence / DUA Record:** `Access = open` in catalog snapshot; zero locally archived commercial/patent licence or DUA text.
- **Commercial / Patent / Derivative Status:** **Unverified**; also scientifically incompatible with Masson's Trichrome U-Net & Ruifrok OD collagen methods.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS06` — KPMP Local Visium Spatial Transcriptomics — Stage 1 Core Cohort (`28` Participants, `29` Libraries, `25,104` Spots)
- **Official Source & DOI / Accession:** KPMP Tissue Atlas (`data\*\visium\`), `29` Space Ranger `outs` / expression packages.
- **Dataset Owner / Institution:** KPMP Consortium (Spatial Transcriptomics TIS).
- **Exact Licence / DUA Record:** `Access = open` catalog label without archived DUA or verified per-file commercial terms across all `28` participants.
- **Commercial / Patent / Derivative Status:** Unverified commercial/patent clearance; downstream `stage1d_freeze\frozen_model_state.pt` weights trained on these spots inherit the unverified permission status.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS07` — KPMP Local Visium Spatial Transcriptomics — Stage 1d Confirmation Cohort (`12` Participants, `9,631` Spots)
- **Official Source & DOI / Accession:** KPMP Tissue Atlas under `D:\patent\data_confirm\` (`24` ZIP/tar archives); paired with `DS06` in `stage_FA` (`40` participants / `41` libraries / `34,735` spots).
- **Dataset Owner / Institution:** KPMP Consortium.
- **Exact Licence / DUA Record:** Mixed catalog metadata: `16/24` files carry KPMP `CC BY 4.0` DOIs (`10.48698/16dd-vj20`, `10.48698/3z31-8924`), whereas **`8/24` files lack DOIs** in `atlas_repository_filelist-20261105.csv` (verified in `STAGE1D_REPORT.md` and `stage3b_inspect4` matching check).
- **Commercial / Patent / Derivative Status:** Even though DOI-tagged `16/24` subset aligns with KPMP `CC BY 4.0` attribution terms, the `8/24` files lacking DOIs prevent wholesale commercial or patent clearance.
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`**

---

### `DS08` — KPMP Local Multimodal, IMC, CODEX & Incomplete Folders (`16410\`, `16420\`, `working\Analyses_and_QC\`, Root TIFFs)
- **Official Source & Accession:** Uncurated/partial local KPMP downloads:
  - `16410\` (`2.714 GB`, `9` files): Imaging Mass Cytometry `Sample95` collection (`Sample95.svs`, OME-TIFFs, `cortex/medulla` CSVs), CODEX `25-0277` (`CDX_25-0277_DAPIcomposite.tif`, `CDX_HE_25-0277_Section4.tif`), Multiome & snRNA metadata XLSX, expression zips.
  - `16420\` (`1.478 GB`, `3` files): `9faad2eb-..._single-nuc_expression_matrix.zip` + **2 incomplete `.crdownload` browser temp files** (`Unconfirmed 688468.crdownload`, `Unconfirmed 888167.crdownload`).
  - Root TIFFs & `working\1d27486e-..._Analyses_and_QC\`: `40fc37d9..._AF_SHG...tif`, `73adc9da..._IF...tif`, `bb6b6335..._Keyence...tif`, IU/OSU `Analyses_and_QC` (`SUM_25-0286_6_AF_SHG`, `MAX_25-0286_6_IF`, `25-0286_6_16ch_AF_102425.lif`).
- **Dataset Owner / Institution:** KPMP Consortium / IU-OSU TIS.
- **Exact Licence / DUA Record:** No licence text archived; `HOUSEKEEPING_REPORT.md` §Phase A explicitly flags `16410` and `16420` as **`UNKNOWN`** provenance/completeness.
- **Commercial / Patent / Derivative Status:** **Unusable / Incomplete.**
- **Stage 3B Classification:** **`UNKNOWN`**

---

### `DS09` — KPMP Remote Catalog (`atlas_repository_filelist-20261105.csv`: `5,908` Open / `4,092` Controlled; `1,315` Open TRI + `KPMP TIV Descriptor Scores 10.12.2026.xlsx`)
- **Official Source & Accession:** KPMP Atlas remote API/portal (`atlas_repository_filelist-20261105.csv` `10,000`-row capped snapshot; target workbook `06f24766-..._KPMP TIV Descriptor Scores 10.12.2026.xlsx` attempted in `stage_NRM2`, aborted before retrieval due to TLS/browser interruption).
- **Dataset Owner / Institution:** KPMP Consortium.
- **Exact Licence / DUA Record:** Split across two statutory tiers:
  - **`4,092` `controlled` rows** (raw sequence / clinical / participant-level phenotype files): strictly controlled-access, requiring formal KPMP DUA & institutional sign-off (`Access = controlled`; accessing without DUA or bypassing controls is **`PROHIBITED`**).
  - **`5,908` `open` rows** (incl. `1,315` `TRI` WSI records from `666` participants / `22` Healthy Reference `TRI` from `21` participants, plus `426` descriptor workbook participant IDs): `Access = open` only, per-file `DOIs` largely absent in the snapshot, commercial/patent/redistribution terms **NOT VERIFIED** (`NRM2_pathology_label_audit_v4.md` §4).
- **Stage 3B Classification:** **`PERMISSION_REQUIRED`** *(with **`PROHIBITED`** without executed DUA for all `4,092` controlled-access records)*

---

### `DS10` — External Spatial GEO Dataset `GSE333529`
- **Official Source & Accession:** NCBI GEO Accession `GSE333529` (local archives `GSE333529_RAW (1).tar` and `stage2A_audit\external_datasets\GSE333529\GSE333529_RAW.tar`, `80,558,080` B, SHA-256 `41cd3def3408b043fe0918708ce9df5850bc3115d1578bb88c21c4e67b3bacb6`; derived `P1_input.slidescape_export.tiff`, `P1–P4` Visium `H&E` PNGs).
- **Dataset Owner / Institution:** Submitting academic authors of the UV skin-kidney neutrophil axis study (associated accessions `GSE333688`, `GSE333689` on NCBI GEO).
- **Exact Licence / DUA Record:** No licence file exists inside the `.tar` archive or GEO summary in `stage2A_audit\GSE333529_SPATIAL_DEMO.md`. Public NIH/GEO deposit does not by itself grant commercial product or patent exploitation rights from third-party submitters.
- **Commercial / Patent / Redistribution / Derivative Status:** **Unverified (`UNKNOWN`)**; also not human clinical fibrosis Trichrome histology.
- **Stage 3B Classification:** **`UNKNOWN`**

---

### `DS11` — Stage EXT Six External Public Kidney Candidates (`stage_EXT\EXT_DATASET_REGISTER.md`)
- **Official Sources Identified:** (1) `Zenodo 4299694`, (2) `Dryad r2280gbbz`, (3) `patologiivest/InterstitialFibrosis`, (4) `Kaggle FTU`, (5) `Kaggle HuBMAP`, (6) `Kaggle kairabnextlevel`.
- **Local Download Status:** **0 files downloaded**; evaluated remotely and filtered out as **`0` eligible** in `EXT_DATASET_REGISTER.md`.
- **Exact Licence / DUA Record:** Per-dataset terms were not archived locally as executable agreements for RenalFibro-AI commercial/patent reuse; several Kaggle/community/repository entries lack verified patient-level biopsy metadata or compatible Masson's trichrome fibrosis masks.
- **Stage 3B Classification:** **`UNKNOWN`** *(unevaluated legal clearance locally; rejected scientifically prior to download)*

---

### `DS12` — Stage PXY Proxy Literature Repositories (`stage_PXY\PXY_REPORT.md`)
- **Official Sources Identified:**
  1. `SarderLab/Multi-Compartment-Segmentation` — No repository licence located; workflow depends on Digital Slide Archive (DSA) login and remote data upload. Uploading unpublished patent-sensitive images/code is **`PROHIBITED`** under pre-filing confidentiality rules. Classification: **`UNKNOWN`** *(DSA upload **`PROHIBITED`**)*.
  2. `vkola-lab/ajpa2021` — MIT-licensed software repository, **contains zero public checkpoint weights and zero training/test biopsy datasets**. Classification: **`RESTRICTED`** *(code inspection only; no dataset or weights)*.
- **Stage 3B Classification:** **`UNKNOWN`** (`SarderLab`) / **`RESTRICTED`** (`vkola-lab/ajpa2021` code-only)

---

### `DS13` — Model Checkpoints, Foundation Encoders & Architecture Packages
| Asset | Source / Hash | Licence / Legal Provenance | Commercial / Patent / Derivative Status | Stage 3B Classification |
|---|---|---|---|---|
| **Phikon-v2** (`PREREG_2C.md`, `STAGE2_SUMMARY.md`) | Owkin (never downloaded; `0` weights on disk) | **Owkin Non-Commercial Licence** (`D-006` blocker) | Explicitly non-commercial; `PATENT_PERMISSIONS_REGISTER.md` requires written Owkin authorization or **strict exclusion from all patent embodiments**. | **`PROHIBITED`** *(for commercial / patent use without written licence)* |
| **Frozen RENFAST U-Net (`checkpoint_best.pt`)** | `stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (SHA-256 `674b0045...`; trained `2026-11-16`) | Trained directly on `DS01` (`105` train / `18` val) | Inherits `DS01`'s unresolved local licence conflict; `PROTO_LICENCE_NOTE.md` blocks distribution until RENFAST terms are archived. | **`PERMISSION_REQUIRED`** |
| **Phase C U-Net Ensemble (`PHASEC_UNET_seed_20261122.pt`, `20261123.pt`)** | `stage2A_audit\PHASEC_UNET_seed_20261122/23_checkpoint.pt` (SHA-256 `df33949e...`, `0b54a0d6...`; trained `2026-11-16`) | Trained on identical `DS01` split (`105` / `18`) | Same `DS01` derived-weights legal ambiguity as `checkpoint_best.pt`. | **`PERMISSION_REQUIRED`** |
| **Stage 1d Frozen MLP (`frozen_model_state.pt`)** | `stage1d_freeze\frozen_model_state.pt` (SHA-256 `c96568c1...`; trained `2026-11-13`) | Trained on KPMP Stage 1 Visium (`DS06`) + torchvision `resnet50-11ad3fa6.pth` | Inherits KPMP `DS06` DUA ambiguity; also biologically non-valid (`0.115` Spearman `FAIL`). | **`PERMISSION_REQUIRED`** |
| **`torchvision` DeepLabV3-ResNet50 implementation** | `torchvision 0.22.1+cu118` (`PHASEC_CMP`: `BLOCKED_BEFORE_TRAINING`, `0` weights) | **BSD-3-Clause** (architecture code only) | Permissive commercial/patent code reuse with BSD notice preservation; no weights trained. | **`CLEARED`** *(code only; no trained checkpoint)* |

---

### `DS14` — User-Uploaded Uncalibrated Scratch Images (`media_*.jpg`, `image.png`)
- **Files:** Chat-uploaded `media_1795009868866_85efcaf6.jpg`, `media_1795010161765_654f179b.jpg`, `media_1795010395407_fe0354d3.jpg`, and test input `image.png` (`scratch\SCRATCH_*_METADATA.json`).
- **Licence / Consent / Origin:** Third-party figure screenshots / web JPEG/PNG images lacking original patient consent, IRB provenance, or copyright clearance.
- **Stage 3B Classification:** **`UNKNOWN`**

---

### `DS15` — Internal Project Synthetic Verification Fixtures
- **Files:** `RenalFibro_AI_v2\outputs\smoke_calibrated_trichrome\synthetic_trichrome_4_1um.tif`, `smoke_scratch_uncalibrated`, and in-memory test fixtures generated in `RenalFibro_AI_v2\tests\WSI_CALIBRATION_TESTS.py`.
- **Owner / Licence:** Authored directly inside the `RenalFibro_AI_v2` codebase; contains zero external patient data.
- **Stage 3B Classification:** **`CLEARED`** *(software QA fixtures only — strictly non-clinical)*

---

## Software Dependency Licence Compliance Note (Commercial Build Readiness)
- **OpenSlide (`libopenslide-1.dll`, `slidescape-0.50`)**: `DATA_PERMISSION_REGISTER.md` records `LGPL-2.1-only` with bundled **`GPL-2.0-only`** binaries (`stage2A_audit\external_tools\slidescape-0.50*\`). Any commercial redistribution of bundled `slidescape` or statically linked OpenSlide components triggers GPL/LGPL obligations and requires legal packaging review.
- **GIMP** (mentioned as an optional offline annotation tool in `PHASEB2_LICENCE_REGISTER.md`, not bundled): **`GPL-3.0`**; do not bundle into proprietary commercial installers.
- **Core Python Scientific Stack (`Python`, `NumPy`, `SciPy`, `Pillow`, `PyTorch`, `Streamlit`, `h5py`)**: PSF-2.0 / BSD / MIT-CMU / Apache-2.0 for listed packages, except `h5py` licence metadata unrecorded locally (`PROTO_LICENCE_NOTE.md`) and CUDA runtime redistribution terms unaudited (`PATENT_PERMISSIONS_REGISTER.md`). Full SBOM legal review is required before commercial distribution.

---

## Verified Model & Experiment Provenance Summary (Audit Requirement 5)

Live read-only verification executed on `2026-11-19` confirmed:
1. **Cryptographic Integrity Verified Bit-for-Bit:**
   - `m2t49zf6xr-1.zip` (`518,896,940` B, `mtime 2026-11-05T10:36:59`): SHA-256 `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`.
   - `checkpoint_best.pt` (`31,058,489` B, `mtime 2026-11-16T01:18:23`): SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (`seed=20261116`, `best_epoch=78`, `val_dice=0.9428534372573901`, `threshold=0.5`).
   - `PHASEC_UNET_seed_20261122_checkpoint.pt` (`31,059,865` B, `mtime 2026-11-16T21:34:14`): SHA-256 `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` (`seed=20261122`, `best_epoch=63`, `val_dice=0.9349001193646606`).
   - `PHASEC_UNET_seed_20261123_checkpoint.pt` (`31,059,865` B, `mtime 2026-11-16T21:53:12`): SHA-256 `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` (`seed=20261123`, `best_epoch=79`, `val_dice=0.9376785108409749`).
   - `stage1d_freeze\frozen_model_state.pt` (`1,057,739` B, `mtime 2026-11-13T10:32:22`): SHA-256 `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53`.
   - `GSE333529_RAW.tar` & root copy `GSE333529_RAW (1).tar` (`80,558,080` B): identical SHA-256 `41cd3def3408b043fe0918708ce9df5850bc3115d1578bb88c21c4e67b3bacb6`.
2. **Future-Dated Filenames Explained (Zero Backdating/Tampering):** `PHASEC_UNET_seed_20261122_*` and `20261123_*` embed 8-digit integer PRNG seeds (`PHASEC_run.py` line 38; bootstrap seed `20261125` at line 40). True filesystem timestamps are `2026-11-16` (`0` workspace files have `mtime > audit time`).
3. **Full Metric Reproducibility Confirmed Live (Read-Only):** Executing the frozen Phase A/C U-Net ensemble live from saved `.pt` checkpoints against the `50` official `PHASEA_final_split_manifest.csv` test patches (`13,107,200` pixels) reproduced **`0.9153306335833998`** frozen U-Net image-macro Dice, **`0.824923731160496`** `B-R >= 2` family-macro Dice, and **`0.04663174521178007`** ensemble Brier score (`0.0` numerical discrepancy). Note that `prototype\PROTO_QUANTIFY.py` differs from its frozen Phase 1 hash (`a1390e8c...` $\rightarrow$ `0b1f03f3...`) due to a pre-existing `2026-11-18 14:51:38` edit (`34/35` other tracked prototype files match).
