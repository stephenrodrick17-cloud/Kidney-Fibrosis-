# Stage 2.2B.1 Known Limitations & Risk Register
**Document ID:** `LIM-STAGE2-2B-1-V4`  
**Stage:** Stage 2.2B.1 — Independent WSI Engine Forensic Audit  
**Target Release Under Audit:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Risk Governance & Limitations Register (RUO)

---

## 1. Architectural & Memory Limitations
1. **Unbounded RAM Allocation during Prediction Reconstruction:**
   - In `src/wsi/reconstruction.py`, `WSIPredictionReconstructor` allocates both `prob_accumulator` and `weight_accumulator` as monolithic `float32` arrays in host RAM (`np.zeros`).
   - On full-scale clinical biopsy scans (e.g. Aperio 40x $67,761 \times 39,437 \text{ px}$), this requires **$21.38 \text{ GB}$ of RAM**, exceeding the $4 \text{ GB}$ workstation design budget.
   - `MemmapCanvasManager` (`src/wsi/storage.py`) provides out-of-core disk-backed storage, but is not currently wired as the default storage backend in `WSIStreamingPipeline`.
2. **Receptive Field Edge Discontinuity Mitigation vs. Elimination:**
   - Windowed spatial blending (Cosine or Hann) feathers and smooths output probability transitions across overlapping tile boundaries.
   - It **does not eliminate** internal convolutional zero-padding distortion or the loss of contextual receptive field at tile perimeters. The original claim of "hard seam elimination" has been formally downgraded to "seam artifact mitigation".

---

## 2. Model & Domain Calibration Limitations
1. **Target MPP Resolution Mismatch:**
   - The frozen baseline U-Net (`checkpoint_best.pt`) was trained on patches scaled to **$0.50 \ \mu\text{m/px}$**.
   - The WSI adapter extracts tiles at Level 0 (typically $\approx 0.25 \ \mu\text{m/px}$ on 40x scans). Because `UNetBaseline` is fully convolutional, it evaluates without dimension errors, but operates at twice the optical magnification (halving the physical receptive field) relative to its training domain.
2. **Frozen Model Immutability:**
   - Baseline weights are strictly frozen and cannot be adapted to new stains, illumination drifts, or scanner optics within Stage 2.2.

---

## 3. Data Governance & Regulatory Boundaries
1. **Lack of Documented DUA for Local SVS:**
   - Local slide `1981e918-d8d5-4951-83d1-45a8fce9fc09_S-2010-012948_PAS_2of2.svs` was tested as a 1-tile smoke test, but lacks formal institutional DUA/IRB provenance documentation in `DATA_PERMISSION_REGISTER.md`.
   - Further WSI processing of real biopsy slides is strictly halted until documentation is complete.
2. **Research Use Only (RUO):**
   - RenalFibro-AI V4 is an independent computational research pipeline. It has not received FDA clearance or CE-IVD mark and cannot be used for clinical diagnostic decision-making.
