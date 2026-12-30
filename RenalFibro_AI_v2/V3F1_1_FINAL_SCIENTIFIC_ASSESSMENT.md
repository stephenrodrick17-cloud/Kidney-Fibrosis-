# RENALFIBRO-AI V3-F1.1 — FINAL SCIENTIFIC AND FORENSIC RECONCILIATION ASSESSMENT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md`  
**Assessment Date (UTC):** `2026-11-20T05:10:00Z`  
**Status:** COMPLETE, AUDITED, AND INDEPENDENTLY RECALCULATED  
**Governing Standard:** RIGOROUS CLINICAL AI REPRODUCIBILITY & METROLOGICAL INTEGRITY  

---

## 1. EXECUTIVE ASSESSMENT & STRICT THREE-CATEGORY SEPARATION

Stage V3-F1.1 conducted a read-only scientific and numerical audit of the completed Stage V3-F1 multi-image evaluation without retraining models, modifying frozen checkpoints, downloading datasets, or altering rejection thresholds.

**Core Scientific Principle:** Never pool distinct evaluation categories into a single monolithic "model accuracy" score. All independently recalculated metrics are strictly partitioned into three non-overlapping categories:

- **Category A — AI versus `REFERENCE_MASK` Agreement ($N=8$ RENFAST Test Patches):** Measures replication of uncertified dataset-supplied binary masks (`MANUAL_FIBROSIS`) on filename-family clusters. Patient-level aggregation is **blocked**.
- **Category B — AI versus Classical Collagen Algorithm Agreement ($N=20$ Image-Level Samples):** Measures spatial overlap and percentage-point discordance between two algorithmic methods (frozen U-Net vs. Ruifrok–Johnston optical density + Lab-Otsu thresholding). Not a clinical ground-truth accuracy metric.
- **Category C — External-Domain Exploratory Measurements ($N=8$ Verified KPMP Patients):** Patient-level descriptive fibrosis distributions on verified human participants under severe stain domain shift ($100\%$ OOD rejected).

---

## 2. CATEGORY A: AI VERSUS `REFERENCE_MASK` AGREEMENT ($N=8$ RENFAST)

- **Sample Identity Tier:** **`Filename-family cluster`** (8 distinct filename prefixes; patient IDs omitted by dataset creators). **Patient-level aggregation is strictly NOT permitted.**
- **Reference Provenance:** Reclassified from "pathologist ground truth" to **`REFERENCE_MASK`** (`V3F1_1_REFERENCE_MASK_PROVENANCE.md`).
- **Denominator Note:** Historical V3-F1 (`scripts/run_v3f1_evaluation.py`, line 456) computed segmentation overlap on the whole $512 \times 512$ canvas. Both whole-canvas (reproducing V3-F1) and eligible-tissue-restricted metrics were independently recalculated from the frozen checkpoint (`checkpoint_best.pt`) and raw `MANUAL_FIBROSIS` masks:

