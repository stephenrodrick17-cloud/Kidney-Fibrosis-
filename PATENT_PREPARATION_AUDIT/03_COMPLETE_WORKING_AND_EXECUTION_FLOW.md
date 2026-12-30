# 03 — Complete Working and Execution Flow

## 1. User input and orchestration

1. The user opens the ten-page Streamlit V3 workbench (`src/application/streamlit_app.py:72`). The UI accepts PNG, JPG/JPEG, TIFF, SVS, NDPI, MRXS, SCN and BIF on Page 1 (`:99`), plus a user-selected stain, optional MPP, optional stage-micrometer calibration, preview/tiled WSI mode and optional scratch permission.
2. Streamlit writes an uploaded file into a temporary directory, builds `SampleMetadata`, then calls `run_v3_integrated_analysis` (`:149`). This is one local UI path; V3 can also be called directly from Python.
3. V3 refuses an empty request with no modality and assigns report/case/run metadata (`src/application/v3_orchestrator.py:159`). If an image is supplied, it calls `run_analysis_pipeline` (`:209` onward). Molecular input is processed separately and can be associated only through explicit pairing or a supplied paired cohort table.

## 2. Image ingestion and calibration

`ingestion/loader.py:197` handles either path or byte input. Standard images are decoded with Pillow, EXIF orientation is applied, alpha is composited on white, and non-RGB images are converted to RGB uint8 (`:169`). TIFF metadata is searched for OME-XML physical size or classic TIFF resolution tags. The image bytes/file are SHA-256 hashed and dimensions, original mode, format, source name, source path and calibration metadata are returned.

WSI formats are path based and read through OpenSlide. The loader records level-0 dimensions, vendor/scanner properties when available, native MPP, selected pyramid level, anisotropic X/Y downsample factors, preview dimensions and the derived preview MPP (`loader.py:197-260`). If calibration is unavailable, the pyramid may still be read for preview, but normal quantitative processing is not calibrated.

The calibration resolver prioritizes valid embedded header values, then an optional stage-micrometer record, then explicit user values; it never invents a default (`ingestion/calibration.py:307`). Stage-micrometer calculation takes repeated known-distance/pixel spans and propagates estimated reading/ruling uncertainty (`:129`). `compute_physical_area` multiplies integer pixel count by X and Y MPP (`:390`). Header values are software metadata and are not independently certified measurements.

The QC configuration declares `max_file_bytes: 2147483648` and `max_tile_pixels: 100000000`, but a source search found no enforcement of either setting in the active `src` path. Streamlit upload handling also receives file content before it is written to a temporary path. Do not describe those config values as enforced resource or decompression-bomb limits.

## 3. Quality/stain/tissue eligibility

`quality_control/qc_engine.py:262` computes checks on the actual analyzed RGB array. The stain is selected by the user; code normalizes aliases but does not infer a stain from pixels. The policy table permits U-Net inference only for Masson's trichrome, collagen-associated measurement for Masson's trichrome and Sirius Red, and neither for other declared stains.

The QC features include:

* foreground/tissue fraction from mean RGB below 245;
* grayscale Laplacian variance as a focus heuristic;
* grayscale mean and standard deviation;
* HSV saturation mean;
* fraction at grayscale >=250 or <=25;
* likely artefact fraction based on dark pixels and highly saturated bright marker-like pixels;
* physical MPP relative to the 4.1 um/px target and configured scale-factor range;
* six whole-array RGB means/standard deviations standardized against saved RENFAST training statistics.

Configured values include tissue fraction minimum 0.20, Laplacian variance 50, mean brightness range 70-242, contrast standard deviation 15, max artefact fraction 0.25, OOD absolute z-score 3 and target MPP 4.1. These are heuristics, not pathologist- or clinical-calibrated thresholds. The 0-100 quality score is a fixed penalty sum in `_finalize_qc_report` (`qc_engine.py:84` onward), not a calibrated probability of measurement error. Some warnings (brightness/contrast/exposure) do not directly subtract from the score.

