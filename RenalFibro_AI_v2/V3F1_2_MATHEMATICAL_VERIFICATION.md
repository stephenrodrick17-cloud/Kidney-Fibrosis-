# RENALFIBRO-AI V3-F1.2 — MATHEMATICAL CONSISTENCY & DENOMINATOR AUDIT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_2_MATHEMATICAL_VERIFICATION.md`  
**Audit Date (UTC):** `2026-11-20T05:45:00Z`  
**Audit Rules:**
1. Categories A, B, and C are strictly separated and **never** combined into a single accuracy score.
2. Both **Population Standard Deviation (`ddof=0`, $\sigma = \sqrt{\frac{1}{N}\sum (x_i - \bar{x})^2}$)** and **Sample Standard Deviation (`ddof=1`, $s = \sqrt{\frac{1}{N-1}\sum (x_i - \bar{x})^2}$)** are reported explicitly.
3. All discrepancies between historical V3-F1 / V3-F1.1 tables and raw recalculations are recorded side-by-side without silent overwriting.

---

## 1. DENOMINATOR DEFINITIONS & MATHEMATICAL FORMULAS

Across `src/preprocessing/stain_deconv.py`, `src/measurement/engine.py`, `src/fibrosis_segmentation/metrics.py`, and `scripts/run_v3f1_evaluation.py`:

1. **`whole_image` ($N_{\text{whole}} = H \times W$):** Total raster pixels in the 2D image canvas.
2. **`foreground_tissue` ($N_{\text{fg}}$):** Pixels satisfying $\frac{1}{3}(R + G + B) < 245.0$ (`stain_deconv.py:102`).
3. **`eligible_tissue` ($N_{\text{elig}}$):** Foreground tissue pixels after excluding dark/ink and hyper-saturated glare artefacts (`stain_deconv.py:103–115`: $N_{\text{elig}} = |M_{\text{fg}} \setminus M_{\text{art}}|$).
4. **`eligible_cortex`, `eligible_interstitium`, `eligible_medulla`:** Explicitly `UNAVAILABLE` (`null`) across all 20 images because no validated renal compartment segmentation model checkpoint exists.

---

## 2. CATEGORY A — AI VERSUS `REFERENCE_MASK` AGREEMENT ($N=8$ RENFAST CLUSTERS)

- **Identity Tier:** `Filename-family cluster` ($N=8$). **Patient-level aggregation is prohibited.**
- **Denominator Note:** In `scripts/run_v3f1_evaluation.py` (line 456), `compute_binary_segmentation_metrics(ai_mask, ref_mask)` was evaluated over the **whole $512 \times 512$ canvas** ($262,144$ px). Below we report both the whole-canvas metrics (reproducing `V3F1_SAMPLE_MANIFEST.csv`) and the `eligible_tissue`-restricted metrics (`ai_mask & el_mask` vs. `ref_mask & el_mask`) recalculated directly from `checkpoint_best.pt`:

### 2.1 Per-Image & Macro-Average Verification Table ($N=8$)

