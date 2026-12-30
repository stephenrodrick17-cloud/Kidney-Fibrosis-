# RENALFIBRO-AI V3-F1.1 — OUT-OF-DISTRIBUTION (OOD) FORENSIC RECONCILIATION

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_1_OOD_RECONCILIATION.md`  
**Audit Date (UTC):** `2026-11-20T05:10:00Z`  
**Audit Target:** Sample `media_1795087389635_7e638a91.jpg` ($583 \times 546$ px) + Full 20-Image Cohort Cross-Check  
**Historical Run 1:** `v3rep_791507eff4e740` (`outputs/v3_sample_7e638a91_rev2/v3_integrated_report.json`)  
**Historical Run 2:** `v3f1_eval_20261119_cohort20` (`V3F1_SAMPLE_MANIFEST.csv`, record `V3F1_USER_001`)  
**Status:** RECONCILED WITH EXACT MATHEMATICAL AND SOURCE-CODE PROOF  

---

## 1. THE DISCREPANCY UNDER INVESTIGATION

Two historical evaluations of sample `7e638a91` produced contradictory RGB OOD classifications under the identical threshold ($|z| > 3.0$):

| Metric | Run 1 (`v3rep_791507eff4e740`) | Run 2 (`V3F1_SAMPLE_MANIFEST.csv`) | Difference (Run 2 $-$ Run 1) |
| :--- | :---: | :---: | :---: |
| **Blue Mean Z-Score ($z_{\text{B\_mean}}$)** | **$+3.0860$** | **$+2.8787$** | $-0.2073$ |
| **Max Absolute Z-Score ($z_{\max}$)** | **$3.0860$** | **$2.8787$** | $-0.2073$ |
| **OOD Decision Threshold** | $3.0000$ | $3.0000$ | $0.0000$ (Identical) |
| **RGB OOD Status** | **`UNUSUAL`** | **`IN_RANGE`** | **State Inversion** |
| **Overall Rejection Recommended** | **`TRUE`** | **`TRUE`** | Invariant (Still Rejected) |

---

## 2. CONTROLLED RE-RUN WITH IDENTICAL INPUTS & REFERENCE STATISTICS

Both computations were independently re-executed using identical inputs, dimensions, masks, preprocessing, and reference statistics:

- **Source Image:** `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795087389635_7e638a91.jpg`
- **Source SHA-256:** `ee610e71152eb08854d36140c80805c882847cb3a2311c0c109d38899b1a28c6`
- **Native Dimensions:** $583\text{ W} \times 546\text{ H}$ ($318,318$ whole-image pixels; $289,832$ foreground pixels with mean RGB $< 245$; $288,813$ eligible tissue pixels after removing $1,019$ dark/ink artefact pixels)
- **Reference Statistics File:** `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json`
- **Reference SHA-256:** `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29`
- **Feature Order:** `["R_mean", "G_mean", "B_mean", "R_sd", "G_sd", "B_sd"]`
- **Exact Reference Parameters (`PHASEC_ood_feature_stats.json`, `Phase A training only`):**
  - $\boldsymbol{\mu}_{\text{train}} = [109.893736,\ 102.454218,\ 112.092660,\ 61.282940,\ 66.704641,\ 63.264136]$
  - $\boldsymbol{\sigma}_{\text{train}} = [27.373896,\ 27.293116,\ 26.972227,\ 15.038888,\ 14.432072,\ 13.748254]$

---

## 3. EXACT ROOT CAUSE: PIXEL-DOMAIN MISMATCH

The numerical discrepancy arises **solely** from which pixels were included when computing the 6-element RGB feature vector:

### Case A — Canonical Platform Pipeline (`src/quality_control/qc_engine.py`, lines 298–299)
Extracts channel means and standard deviations over the **entire unmasked raster canvas** ($318,318$ pixels, including white glass background):
```python
# src/quality_control/qc_engine.py, lines 298-299
ch = np.moveaxis(rgb.astype(np.float64), 2, 0)
rgb_vals = np.array([c.mean() for c in ch] + [c.std() for c in ch], dtype=np.float64)
```
- **Observed Feature Vector:** $[149.3052,\ 144.0727,\ 195.3286,\ 60.9441,\ 59.0079,\ 47.7967]$
- **Standardized Z-Scores:**
  - $z_{\text{R\_mean}} = (149.3052 - 109.8937) / 27.3739 = +1.4397$
  - $z_{\text{G\_mean}} = (144.0727 - 102.4542) / 27.2931 = +1.5249$
  - **$z_{\text{B\_mean}} = (195.3286 - 112.0927) / 26.9722 = \mathbf{+3.0860}$** ($> 3.0$)
  - $z_{\text{R\_sd}} = (60.9441 - 61.2829) / 15.0389 = -0.0225$
  - $z_{\text{G\_sd}} = (59.0079 - 66.7046) / 14.4321 = -0.5333$
  - $z_{\text{B\_sd}} = (47.7967 - 63.2641) / 13.7483 = -1.1250$
- **Result:** $\max |z| = 3.0860 > 3.0 \implies$ **`UNUSUAL`** (reproduces Run 1 `v3rep_791507eff4e740` to 4 decimal places).

### Case B — V3-F1 Batch Evaluation Script (`scripts/run_v3f1_evaluation.py`, lines 395–402)
Extracts channel means and standard deviations over **foreground tissue pixels only** ($\text{mean RGB} < 245$, $289,832$ pixels, excluding $28,486$ white glass pixels):
```python
# scripts/run_v3f1_evaluation.py, lines 395-398
fg_rgb = rgb[fg_mask].astype(np.float64)
r_m, g_m, b_m = fg_rgb.mean(axis=0)
r_s, g_s, b_s = fg_rgb.std(axis=0)
obs_feats = np.array([r_m, g_m, b_m, r_s, g_s, b_s], dtype=np.float64)
```
- **Observed Feature Vector:** $[139.3276,\ 133.7559,\ 189.7387,\ 54.4524,\ 51.3062,\ 46.4614]$
- **Standardized Z-Scores:**
  - $z_{\text{R\_mean}} = (139.3276 - 109.8937) / 27.3739 = +1.0753$
  - $z_{\text{G\_mean}} = (133.7559 - 102.4542) / 27.2931 = +1.1469$
  - **$z_{\text{B\_mean}} = (189.7387 - 112.0927) / 26.9722 = \mathbf{+2.8787}$** ($\le 3.0$)
  - $z_{\text{R\_sd}} = (54.4524 - 61.2829) / 15.0389 = -0.4542$
  - $z_{\text{G\_sd}} = (51.3062 - 66.7046) / 14.4321 = -1.0670$
  - $z_{\text{B\_sd}} = (46.4614 - 63.2641) / 13.7483 = -1.2222$
- **Result:** $\max |z| = 2.8787 \le 3.0 \implies$ **`IN_RANGE`** (reproduces Run 2 `V3F1_SAMPLE_MANIFEST.csv` to 4 decimal places).

*(For completeness, evaluating on eligible tissue = foreground minus dark/ink artefacts, $288,813$ px, yields $[139.7277, 134.1951, 190.2177, 54.1218, 50.8584, 45.8272]$ and $z_{\text{B\_mean}} = +2.8965$, still `IN_RANGE`.)*

---

## 4. METHODOLOGICAL VERIFICATION AGAINST TRAINING REFERENCE GENERATION

Inspection of `D:\patent\stage2A_audit\PHASEC_run.py` (lines 656–679) confirms how `PHASEC_ood_feature_stats.json` was fit:

```python
# stage2A_audit/PHASEC_run.py, lines 658-664
for record in split["training"]:
    rgb, _ = read_pair(archive, record)
    channels = np.moveaxis(rgb.astype(np.float64), 2, 0)
    training_features.append(
        [float(channels[channel].mean()) for channel in range(3)]
        + [float(channels[channel].std()) for channel in range(3)]
    )
