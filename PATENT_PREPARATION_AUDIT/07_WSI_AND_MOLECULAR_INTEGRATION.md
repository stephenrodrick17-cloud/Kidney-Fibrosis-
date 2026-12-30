# 07 — WSI and Molecular Integration

## Whole-slide image (WSI) path

### Formats and reader

The current loader identifies SVS, NDPI, MRXS, SCN and BIF as WSI extensions; TIFF may be treated as WSI when OpenSlide identifies multiple levels (`ingestion/loader.py:28-30`, `:185-195`). OpenSlide supplies dimensions, pyramid levels and available vendor properties. TIFF metadata parsing supports OME-XML and resolution tags. Real scanner format compatibility is not established by extension registration alone; no real SCN/BIF scanner slide benchmark is recorded.

### Level selection and physical geometry

`_select_wsi_level` and `select_wsi_level_for_target_mpp` choose a requested or nearest pyramid level using native MPP and level downsample; absent MPP the coarsest level is selected for preview (`loader.py:413-492`). X/Y downsample is derived separately from level dimensions. Selected-array MPP is native MPP multiplied by the corresponding downsample. `verify_no_double_rescaling` checks this relationship (`preprocessing/tiling.py:28-57`).

### Preview and tiled streaming

* Preview mode reads a selected level into one RGB array, capped by the 16-million-pixel preview threshold. Oversized selected levels must use tiled mode.
* Tiled mode is path-based and performs two WSI passes: streaming QC; then per-tile segmentation, optional stain estimation, entropy and count aggregation (`pipeline.py:113-519`). Tile images are yielded from OpenSlide as needed. Tile size is selected between 512 and 4096 if not supplied.
* Each tile is processed with its own tile MPP; exact pixel counts are summed to image-level denominators. It does not retain all decoded WSI tiles in memory.
* If selected-level pixels are <= `max_canvas_pixels` (default 16,000,000), the code allocates RGB, eligible, probability, fibrosis mask, collagen mask and intensity canvases. Their nominal element storage is approximately 14 bytes/pixel (about 224 MB decimal at 16 million pixels) before model/library/runtime overhead. Above the limit, only a bounded RGB thumbnail is constructed; full mask/probability canvases are unavailable.
* A Python `tile_manifest` still grows with the number of WSI tiles, so total process memory is not strictly O(1) with tile count. The O(1) claim in Stage 5A is specifically bounded tile-image buffering, not every retained metadata/output object.
* WSI grid tiles have no cross-tile overlap blending in the streaming branch; generic `stitch_tile_probabilities` supports overlap for preview inference. Real slide boundary artifact behavior has not been measured.
* Cortex/interstitium masks are not produced by the tiled branch; its compartment result is unavailable.

### Known MPP/rescaling defect and current status

Stage 5A documents a historical WSI physical-area error caused by omitting the 519-to-512 resize factor in the separate V3-F1 evaluation script. The correct effective spacing for that external crop operation is `MPP_eff = MPP_L2 * 519/512`; omitting it underestimated areas by roughly 2.68%-2.72%. The same forensic review found hard-coded wrong slide IDs and copy-pasted MPP metadata for four of eight historical KPMP rows. Those are historical evaluation-script defects, not evidence that the present pipeline used those specific rows correctly.

The current pipeline carries native, selected-level and preview MPP separately and measures at the analyzed array's MPP. Stage 5A added a no-double-rescaling guard and synthetic cross-pyramid/preview-vs-tiled regression tests. This is an implemented code-level correction with synthetic evidence; it does not establish real-scanner metrological accuracy. Even KPMP SVS header MPP values checked in the later V3-F1 forensic work are nominal optical metadata, not calibration against a traceable physical stage micrometer.

### Existing WSI memory evidence

The Stage 5A report records synthetic anisotropic pyramid TIFF tests at 1024x1024, 2048x2048 and 4096x4096 pixels (4, 16 and 64 tiles). With a deterministic test model and a forced small canvas threshold, `tracemalloc` peak Python heap was 33.61, 33.62 and 33.68 MB. The iterator used 2.26 MB at 64 tiles versus 48.79 MB for a materialized legacy list. Native OpenSlide/Torch allocations are not included in `tracemalloc`; real multi-gigabyte SVS/NDPI/MRXS slides were not benchmarked. Treat this as synthetic engineering evidence, not clinical-scale performance.

## Molecular workflow

### Measured data accepted

`molecular_integration/ingestion.py` supports CSV/TSV expression tables, AnnData `.h5ad`, 10x Visium HDF5 and MTX directories, and spatial position CSV files. The caller must declare expression scale (raw counts, TPM, FPKM or log-normalized) and orientation. Inputs are hashed; metadata columns are checked against direct-PII field names.

The V3 path maps Ensembl IDs to a configurable HGNC panel, collapses duplicate genes according to declared scale, computes missingness/library-size QC, and applies scale-specific normalization. Optional batch diagnostics use PC1 tests; differential expression offers Mann-Whitney U or Welch t-tests with Benjamini-Hochberg FDR (`molecular_integration/preprocessing.py:49-340`). Spatial positions can be mapped to caller-supplied anatomical labels; spot capture is multicellular and is not single-cell truth.

### Histology association and prediction boundary

V3 can associate supplied histology metrics with **measured** gene expression when explicit sample pairing exists, aggregating non-spatial records by patient or using spatial-block analysis (`association.py:126`). This is statistical co-variation, not causation. The UI's paired cohort requires a `patient_id` column.

The system does **not** predict expression from histology images in the active V3 application. `multimodal_disabled.py:44` raises an explicit blocked error. Legacy Stage 1 image-feature/spatial-expression work is separate; its preregistered Stage-1 Gate A failed. It must not be presented as a deployed model.

### Anatomical integration limitations

The V3 orchestrator can accept reference compartment masks and pair measured spatial transcriptomics with those labels. The ordinary UI does not supply a trained compartment model or validated renal labels. No molecular integration demonstrates a clinical biomarker, causal mechanism or cross-cohort diagnostic prediction.

