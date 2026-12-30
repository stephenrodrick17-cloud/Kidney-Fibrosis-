# RenalFibro-AI v2 — Data Quality and Permission Report

**Date:** 2026-11-19  
**Rule:** Openly accessible or publicly downloadable data is **never** treated as unrestricted for commercial deployment or patent-filing embodiments.

---

## 1. Permission and Licensing Status

| Asset | Licence / Terms Status | Risk Level | Permitted Action Now |
|---|---|---|---|
| **RENFAST Dataset (`m2t49zf6xr-1.zip`)** | Blank licence field on Mendeley; no licence file in ZIP; blank `PHASEA_PERMISSION_RECORD.md` | **HIGH (Blocker)** | Read-only baseline reproduction & unit verification only; **NO retraining for commercial/patent release**. |
| **Frozen U-Net Checkpoints (`checkpoint_best.pt`, `PHASEC_UNET_seed_20261122/23`)** | Derived from RENFAST; inherits RENFAST status | **HIGH (Blocker)** | Read-only baseline inference & comparison (`EXPLORATORY` / `RESEARCH USE ONLY`); **NO redistribution or clinical use**. |
| **KPMP Local Assets (`58` SVS, `41` Visium, `11` PAS Seg, `16410`/`16420`)** | Catalog `Access=open`; commercial/patent terms unstated (`8/24` Stage 1d files lack DOI; `16` have `CC BY 4.0` DOI) | **HIGH (Blocker)** | Local exploratory evaluation & pipeline software testing only; obtain KPMP DUA/reuse confirmation before external validation or filing. |
| **External Public Candidates (`Stage EXT`)** | `Zenodo 4299694` (`CC BY 4.0`, glomeruli-only), `patologiivest` (`CC BY-NC-SA 4.0`), Kaggle (`Unknown`/`MIT`, no fibrosis labels) | **BLOCKED** | `0` eligible external fibrosis datasets; do not download. |
| **Software Dependencies** | Python (`PSF-2.0`), PyTorch/torchvision (`BSD-3-Clause`), NumPy/SciPy (`BSD`), MONAI (`Apache-2.0`), Pillow (`MIT-CMU`), ReportLab (`BSD`), **OpenSlide (`LGPL-2.1-only` + bundled `GPL-2.0` terms)** | **MEDIUM** | Safe for local research; legal review required on `OpenSlide` LGPL/GPL bundling before commercial distribution. |

---

## 2. Data Quality & Calibration Issues

1. **Missing Physical Scale:** RENFAST (`512×512` PNGs), user JPEGs, and `V13U21-399` fullres Visium TIFF lack `µm/px` spacing. By contrast, all `58` KPMP `.svs` slides carry verified OpenSlide `mpp-x`/`mpp-y` (`0.2527–0.262968 µm/px` at `40×`) across three ScanScope IDs (`SS7032`, `SS12093`, `SS12092`).
2. **Colour / Stain Drift (`UNUSUAL` RGB Flag):** `36/41` KPMP Visium images (`87.8%`) and `2/2` user trichrome uploads triggered `|z| > 3.0` on RENFAST training RGB statistics. Image-colour hue quartiles confounded Stage FA gene associations (`eta^2 = 0.0757 > max gene rho^2 = 0.0331`).
3. **Focus & Predicted-Area Anomalies:** `25/40` KPMP Phase B regions triggered low-focus (`Laplacian variance < 50`), and `27/40` triggered `<1%` or `>80%` predicted area (`9/41` Visium slides `<1%`).
4. **Annotation Provenance Gaps:** `250` colliding duplicates + `127` family-overlap exclusions in RENFAST; `0` confirmed expert interstitial fibrosis masks on KPMP; `IFTA` v1 vs. v2 README conflict in `Seg_Masks_Features` on `PAS` slides.
5. **Reconciled Checkpoints (`20261122`, `20261123`):** Filesystem timestamps confirm `2026-11-16` creation; `20261122`/`20261123` are PRNG seed numbers (`PHASEC_run.py` line 38), not future dates.
