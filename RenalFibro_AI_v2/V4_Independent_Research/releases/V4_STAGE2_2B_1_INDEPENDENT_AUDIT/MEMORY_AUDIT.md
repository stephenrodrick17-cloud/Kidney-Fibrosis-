# Stage 2.2B.1 Streaming & Memory Architecture Forensic Audit
**Document ID:** `AUDIT-MEM-STAGE2-2B-1-V4`  
**Stage:** Stage 2.2B.1 — Independent WSI Engine Forensic Audit  
**Target Release Under Audit:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Performance, Resource & Scalability Audit (RUO)

---

## 1. Executive Summary & Design Envelope
The Stage 2.2B architecture was tasked with processing whole-slide biopsy images within a strict **4 GB host RAM** envelope. This independent audit investigated the memory behavior of both the tile streaming generator and the spatial prediction reconstructor.

---

## 2. Tile Extraction: Verified Bounded Generator
- **Module:** `src/wsi/extractor.py` (`stream_tiles`)
- **Mechanism:** Python generator lazily reads and yields a single $(1024, 1024, 3)$ tile at a time.
- **Observed Peak RAM during Streaming:** **$< 160 \text{ MB}$** process-wide.
- **Garbage Collection:** Explicit `del tile` and `gc.collect()` cadence prevents tile buffer accumulation.
- **Verdict:** **PASS.** Tile extraction memory is genuinely bounded and independent of slide dimensions.

---

## 3. CRITICAL AUDIT FINDING: Unbounded RAM Allocation in Prediction Reconstructor

While tile extraction is memory-bounded, the independent audit reveals an architectural discrepancy in prediction reconstruction:

### 3.1 Code Inspection of `WSIPredictionReconstructor`
In `src/wsi/reconstruction.py`:
```python
# Lines 84-89:
if self.num_classes == 1:
    self.prob_accumulator = np.zeros((self.height, self.width), dtype=self.dtype)
else:
    self.prob_accumulator = np.zeros((self.height, self.width, self.num_classes), dtype=self.dtype)

self.weight_accumulator = np.zeros((self.height, self.width), dtype=self.dtype)
```
- Both `prob_accumulator` and `weight_accumulator` are instantiated as **monolithic in-memory NumPy arrays** (`np.zeros`).
- While `MemmapCanvasManager` was developed in `src/wsi/storage.py` and passed standalone unit tests, `WSIStreamingPipeline` currently instantiates `WSIPredictionReconstructor` with default in-memory NumPy arrays!

### 3.2 Memory Scaling Analysis across Biopsy Dimensions

| Biopsy Slide Scenario | Canvas Dimensions ($H \times W$) | Total Pixels | Float32 Canvases (Prob + Weight) | Reconstructor RAM Required | Status vs 4 GB Limit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Stage 2.2B Benchmark** | $4096 \times 4096$ | $16.78 \text{ Mpx}$ | $2 \times 64 \text{ MB}$ | **151.0 MB** | PASS ($< 4 \text{ GB}$) |
| **Moderate Needle Biopsy** | $20,000 \times 15,000$ | $300.0 \text{ Mpx}$ | $2 \times 1.12 \text{ GB}$ | **2.24 GB** | PASS ($< 4 \text{ GB}$) |
| **Full Clinical Biopsy WSI** | $67,761 \times 39,437$ | $2,672 \text{ Mpx}$ | $2 \times 9.95 \text{ GB}$ | **21.38 GB** | **VIOLATION ($> 4 \text{ GB}$)** |
| **Maximum KPMP Scan** | $195,312 \times 65,821$ | $12,855 \text{ Mpx}$ | $2 \times 47.89 \text{ GB}$ | **102.84 GB** | **VIOLATION ($> 4 \text{ GB}$)** |

### 3.3 Root Cause of Previous "Passing" Benchmark
The Stage 2.2B performance benchmark passed with $151.0 \text{ MB}$ peak RAM because the benchmark fixture was run on a synthetic canvas of $4096 \times 4096 \text{ px}$. It was not tested on a full $67,761 \times 39,437 \text{ px}$ canvas.
If a full-slide reconstruction were executed in RAM on the Aperio slide, it would require $21.38 \text{ GB}$, causing host paging or an OOM crash.

---

## 4. Corrective Architecture Plan for Future Release
To fulfill the 4 GB limit on true clinical WSIs, `WSIPredictionReconstructor` must accept `MemmapCanvasManager` views for its accumulators:
```python
if use_memmap:
    self.prob_mgr = MemmapCanvasManager((self.height, self.width), dtype=self.dtype)
    self.weight_mgr = MemmapCanvasManager((self.height, self.width), dtype=self.dtype)
    self.prob_accumulator = self.prob_mgr.get_view()
    self.weight_accumulator = self.weight_mgr.get_view()
```
This ensures accumulator writes stream directly to disk cache, holding active RAM under $500 \text{ MB}$.
