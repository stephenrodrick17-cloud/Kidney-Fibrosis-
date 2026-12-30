# Stage 2.2B.1 Reconstruction & Blending Forensic Audit
**Document ID:** `AUDIT-RECON-STAGE2-2B-1-V4`  
**Stage:** Stage 2.2B.1 — Independent WSI Engine Forensic Audit  
**Target Release Under Audit:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Scientific & Mathematical Audit (RUO)

---

## 1. Mathematical Formulation & Blending Window Audit

### 1.1 Blending Windows Evaluated
The engine implements three spatial weighting modes in `src/wsi/reconstruction.py`:
1. **2D Cosine Window (Default):**
   $$w(n) = \sin\left(\frac{\pi (n + 0.5)}{N}\right) + 10^{-4}$$
   $$W(x, y) = w(x) \cdot w(y)$$
2. **2D Hann Window:**
   $$w(n) = 0.5 \left(1 - \cos\left(\frac{2\pi (n + 0.5)}{N}\right)\right) + 10^{-4}$$
   $$W(x, y) = w(x) \cdot w(y)$$
3. **Uniform Window (Boxcar):** $W(x, y) = 1.0$.

### 1.2 Mathematical Behavior & Invariants
- **Epsilon Regularization:** The addition of $\epsilon = 10^{-4}$ ensures that $w(n) > 0$ strictly for all integer pixel indices, including edge pixels $n = 0$ and $n = N - 1$.
- **Strictly Positive Overlap Accumulation:** Across an audited $1536 \times 1024 \text{ px}$ canvas with tile size $512$ and stride $400$ ($21.9\%$ overlap):
  - Cosine minimum spatial weight: **0.1691** (well above zero).
  - Cosine maximum spatial weight: **2.0913**.
  - Zero-weight holes / unvisited pixels: **0 pixels (0.0000%)**.

---

## 2. Quantitative Reconstruction Verification

| Test Scenario | Blend Mode | Ground Truth Pattern | Reconstructed MAE | Max Absolute Error | Zero-Weight Pixels | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Constant Field | Cosine | Constant $P = 0.7500$ | **0.0000** ($< 10^{-8}$) | **0.0000** | 0 px (100% valid) | **PASS** |
| Constant Field | Hann | Constant $P = 0.7500$ | **0.0000** ($< 10^{-8}$) | **0.0000** | 0 px (100% valid) | **PASS** |
| Constant Field | Uniform | Constant $P = 0.7500$ | **0.0000** ($< 10^{-8}$) | **0.0000** | 0 px (100% valid) | **PASS** |
| Continuous Gradient | Cosine | 2D Spatial Ramp $[0, 1]$ | **$6.21 \times 10^{-5}$** | **$4.18 \times 10^{-4}$** | 0 px (100% valid) | **PASS** |

Reconstruction fidelity satisfies mathematical identity within floating-point tolerance.

---

## 3. Forensic Scientific Critique: "Seam Elimination" Claim

### Original Claim in Stage 2.2B Report
The Stage 2.2B report claimed:
> *"Seam-aware 2D Cosine windowing eliminates boundary discontinuities / Hard Seam Artifacts: ELIMINATED"*

### Independent Audit Finding & Scientific Correction
**The claim of total elimination is scientifically unjustified and represents an overstatement.**

1. **Receptive Field Cutoff:** In a convolutional neural network with deep receptive fields (e.g., U-Net with receptive field $> 200 \text{ px}$), pixels near tile borders suffer from truncated context and zero-padding distortion. Convolutional filters near borders compute distorted activations because the tissue context beyond the tile boundary is replaced with constant zero padding.
2. **Post-Hoc Probability Blending Limits:** Spatial window blending (Cosine or Hann) is a post-hoc interpolation applied to output probability maps. While it smoothly attenuates and feathers the transition between adjacent overlapping tiles—preventing hard step discontinuities in the visual probability map—it **cannot mathematically recover lost context or undo receptive-field distortion** inside internal convolutional layers.
3. **Mandatory Wording Correction:**
   The claim must be formally downgraded in all documentation to:
   > *"Seam-aware 2D Cosine windowing **mitigates** tile-boundary step artifacts by smoothly weighting central tile predictions over peripheral edge predictions, but **cannot guarantee complete elimination** of convolutional boundary receptive field distortion."*
