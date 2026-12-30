# Stage 5A — Bounded-Memory Streaming WSI Architecture

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Primary Modules Modified:**
- [`src/application/pipeline.py`](file:///D:/patent/RenalFibro_AI_v2/src/application/pipeline.py) (`_run_wsi_tiled_branch`)
- [`src/quality_control/qc_engine.py`](file:///D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py) (`TiledQcAccumulator`, `evaluate_tiled_quality_control`)
- [`src/uncertainty/reliability.py`](file:///D:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py) (`assess_prediction_reliability`)
- [`src/ingestion/loader.py`](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py) (`iter_wsi_tile_records`)

---

## 1. Architectural Defect Before Stage 5A

Prior to Stage 5A, `_run_wsi_tiled_branch()` suffered from three coupled scalability defects:
1. **Unbounded RAM Materialization (`BUG-03`):** `tiles: list[WsiTile] = list(iter_wsi_tile_records(...))` decoded and retained every RGB tile of the selected pyramid level in a Python list before Pass 1 QC or Pass 2 inference even began. On a `4096×4096` RGB level, raw tile buffers alone consumed ~49 MB; on a clinical `40,000×40,000` Level-0 WSI, eager materialization would attempt to allocate >4.8 GB just for raw uint8 RGB tiles before PyTorch tensors.
2. **All-or-Nothing Full Canvas Allocation:** When `lw * lh > max_canvas_pixels`, `fib_prob_canvas` was set to `None`, while no streaming thumbnail or streaming entropy accumulator existed.
3. **False Reliability Refusal (`BUG-04`):** Passing `probability_map=None` to `assess_prediction_reliability()` triggered an automatic `ReliabilityTier.REFUSED` verdict (`"No fibrosis probability map was produced."`) even though U-Net inference completed cleanly on every tile and generated valid physical measurements.

---

## 2. Stage 5A Two-Pass $O(1)$-Tile Streaming Design

`_run_wsi_tiled_branch()` now operates strictly over the lazy generator `iter_wsi_tile_records(...)` so only **one tile (`tile_size × tile_size × 3`)** resides in RAM at any instant:

```
WSI File (OpenSlide / Pyramidal TIFF)
  │
  ├── Header-Only Ingest (`load_preview=False`): reads dimensions, pyramid levels,
  │   native MPP (OpenSlide / OME-XML / TIFF / Stage Micrometer / User), no full pixel load.
  │
  ├── PASS 1 — Streaming Quality Control (O(1) tile RAM)
  │     └── for tile in iter_wsi_tile_records(...):
  │           • verify_no_double_rescaling() on first tile
  │           • TiledQcAccumulator.update(tile.rgb_tile)
  │             (accumulates exact pixel-weighted tissue/artefact/exposure counts,
  │              running grayscale & per-channel RGB sums + sum-of-squares, Laplacian variance)
  │     └── qc = qc_acc.finalize(ingested, meta, ...)
  │
  ├── Canvas Budget Allocation
  │     ├── If lw * lh <= max_canvas_pixels: allocate full visualization canvases
  │     └── Else: allocate bounded RGB thumbnail canvas (<= max_canvas_pixels) ONLY;
  │               set full-res prob/mask canvases to None (O(1) memory)
  │
  ├── PASS 2 — Streaming Inference, Collagen OD, Entropy & Measurements (O(1) tile RAM)
  │     └── for tile in iter_wsi_tile_records(...):
  │           • Paste tile into full canvas OR downsampled bounded thumbnail
  │           • Eligible tissue mask on current tile
  │           • Single-pass LANCZOS rescaling (tile_mpp -> 4.1 um/px) if needed
  │           • Frozen U-Net inference on current tile (no gradient graph)
  │           • Accumulate exact binary Shannon entropy sum:
  │               H(p) = -[p log2(p) + (1-p) log2(1-p)] / ln(2)
  │           • Classical Masson Trichrome collagen OD mask on current tile
  │           • Increment scalar integer pixel counters:
  │               whole_px, eligible_tissue_px, fib_whole_px, fib_tissue_px,
  │               col_whole_px, col_tissue_px, inter_tissue_px
  │           • Discard tile arrays immediately after each iteration
  │
  ├── Aggregation & Reliability (Zero Full-Canvas Dependency)
  │     ├── aggregate_tiled_measurements(...) -> exact um2, mm2, ± uncertainty, %
  │     └── assess_prediction_reliability(
  │             qc,
  │             probability_map=fib_prob_canvas,  # may be None on large WSI
  │             mean_entropy_override=entropy_sum / max(1, whole_px),
  │             probability_produced=run_unet,
  │         )
  └── Structured Provenance Payload (`streaming_mode=True`, `full_canvas_built=bool`)
```

---

## 3. Exactness Guarantees

- **Zero Tile Overlap / Zero Pixel Loss:** `iter_wsi_tile_records()` partitions the selected level into exact non-overlapping tiles including partial right/bottom edge tiles (verified on `600×530` with `tile_size=256` -> exact `318,000` pixels across `9` tiles).
- **Exact Streaming QC Parity:** `TiledQcAccumulator` computes exact population mean and standard deviation from running first and second moments ($\sum x, \sum x^2$) rather than averaging tile-level standard deviations, matching `evaluate_tiled_quality_control` within $10^{-6}$.
- **Exact Streaming Entropy Parity:** Mean binary entropy is summed pixel-by-pixel across all tiles and divided by total level pixels, matching full-canvas mean entropy without allocating a `float32` canvas of size `H × W`.
- **Single-Pass Rescaling Guard Preserved:** `verify_no_double_rescaling()` executes on Pass 1 tile 0 to prevent accidental double-scaling between pyramid level selection and U-Net target MPP rescaling.
- **No Unverified Claims:** Streaming performance has been benchmarked on synthetic multi-level anisotropic pyramidal TIFFs up to `4096×4096` (64 tiles; see `STAGE5A_MEMORY_BENCHMARK.md`). Real clinical scanner slides (`.svs`, `.ndpi`, `.mrxs`, `.scn`, `.bif`) have not yet been benchmarked on disk due to absence of authorized scanner files in the workspace.
