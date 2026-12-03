# RenalFibro-AI — Data Permission and Licence Register

**Project Directory:** `D:\patent\`  
**Date:** 2026-11-18  
**Patent Status:** NOT FILED — Internal audit only.  
**Rule:** Publicly downloadable or `open` catalog access is **NOT** treated as permission for model redistribution, commercial productization, or patent filing embodiments.

---

## 1. Dataset and Model Asset Permissions

| Asset / Dataset | Source / Identifier | Observed Licence / Terms Text | Commercial / Patent Reuse Status | Local Evidence / Audit Reference | Required Action to Resolve |
|---|---|---|---|---|---|
| **RENFAST Fibrosis & Vessel Dataset** | Mendeley Data DOI `10.17632/m2t49zf6xr.1`, v1 (`m2t49zf6xr-1.zip`, SHA-256 `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`) | **Blank licence field** on Mendeley record; **no licence/README file** inside archive. `PHASEA_PERMISSION_RECORD.md` is blank. | **UNRESOLVED / BLOCKED** for commercial, patent, or redistribution use. | `stage2A_audit/PHASEA_LICENCE_REGISTER.md`, `PHASEA_PERMISSION_RECORD.md` | Obtain and record exact verbatim licence or signed permission from the RENFAST authors explicitly addressing derivative models and commercial/patent use. |
| **Frozen RENFAST U-Net Checkpoints (`3` files)** | `checkpoint_best.pt` (`674b0045...`), `PHASEC_UNET_seed_20261122_checkpoint.pt` (`df33949e...`), `PHASEC_UNET_seed_20261123_checkpoint.pt` (`0b54a0d6...`) | Derived solely from RENFAST dataset; no separate weight licence established. | **UNRESOLVED / BLOCKED** (inherits RENFAST permission status). | `PHASEA_LICENCE_REGISTER.md`, `PHASEC_LICENCE_REGISTER.md`, `PROTO_LICENCE_NOTE.md` | Cannot be commercialized, redistributed, or included in patent claims until RENFAST derivative rights are resolved or replaced by cleanly licensed training data. |
| **KPMP Local Pathology WSIs (`58` `.svs` files)** | KPMP Kidney Tissue Atlas (`34` `_TRI_`, `16` `_PAS_`, `6` `_HE_`, `2` `_TOL_`) | `atlas_repository_filelist-20261105.csv` lists `Access=open`; catalog does **not** quote explicit per-file commercial/patent reuse terms. | **UNRESOLVED** (internal exploratory check only; commercial/patent terms unverified). | `PHASEB_LICENCE_REGISTER.md`, `REFSCORE_REPORT.md`, `NRM2_STAGE2_COMPREHENSIVE_DATASET_PATHOLOGY_AUDIT.md` | Inspect official KPMP Data Use Agreement / Atlas CC BY / commercial & patent-filing terms and obtain explicit legal clearance. |
| **KPMP Local Visium & Segmentation Packages (`41` Visium, `11` PAS Seg)** | KPMP (`data\`, `data_confirm\`) | Stage 1d (`24` files): `16` files link to DOI collections stating `CC BY 4.0`; **`8` files lack DOI**; Stage 1 (`28` participants): `Access=open`, per-file licence unverified. | **UNRESOLVED** for commercial/patent and full cohort claims (`8` Stage 1d files lack DOI; Stage FA terms unresolved). | `STAGE1D_REPORT.md`, `FA_LICENCE_NOTE.md`, `DATASET_AUDIT.md` | Verify per-package DOI and KPMP Data Use Terms for all `40` participants before any downstream use beyond internal exploration. |
| **KPMP `16410\` / `16420\` / `working\` & Multimodal TIFFs** | KPMP (`Sample95`, `25-0277`, `27-10217`, `29-10016`, `29-10408`, incomplete `.crdownload`) | Incomplete downloads (`16420\`) and unverified per-package terms; `16410`/`16420` classified `UNKNOWN`. | **UNRESOLVED / UNKNOWN** | `housekeeping/HOUSEKEEPING_REPORT.md` | Do not use for modeling or validation; verify provenance or purge per approved housekeeping plan. |
| **GEO `GSE333529` Lupus Nephritis Visium** | NCBI GEO (`GSE333529_RAW.tar`, SHA-256 `41cd3def...`) | Public GEO deposit used for technical spatial mapping demo only; commercial/patent terms not audited. | **UNRESOLVED** (not audited for commercial/patent reuse). | `stage2A_audit/GSE333529_SPATIAL_DEMO.md` | Not usable for fibrosis validation (`0` fibrosis masks). |
| **External Public Candidates Reviewed in Stage EXT** | Zenodo `4299694` (`CC BY 4.0`), Dryad `r2280gbbz` (`CC0`), `patologiivest/InterstitialFibrosis` (`CC BY-NC-SA 4.0`), Kaggle (`MIT` / `Unknown`) | Audited in `EXT_DATASET_REGISTER.md`; `CC BY-NC-SA 4.0` explicitly restricts non-commercial use; Kaggle licences unverified. | **0 ELIGIBLE** (either non-commercial, unknown licence, or wrong labels/modality). | `stage_EXT/EXT_DATASET_REGISTER.md` | Do not download; seek properly licensed human interstitial fibrosis datasets or institutional hospital cohorts. |
| **External Proxy Code/Models Reviewed in Stage PXY** | `SarderLab/Multi-Compartment-Segmentation`, `vkola-lab/ajpa2021` (`MIT`) | `SarderLab`: no licence found, requires DSA login/upload; `vkola-lab`: `MIT` code, no public weights. | **BLOCKED / UNAVAILABLE** | `stage_PXY/PXY_REPORT.md` | Not usable as external baselines. |
| **User-Uploaded Scratch Microscopy Images (`3` JPEGs)** | Session uploads (`.user_uploaded\media_*.jpg`) | User-provided for interactive inspection; original publication/copyright source unknown. | **SCRATCH VISUALIZATION ONLY** | `scratch/SCRATCH_uploaded_*_METADATA.json` | Do not incorporate into training/validation datasets without verified origin and permission. |

---

## 2. Software & Runtime Dependencies (Redistribution / Commercial Audit Note)

| Software Component | Installed Version | Observed Licence Metadata | Redistribution / Commercial Caution |
|---|---|---|---|
| Python | `3.13.1` | PSF-2.0 | Runtime only. |
| PyTorch / torchvision | `2.7.1+cu118` / `0.22.1+cu118` | BSD-3-Clause | Permitted; check CUDA toolkit redistribution terms if shipping binaries. |
| NumPy / SciPy / Matplotlib | `2.2.6` / `1.18.1` / `3.10.8` | BSD / PSF-compatible | Permitted with attribution. |
| Pillow | `11.1.0` (venv `12.1.1`) | MIT-CMU | Permitted with attribution. |
| **OpenSlide (`openslide-python` & `openslide-bin`)** | `1.4.7` / `4.0.1.2` | **`LGPL-2.1-only`** (+ bundled `GPL-2.0-only` / `BSD` / `MIT` / `Zlib`) | **Copyleft review required** (`LGPL-2.1` / `GPL-2.0` components) before bundling or distributing commercial software. |
| GIMP (referenced in Phase B2) | External tool | `GPL-3.0` | Annotation tool only; not bundled. |
