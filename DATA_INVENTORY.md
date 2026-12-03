# RenalFibro-AI — Stage 1 Finalized Data Inventory

**Project Directory:** `D:\patent\`  
**Project Name:** RenalFibro-AI  
**Inventory Date:** 2026-11-18  
**Patent Status:** NOT FILED — Internal read-only inventory. Publicly downloadable access is NOT treated as commercial or patent reuse permission.  
**Core Stain Rule:** **Do NOT classify KPMP `TRI` or Visium images as confirmed Masson's Trichrome without explicit protocol evidence.**

---

## 1. TASK 1 — RENFAST Provenance & Split Arithmetic Reconciliation

- **Dataset Source:** Mendeley Data record `m2t49zf6xr`, **Version 1**, DOI: `10.17632/m2t49zf6xr.1`.
- **Local Archive:** `D:\patent\m2t49zf6xr-1.zip` (`518,896,940` bytes; uncompressed member total `520,111,286` bytes; extracted copy in `working\m2t49zf6xr-1\`).
- **Verified Archive SHA-256:** `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`.
- **Dataset Licence & Commercial Reuse:** **UNRESOLVED.** The Mendeley Data licence field is blank; `m2t49zf6xr-1.zip` contains `0` licence or README files; `D:\patent\stage2A_audit\PHASEA_PERMISSION_RECORD.md` remains blank. Commercial/patent reuse is **not established**.
- **Complete Archive File Count (`2,350` files across `2,364` ZIP entries):**
  - `FIBROSIS_TRAIN/IMAGES`: `500` `.png` files (`512 × 512` RGB)
  - `FIBROSIS_TRAIN/MANUAL_FIBROSIS`: `500` `.tif` / `.tif 1` files (`512 × 512`, binary `{0, 255}`)
  - `FIBROSIS_TRAIN/MANUAL_TISSUE`: `500` `.tif` / `.tif 1` files
  - `FIBROSIS_TEST/IMAGES`: `50` `.png` files (`512 × 512` RGB)
  - `FIBROSIS_TEST/MANUAL_FIBROSIS`: `50` `.tif` files (`512 × 512`, binary `{0, 255}`)
  - `FIBROSIS_TEST/MANUAL_TISSUE`: `50` `.tif` files
  - `VESSEL_TRAIN/IMAGES`: `300` files; `VESSEL_TRAIN/MANUAL`: `300` files
  - `VESSEL_TEST/IMAGES`: `50` files; `VESSEL_TEST/MANUAL`: `50` files
- **Patient / Slide Identity Status:** Filename-family prefixes (e.g., `1004762` through `1004798`) are **NOT verified patient or slide identifiers** (`PHASEA_RESULTS.md`). Physical pixel spacing (`µm/px`) is **NOT AVAILABLE**.
- **Exact Arithmetic Reconciliation (`550` raw → `300` unique → `173` active split):**

| Category / Assignment (`renfast_pair_manifest.csv`) | Pair Count | Filename Families | Explanation |
|---|---:|---:|---|
| Raw `FIBROSIS_TRAIN` entries | `500` | `17` | Contains `250` colliding duplicate copies suffixed with ` 1` (e.g., `1004786_5.tif 1`). |
| `duplicate_copy` (excluded in deduplication) | `-250` | `17` | Byte-identical duplicate image+mask copies within `FIBROSIS_TRAIN`. |
| **Unique `FIBROSIS_TRAIN` pairs** | **`250`** | `17` | Deduplicated training folder pool. |
| **Unique `FIBROSIS_TEST` pairs (`official_test`)** | **`50`** | **`10`** | `1004762, 1004764, 1004766, 1004768, 1004774, 1004780, 1004784, 1004788, 1004790, 1004798` (`0` duplicates). |
| **Total unique fibrosis image-mask pairs** | **`300`** | `17` | `250` unique train + `50` unique test. |
| `excluded_shared_with_test_family` | **`-127`** | **`10`** | Unique `FIBROSIS_TRAIN` pairs sharing a filename-family prefix with the `10` official test families; excluded by `run_renfast_baseline.py` to prevent family leakage. |
| `training` (active split) | **`105`** | **`6`** | `1004772, 1004776, 1004778, 1004786, 1004792, 1004794` (`foreground_fraction` `0.2028–0.6314`). |
| `validation` (active split) | **`18`** | **`1`** | `1004770` (`~20%` of the `7` eligible train-only families). |
| `official_test` (active split) | **`50`** | **`10`** | Held-out test split (`25.24%–59%+` foreground fibrosis). |
| **Total active split (`105 + 18 + 50`)** | **`173`** | **`17`** | **`173` active + `127` family-overlap excluded = `300` unique pairs (`+ 250` duplicates = `550` raw).** |

---

## 2. TASK 2 — Model Checkpoint Provenance & Future-Dated Filename Reconciliation

Direct inspection of filesystem `ctime`/`mtime`, `run_metadata.json`, `PHASEC_UNET_seed_*_metadata.json`, `PHASEC_run.py`, and internal PyTorch checkpoint dictionaries:

| Checkpoint File | Filesystem `ctime` / `mtime` | Internal `seed` | Best Epoch / Val Dice | SHA-256 | Provenance & Reconciliation |
|---|---|---:|---|---|---|
| `stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (`31,058,489` B) | `2026-11-16T01:18:23` | `20261116` | Epoch `78` / `0.942853` (`90` epochs, `1215.39 s`) | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | Phase A frozen U-Net (`run_renfast_baseline.py`, `105` train / `18` val). Inherits RENFAST **UNRESOLVED** permission status. |
| `stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` (`31,059,865` B) | `2026-11-16T21:34:14` | `20261122` | Epoch `63` / `0.934900` (`75` epochs, `898.23 s`) | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | Phase C ensemble member 2 (`PHASEC_run.py` line 38: `TRAIN_SEEDS = (20261122, 20261123)`). |
| `stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` (`31,059,865` B) | `2026-11-16T21:53:12` | `20261123` | Epoch `79` / `0.937679` (`91` epochs, `1149.94 s`) | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | Phase C ensemble member 3 (`PHASEC_run.py` line 38: `TRAIN_SEEDS = (20261122, 20261123)`). |

