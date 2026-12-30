# WSI Tile Extraction Specification
**Document ID:** `SPEC-WSI-TILE-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Technical Architecture Specification (RUO)

---

## 1. Objective & Design Rationale
Whole-slide histology images exceed standard host RAM (frequently $60,000 \times 40,000$ to $200,000 \times 70,000$ pixels, representing 10 GB to 45 GB uncompressed 24-bit RGB per slide). Direct monolithic image loading causes Out-of-Memory (OOM) operating system crashes.

This specification defines the deterministic tiled windowing engine that streams manageable spatial patches through memory while guaranteeing 100% spatial coverage.

---

## 2. Geometric Tile Parameters
- **Tile Size ($T$):** Default $1024 \times 1024 \text{ px}$ (configurable, e.g. $512 \times 512 \text{ px}$).
- **Stride ($S$):** Default $896 \text{ px}$ (for $1024$ tile) or $448 \text{ px}$ (for $512$ tile).
- **Overlap ($O = T - S$):** Default $128 \text{ px}$ ($12.5\%$ overlap) or $64 \text{ px}$.
- **Target Level ($k$):** Pyramid level to extract (default $k=0$ for native 40x resolution).

---

## 3. Deterministic Tile Identifier Scheme
Every extracted tile receives a globally unique, reproducible, human- and machine-readable identifier:

$$\mathbf{ID} = \texttt{\{slide\_id\}\_L\{level\}\_x\{x0:06d\}\_y\{y0:06d\}\_tile\{tile\_idx:06d\}}$$

- `slide_id`: Sanitized base name of the slide.
- `level`: Extraction pyramid level ($0$ to $L-1$).
- `x0`, `y0`: Level 0 top-left anchor coordinates in pixels.
- `tile_idx`: 0-indexed raster order counter ($0, 1, \dots, N_{\text{total}} - 1$).

Example:
`1981e918-d8d5-4951-83d1-45a8fce9fc09_S-2010-012948_PAS_2of2_L0_x000896_y001792_tile000042`

---

## 4. Boundary and Partial Tile Handling
When canvas dimensions $W$ or $H$ are not integer multiples of stride $S$:
1. **Grid Bounding:** Tiling continues up to $\lceil W / S \rceil$ and $\lceil H / S \rceil$.
2. **Edge Truncation:** Unpadded extracted image width is $W_{\text{ext}} = \min(T, W - X)$, and height is $H_{\text{ext}} = \min(T, H - Y)$.
3. **Padding Policy:**
   - Boundary tiles where $W_{\text{ext}} < T$ or $H_{\text{ext}} < T$ are flagged with `is_padded = True`.
   - The tile is padded to full $(T, T, 3)$ using constant background fill $(255, 255, 255)$ (standard brightfield glass).
   - `pad_right = T - W_{\text{ext}}` and `pad_bottom = T - H_{\text{ext}}` are recorded in tile metadata.
   - During reconstruction, padded margins are strictly masked out to prevent artificial border features from contaminating the probability field.
