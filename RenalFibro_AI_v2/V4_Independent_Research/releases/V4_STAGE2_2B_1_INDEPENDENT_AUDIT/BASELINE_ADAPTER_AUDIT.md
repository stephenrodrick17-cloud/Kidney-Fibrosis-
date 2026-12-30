# Stage 2.2B.1 Frozen Model Adapter Forensic Audit
**Document ID:** `AUDIT-ADAPTER-STAGE2-2B-1-V4`  
**Stage:** Stage 2.2B.1 — Independent WSI Engine Forensic Audit  
**Target Release Under Audit:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Deep Learning & Model Governance Audit (RUO)

---

## 1. Frozen Baseline Checkpoint Integrity

- **Checkpoint File:** `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`
- **File Size:** 31,058,489 bytes (29.62 MB)
- **Authoritative Baseline SHA-256:**
  `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- **Current Audited SHA-256:**
  `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- **Status:** **IDENTICAL & UNCHANGED.** Zero byte drift or modification.

---

## 2. Model Architecture & Parameter Freezing Audit

```python
# Inspected in src/wsi/streaming.py:
model = UNetBaseline(dropout_p=0.0).to(self.device)
state = torch.load(self.checkpoint_path, map_location=self.device, weights_only=True)
...
model.load_state_dict(state_dict)
model.eval()
for param in model.parameters():
    param.requires_grad = False
```

- **Architecture Definition:** `fibrosis_segmentation.architectures.UNetBaseline` (3-channel RGB in, 1-channel logit out, 4-stage encoder-decoder).
- **Total Network Parameters:** 7,761,985 parameters.
- **Trainable Parameters:** **0 parameters** (`requires_grad == False` on 100% of tensors).
- **Execution Mode:** Strictly evaluated under `torch.no_grad()`.
- **Checkpoint Overwrites / Disk Writes:** Zero.

---

## 3. Preprocessing & Input Calibration Audit

### 3.1 Pixel Normalization
- **Adapter Preprocessing:** Input RGB `uint8` $[0, 255]$ array is cast to `float` and divided by $255.0 \implies [0.0, 1.0]$.
- **Authoritative Baseline Preprocessing (`baseline_loader.py`):** Divides by $255.0 \implies [0.0, 1.0]$.
- **Status:** **EXACT MATCH.**

---

## 4. CRITICAL AUDIT FINDING: Target MPP & Resolution Calibration Mismatch

While the adapter functions mathematically, the independent audit identifies a critical discrepancy between the training resolution of the baseline model and the WSI adapter's default tile extraction:

1. **Baseline Authoritative Pipeline (`src/fibrosis_segmentation/baseline_loader.py`):**
   - Explicitly rescales every incoming patch to **`target_mpp = 0.50 um/px`** before tile extraction.
   - Authoritative tile size is **$512 \times 512 \text{ px}$** at $0.50 \ \mu\text{m/px}$ (representing a physical field of view of $256 \times 256 \ \mu\text{m}$).
2. **WSI Streaming Adapter (`src/wsi/streaming.py` & `src/wsi/extractor.py`):**
   - By default, extracts tiles at **Level 0** without checking native MPP or rescaling to $0.50 \ \mu\text{m/px}$.
   - On standard 40x brightfield scans (e.g. Aperio SVS at $0.2527 \ \mu\text{m/px}$), an extracted tile of $1024 \times 1024 \text{ px}$ covers a physical area of $258.8 \times 258.8 \ \mu\text{m}$.
   - Because `UNetBaseline` is fully convolutional, it evaluates without throwing a dimension error. However:
     - The convolutional filters observe histological features (collagen fibrils, glomeruli) at **twice the pixel scale** (half the physical feature density per receptive field) relative to the $0.50 \ \mu\text{m/px}$ training domain.
     - Alternatively, if Level 1 is extracted ($d_1 = 4.0$, $1.01 \ \mu\text{m/px}$), the resolution is half the training resolution.

### Risk & Recommendation for Stage 2.2C
For Stage 2.2C, the WSI engine must incorporate resolution-aware tile extraction:
$$\text{level\_target} = \arg\min_k |\mathrm{mpp}_k - \mathrm{mpp}_{\text{target}}|$$
or apply an on-the-fly isotropic rescaling step to guarantee that input patches match the native $0.50 \ \mu\text{m/px}$ domain of the fibrosis model.
