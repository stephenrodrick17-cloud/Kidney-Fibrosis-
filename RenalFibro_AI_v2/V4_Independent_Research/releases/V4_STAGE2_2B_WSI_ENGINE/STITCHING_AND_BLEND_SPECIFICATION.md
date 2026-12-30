# WSI Prediction Stitching and Seam-Aware Blending Specification
**Document ID:** `SPEC-WSI-STITCH-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Technical Architecture Specification (RUO)

---

## 1. Problem Definition: The Boundary Tile Seam Effect
Convolutional neural networks (including the frozen baseline U-Net) suffer from degraded predictive accuracy near tile boundaries due to zero-padding artifacts, receptive field cutoff, and edge distortion. If adjacent tiles are assembled using simple boxcar (unweighted) stitching:
1. Sharp discontinuities ("checkerboard seams") appear at tile edges.
2. Interstitial fibrosis and collagen fibers crossing tile borders are artificially fractured or duplicated.
3. Compartment contours (glomeruli, tubular basements) exhibit linear step artifacts.

---

## 2. Mathematical Blending Formulation
To eliminate tile edge seams, RenalFibro-AI V4 applies smooth 2D windowed spatial accumulation.

### 2.1 2D Cosine Blending Window (Default)
For a tile of size $N \times N$, a 1D half-wave sinusoidal bell is defined over $n \in \{0, 1, \dots, N-1\}$:
$$w(n) = \sin\left(\frac{\pi (n + 0.5)}{N}\right) + \epsilon$$
where $\epsilon = 10^{-4}$ prevents numerical underflow at the absolute boundary.
The separable 2D spatial weighting window is:
$$W(x, y) = w(x) \cdot w(y)$$

### 2.2 2D Hann Blending Window (Alternative)
$$w_{\text{hann}}(n) = 0.5 \left(1 - \cos\left(\frac{2\pi (n + 0.5)}{N}\right)\right) + \epsilon$$
$$W_{\text{hann}}(x, y) = w_{\text{hann}}(x) \cdot w_{\text{hann}}(y)$$

### 2.3 Normalized Spatial Accumulation
For each pixel $(x, y)$ on the slide canvas receiving overlapping predictions from a set of intersecting tiles $\mathcal{I}_{(x, y)}$:

$$\mathbf{A}_{\text{prob}}(x, y) = \sum_{i \in \mathcal{I}_{(x, y)}} W_i(x_{\text{loc}}, y_{\text{loc}}) \cdot P_i(x_{\text{loc}}, y_{\text{loc}})$$
$$\mathbf{A}_{\text{weight}}(x, y) = \sum_{i \in \mathcal{I}_{(x, y)}} W_i(x_{\text{loc}}, y_{\text{loc}})$$

The final normalized probability field is:
$$\hat{P}(x, y) = \begin{cases}
\dfrac{\mathbf{A}_{\text{prob}}(x, y)}{\mathbf{A}_{\text{weight}}(x, y)}, & \text{if } \mathbf{A}_{\text{weight}}(x, y) > 0 \\
0.0, & \text{otherwise}
\end{cases}$$

---

## 3. Mask and Multi-Class Reconstruction Rules
1. **Binary Masks:** Thresholding is strictly deferred until after probability blending:
   $$M_{\text{binary}}(x, y) = \mathbb{I}(\hat{P}(x, y) \ge \tau)$$
   where default $\tau = 0.50$. Hard binary masks are NEVER blended directly.
2. **Multi-Class Compartments:** Continuous probability fields for all $K$ classes are accumulated and normalized independently:
   $$\hat{P}_k(x, y) = \frac{\mathbf{A}_{\text{prob}, k}(x, y)}{\mathbf{A}_{\text{weight}}(x, y)}$$
   The discrete compartment index map is then derived via argmax:
   $$\mathcal{C}(x, y) = \arg\max_{k \in \{0, \dots, K-1\}} \hat{P}_k(x, y)$$
3. **Zero-Weight Detection:** Any canvas pixel where $\mathbf{A}_{\text{weight}}(x, y) == 0$ is flagged as an uncovered void. The test suite enforces that for all valid slides, uncovered pixels = 0 ($100.0\%$ coverage).
