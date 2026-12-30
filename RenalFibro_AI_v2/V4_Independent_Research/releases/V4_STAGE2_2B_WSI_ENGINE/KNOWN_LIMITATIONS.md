# Stage 2.2B Known Limitations & Operational Constraints
**Document ID:** `LIM-STAGE2-2B-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Risk Governance & Limitations Document (RUO)

---

## 1. Engine Scope Limitations
1. **Infrastructure Only:** Stage 2.2B is strictly a computational tiling, coordinate, and prediction-reconstruction infrastructure. It does NOT implement, train, or validate anatomical segmentation models (glomeruli, tubules, vessels, or interstitium).
2. **Frozen Baseline Preserved:** Inference capabilities are strictly limited to the frozen baseline U-Net (`checkpoint_best.pt`, SHA-256: `674b0045...bcbb`). Zero fine-tuning, retraining, or weight modification was performed.
3. **No Clinical Validation:** This engine has not undergone diagnostic clinical trials, FDA review, or CE-IVD mark certification. It is strictly for Research Use Only (RUO).

---

## 2. Technical & Hardware Constraints
1. **Pyramid Level 0 Resource Demands:** Full-slide 40x reconstruction of massive slides ($>100,000 \text{ px}$ width) requires allocating hundreds of megabytes or gigabytes of disk space for memory-mapped canvas buffers (`np.memmap`). Storage disks must have sufficient free temporary capacity.
2. **OpenSlide Dependency:** Native OpenSlide C libraries are required for vendor proprietary formats (`.svs`, `.ndpi`, `.mrxs`). If OpenSlide is absent, the engine falls back to PIL/TIFF parsers with restricted single-layer decoding.
3. **Stain Variability:** Color normalization (e.g. Macenko/Vahadane) is not applied during raw tile extraction. Stain variation across different laboratories must be accounted for by downstream anatomical models in Stage 2.2C.

---

## 3. Data Governance Constraints
1. **No External Network Requests:** Zero datasets or pretrained weights were downloaded.
2. **Single-Tile Real WSI Smoke Test:** Exactly one local SVS slide was inspected for header verification, and exactly one tile was extracted and scored to verify adapter compatibility. No mass clinical slide processing was conducted.