```

1. **Reference Baseline Domain:** The Phase C reference statistics were fit on **unmasked whole $512 \times 512$ training patches** (including background glass pixels).
2. **Domain Symmetry Verdict:** **Case A (`qc_engine.py`) is consistent with the training reference domain.** Case B (`run_v3f1_evaluation.py`) introduces an asymmetric train/test domain mismatch: removing bright background pixels ($\ge 245$) from test images while comparing against an unmasked training reference systematically lowers test channel means and depresses positive $z$-scores.

---

## 5. COHORT-WIDE SENSITIVITY CHECK (ALL 20 IMAGES)

Re-running both Case A (whole-canvas canonical) and Case B (V3-F1 foreground-only) across all 20 images shows that **three** User Scratch samples invert state across the $3.0$ SD boundary, while all 8 KPMP samples remain `UNUSUAL` and all 8 RENFAST samples remain `IN_RANGE`:

| Image ID | Source Dataset | Case A Max $|z|$ (Canonical Whole-Canvas) | Case A Status | Case B Max $|z|$ (V3-F1 Foreground) | Case B Status | State Inversion? |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `V3F1_USER_001` (`7e638a91`) | User Scratch | **3.0860** | **`UNUSUAL`** | **2.8787** | **`IN_RANGE`** | **YES (FLIP)** |
| `V3F1_USER_002` (`3dedb409`) | User Scratch | **3.2510** | **`UNUSUAL`** | **2.6394** | **`IN_RANGE`** | **YES (FLIP)** |
| `V3F1_USER_003` (`a39fd53a`) | User Scratch | 1.5409 | `IN_RANGE` | 1.5368 | `IN_RANGE` | No |
| `V3F1_USER_004` (`654f179b`) | User Scratch | **3.0799** | **`UNUSUAL`** | **2.3762** | **`IN_RANGE`** | **YES (FLIP)** |
| `V3F1_KPMP_001`..`008` ($N=8$) | KPMP WSI | 3.7130–5.1351 | `UNUSUAL` (8/8) | 3.7033–5.1347 | `UNUSUAL` (8/8) | No (0/8 flip) |
| `V3F1_RENFAST_001`..`008` ($N=8$) | RENFAST | 0.5122–1.3608 | `IN_RANGE` (8/8) | 0.5117–1.3610 | `IN_RANGE` (8/8) | No (0/8 flip) |

### Impact on Gate Eligibility & Preservation of Historical Runs
1. **Both Historical Runs Preserved Read-Only:** Neither `v3rep_791507eff4e740` (Case A: $z = +3.0860$, `UNUSUAL`) nor `V3F1_SAMPLE_MANIFEST.csv` (Case B: $z = +2.8787$, `IN_RANGE`) has been altered, and no OOD thresholds were modified.
2. **Sample `7e638a91` Rejection Invariance:** Sample `7e638a91` remains **rejected** under both Case A and Case B because physical calibration is `UNAVAILABLE` and AI-vs-classical disagreement is $26.34\text{ pp} > 15.0\text{ pp}$.
3. **Cohort-Wide Gate Impact:** Under historical V3-F1 Case B, $12/20$ images pass the OOD gate and $10/20$ pass the combined dimensionless pixel-exploratory gate (QC + In-Distribution + Agreement). Under canonical Case A (matching `PHASEC_run.py` and `qc_engine.py`), $9/20$ images pass the OOD gate (`V3F1_USER_003` + 8 RENFAST) and $9/20$ pass the combined pixel-exploratory gate (`V3F1_USER_002` flips to `UNUSUAL`).
