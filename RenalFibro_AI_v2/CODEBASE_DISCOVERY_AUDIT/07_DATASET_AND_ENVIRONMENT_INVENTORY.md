# 07 — Local Dataset & Compute Environment Inventory

This inventory reflects **only assets already present locally on `D:\patent\`** and the **installed local Python/CUDA runtime**, inspected read-only without downloading datasets or installing packages.

Machine-readable dataset table: [`dataset_inventory.csv`](file:///D:/patent/RenalFibro_AI_v2/CODEBASE_DISCOVERY_AUDIT/dataset_inventory.csv).

---

## 1. Existing Local Dataset Registry (`data/dataset_registry/registry.json`)

`D:\patent\RenalFibro_AI_v2\data\dataset_registry\registry.json` currently tracks `4` local dataset entries — **all `4` are currently blocked by `DatasetRegistry.is_training_eligible()`** for commercial/patent training:

| Registered ID | Eligibility Class | Annotation Tier | Commercial / Patent Permitted | Stain Confirmed | MPP Verified | Blocking Reason |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `RENFAST_FIBROSIS_V1` | `D` | 4 | `False` / `False` | `False` | `False` | Blank Mendeley licence; no MPP; no verified patient/slide IDs |
| `KPMP_LOCAL_TRI_WSI` | `E` | 6 | `False` / `False` | `False` | `True` | `0` expert masks; TRI reagent unconfirmed; commercial/patent DUA unverified |
| `KPMP_LOCAL_PAS_SEG` | `F` | 5 | `False` / `False` | `True` (PAS) | `True` | PAS stain (not Trichrome); automated DL+QC masks; 0 slide-ID overlap with TRI |
| `KPMP_LOCAL_VISIUM` | `B` | 5 | `False` / `False` | `False` | `True` (derived) | Unspecified/H&E capture tissue; 0 expert fibrosis masks; mixed DOI/DUA status |

---

## 2. Complete Local Data Assets Across `D:\patent\` (`12` Dataset Groups)

| ID | Dataset Name | Local Path | File Count & Formats | Dimensions / Scale | Masks / Labels | Molecular Data | Permission Status | Current Usability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **DS01** | RENFAST Fibrosis | `D:\patent\m2t49zf6xr-1.zip`, `working\m2t49zf6xr-1\FIBROSIS_*` | `1,650` files (`550` raw → `300` unique → `173` active leak-free pairs); `.png`, `.tif` | `512 × 512` RGB; MPP `UNKNOWN` (`4.1` assumed) | Binary `MANUAL_FIBROSIS` & `MANUAL_TISSUE` (`0` compartments) | None | **UNRESOLVED / BLOCKED** | Read-only internal baseline regression ONLY |
| **DS02** | RENFAST Vessel | `D:\patent\m2t49zf6xr-1.zip` (`VESSEL_*`) | `700` files (`350` pairs); `.png`, `.tif` | `512 × 512` RGB | Binary vessel masks (PAS; 7/7 test families leaked) | None | **UNRESOLVED / BLOCKED** | Permanently excluded |
| **DS03** | KPMP Local `_TRI_` WSIs | `D:\patent\data\*\wsi\*_TRI_*.svs`, root `S-2209-009414_TRI_1of2.svs` | `34` `.svs` (`29` participants) | `25,908×26,182` to `195,312×65,821` px; `0.2527–0.2630 µm/px` (Aperio 40×) | **None** (`0/40` Phase B & `0/20` Phase B2 completed) | Participant-matched to DS06/DS07 (different sections) | **UNRESOLVED** (`Access=open`; no commercial/patent DUA) | WSI ingestion/calibration QA only until cleared & annotated |
| **DS04** | KPMP Local `_PAS_` WSIs & `Seg_Masks_Features` | `D:\patent\data\*\masks\`, root `*_PAS_*.svs` & `Seg_Masks_Features.zip` | `16` `.svs` (`15` unique slides / `14` patients) + `12` Seg ZIPs (`.ome.tiff`, `.xml`, `.xlsx`) | `34,788×44,371` to `153,460×47,945` px; `0.2527–0.2630 µm/px` | Automated DL+QC compartment OME-TIFFs (gloms/tubules/vessels; IFTA v2 caveat) | Participant-matched only | **UNRESOLVED** | Exploratory PAS inspection only; incompatible with Trichrome without registration & DUA |
| **DS05** | KPMP Local `_HE_` & `_TOL_` WSIs | `D:\patent\data\27-10207\wsi\`, root `*_HE_*.svs` | `8` `.svs` (`6` H&E + `2` Toluidine Blue) | `42,962×75,146` to `107,621×34,192` px; `0.2527–0.2628 µm/px` | None | Participant-matched only | **UNRESOLVED** | Stain-refusal QA only |
| **DS06** | KPMP Visium Stage 1 Core | `D:\patent\data\*\visium\` (`28` participant dirs; `29` libraries) | `662` total files in `data\` (`35` `.h5`, `99` `.png`, `141` `.csv`, `36` `.json`, `50` `.svs`, `47` `.zip`) | `tissue_hires_image.png` `~1923×2000` px (`3.31–3.63 µm/px` derived) | Computational `FA_MASK_*.npz` only (`0` expert masks) | **YES:** 10x Visium `.h5` (`36,601` genes × `~969` spots/sample; all 8 target genes verified present) | **UNRESOLVED** (mixed DOI/DUA) | Exploratory molecular loader & Module I development ONLY |
| **DS07** | KPMP Visium Stage 1d Confirmation | `D:\patent\data_confirm\` (`12` participants; `9,631` spots) | `24` archives (`15` `.zip`, `9` `.gz`) | Visium PNGs `~2000×2000` px | Computational masks only | **YES:** 10x Visium spatial RNA-seq (`12` patients) | **UNRESOLVED** (`16/24` CC BY 4.0 DOI; `8/24` lack DOI) | Negative confirmation archive & molecular pipeline QA only |
| **DS08** | KPMP Multimodal (`AF_SHG`, `IF`, `Keyence`, `Analyses_and_QC`) | `D:\patent\working\Analyses_and_QC\`, root `.tif` files | `15+` non-OpenSlide TIFF/ZIP archives | Up to `3,059×29,627` & `3,973×23,819` px | Fluorescence cell density outlines only | None | **UNKNOWN / BLOCKED** | Quarantined; excluded from brightfield pipelines |
| **DS09** | NCBI GEO `GSE333529` Spatial Transcriptomics | `D:\patent\GSE333529_RAW (1).tar` | `36` `.gz` entries (`4` GSM samples `P1–P4`: `.mtx.gz`, `features.tsv.gz`, `barcodes.tsv.gz`, `tissue_positions.csv.gz`, PNGs) | Visium hires/lowres PNGs | None (lupus UV skin-kidney demo; `0` fibrosis truth) | **YES:** Standard 10x SpaceRanger MTX format (`~3,454` spots) | **UNKNOWN** (public GEO; commercial unaudited) | Format-compatibility fixture for 10x MTX loader ONLY |
| **DS10** | Derived Plan A / Plan B Tables & Tiles | `D:\patent\plan_a_plan_b\` | `25,663` files (`25,626` spot `.png` tiles, `28` galleries, `5` `.csv` incl. `5.15 MB` `plan_b_spot_expression_long.csv`) | Spot-level PNG tiles | Derived spot expression & audit tables | Derived from DS06 KPMP Visium | **UNRESOLVED** (derived from DS06) | Historical reference only |
| **DS11** | User-Uploaded Scratch Images | Brain `.user_uploaded\` & `D:\patent\scratch\` | `5+` RGB JPEGs | `596×448`, `1024×575` px | None | None | **UNKNOWN** | Uncalibrated `SCRATCH_VISUALIZATION` smoke testing ONLY |
| **DS12** | Internal Synthetic Verification Fixtures | `RenalFibro_AI_v2\outputs\smoke_*` & `tests\` | `10` static files + runtime `tmp_path` fixtures | `512×512`, `1024×1024` synthetic TIFF/PNG | Synthetic geometric phantoms | Synthetic DataFrames | **CLEARED** (internal QA) | Software engineering QA ONLY (`0%` biological validity) |

---

## 3. Local Compute & Python Environment Inventory (Read-Only Probe)

### 3.1 Hardware & OS
- **Operating System:** `Windows-11-10.0.26300-SP0`
- **CPU:** `16` logical cores
- **System RAM:** `15.82 GB`
- **GPU:** `1 × NVIDIA GeForce RTX 3050 Laptop GPU` — **`4.0 GB` VRAM**
- **CUDA:** Available (`True`), PyTorch CUDA runtime `11.8`
- **Python Executable:** `C:\Users\asus\python.exe` — **Python `3.13.1`**

### 3.2 Installed vs. Missing Relevant Python Packages

| Category | Package | Installed Version | Status & Relevance to Features A / B / C |
| :--- | :--- | :--- | :--- |
| **Deep Learning** | `torch` / `torchvision` | `2.7.1+cu118` / `0.22.1+cu118` | **Installed** — GPU training & inference ready (4 GB VRAM requires AMP + small batch/grad accum) |
| **Medical Imaging DL** | `monai` | `1.5.2` | **Installed** — Ready for multi-class 2D segmentation losses & `SlidingWindowInferer` |
| **DL Model Zoos** | `timm` / `segmentation_models_pytorch` | `NOT_INSTALLED` | **Missing** — Rely on `torchvision` + `monai` + in-house architectures unless explicitly approved later |
| **WSI & Image I/O** | `openslide` / `tifffile` / `PIL` / `cv2` | `1.4.7` / `2025.10.16` / `11.1.0` / `4.10.0` | **Installed** — Full Feature A WSI & TIFF I/O support (note OpenSlide LGPL-2.1/GPL-2.0 SBOM obligation) |
| **Scientific Computing** | `numpy` / `scipy` / `pandas` / `skimage` / `sklearn` / `statsmodels` | `2.2.6` / `1.18.1` / `3.0.6` / `0.25.2` / `1.6.1` / `0.14.6` | **Installed** — Ready for Feature A/B/C statistics, BH-FDR (`statsmodels`), mixed-effects, and CV |
| **Bioinformatics / Single-Cell** | `scanpy` / `anndata` / `Bio` (BioPython) / `h5py` / `zarr` | `1.12.4` / `0.13.4` / `1.86` / `3.16.0` / `3.4.0` | **Installed** — **Feature C bioinformatics stack is ALREADY installed locally!** |
| **Tabular / Reporting / UI** | `pyarrow` / `openpyxl` / `matplotlib` / `reportlab` / `streamlit` / `fastapi` / `yaml` / `shapely` / `pytest` | `21.0.0` / `3.1.5` / `3.10.8` / `4.4.4` / `1.50.0` / `0.115.12` / `6.0.2` / `2.1.2` / `9.0.2` | **Installed** — Full reporting, geometry, API, and test stack ready |
| **Optional Parsers** | `python-docx` (`docx`) / `pypdf` / `geojson` / `fastparquet` | `NOT_INSTALLED` | **Missing** — `parser.py` uses stdlib `zipfile`/`xml` for DOCX and pure-Python stream extraction for PDF; `annotation/io.py` uses stdlib `json` |

### 3.3 Hardware Implications for v3 Architecture
1. **`4.0 GB` VRAM hard ceiling:** Prohibits large pathology foundation models (`Phikon-v2` — also legally blocked — or large ViT-L/DeepLabV3-ResNet50 at high batch sizes) for local training. Favors `AttentionUNet`, `UNetPlusPlus`, or `ResNet-34`/`EfficientNet-B0` encoder-decoder models trained with `torch.amp.autocast('cuda')`, `batch_size=2–4`, and gradient accumulation.
2. **`15.82 GB` System RAM:** Makes streaming tiled WSI processing mandatory (fixing `pipeline.py:139` which currently materializes all tiles in a Python list) and requires out-of-core / on-disk PyTorch `Dataset` loaders rather than `trainer.py`'s in-RAM `TensorDataset`.
