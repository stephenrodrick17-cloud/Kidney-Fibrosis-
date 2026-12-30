# Stage 5A — Streaming WSI Memory & Runtime Benchmark

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Benchmark Script:** `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\scratch\stage5a_benchmark_and_verify.py`  
**Raw Measurements JSON:** `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\scratch\stage5a_benchmark_results.json`  
**Test Hardware:** Windows 11, Python `3.13.1`, PyTorch `2.7.1+cu118`, `15.82 GB` system RAM, CPU inference mode (`_FastDeterministicModel` used to isolate WSI streaming I/O, QC, collagen OD, entropy, and measurement overhead).

---

## 1. Benchmark Protocol

Synthetic 2-level anisotropic pyramidal TIFFs (`mpp_x = 0.5 µm/px`, `mpp_y = 1.0 µm/px`, `pixel_area = 0.5 µm²`) were generated at three increasing spatial scales (`1024×1024`, `2048×2048`, and `4096×4096`, spanning a **16× increase in pixel count** and tile count from `4` to `64` tiles at `tile_size = 512`).

Each slide was evaluated under two measurements:
1. **End-to-End Streaming Pipeline (`run_analysis_pipeline(..., wsi_processing_mode="tiled", max_canvas_pixels=262_144)`):** Forces `full_canvas_built=False` (bounded thumbnail canvas only) so peak Python heap (`tracemalloc`), end heap, wall-clock runtime, physical area accuracy, and reliability verdict are measured in true large-WSI streaming mode.
2. **Direct Tile-Loading Comparison (`iter_wsi_tile_records` generator vs. legacy `list(iter_wsi_tile_records(...))`):** Directly quantifies peak tile-buffer RAM reduction relative to the pre-Stage-5A `BUG-03` implementation.

---

## 2. Measured Results

### A. End-to-End Streaming Pipeline (`full_canvas_built = False`, `streaming_mode = True`)

| Level-0 Dimensions | File Size (MB) | Tiles (`512×512`) | Wall Time (s) | Peak Python Heap (`tracemalloc`, MB) | Post-Run Heap (MB) | Exact Whole Area ($\text{mm}^2$) | Eligible Tissue Area ($\text{mm}^2$) | Reliability Tier (Reject?) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `1024×1024` | 3.751 | 4 | 1.226 | **33.61** | 0.81 | `0.524288` | `0.401408` | `UNCERTAIN` (`False`) |
| `2048×2048` | 15.001 | 16 | 3.516 | **33.62** | 0.82 | `2.097152` | `1.605632` | `UNCERTAIN` (`False`) |
| `4096×4096` | 60.003 | 64 | 12.230 | **33.68** | 0.89 | `8.388608` | `6.422528` | `UNCERTAIN` (`False`) |

### B. Direct Tile-Iterator Peak Memory: Streaming Generator vs. Pre-Stage-5A `list(...)`

| Level-0 Dimensions | Tiles | Streaming Generator Peak (`tracemalloc`, MB) | Legacy `list(...)` Peak (`tracemalloc`, MB) | Tile-Buffer Peak RAM Reduction |
| :--- | ---: | ---: | ---: | ---: |
| `1024×1024` | 4 | **2.26 MB** | 3.76 MB | **39.9%** |
| `2048×2048` | 16 | **2.26 MB** | 12.77 MB | **82.3%** |
| `4096×4096` | 64 | **2.26 MB** | 48.79 MB | **95.4%** |

---

## 3. Engineering Conclusions & Honest Caveats

1. **$O(1)$ Bounded Streaming Memory Verified:** Across a **16× increase** in WSI pixel area (`1.05M → 16.78M` pixels), end-to-end streaming peak Python heap rose by only **0.07 MB** (`33.61 MB → 33.68 MB`), and tile-iterator peak memory stayed completely flat at **2.26 MB** vs. linear $O(N_{\text{tiles}})$ growth to **48.79 MB** (`95.4%` reduction at 64 tiles).
2. **Exact Physical Scaling Verified:** Measured whole-image areas scaled by exact integer factors (`0.524288 → 2.097152 → 8.388608 mm²`, exact to 6 decimal places for `mpp_x=0.5, mpp_y=1.0`).
3. **False `REFUSED` Defect Eliminated:** All three `full_canvas_built=False` streaming runs returned `reliability_tier='UNCERTAIN'`, `rejection_recommended=False` (correctly reflecting synthetic RGB OOD warnings without falsely emitting `REFUSED` due to omitted full probability canvas).
4. **Measurement Limitations:**
   - Windows `GetProcessMemoryInfo` ctypes probe returned `-1.0` in this run (`psapi` signature fallback); Python heap measurements come directly from `tracemalloc.get_traced_memory()`. Native C/OpenSlide library allocations outside Python's allocator are not included in `tracemalloc`.
   - Real multi-gigabyte clinical scanner WSIs (e.g., `50,000×50,000` `.svs`/`.ndpi`/`.mrxs`) have not yet been benchmarked because no authorized real scanner WSIs are present in this workspace.