| Image ID | Filename | Family Cluster | Whole-Canvas Dice | Whole-Canvas IoU | Precision (PPV) | Recall (Sens.) | Eligible-Tissue Dice | Eligible-Tissue IoU |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_RENFAST_001` | `1004762.png` | `1004762` | `0.9479` | `0.9010` | `0.9438` | `0.9520` | `0.9523` | `0.9090` |
| `V3F1_RENFAST_002` | `1004764_2.png` | `1004764` | `0.9312` | `0.8713` | `0.9275` | `0.9350` | `0.9398` | `0.8864` |
| `V3F1_RENFAST_003` | `1004766.png` | `1004766` | `0.9436` | `0.8932` | `0.9663` | `0.9219` | `0.9436` | `0.8933` |
| `V3F1_RENFAST_004` | `1004768_10.png` | `1004768` | `0.9658` | `0.9339` | `0.9535` | `0.9784` | `0.9664` | `0.9349` |
| `V3F1_RENFAST_005` | `1004774.png` | `1004774` | `0.9149` | `0.8431` | `0.8469` | `0.9947` | `0.9178` | `0.8481` |
| `V3F1_RENFAST_006` | `1004780.png` | `1004780` | `0.8183` | `0.6925` | `0.6948` | `0.9951` | `0.8196` | `0.6944` |
| `V3F1_RENFAST_007` | `1004784_2.png` | `1004784` | `0.9346` | `0.8772` | `0.9355` | `0.9337` | `0.9413` | `0.8892` |
| `V3F1_RENFAST_008` | `1004790_2.png` | `1004790` | `0.8965` | `0.8124` | `0.8148` | `0.9964` | `0.9234` | `0.8578` |
| **Macro-Average (pop. SD)** | — | **$N=8$ clusters** | **$0.9191 \pm 0.0428$** | **$0.8531 \pm 0.0697$** | **$0.8854 \pm 0.0878$** | **$0.9634 \pm 0.0292$** | **$0.9255 \pm 0.0428$** | **$0.8641 \pm 0.0686$** |
| **Sample SD (`ddof=1`)** | — | — | $\pm 0.0458$ | $\pm 0.0745$ | $\pm 0.0938$ | $\pm 0.0312$ | $\pm 0.0458$ | $\pm 0.0734$ |

---

## 3. CATEGORY B: AI VERSUS CLASSICAL COLLAGEN ALGORITHM AGREEMENT ($N=20$)

Evaluates spatial co-localization between the frozen RENFAST U-Net and classical optical-density collagen quantification within eligible tissue across all 20 image-level samples:

### 3.1 Per-Image Algorithmic Agreement Table

| Image ID | Sub-Cohort | Identity Tier | AI Fibrosis % (Elig.) | Classical Collagen % (Elig.) | Algo Dice | Algo IoU | Abs. Disagreement (pp) | Disagreement Flag ($>15$ pp) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_USER_001` | User Scratch | Unknown identity | `57.2720%` | `30.9290%` | `0.6258` | `0.4553` | `26.3430` | **TRUE** |
| `V3F1_USER_002` | User Scratch | Unknown identity | `12.1616%` | `10.8261%` | `0.5271` | `0.3579` | `1.3355` | False |
| `V3F1_USER_003` | User Scratch | Unknown identity | `25.5036%` | `13.6345%` | `0.5764` | `0.4049` | `11.8691` | False |
| `V3F1_USER_004` | User Scratch | Unknown identity | `32.6523%` | `5.6341%` | `0.1813` | `0.0997` | `27.0182` | **TRUE** |
| `V3F1_KPMP_001` | KPMP WSI | Verified patient | `0.0000%` | `0.7898%` | `0.0000` | `0.0000` | `0.7898` | False |
| `V3F1_KPMP_002` | KPMP WSI | Verified patient | `0.0000%` | `2.9810%` | `0.0000` | `0.0000` | `2.9810` | False |
| `V3F1_KPMP_003` | KPMP WSI | Verified patient | `0.9732%` | `1.7567%` | `0.5689` | `0.3976` | `0.7835` | False |
| `V3F1_KPMP_004` | KPMP WSI | Verified patient | `0.0000%` | `1.2186%` | `0.0000` | `0.0000` | `1.2186` | False |
| `V3F1_KPMP_005` | KPMP WSI | Verified patient | `19.8779%` | `18.9743%` | `0.7952` | `0.6600` | `0.9036` | False |
| `V3F1_KPMP_006` | KPMP WSI | Verified patient | `4.7800%` | `6.4452%` | `0.7172` | `0.5591` | `1.6652` | False |
| `V3F1_KPMP_007` | KPMP WSI | Verified patient | `10.1355%` | `8.4493%` | `0.7727` | `0.6296` | `1.6862` | False |
| `V3F1_KPMP_008` | KPMP WSI | Verified patient | `0.0000%` | `0.9229%` | `0.0000` | `0.0000` | `0.9229` | False |
| `V3F1_RENFAST_001` | RENFAST | Family cluster | `39.3134%` | `42.2899%` | `0.8931` | `0.8068` | `2.9765` | False |
| `V3F1_RENFAST_002` | RENFAST | Family cluster | `43.9585%` | `44.1550%` | `0.8896` | `0.8012` | `0.1965` | False |
| `V3F1_RENFAST_003` | RENFAST | Family cluster | `31.2339%` | `36.1357%` | `0.8895` | `0.8010` | `4.9018` | False |
| `V3F1_RENFAST_004` | RENFAST | Family cluster | `55.5625%` | `60.8657%` | `0.9376` | `0.8826` | `5.3032` | False |
| `V3F1_RENFAST_005` | RENFAST | Family cluster | `55.4012%` | `61.5063%` | `0.9265` | `0.8630` | `6.1051` | False |
| `V3F1_RENFAST_006` | RENFAST | Family cluster | `61.4615%` | `70.3081%` | `0.8995` | `0.8173` | `8.8466` | False |
| `V3F1_RENFAST_007` | RENFAST | Family cluster | `33.4148%` | `34.4412%` | `0.8932` | `0.8070` | `1.0264` | False |
| `V3F1_RENFAST_008` | RENFAST | Family cluster | `51.2460%` | `55.8403%` | `0.9294` | `0.8681` | `4.5943` | False |

