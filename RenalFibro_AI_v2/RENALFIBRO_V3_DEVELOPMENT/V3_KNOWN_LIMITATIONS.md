# RenalFibro-AI v3 — Known Limitations & Explicit Non-Claims

**Date (UTC):** `2026-11-19`

---

## 1. Scientific & Clinical Limitations

1. **Research-Use Only — Not Clinically Validated:** RenalFibro-AI v3 is NOT a medical device, is NOT approved for clinical diagnosis or patient management, and does NOT generate validated Banff (`ci`, `ct`, `cg`, `cv`) or IFTA clinical grades.
2. **Frozen RENFAST Baseline Domain Boundary:** The frozen fibrosis U-Net (`checkpoint_best.pt`) was trained and evaluated on RENFAST Masson's Trichrome images at `~4.1 µm/px` (`10` filename families in test set). Biological accuracy across external scanners, hospitals, stains, or magnifications has NOT been established.
3. **Renal Compartment Models UNAVAILABLE:** No trained or validated multi-class renal compartment model exists in the workspace. Cortical fibrosis, interstitial fibrosis, medullary fibrosis, and glomerular/tubular/vascular area measurements remain strictly `UNAVAILABLE` unless caller-supplied expert reference masks are provided.
4. **Collagen Staining Is Not Collagen Concentration:** Ruifrok-Johnston optical-density staining area reflects dye-positive pixels only (`CLASSICAL_ESTIMATE`) and is NOT a direct measurement of total collagen mass or biochemical concentration.
5. **Molecular Integration Is Non-Causal & Image-to-Gene Prediction Is Disabled:** Measured bulk RNA-seq and spatial Visium analyses report statistical associations (`STATISTICALLY_ASSOCIATED`), not causality. Visium spots represent multi-cellular mixtures (not single cells). Image-to-gene prediction (`Stage V3-G`) is permanently disabled.

## 2. Engineering & Operational Limitations

1. **Untested Commercial Scanner Formats:** `.ndpi`, `.mrxs` (multi-file `.dat` bundles), `.scn`, `.bif`, and real clinical `.svs` captures are registered in ingestion code but have NOT been tested on real scanner hardware due to absence of authorized files.
2. **Untested Multi-Gigabyte Clinical WSI Throughput:** Streaming memory scaling (`O(1)` tile buffer, `2.26 MB` flat peak across 4–64 tiles) was verified on synthetic pyramidal TIFFs up to `4096×4096`; real `50,000×50,000` clinical WSIs remain unbenchmarked.
3. **Untested Real Optical Stage-Micrometer Captures:** Stage-micrometer calibration and uncertainty propagation have been tested synthetically only.
4. **Local Hash-Chain Storage Only:** SQLite and JSONL provenance chains are local tamper-evident logs, not externally anchored immutable ledgers.
5. **Minor Upstream Library Deprecation:** `scipy.io.mmread` emits a future SciPy `1.20` deprecation warning (`spmatrix` → `sparray`) when loading `.mtx` directories.