- **Reconciliation of Future-Dated Filenames (`20261122`, `20261123`) Against `2026-11-18` Audit Date:**
  - The substrings `20261122` and `20261123` are **NOT future calendar dates**.
  - `PHASEC_run.py` (line 38) explicitly defines `TRAIN_SEEDS = (20261122, 20261123)` as sequential 8-digit PRNG seed integers incremented from earlier project seeds (`20261116`, `20261117`, `20261118`).
  - Actual file creation/modification timestamps (`2026-11-16T21:34` and `2026-11-16T21:53`) confirm all three checkpoints were trained on **`2026-11-16`**, prior to the `2026-11-18` audit date.

---

## 3. TASK 3 — Complete KPMP Local Histology Image Inventory

### 3A. Local Whole-Slide Images (`58` `.svs` Files / `57` Unique Slides)

All `58` `.svs` files were verified via `openslide`: all are **Aperio `40×`** (`AppMag = 40`) brightfield WSI pyramids across three ScanScope instruments (`SS7032`: `48`, `SS12093`: `6`, `SS12092`: `4`; ICC profile `UNKNOWN`). Tissue type in KPMP catalog context is human kidney biopsy (`Light Microscopic Whole Slide Images`); exact per-slide cortex/medulla/disease status is **NOT verified** locally (descriptor workbook not downloaded).