### 3.2 Sub-Cohort Algorithmic Agreement Summary (Macro-Average, Pop. SD)

| Sub-Cohort | $N$ | Sample Identity Tier | Macro Algo Dice | Macro Algo IoU | Mean Disagreement (pp) | Mean AI Fibrosis % | Mean Classical Collagen % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **User Scratch** | 4 | Image-level (Unknown) | $0.4777 \pm 0.1746$ | $0.3294 \pm 0.1370$ | $16.64 \pm 10.71$ | $31.90\%$ | $15.26\%$ |
| **KPMP WSI** | 8 | Verified Patient-Level | $0.3568 \pm 0.3622$ | $0.2808 \pm 0.2898$ | $1.37 \pm 0.70$ | $4.47\%$ | $5.19\%$ |
| **RENFAST** | 8 | Filename-Family Cluster | $0.9073 \pm 0.0189$ | $0.8309 \pm 0.0320$ | $4.24 \pm 2.61$ | $46.45\%$ | $50.69\%$ |
| **All 20 Images (Image-Level Only)** | **20** | **Mixed (Not Patient-Aggregated)** | **$0.6012 \pm 0.2854$** | **$0.5106 \pm 0.2741$** | **$6.94 \pm 8.16$** | **$26.75\%$** | **$25.41\%$** |

*Diagnostic Note:* In KPMP, four regions (`001`, `002`, `004`, `008`) yield `0.0%` AI-positive pixels under OOD shift while classical collagen marks `0.79%–2.98%`, producing `Algo Dice = 0.0000` despite small absolute differences (`0.79–2.98 pp`). Conversely, on the four non-zero KPMP regions (`003`, `005`, `006`, `007`), `Algo Dice` ranges from `0.5689` to `0.7952`.

---

## 4. CATEGORY C: EXTERNAL-DOMAIN EXPLORATORY MEASUREMENTS ($N=8$ VERIFIED KPMP PATIENTS)

Patient-level aggregation is performed **exclusively** on the 8 verified KPMP participants (1 distinct WSI and 1 cortical region per verified participant):