| Image ID | Family Cluster | Whole-Canvas Dice | Whole-Canvas IoU | Whole-Canvas Precision | Whole-Canvas Recall | Eligible-Tissue Dice | Eligible-Tissue IoU |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_RENFAST_001` | `1004762` | `0.9479` | `0.9010` | `0.9438` | `0.9520` | `0.9523` | `0.9090` |
| `V3F1_RENFAST_002` | `1004764` | `0.9312` | `0.8713` | `0.9275` | `0.9350` | `0.9398` | `0.8864` |
| `V3F1_RENFAST_003` | `1004766` | `0.9436` | `0.8932` | `0.9663` | `0.9219` | `0.9436` | `0.8933` |
| `V3F1_RENFAST_004` | `1004768` | `0.9658` | `0.9339` | `0.9535` | `0.9784` | `0.9664` | `0.9349` |
| `V3F1_RENFAST_005` | `1004774` | `0.9149` | `0.8431` | `0.8469` | `0.9947` | `0.9178` | `0.8481` |
| `V3F1_RENFAST_006` | `1004780` | `0.8183` | `0.6925` | `0.6948` | `0.9951` | `0.8196` | `0.6944` |
| `V3F1_RENFAST_007` | `1004784` | `0.9346` | `0.8772` | `0.9355` | `0.9337` | `0.9413` | `0.8892` |
| `V3F1_RENFAST_008` | `1004790` | `0.8965` | `0.8124` | `0.8148` | `0.9964` | `0.9234` | `0.8578` |
| **Macro Mean** | — | **`0.919100`** (`0.9191`) | **`0.853075`** (`0.8531`) | **`0.885388`** (`0.8854`) | **`0.963400`** (`0.9634`) | **`0.925525`** (`0.9255`) | **`0.864138`** (`0.8641`) |
| **Population SD (`ddof=0`)** | — | **`0.042846`** (`0.0428`) | **`0.069724`** (`0.0697`) | **`0.087800`** (`0.0878`) | **`0.029239`** (`0.0292`) | **`0.042785`** (`0.0428`) | **`0.068635`** (`0.0686`) |
| **Sample SD (`ddof=1`)** | — | **`0.045804`** (`0.0458`) | **`0.074539`** (`0.0745`) | **`0.093862`** (`0.0939`) | **`0.031258`** (`0.0313`) | **`0.045738`** (`0.0457`) | **`0.073374`** (`0.0734`) |
| **Min / Max** | — | `0.8183` / `0.9658` | `0.6925` / `0.9339` | `0.6948` / `0.9663` | `0.9219` / `0.9964` | `0.8196` / `0.9664` | `0.6944` / `0.9349` |

- **Consistency Verdict:** All Category A means and population standard deviations (`ddof=0`) in `V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md` match the raw manifest values to 4 decimal places (`0.0000` discrepancy).

---

## 3. CATEGORY B — AI VERSUS CLASSICAL COLLAGEN ALGORITHM AGREEMENT ($N=20$)

- **Denominator:** All Category B masks and percentages in `run_v3f1_evaluation.py` (lines 414–444) are restricted to **`eligible_tissue`** ($F_{\text{el}} = M_{\text{AI}} \cap M_{\text{elig}}$, $C_{\text{el}} = M_{\text{col}} \cap M_{\text{elig}}$).

### 3.1 Exact Subgroup & Overall Recalculation (`ddof=0` vs. `ddof=1`)

| Subgroup | Metric | Exact Mean | Pop. SD (`ddof=0`) | Sample SD (`ddof=1`) | Median | V3-F1.1 Reported (`ddof=0`) | Match / Discrepancy Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`USER_UPLOAD_SCRATCH` ($N=4$)** | `algo_dice` | `0.477650` | `0.174620` | `0.201634` | `0.551750` | `0.4777 ± 0.1746` | **EXACT MATCH** (`ddof=0`) |
| | `algo_iou` | `0.329450` | `0.137045` | `0.158246` | `0.381400` | `0.3294 ± 0.1370` | **EXACT MATCH** (`ddof=0`) |
| | `algo_disagreement_pp` | `16.641450` | `10.710327` | `12.367221` | `19.106050` | `16.64 ± 10.71 pp` | **EXACT MATCH** (`ddof=0`) |
| | `ai_fibrosis_pct_eligible` | `31.897375%` | `16.392244%` | `18.928133%` | `29.077950%` | `31.90%` | **EXACT MATCH** |
| | `collagen_pct_eligible` | `15.255925%` | `9.493118%` | `10.961709%` | `12.230300%` | `15.26%` | **EXACT MATCH** |
| **`KPMP_LOCAL_TRI_WSI` ($N=8$)** | `algo_dice` | `0.356750` | `0.362158` | `0.387163` | `0.284450` | `0.3568 ± 0.3622` | **EXACT MATCH** (`ddof=0`) |
| | `algo_iou` | `0.280788` | `0.289815` | `0.309825` | `0.198800` | `0.2808 ± 0.2898` | **EXACT MATCH** (`ddof=0`) |
| | `algo_disagreement_pp` | `1.368850` | `0.698516` | `0.746745` | `1.070750` | `1.37 ± 0.70 pp` | **EXACT MATCH** (`ddof=0`) |
| | `ai_fibrosis_pct_eligible` | `4.470825%` | `6.724476%` | `7.188767%` | `0.486600%` | `4.47%` | **EXACT MATCH** |
| | `collagen_pct_eligible` | `5.192225%` | `5.833252%` | `6.236008%` | `2.368850%` | `5.19%` | **EXACT MATCH** *(Note: `V3F1_SAMPLE_REPORT.md:106` wrote `5.86%`, off by `+0.03%`)* |
| **`RENFAST_FIBROSIS_V1` ($N=8$)** | `algo_dice` | `0.907300` | `0.018929` | `0.020236` | `0.896350` | `0.9073 ± 0.0189` | **EXACT MATCH** (`ddof=0`) |
| | `algo_iou` | `0.830875` | `0.032016` | `0.034227` | `0.812150` | `0.8309 ± 0.0320` | **EXACT MATCH** (`ddof=0`) |
| | `algo_disagreement_pp` | `4.243800` | `2.614065` | `2.794553` | `4.748050` | `4.24 ± 2.61 pp` | **EXACT MATCH** (`ddof=0`) |
| | `ai_fibrosis_pct_eligible` | `46.448975%` | `10.428885%` | `11.148947%` | `47.602250%` | `46.45%` | **EXACT MATCH** |
| | `collagen_pct_eligible` | `50.692775%` | `12.354410%` | `13.207420%` | `49.997650%` | `50.69%` | **EXACT MATCH** *(Note: `V3F1_SAMPLE_REPORT.md:88` rounded to `50.70%`)* |
| **`OVERALL IMAGE-LEVEL` ($N=20$)** | `algo_dice` | `0.601150` | **`0.350912`** | **`0.360028`** | `0.744950` | `0.6012 ± 0.2854` | **Mean matches (`0.6012`); SD in V3-F1.1 table (`0.2854`) was under-reported vs. true pop SD `0.3509` / sample SD `0.3600`** |
| | `algo_iou` | `0.510555` | **`0.326316`** | **`0.334794`** | `0.594350` | `0.5106 ± 0.2741` | **Mean matches (`0.5106`); SD in V3-F1.1 table (`0.2741`) was under-reported vs. true pop SD `0.3263` / sample SD `0.3348`** |
| | `algo_disagreement_pp` | **`5.573350`** | **`7.625582`** | **`7.823682`** | `2.331350` | `6.94 ± 8.16 pp` | **Discrepancy identified: V3-F1.1 Overall row wrote `6.94 ± 8.16 pp` (neither printed by `reconcile_v3f1_audit.py`), whereas true 20-image mean is `5.57 pp` (`± 7.63` pop / `± 7.82` sample)** |
| | `ai_fibrosis_pct_eligible` | `26.747395%` | `21.780652%` | `22.346478%` | `28.368750%` | `26.75%` | **EXACT MATCH** |
| | `collagen_pct_eligible` | `25.405185%` | `23.075941%` | `23.675416%` | `16.304400%` | `25.41%` | **EXACT MATCH** |

---

## 4. CATEGORY C — VERIFIED KPMP PATIENT-LEVEL STATISTICS & ANISOTROPIC PHYSICAL AREA ($N=8$)

### 4.1 Anisotropic Effective MPP & Physical Area Formula
For each KPMP region $i \in \{1,\dots,8\}$ extracted at Pyramid Level 2 (`source_width_at_level` $W_{\text{crop}} = 519$, `source_height_at_level` $H_{\text{crop}} = 519$) and resized to $W_{\text{out}} = 512, H_{\text{out}} = 512$:

$$\text{MPP}_{\text{eff},x}^{(i)} = \text{MPP}_{\text{L2},x}^{(i)} \times \frac{W_{\text{crop}}}{W_{\text{out}}}, \qquad \text{MPP}_{\text{eff},y}^{(i)} = \text{MPP}_{\text{L2},y}^{(i)} \times \frac{H_{\text{crop}}}{H_{\text{out}}}$$

$$A_{\text{px}}^{(i)} = \left(\text{MPP}_{\text{eff},x}^{(i)} \times 10^{-3}\right)\left(\text{MPP}_{\text{eff},y}^{(i)} \times 10^{-3}\right)\ \text{mm}^2$$

Because all 8 KPMP slides have isotropic native spacing (`mpp_x = mpp_y = 0.2527 µm/px`) and square crops ($519 \times 519 \to 512 \times 512$), $\text{MPP}_{\text{eff},x}^{(i)} = \text{MPP}_{\text{eff},y}^{(i)}$ for all 8 regions, and the rescaling area factor is $(519/512)^2 = 1.0275325775$.

### 4.2 Per-Patient Recalculation Table ($N=8$ Verified KPMP Participants)

| V3-F1 ID | Verified Participant | True Slide ID | True $\text{MPP}_{\text{L2},x} = \text{MPP}_{\text{L2},y}$ ($\mu\text{m}$) | Effective $\text{MPP}_{\text{eff},x} = \text{MPP}_{\text{eff},y}$ ($\mu\text{m}$) | Eligible Tissue Px | AI Pos. Px (Elig.) | Collagen Pos. Px (Elig.) | V3-F1 Unrescaled Fibrosis ($\text{mm}^2$) | **True Rescaled Fibrosis ($\text{mm}^2$)** | V3-F1 Unrescaled Collagen ($\text{mm}^2$) | **True Rescaled Collagen ($\text{mm}^2$)** | V3-F1 Unrescaled Tissue ($\text{mm}^2$) | **True Rescaled Tissue ($\text{mm}^2$)** |
| :--- | :---: | :---: | :---: | :---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `34-10730` | `S-2209-009414` | `4.043976` | `4.099264` | 259,700 | 0 | 2,051 | `0.000000` | **`0.000000`** | `0.033542` | **`0.034465`** | `4.247067` | **`4.363990`** |
| `V3F1_KPMP_002` | `27-10157` | `S-2105-008148` | `4.043614` | `4.098897` | 261,419 | 0 | 7,793 | `0.000000` | **`0.000000`** | `0.127422` | **`0.130930`** | `4.274413` | **`4.392090`** |
| `V3F1_KPMP_003` | `33-10005` | `S-1908-009834` | `4.043818` | `4.099104` | 260,372 | 2,534 | 4,574 | `0.041437` | **`0.042578`** | `0.074796` | **`0.076855`** | `4.257724` | **`4.374941`** |
| `V3F1_KPMP_004` | `27-10262` | `S-2212-003370` | `4.043544` | `4.098827` | 261,769 | 0 | 3,190 | `0.000000` | **`0.000000`** | `0.052157` | **`0.053593`** | `4.279988` | **`4.397819`** |
| `V3F1_KPMP_005` | `29-10422` | `S-2107-015180` | `4.043602` | `4.098885` | 260,299 | 51,742 | 49,390 | `0.846024` | **`0.869310`** | `0.807567` | **`0.829795`** | `4.256101` | **`4.373248`** |
| `V3F1_KPMP_006` | `28-12557` | `S-2109-007005` | `4.043985` | `4.099274` | 260,270 | 12,441 | 16,775 | `0.203420` | **`0.209059`** | `0.274285` | **`0.281888`** | `4.255626` | **`4.373589`** |
| `V3F1_KPMP_007` | `31-10340` | `S-2108-000599` | `4.044385` | `4.099680` | 259,159 | 26,267 | 21,897 | `0.429487` | **`0.441479`** | `0.358034` | **`0.368032`** | `4.237461` | **`4.355782`** |
| `V3F1_KPMP_008` | `31-10078` | `S-2001-005361` | `4.043658` | `4.098942` | 261,770 | 0 | 2,416 | `0.000000` | **`0.000000`** | `0.039504` | **`0.040591`** | `4.280153` | **`4.398084`** |

### 4.3 Patient-Level Summary Statistics ($N=8$ Verified Patients: `ddof=0` vs. `ddof=1`)

| Patient-Level Metric ($N=8$) | Mean | Median | Pop. SD (`ddof=0`) | Sample SD (`ddof=1`) | IQR (25th–75th Pct) | Min – Max |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **AI Fibrosis % (`eligible_tissue`)** | `4.4708%` (`4.47%`) | `0.4866%` (`0.49%`) | `6.7245%` (`6.72%`) | `7.1888%` (`7.19%`) | `[0.0000%, 6.1189%]` | `0.0000% – 19.8779%` |
| **Classical Collagen % (`eligible_tissue`)** | `5.1922%` (`5.19%`) | `2.3689%` (`2.37%`) | `5.8333%` (`5.83%`) | `6.2360%` (`6.24%`) | `[1.1447%, 6.9462%]` | `0.7898% – 18.9743%` |
| **AI Fibrosis Area — V3-F1 Unrescaled ($\text{mm}^2$)** | `0.190046` | `0.020719` | `0.286001` | `0.305748` | `[0.000000, 0.259937]` | `0.000000 – 0.846024` |
| **AI Fibrosis Area — True Rescaled ($\text{mm}^2$)** | **`0.195303`** | **`0.021289`** | **`0.293891`** | **`0.314183`** | **`[0.000000, 0.267164]`** | **`0.000000 – 0.869310`** |
| **Classical Collagen Area — V3-F1 Unrescaled ($\text{mm}^2$)** | `0.220913` | `0.101109` | `0.248093` | `0.265222` | `[0.048994, 0.295222]` | `0.033542 – 0.807567` |
| **Classical Collagen Area — True Rescaled ($\text{mm}^2$)** | **`0.227019`** | **`0.103893`** | **`0.254932`** | **`0.272534`** | **`[0.050343, 0.303424]`** | **`0.034465 – 0.829795`** |
| **Eligible Tissue Area — V3-F1 Unrescaled ($\text{mm}^2$)** | `4.261067` | `4.256913` | `0.014659` | `0.015671` | `[4.253486, 4.275807]` | `4.237461 – 4.280153` |
| **Eligible Tissue Area — True Rescaled ($\text{mm}^2$)** | **`4.378693`** | **`4.374265`** | **`0.014715`** | **`0.015731`** | **`[4.370933, 4.393522]`** | **`4.355782 – 4.398084`** |

---

## 5. OOD CLASSIFICATIONS & REJECTION-GATE COUNTS (CASE A VS. CASE B ACROSS ALL 20 IMAGES)

### 5.1 Complete 20-Image OOD Z-Score Verification

| Image ID | Sub-Cohort | Case A Max $|z|$ (Canonical Whole-Canvas) | Case A Status | Case B Max $|z|$ (V3-F1 Foreground) | Case B Status | Discordance $>15$ pp? | Calibrated? | QC Pass? |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_USER_001` | User Scratch | `3.0860` | **`UNUSUAL`** | `2.8787` | `IN_RANGE` | **Yes (`26.34 pp`)** | No | Yes |
| `V3F1_USER_002` | User Scratch | `3.2510` | **`UNUSUAL`** | `2.6394` | `IN_RANGE` | No (`1.34 pp`) | No | Yes |
| `V3F1_USER_003` | User Scratch | `1.5409` | `IN_RANGE` | `1.5368` | `IN_RANGE` | No (`11.87 pp`) | No | Yes |
| `V3F1_USER_004` | User Scratch | `3.0799` | **`UNUSUAL`** | `2.3762` | `IN_RANGE` | **Yes (`27.02 pp`)** | No | Yes |
| `V3F1_KPMP_001` | KPMP WSI | `5.1137` | `UNUSUAL` | `5.1119` | `UNUSUAL` | No (`0.79 pp`) | Yes | Yes |
| `V3F1_KPMP_002` | KPMP WSI | `5.1351` | `UNUSUAL` | `5.1347` | `UNUSUAL` | No (`2.98 pp`) | Yes | Yes |
| `V3F1_KPMP_003` | KPMP WSI | `4.9905` | `UNUSUAL` | `4.9886` | `UNUSUAL` | No (`0.78 pp`) | Yes | Yes |
| `V3F1_KPMP_004` | KPMP WSI | `5.1251` | `UNUSUAL` | `5.1249` | `UNUSUAL` | No (`1.22 pp`) | Yes | Yes |
| `V3F1_KPMP_005` | KPMP WSI | `3.7130` | `UNUSUAL` | `3.7033` | `UNUSUAL` | No (`0.90 pp`) | Yes | Yes |
| `V3F1_KPMP_006` | KPMP WSI | `4.4576` | `UNUSUAL` | `4.4514` | `UNUSUAL` | No (`1.67 pp`) | Yes | Yes |
| `V3F1_KPMP_007` | KPMP WSI | `4.0837` | `UNUSUAL` | `4.0692` | `UNUSUAL` | No (`1.69 pp`) | Yes | Yes |
| `V3F1_KPMP_008` | KPMP WSI | `5.0838` | `UNUSUAL` | `5.0835` | `UNUSUAL` | No (`0.92 pp`) | Yes | Yes |
| `V3F1_RENFAST_001` | RENFAST | `0.5122` | `IN_RANGE` | `0.5117` | `IN_RANGE` | No (`2.98 pp`) | No | Yes |
| `V3F1_RENFAST_002` | RENFAST | `1.3608` | `IN_RANGE` | `1.3610` | `IN_RANGE` | No (`0.20 pp`) | No | Yes |
| `V3F1_RENFAST_003` | RENFAST | `1.2993` | `IN_RANGE` | `1.2993` | `IN_RANGE` | No (`4.90 pp`) | No | Yes |
| `V3F1_RENFAST_004` | RENFAST | `0.8711` | `IN_RANGE` | `0.8692` | `IN_RANGE` | No (`5.30 pp`) | No | Yes |
| `V3F1_RENFAST_005` | RENFAST | `0.6196` | `IN_RANGE` | `0.6134` | `IN_RANGE` | No (`6.11 pp`) | No | Yes |
| `V3F1_RENFAST_006` | RENFAST | `0.8551` | `IN_RANGE` | `0.8545` | `IN_RANGE` | No (`8.85 pp`) | No | Yes |
| `V3F1_RENFAST_007` | RENFAST | `0.8157` | `IN_RANGE` | `0.8158` | `IN_RANGE` | No (`1.03 pp`) | No | Yes |
| `V3F1_RENFAST_008` | RENFAST | `1.2641` | `IN_RANGE` | `1.2641` | `IN_RANGE` | No (`4.59 pp`) | No | Yes |