| Stain Tag (Filename / Atlas) | File Count | Unique Slides / Participants | Staining Method Verification | Scanner / Objective | Native MPP (`µm/px`) | Dimensions Range (W × H px) | Annotations | Usage Permissions | Training / Ext. Validation Suitability |
|---|---|---|---|---|---|---|---:|---|---|
| **`_TRI_`** | `34` | `34` / `29` | Catalog **`TRI stain` only**; **Masson's Trichrome NOT confirmed** | Aperio (`SS7032`, `SS12093`, `SS12092`), `40×` | `0.2527` (`29`), `0.262761` (`4`), `0.262438` (`1`), `0.262968` (`1` via `936-10217`) | `25,908 × 26,182` to `195,312 × 65,821` | **None** (`40` Phase B regions unreviewed; `20` Phase B2 pending) | **UNRESOLVED** (`Access=open`; commercial/patent terms unstated) | **Training: NO** (`0` masks); **Ext Val: Conditional** (blocked on expert masks + Masson's check + terms) |
| **`_PAS_`** | `16` | `15` / `14` | **`PAS` stain** (Periodic Acid-Schiff; **NOT Masson's**) | Aperio (`SS7032`, `SS12093`, `SS12092`), `40×` | `0.2527` (`14` files / `13` slides), `0.262761` (`1`), `0.262968` (`1`) | `34,788 × 44,371` to `153,460 × 47,945` | `11` slides have paired `Seg_Masks_Features` automated OME-TIFF/XML compartment masks | **UNRESOLVED** (`Access=open`; terms unstated) | **Trichrome Training/Val: NO** (wrong stain; masks are automated predictions with QC, not expert fibrosis) |
| **`_HE_`** | `6` | `6` / `5` | **`H&E` stain** (**NOT Masson's**) | Aperio (`SS7032`, `SS12093`), `40×` | `0.2527` (`4`), `0.262761` (`1`), `0.262438` (`1`) | `42,962 × 75,146` to `107,621 × 34,192` | **None** | **UNRESOLVED** | **NO** (wrong stain, no annotations) |
| **`_TOL_`** | `2` | `2` / `1` (`27-10207`) | **`Toluidine Blue`** (**NOT Masson's**) | Aperio (`SS7032`), `40×` | `0.2527` (`2`) | `59,789 × 48,676`, `75,733 × 66,031` | **None** | **UNRESOLVED** | **NO** (wrong stain, no annotations) |

#### Complete Per-Slide `_TRI_` Table (`34` Files)

| Participant ID | Slide ID | Scanner ID | Native MPP (`µm/px`) | Dimensions (W × H px) | Annotations | Local Path |
|---|---|---|---:|---:|---|---|
| `34-10730` | `S-2209-009414` | `SS7032` | `0.2527` | `25,908 × 26,182` | None (`Phase B` region source) | `97fe61fb-b97a-44e3-b4a6-258990851278_S-2209-009414_TRI_1of2.svs` |
| `27-10157` | `S-2105-008148` | `SS7032` | `0.2527` | `193,319 × 65,323` | None | `data\27-10157\wsi\90242f36-6827-4a88-a900-bd61ce830d70_S-2105-008148_TRI_1of2.svs` |
| `27-10201` | `S-2305-006601` | `SS7032` | `0.2527` | `95,663 × 46,564` | None | `data\27-10201\wsi\31194b20-508e-4f88-abb2-8432fc8ad870_S-2305-006601_TRI_2of2.svs` |
| `27-10206` | `S-2305-006649` | `SS7032` | `0.2527` | `73,740 × 26,890` | None | `data\27-10206\wsi\5f69b6ac-9636-4a43-9783-b75ef56531c3_S-2305-006649_TRI_1of2.svs` |
| `27-10207` | `S-2305-006554` | `SS7032` | `0.2527` | `111,607 × 34,195` | None | `data\27-10207\wsi\S-2305-006554_TRI_2of2.svs` |
| `27-10207` | `S-2305-006555` | `SS7032` | `0.2527` | `69,754 × 39,767` | None | `data\27-10207\wsi\S-2305-006555_TRI_1of2.svs` |
| `27-10228` | `S-2306-012928` | `SS7032` | `0.2527` | `73,740 × 30,689` | None | `data\27-10228\wsi\d369cf7f-0bd6-4f4b-9ba0-e79b80f6d27f_S-2306-012928_TRI_2of2.svs` |
| `27-10262` | `S-2212-003370` | `SS7032` | `0.2527` | `53,810 × 37,605` | None | `data\27-10262\wsi\39d186f8-82e5-4256-a9a7-12378237e1ec_S-2212-003370_TRI_1of2.svs` |
| `27-10371` | `S-2311-013369` | `SS7032` | `0.2527` | `99,649 × 30,880` | None | `data\27-10371\wsi\e5b859cd-4e8e-48c6-87fd-92482a605c65_S-2311-013369_TRI_1of2.svs` |
| `28-12265` | `S-2102-006556` | `SS7032` | `0.2527` | `107,621 × 54,337` | None | `data\28-12265\wsi\0a3cacc3-0527-43c3-bb57-e8b42024c599_S-2102-006556_TRI_1of2.svs` |
| `28-12557` | `S-2109-007005` | `SS7032` | `0.2527` | `71,747 × 40,430` | None | `data\28-12557\wsi\e8246ba9-6f85-4729-ad3e-d315d4c5c05b_S-2109-007005_TRI_1of2.svs` |
| `28-12626` | `S-2307-011591` | `SS7032` | `0.2527` | `57,796 × 17,958` | None | `data\28-12626\wsi\bcea82a1-a58a-4503-b51f-7e68ca4879db_S-2307-011591_TRI_1of2B.svs` |
| `29-10394` | `S-2102-006650` | `SS7032` | `0.2527` | `93,670 × 30,050` | None | `data\29-10394\wsi\8133f419-4d62-464a-afb5-5eb29734e1a7_S-2102-006650_TRI_2of2.svs` |
| `29-10400` | `S-2002-007558` | `SS7032` | `0.2527` | `103,635 × 34,022` | None | `data\29-10400\wsi\94bb7fdb-650c-4003-8dd2-f3985c2f2a63_S-2002-007558_TRI_2of2.svs` |
| `29-10400` | `S-2002-007559` | `SS7032` | `0.2527` | `151,467 × 54,383` | None | `data\29-10400\wsi\e73b0691-0a9e-4858-b910-1c450d7b9956_S-2002-007559_TRI_1of2.svs` |
| `29-10422` | `S-2107-015180` | `SS7032` | `0.2527` | `101,642 × 29,891` | None | `data\29-10422\wsi\47d67899-8e0d-426e-9235-09816e2ea23b_S-2107-015180_TRI_2of2.svs` |
| `29-10439` | `S-2206-007954` | `SS7032` | `0.2527` | `107,621 × 15,364` | None | `data\29-10439\wsi\3b191a40-b129-4668-9b3d-157a5d7dd005_S-2206-007954_TRI_2of2.svs` |
| `30-10125` | `S-2002-007746` | `SS7032` | `0.2527` | `67,761 × 38,610` | None | `data\30-10125\wsi\74f87672-fd20-4365-83af-11b8bfd97e09_S-2002-007746_TRI_2of2.svs` |
| `30-11084` | `S-2006-001759` | `SS7032` | `0.2527` | `139,509 × 79,141` | None | `data\30-11084\wsi\19c86560-b1ec-42f3-b42e-57104ab8a02e_S-2006-001759_TRI_1of2.svs` |
| `30-11141` | `S-2307-002343` | `SS7032` | `0.2527` | `43,845 × 30,825` | None | `data\30-11141\wsi\36171840-db11-4ce4-8d8d-d861c542b550_S-2307-002343_TRI_1of2.svs` |
| `30-11141` | `S-2307-002342` | `SS7032` | `0.2527` | `55,803 × 32,984` | None | `data\30-11141\wsi\b3351edc-00f7-45d4-ab54-e1f3f1b693e4_S-2307-002342_TRI_2of2.svs` |
| `30-11192` | `S-2405-000801` | `SS12093` | `0.262761` | `58,147 × 50,361` | None | `data\30-11192\wsi\287d6060-10e4-4065-ad00-67d77b607b55_S-2405-000801_TRI_2of2.svs` |
| `30-11192` | `S-2405-000802` | `SS12093` | `0.262761` | `52,557 × 50,361` | None | `data\30-11192\wsi\8f443d76-6a7a-416d-b569-f4c4ab965245_S-2405-000802_TRI_1of2.svs` |
| `30-11197` | `S-2312-004255` | `SS12093` | `0.262761` | `56,949 × 41,975` | None | `data\30-11197\wsi\28655ea1-2b13-4d92-a81c-01fe5ab0d02c_S-2312-004255_TRI_1of2.svs` |
| `30-11197` | `S-2312-004254` | `SS12093` | `0.262761` | `66,732 × 45,569` | None | `data\30-11197\wsi\e36089fa-b099-42fa-a244-7e233ed67215_S-2312-004254_TRI_2of2.svs` |
| `31-10013` | `S-1910-000140` | `SS7032` | `0.2527` | `45,838 × 45,029` | None | `data\31-10013\wsi\760e7379-a792-4438-bf24-bd9008737778_S-1910-000140_TRI_2of2.svs` |
| `31-10078` | `S-2001-005361` | `SS7032` | `0.2527` | `71,747 × 54,138` | None | `data\31-10078\wsi\abd5770d-321f-4c53-bb8f-292c77eecb6c_S-2001-005361_TRI_1of2.svs` |
| `31-10340` | `S-2108-000599` | `SS7032` | `0.2527` | `57,796 × 29,023` | None | `data\31-10340\wsi\314fd18b-0e4e-40fe-81ee-c547502ef632_S-2108-000599_TRI_2of2.svs` |
| `32-10205` | `S-2006-001852` | `SS7032` | `0.2527` | `53,810 × 43,385` | None | `data\32-10205\wsi\09d79760-32e4-4cd6-8915-040e007f103a_S-2006-001852_TRI_2of2.svs` |
| `33-10005` | `S-1908-009834` | `SS7032` | `0.2527` | `45,838 × 35,616` | None | `data\33-10005\wsi\c75c3d98-199c-45de-8fe3-227c11b926b9_S-1908-009834_TRI_2of2.svs` |
| `34-11066` | `S-2309-028495` | `SS7032` | `0.262438` | `58,750 × 28,186` | None | `data\34-11066\wsi\3915d4a1-fa62-4c27-9fdf-d98ba83e18fa_S-2309-028495_TRI_2of2.svs` |
| `934-10003` | `S-2301-008575` | `SS7032` | `0.2527` | `195,312 × 65,821` | None | `data\934-10003\wsi\6111fe1d-1810-4f7c-a99a-fcc46b4cc3a9_S-2301-008575_TRI_1of2.svs` |
| `934-10007` | `S-2303-008740` | `SS7032` | `0.2527` | `139,509 × 56,847` | None | `data\934-10007\wsi\2781db46-1a7a-4c03-851a-3b5588ba6a79_S-2303-008740_TRI_2of2.svs` |
| `936-10217` | `S-2310-016569` | `SS12092` | `0.262968` | `75,906 × 43,935` | None | `data\936-10217\wsi\f8fba4af-23b9-46a2-8dc7-b77ed858dd9d_S-2310-016569_TRI_1of2.svs` |

### 3B. Local KPMP Visium Spatial Images (`41` Libraries / `40` Participants) + Other Local Microscopy

- **Visium `tissue_hires_image.png` (`41` libraries across `40` participants: `28` Stage 1 in `data\`, `12` Stage 1d in `data_confirm\`; `28-12265` has `2` libraries):**
  - Format/Dimensions: `PNG` RGB (`1920–2000 × 1853–2000` px).
  - Stain: **Unspecified `Spatial Imaging Data`** (`median_tissue_hue 14.0–177.0`; `36/41` flagged `UNUSUAL` on RENFAST RGB screen; **NOT confirmed Masson's Trichrome**).
  - Pixel spacing: Derived `3.310–3.627 µm/px` from `55 µm / (spot_diameter_fullres * tissue_hires_scalef)`; scanner unknown.
  - Extra full-resolution Visium TIFF (`27-10207`): `data\27-10207\visium\V13U21-399_XY03_24-0213.tif`, `21,556 × 20,715` RGB `uint8`, `XResolution=None` (missing physical spacing).
- **Non-Brightfield / Multimodal Local Files (`root`, `working\`, `16410\`, `16420\`):**
  - `27-10217`: `40fc37d9...MAX_25-0254_8_AF_SHG_112125_NavMerge.tif` (`3,973 × 23,819` `uint16`, `AF/SHG` 2-ch max proj, `unit=1` no metric MPP).
  - `29-10016`: `73adc9da...23-0110_5_IF_031623_sfMerge_Med3D_DyeSep3.tif` (`3,059 × 29,627` `uint16`, 3D 8-ch `IF`, `unit=1`).
  - `29-10408`: `bb6b6335...22-0081_6_Keyence_011023.tif` (`3,455 × 15,313 × 3` `uint8`, Keyence QC image, `XResolution=None`).
  - `16410\` & `16420\`: `Sample95` IMC/TIFF (`image_collection-v2.zip`), `25-0277` CODEX DAPI/HE (`image_collection.zip`), plus single-nuc expression archives and `2` incomplete `.crdownload` files (`UNKNOWN` provenance).
  - `working\1d27486e-08ec-4993-979c-066cf74fdc24_Analyses_and_QC\`: `26` unzipped QC/SHG/VTEA files (`12` `.tif`, `7` `.zip`, `3` `.xlsx`, `.lif`, `.obx`, `.sdm`, `.txt`).

---

## 4. TASK 4 — Annotation Availability Classification

| Mask / Annotation Asset | Count / Scope | Category | Exact Provenance & Gaps |
|---|---|---|---|
| **RENFAST `MANUAL_FIBROSIS` / `MANUAL_TISSUE` / `VESSEL MANUAL`** | `300` unique fibrosis + `350` unique vessel masks (`m2t49zf6xr-1.zip`) | **Dataset-Provided Masks** | Documented as manual annotations in Mendeley record, but annotator identity, adjudication, pixel spacing (`µm/px`), and licence terms are **unverified**. |
| **KPMP `Seg_Masks_Features` (`v1` & `v2`)** | `11` PAS slide packages (`OME-TIFF` + `OME-XML`) | **Automated Segmentation Masks** | Generated by a deep-learning network with subsequent pathologist QC (`segmentation_readme_quotes.csv`); labels are `PAS` compartments (`tubules`, `glomeruli`, `vessels`, `cortex`, `6` listing `IFTA` with v1/v2 `S-2006-005094` conflict); **NOT** aligned to `_TRI_` slides and **NOT** expert-drawn fibrosis. |
| **Stage FA `FA_MASK_*.npz`** | `41` computational NPZ masks (`unet_mask`, `colour_mask`) | **Automated Segmentation Masks** | Generated by frozen RENFAST U-Net and `B - R >= 2` rule on Visium images; `0` expert checks; `9/41` sparse (`<1%`). |
| **Stage SHOWCASE / SCRATCH / DEMO Overlays** | `41` library PNGs + `3` demo + `2` scratch overlays | **Automated Segmentation Masks** | Read-only visual outputs of frozen U-Net / colour baseline; **not** annotations. |
| **Phase B Review Form (`PHASEB_REVIEW_FORM.csv`)** | `40` region rows | **Expert/Pathologist-Annotated Masks** (`0` completed) | All `40` reviewer fields are **blank** (`0` expert assessments received). |
| **Phase B2 Blinded Package (`PHASEB2_ANNOTATOR_PACKAGE`)** | `20` opaque `512 × 512` KPMP `_TRI_` tiles | **Expert/Pathologist-Annotated Masks** (`0` returned) | Prepared for blinded expert outlining; **`0` returned annotations** (`PHASEB2_REPORT.md`). |
| **VTEA / SHG QC & Descriptor Workbook Metadata** | `working\Analyses_and_QC\`, `426` remote workbook IDs | **Unverified Annotations** | VTEA/SHG QC files lack verified brightfield interstitial fibrosis masks; KPMP descriptor workbook was not downloaded (`0` confirmed pathology fibrosis scores). |