| V3-F1 ID | Verified Participant | True Source Slide ID | Canonical OOD Max $|z|$ | AI Fibrosis % | Classical Collagen % | V3-F1 Unrescaled Fibrosis ($\text{mm}^2$) | **True Rescaled Fibrosis ($\text{mm}^2$)** | **True Rescaled Tissue ($\text{mm}^2$)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `34-10730` | `S-2209-009414` | `5.1137` (`UNUSUAL`) | `0.0000%` | `0.7898%` | `0.000000` | `0.000000` | `4.363990` |
| `V3F1_KPMP_002` | `27-10157` | `S-2105-008148` | `5.1351` (`UNUSUAL`) | `0.0000%` | `2.9810%` | `0.000000` | `0.000000` | `4.392090` |
| `V3F1_KPMP_003` | `33-10005` | `S-1908-009834` | `4.9905` (`UNUSUAL`) | `0.9732%` | `1.7567%` | `0.041437` | `0.042578` | `4.374941` |
| `V3F1_KPMP_004` | `27-10262` | `S-2212-003370` | `5.1251` (`UNUSUAL`) | `0.0000%` | `1.2186%` | `0.000000` | `0.000000` | `4.397819` |
| `V3F1_KPMP_005` | `29-10422` | `S-2107-015180` | `3.7130` (`UNUSUAL`) | `19.8779%` | `18.9743%` | `0.846024` | `0.869310` | `4.373248` |
| `V3F1_KPMP_006` | `28-12557` | `S-2109-007005` | `4.4576` (`UNUSUAL`) | `4.7800%` | `6.4452%` | `0.203420` | `0.209059` | `4.373589` |
| `V3F1_KPMP_007` | `31-10340` | `S-2108-000599` | `4.0837` (`UNUSUAL`) | `10.1355%` | `8.4493%` | `0.429487` | `0.441479` | `4.355782` |
| `V3F1_KPMP_008` | `31-10078` | `S-2001-005361` | `5.0838` (`UNUSUAL`) | `0.0000%` | `0.9229%` | `0.000000` | `0.000000` | `4.398084` |

### Verified Patient-Level Summary Statistics ($N=8$ KPMP Patients)
- **AI Fibrosis Percentage:** Mean $= 4.47\%$, Median $= 0.49\%$, Pop. SD $= 6.72\%$, IQR $= [0.00\%,\ 6.12\%]$.
- **Classical Collagen Percentage:** Mean $= 5.19\%$, Median $= 2.37\%$, Pop. SD $= 5.83\%$, IQR $= [1.14\%,\ 6.95\%]$.
- **Physical AI Fibrosis Area (V3-F1 Unrescaled):** Mean $= 0.1900\ \text{mm}^2$, Median $= 0.0207\ \text{mm}^2$, Range $= [0.0000,\ 0.8460]\ \text{mm}^2$.
- **Physical AI Fibrosis Area (True Rescaled, $\text{MPP}_{\text{eff}} \approx 4.099\ \mu\text{m}$):** Mean $= 0.1953\ \text{mm}^2$, Median $= 0.0213\ \text{mm}^2$, Pop. SD $= 0.2939\ \text{mm}^2$, Range $= [0.0000,\ 0.8693]\ \text{mm}^2$.
- **Eligible Tissue Area per Region (True Rescaled):** Mean $= 4.3787\ \text{mm}^2$ (vs. V3-F1 unrescaled $4.2611\ \text{mm}^2$; $-2.69\%$ bias).
- **OOD Rejection Rate:** **$8 / 8$ participants ($100.0\%$)** exceed $|z| > 3.0$ under both Case A and Case B. These values are strictly **external-domain exploratory measurements**, not clinically accepted outputs.

---

## 5. INDEPENDENT REJECTION-GATE ELIGIBILITY SUMMARY ($N=20$)

From `V3F1_1_REJECTION_DECOMPOSITION.csv` (preserving the historical V3-F1 manifest run) alongside the canonical Case A OOD reconciliation (`V3F1_1_OOD_RECONCILIATION.md`):