### 5.2 Rejection-Gate Eligibility Mathematical Verification (Out of 20 Images)
- **Gate 1 — Physical Calibration Present:** $8/20$ eligible (`KPMP_001..008`), $12/20$ rejected (`USER_001..004`, `RENFAST_001..008`).
- **Gate 2 — RGB OOD In-Range ($|z|_{\max} \le 3.0$):**
  - Under Historical V3-F1 Foreground-Only (Case B): **$12/20$ eligible** (`USER_001..004`, `RENFAST_001..008`), $8/20$ flagged `UNUSUAL` (`KPMP_001..008`).
  - Under Canonical Whole-Canvas `qc_engine.py` (Case A): **$9/20$ eligible** (`USER_003`, `RENFAST_001..008`), $11/20$ flagged `UNUSUAL` (`USER_001`, `USER_002`, `USER_004`, `KPMP_001..008`).
- **Gate 3 — AI vs. Classical Disagreement ($\le 15.0\text{ pp}$):** $18/20$ eligible, $2/20$ flagged (`USER_001` at $26.3430\text{ pp}$, `USER_004` at $27.0182\text{ pp}$).
- **Gate 4 — Tissue Quality Control ($\ge 20\%$ eligible tissue):** $20/20$ eligible ($0/20$ fail; minimum eligible tissue fraction is `USER_002` at $0.729153 = 72.92\%$).
- **Gate 5 — Validated Compartment Model Present:** $0/20$ eligible ($20/20$ fail).
- **Combined Dimensionless Pixel-Exploratory Gate ($\text{Gate 2} \land \text{Gate 3} \land \text{Gate 4}$):**
  - Under Historical Case B: **$10/20$ eligible** (`USER_002`, `USER_003`, `RENFAST_001..008`).
  - Under Canonical Case A: **$9/20$ eligible** (`USER_003`, `RENFAST_001..008`).
- **Combined Calibrated / Clinical Gate ($\text{Gate 1} \land \text{Gate 2} \land \text{Gate 3} \land \text{Gate 4}$):** **$0/20$ eligible** under both Case A and Case B.
