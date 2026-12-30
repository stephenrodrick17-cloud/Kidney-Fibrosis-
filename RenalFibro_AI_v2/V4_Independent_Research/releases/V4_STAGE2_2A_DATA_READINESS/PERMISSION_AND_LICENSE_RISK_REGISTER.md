# RenalFibro-AI V4 — Data Permission and License Risk Register

**Document Version**: 4.0.0  
**Status**: ACTIVE LEGAL & ETHICAL GOVERNANCE REGISTER  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Governing Rule**: Public accessibility or open catalog access is **NOT** treated as commercial productization, patent embodiment, or unrestricted derivative model training permission.  

---

## 1. Dataset & Checkpoint Legal Risk Registry

| Asset Name | Primary Source & Identifier | Observed License Status | Legal / IP Risk Assessment | Permitted Research Scope | Path to Resolution / Required Action |
|---|---|---|---|---|---|
| **RENFAST Fibrosis & Vessel Benchmark** | Mendeley Data DOI `10.17632/m2t49zf6xr.1`, v1 | **Blank license field** on Mendeley record; 0 license file in archive | **HIGH RISK**: Derivative models trained on this dataset cannot be commercialized, patented, or distributed without clear copyright grant. | **Internal research benchmarking only.** | Obtain written statement from RENFAST authors confirming CC BY or explicit permissive research/commercial terms. |
| **Frozen Baseline U-Net Checkpoints** | `checkpoint_best.pt` (`674b...bcbb`) & Phase C seeds | Weights trained exclusively on RENFAST | **HIGH RISK**: Inherits RENFAST unresolved status; cannot be included in commercial runtime. | **Frozen internal research baseline only.** | Replace baseline weights in production release with model trained on verified CC BY or institutional hospital cohort. |
| **KPMP Local Whole Slide Images** | KPMP Kidney Tissue Atlas (`34` TRI, `16` PAS, `6` HE, `2` TOL) | `atlas_repository_filelist-20261105.csv` notes `Access=open` | **MODERATE RISK**: KPMP Data Use Agreement permits academic research; commercial/patent redistribution terms are unstated. | **Exploratory research, WSI pipeline validation.** | Review official KPMP DUA and Atlas Terms of Use; secure written confirmation for downstream commercial/patent use. |
| **KPMP PAS Automated Segmentation Masks** | KPMP `Seg_Masks_Features` (11 packages) | Automated DL predictions with QC | **MODERATE RISK**: Same as KPMP WSIs; furthermore, masks are machine-generated with known v1/v2 conflicts. | **Architecture exploration only.** | Do not treat as human ground truth; use for exploratory architecture design only. |
| **KPMP Visium Spatial Transcriptomics** | KPMP 10x Genomics Visium (41 libraries) | Stage 1d (`16` packages link to CC BY 4.0 DOIs; `8` lack DOI) | **MODERATE RISK**: Unverified DOIs on subset; not validated for brightfield histology ground truth. | **Spatial transcriptomic correlation studies only.** | Audit individual repository deposit terms before publication. |
| **User-Uploaded Sample Images** | Session upload (`media_1795233174672_824b6430.jpg`) | User interactive upload; origin publication unknown | **LOW (INTERNAL) / HIGH (EXTERNAL)**: Unverified copyright; cannot be packaged into public repository. | **Scratch / offline test tile only.** | Exclude from public software distribution; replace with CC0 or internally generated synthetic phantom. |

---

## 2. Software Runtime & Library License Audit

| Software Library | Version Installed | Declared License | Redistribution / Patent Caution |
|---|---|---|---|
| **Python** | 3.13.1 | PSF-2.0 | Permitted for commercial use; include PSF copyright notice. |
| **PyTorch / torchvision** | 2.7.1+cu118 / 0.22.1 | BSD-3-Clause | Permitted with attribution; retain BSD copyright notice. |
| **OpenCV (`opencv-python`)** | 4.11.0 | Apache-2.0 | Permitted with attribution; patent grant included in Apache 2.0. |
| **NumPy / SciPy** | 2.2.3 / 1.18.1 | BSD-3-Clause | Permitted with attribution. |
| **Pillow (`PIL`)** | 11.1.0 | MIT-CMU | Permitted with attribution. |
| **OpenSlide (`openslide-python` / bin)** | 1.4.7 / 4.0.1.2 | **LGPL-2.1-only** (+ bundled GPL/BSD) | **COPYLEFT REVIEW REQUIRED**: If compiled into standalone binary distributions, dynamic linking must be strictly preserved to comply with LGPL 2.1. |
| **PyPDF (`pypdf` / ReportLab)** | Standard Lib / 4.4.10 | ReportLab: BSD | Permitted with attribution. |

---

## 3. Governance Conclusion
No dataset currently residing in `D:\patent\` possesses unambiguous, verified commercial or patent-filing clearance. All modeling and architecture designs in Stage 2.2A must remain strictly in **RESEARCH USE ONLY (RUO)** mode until dataset licenses are formally resolved or replaced with cleanly licensed institutional data.