| Independent Gate | Eligible under Historical V3-F1 (Case B OOD) | Eligible under Canonical `qc_engine.py` (Case A OOD) | Notes |
| :--- | :---: | :---: | :--- |
| **Physical Calibration Gate Alone** | **8 / 20** (KPMP only) | **8 / 20** (KPMP only) | Regions 5–8 require slide-ID & rescaled-MPP correction |
| **OOD Gate Alone ($|z| \le 3.0$)** | **12 / 20** (8 RENFAST + 4 User) | **9 / 20** (8 RENFAST + `USER_003`) | `USER_001`, `USER_002`, `USER_004` flip to `UNUSUAL` under Case A |
| **AI/Classical Agreement Gate Alone ($\le 15$ pp)** | **18 / 20** | **18 / 20** | `USER_001` (26.34 pp) & `USER_004` (27.02 pp) flagged |
| **Tissue QC Gate Alone ($\ge 20\%$ eligible)** | **20 / 20** | **20 / 20** | All 20 images pass ($72.92\%\text{--}99.95\%$ eligible) |
| **Validated Compartment Model Gate Alone** | **0 / 20** | **0 / 20** | No validated renal compartment model exists |
| **Dimensionless Pixel Exploratory (QC + In-Dist + Agreement)** | **10 / 20** (8 RENFAST + `USER_002`, `USER_003`) | **9 / 20** (8 RENFAST + `USER_003`) | Excludes physical $\text{mm}^2$ and compartment claims |
| **Full Clinical / Calibrated Acceptance (All Gates)** | **0 / 20** | **0 / 20** | Zero images pass simultaneously |

---

## 6. SUMMARY OF THE SIX FORENSIC AUDIT FINDINGS & NON-CLAIMS

1. **Cohort Identity (`V3F1_1_COHORT_IDENTITY_AUDIT.md`):** 20 image-level samples comprise **8 verified patient-level samples** (KPMP), **8 filename-family clusters** (RENFAST, patient identity unknown), and **4 unknown-identity image-level samples** (User Scratch). Never claim "20 independent patients."
2. **Reference-Mask Provenance (`V3F1_1_REFERENCE_MASK_PROVENANCE.md`):** RENFAST `MANUAL_FIBROSIS` masks lack archive-level annotator certification, multi-observer blinding, and adjudication records; strictly reclassified as **`REFERENCE_MASK`**.
3. **OOD Reconciliation (`V3F1_1_OOD_RECONCILIATION.md`):** Exact source of the `7e638a91` shift ($+3.0860$ `UNUSUAL` vs. $+2.8787$ `IN_RANGE`) proven to be whole-canvas (`qc_engine.py`, matching `PHASEC_run.py`) vs. foreground-masked (`run_v3f1_evaluation.py`) pixel domain; three User Scratch images (`USER_001`, `USER_002`, `USER_004`) invert status across the $3.0$ SD boundary.
4. **Rejection Decomposition (`V3F1_1_REJECTION_DECOMPOSITION.csv`):** Complete 20-row Boolean decomposition with primary/secondary reasons; $10/20$ pixel-exploratory eligible under historical Case B ($9/20$ under canonical Case A), $0/20$ fully accepted.
5. **Physical Calibration (`V3F1_1_CALIBRATION_AUDIT.md`):** Direct OpenSlide verification of all 8 KPMP `.svs` files verified 8/8 native MPPs ($0.2527\ \mu\text{m}$) and 8/8 Level 2 $\to$ Level 0 coordinate transforms, exposed 4/8 mistranscribed slide IDs + copy-pasted MPPs in V3-F1 (`KPMP_005..008`), and quantified a $2.68\%\text{--}2.72\%$ physical area underestimation from omitting the $519 \to 512$ rescaling factor. SVS headers remain nominal optical metadata, not certified metrological truth.
6. **Governance Boundaries:** Research-Use-Only (RUO) software; no FDA/CE-MDR clearance; no Banff `ci`/IFTA diagnostic scoring; no unvalidated compartment separation; no histology-to-gene prediction; zero silent exclusion of rejected/OOD cases.