The separate denominator mask (`preprocessing/stain_deconv.py:33`) uses mean RGB >=245 as background; excludes foreground mean RGB <38 and bright green/yellow marker-like pixels. It is not anatomical tissue segmentation. Its dark/marker rules differ from the QC artefact metric, so the two tissue fractions need not match.

## 4. Preprocessing and U-Net prediction

* Image pixels are RGB uint8 and model inputs are float32 divided by 255, giving `[0,1]` values (`fibrosis_segmentation/baseline_loader.py:153` onward).
* If calibrated source MPP differs from configured 4.1 um/px, inference can resample with PIL Lanczos; output pixel spacing is computed using the actual rounded dimensions (`preprocessing/tiling.py:59-98`).
* Input is divided into 512x512 patches by default. Edge patches are white padded; the predictor retains only valid pixels when stitching. Overlap is averaged if configured, but default overlap is zero (`tiling.py:104-176`).
* A four-level 2D U-Net with a 1-channel logit head produces logits. The loader applies sigmoid, then thresholds at 0.5 by default (`baseline_loader.py:104-200`). There is no model training during inference.
* TTA is four deterministic symmetries; ensemble is the baseline plus two configured Phase-C U-Nets. Both are opt-in at API level and not requested by the active UI path.

## 5. Classical collagen-associated staining path

When declared stain is Masson's trichrome or Sirius Red, the classical engine performs Ruifrok-Johnston optical-density deconvolution and a stain-specific Lab colour score, restricts candidate pixels to a stain-colour-dominant region, applies masked Otsu thresholding and returns a separate mask/intensity map (`collagen_quantification/quantifier.py:77`). This does not consume U-Net output and is not chemical collagen mass.

## 6. Measurement and decision

For each available denominator, the engine counts positive pixels within the denominator. Whole-image and eligible-tissue denominators are available when masks exist. Cortex, interstitium, medulla and structures require caller reference masks or a model checkpoint (`measurement/engine.py:143`, `:336`). Pixel percentages may be produced without physical MPP in scratch mode; um2/mm2 are withheld if calibration is unavailable.

Reliability then inspects image eligibility, scale, OOD, the probability map/mean entropy, optional TTA/ensemble variability, cross-method disagreement and eligible-tissue denominator integrity (`uncertainty/reliability.py:196`). It returns REJECTED or QUALIFIED in this version. REJECTED sets the aggregate measurement object to `None`, while QC reasons and diagnostic outputs can remain available. No calibrated ACCEPTED state exists.

## 7. Report and persistence

The V3 orchestrator assembles an 8-section payload (case/image, fibrosis, collagen staining, compartments, measured molecular profile, associations, reliability/provenance, limitations) (`v3_orchestrator.py`, report assembly after `:300`). Exports are PDF, JSON, CSV and optional summary-panel PNG (`reporting/v3_integrated_report.py:121`, `:520`). Optional V3 SQLite persistence stores metadata, calibration, inferences, per-denominator values, molecular records, associations, tile records and a local execution hash chain (`data_model/database.py:54-300`, `:385-750`).

The JSON payload can include source path and input hash; the report records model hash and decision reasons. The summary panel is an overlay, not a standalone raw binary-mask export. Report export is software infrastructure, not independent review or validation.

## 8. End-to-end flow diagram

```mermaid
flowchart LR
    A[Upload image or WSI] --> B[Decode RGB / hash / dimensions]
    B --> C[MPP source and pyramid level]
    C --> D{stain, tissue, focus, scale, RGB checks}
    D -->|refused| Z[Refused; reasons retained]
    D -->|eligible or scratch| E[Foreground and artefact masks]
    E --> F[Frozen U-Net probability and mask]
    E --> G[Optional stain OD collagen mask]
    F --> H[Whole-image / eligible tissue counts]
    G --> H
    H --> I[Optional anatomy labels and denominators]
    H --> J[Entropy; optional TTA/ensemble; disagreement]
    I --> J
    J --> K{Decision}
    K -->|REJECTED| L[Suppress aggregate measurements; retain diagnostics]
    K -->|QUALIFIED| M[Research estimate with provenance]
    K -->|ACCEPTED| N[Unavailable in current policy]
    L --> O[Report, export and optional local DB]
    M --> O
    N --> O
```

