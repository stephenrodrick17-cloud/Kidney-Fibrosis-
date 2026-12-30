# Authoritative WSI Coordinate Systems & Transformations Specification
**Document ID:** `SPEC-WSI-COORD-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Technical Architecture Specification (RUO)

---

## 1. Authoritative Coordinate Anchor: Level 0 Cartesian Frame
All geometric operations, tile anchors, compartment masks, and physical measurements are anchored to the **Level 0 (Native Resolution) 2D Cartesian Coordinate System**:
- **Origin $(0, 0)$:** Strictly defined as the **Top-Left corner** of the Level 0 image.
- **X-Axis:** Horizontal column index increasing monotonically from left to right ($0 \le x \le W_0$).
- **Y-Axis:** Vertical row index increasing monotonically from top to bottom ($0 \le y \le H_0$).
- **Units:** Discrete integer pixels or continuous floating-point sub-pixel coordinates.

---

## 2. Pixel Edge vs. Pixel Center Conventions

### 2.1 Discrete Bounding Boxes (Pixel Edge Convention)
Used for tile extraction bounding boxes, raster slicing, and region indexing:
- Pixel $(i, j)$ occupies the spatial area $[i, i+1) \times [j, j+1)$.
- A tile bounding box $[x_0, y_0, x_1, y_1]$ spans width $x_1 - x_0$ and height $y_1 - y_0$.

### 2.2 Sub-Pixel Centers (Pixel Center Convention)
Used for continuous interpolation, centroid calculation, and spatial distance transforms:
- The physical center of pixel $(i, j)$ is at $(i + 0.5, j + 0.5)$.

---

## 3. Mathematical Coordinate Transformations

### 3.1 Level 0 to Pyramid Level $k$
Given downsample factor $d_k \ge 1.0$:
$$\begin{aligned}
x_k &= \frac{x_0}{d_k} \quad (\text{Pixel Edge}) \\
x_k &= \frac{x_0 - 0.5}{d_k} + 0.5 \quad (\text{Pixel Center})
\end{aligned}$$

### 3.2 Pyramid Level $k$ to Level 0
$$\begin{aligned}
x_0 &= x_k \cdot d_k \quad (\text{Pixel Edge}) \\
x_0 &= (x_k - 0.5) \cdot d_k + 0.5 \quad (\text{Pixel Center})
\end{aligned}$$

### 3.3 Tile-Local Coordinates
For a tile whose top-left corner is at $(X_{\text{origin}}, Y_{\text{origin}})$ in level coordinates:
$$\begin{aligned}
x_{\text{local}} &= x_{\text{level}} - X_{\text{origin}} \\
y_{\text{local}} &= y_{\text{level}} - Y_{\text{origin}}
\end{aligned}$$

### 3.4 Physical Micron Scaling
Given Level 0 horizontal and vertical calibration factors $\mathrm{MPP}_x, \mathrm{MPP}_y \ (\mu\text{m/px})$:
$$\begin{aligned}
x_{\mu\mathrm{m}} &= x_0 \times \mathrm{MPP}_x \\
y_{\mu\mathrm{m}} &= y_0 \times \mathrm{MPP}_y
\end{aligned}$$
$$\begin{aligned}
x_0 &= \frac{x_{\mu\mathrm{m}}}{\mathrm{MPP}_x} \\
y_0 &= \frac{y_{\mu\mathrm{m}}}{\mathrm{MPP}_y}
\end{aligned}$$

---

## 4. Round-Trip Reversibility Guarantee
All forward and inverse transformations are verified in the automated test suite (`test_coordinate_round_trip`) to satisfy the identity condition within numerical tolerance:
$$|x_0 - \mathcal{T}^{-1}(\mathcal{T}(x_0))| \le 10^{-6} \text{ px}$$
Physical calibrations preserve floating-point precision without premature integer truncation.
