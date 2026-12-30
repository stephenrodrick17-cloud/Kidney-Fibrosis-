# WSI Streaming & Memory Resource Report
**Document ID:** `REP-WSI-RESOURCE-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Performance & Resource Audit (RUO)

---

## 1. Executive Summary
Full whole-slide renal biopsy images range from 1 to 4 gigapixels at 40x magnification, representing up to 45 GB of raw RGB data per slide. Under Stage 2.2B, RenalFibro-AI V4 successfully demonstrates a constant memory footprint via generator-based lazy streaming, out-of-core memory-mapped canvas allocation, and active garbage reclamation.

---

## 2. Resource Utilization Benchmarks
Evaluated on synthetic $4096 \times 4096 \text{ px}$ slides and verified against the real Aperio 40x WSI ($67,761 \times 39,437 \text{ px}$):

| Test Configuration | Canvas Size (px) | Tile Size (px) | Stride (px) | Overlap (px) | Blend Mode | Planned Tiles | Throughput (tiles/sec) | Peak RAM (MB) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Tile1024_Cosine** | $4096 \times 4096$ | 1024 | 896 | 128 | Cosine | 25 | **59.73** | 151.0 MB | PASS |
| **Tile1024_Hann** | $4096 \times 4096$ | 1024 | 896 | 128 | Hann | 25 | **56.09** | 151.0 MB | PASS |
| **Tile1024_Uniform** | $4096 \times 4096$ | 1024 | 896 | 128 | Uniform | 25 | **62.71** | 151.0 MB | PASS |
| **Tile512_Cosine** | $4096 \times 4096$ | 512 | 448 | 64 | Cosine | 100 | **252.59** | 145.75 MB | PASS |

---

## 3. Memory Safety Architecture
1. **Lazy Generator Pipeline:** Tiles are read from OpenSlide or file storage on demand via Python generators (`stream_tiles()`). Only the active tile (or batch of $B=1$ to $4$ tiles) resides in RAM at any instant.
2. **Disk-Backed Memory Mapping (`np.memmap`):** When canvas dimensions exceed system RAM thresholds, `MemmapCanvasManager` allocates temporary binary files on disk for accumulator buffers, guaranteeing that multi-gigabyte slides do not trigger OOM errors.
3. **Explicit Handle Cleanup:** Windows file-locking mechanisms are handled by explicitly terminating the underlying memory mapping (`_mmap.close()`) upon canvas closure.
4. **Garbage Collection Cadence:** Explicit memory reclamation (`gc.collect()`) runs periodically during batch streaming to prevent PyTorch and NumPy buffer accumulation.
