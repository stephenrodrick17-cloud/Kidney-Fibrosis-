# RenalFibro-AI V4 — Multi-Scale Whole Slide Image (WSI) Integration Blueprint

**Document Version**: 4.0.0-DRAFT  
**Status**: APPROVED DESIGN BLUEPRINT  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Scope**: Tiling, Edge Blending, Coordinate Transforms, Memory Management & CPU/GPU Fallback  

---

## 1. WSI Architectural Pipeline Overview

Whole Slide Images of renal biopsies typically measure between $40,000 \times 30,000$ and $200,000 \times 80,000$ pixels at $40\times$ optical magnification ($0.25\,\mu\text{m/px}$). Storing or processing a multi-gigapixel canvas in contiguous RAM ($>25\text{ GB}$ uncompressed) is technically impossible on standard workstations.

The WSI integration engine operates across a **three-tier multi-scale hierarchy**:

```
[Level 3 / Thumbnail (~10-20 µm/px)] ──> Tissue Detection & Cortex/Medulla Region Masking
                 │
                 ▼
[Level 1 / Intermediate (~1.0 µm/px)] ─> Glomerular Global Candidate Screening
                 │
                 ▼
[Level 0 / Full Resolution (0.25 µm/px)] > Fine Tiled Inference (Tubules, Vessels, Fibrosis)
                 │
                 ▼
[Reconstruction Engine] ────────────────> Seamless Cosine Blending & Whole-Slide Zarr Export
```

---

## 2. Multi-Scale Tiling & Windowing Strategy

### 2.1 Sliding Window Parameters
- **Tile Dimensions**: $W_{\text{tile}} = 1024 \text{ px}$, $H_{\text{tile}} = 1024 \text{ px}$.
- **Stride**: $S = 896 \text{ px}$ (providing an overlap $\Delta = 128 \text{ px}$, $12.5\%$ overlap).
- **Tissue Filtering Pre-Check**: Before dispatching a Level 0 tile to GPU inference, the tile's bounding box is checked against the Level 3 tissue mask. Tiles containing $< 5.0\%$ tissue foreground are skipped immediately, reducing GPU inference load by $60\text{--}80\%$ across empty slide background.

### 2.2 Seamless Edge Blending (Eliminating Grid Seam Artefacts)
Neural networks exhibit boundary edge degradation due to zero-padding in convolutional layers. To ensure seamless mask reconstruction without harsh rectangular seams:
1. Each tile prediction $\mathbf{P}_k(x, y)$ is multiplied by a 2D separable **Cosine/Hanning blending window**:
   $$w(x, y) = \sin\left(\frac{\pi x}{W_{\text{tile}}}\right) \cdot \sin\left(\frac{\pi y}{H_{\text{tile}}}\right)$$
2. Predictions and weights are accumulated into an out-of-core memory-mapped canvas:
   $$\mathbf{Accum}(X, Y) = \sum_k w_k(x, y) \cdot \mathbf{P}_k(x, y)$$
   $$\mathbf{Weight}(X, Y) = \sum_k w_k(x, y)$$
3. The final normalized probability map is:
   $$\mathbf{P}_{\text{WSI}}(X, Y) = \frac{\mathbf{Accum}(X, Y)}{\mathbf{Weight}(X, Y) + \epsilon}$$

---

## 3. Strict Coordinate Transformation Contracts

To prevent spatial misalignment across pyramid downsampling levels:
1. **Authoritative Reference Space**: **Level 0 Physical Slide Coordinates** $(X_0, Y_0)$ in microns ($\mu\text{m}$) from the slide origin $(0, 0)$.
2. **Pyramid Downsampling Matrix**:
   $$\begin{bmatrix} X_L \\ Y_L \\ 1 \end{bmatrix} = \begin{bmatrix} \frac{1}{\text{downsample}_L} & 0 & 0 \\ 0 & \frac{1}{\text{downsample}_L} & 0 \\ 0 & 0 & 1 \end{bmatrix} \begin{bmatrix} X_0 \\ Y_0 \\ 1 \end{bmatrix}$$
3. **Tile Local $\leftrightarrow$ Global Coordinate Mapping**:
   $$X_0 = X_{\text{origin}} + x_{\text{tile}} \cdot \text{downsample}_L$$
   $$Y_0 = Y_{\text{origin}} + y_{\text{tile}} \cdot \text{downsample}_L$$

---

## 4. Out-of-Core Memory Management & I/O Architecture

1. **Storage Backend**: Output segmentation masks and continuous probability maps are serialized to **Zarr format** (chunk size $1024 \times 1024$, Blosc LZ4 compression).
2. **Zero-Copy Streaming**: Tiles are fetched on-the-fly via `openslide.read_region()` into a circular buffer of 16 pinned host memory buffers.
3. **Asynchronous Prefetching**: A multi-threaded producer pre-fetches and pre-processes tile $k+1$ while GPU executes TensorRT/PyTorch inference on tile $k$.
4. **RAM Footprint Guarantee**: Workstation RAM consumption is capped at **$\le 4.0\text{ GB}$** regardless of whether the WSI is 1 GB or 20 GB on disk.

---

## 5. CPU / GPU Execution Fallback

- **Primary Mode (GPU Accelerated)**: PyTorch CUDA / TensorRT FP16 inference (typical speed: 120 tiles/sec on RTX 4080 / A100).
- **Secondary Mode (CPU Fallback)**: Intel OpenVINO / ONNX Runtime with multi-threaded AVX-512 execution. If CUDA OOM occurs or GPU is absent, the pipeline automatically down-throttles batch size to 1, logs a performance warning, and executes without crashing.
- **Fail-Safe Integrity**: Numerical outputs under CPU fallback are mathematically bit-identical within floating-point tolerance ($\epsilon < 10^{-5}$) to GPU inference.
