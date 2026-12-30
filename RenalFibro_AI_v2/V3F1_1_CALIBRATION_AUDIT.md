# RENALFIBRO-AI V3-F1.1 — PHYSICAL CALIBRATION & COORDINATE AUDIT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_1_CALIBRATION_AUDIT.md`  
**Audit Date (UTC):** `2026-11-20T05:10:00Z`  
**Audit Target:** 8 KPMP Whole-Slide Biopsy Regions (`V3F1_KPMP_001..008`)  
**Status:** COMPLETE AND DIRECTLY VERIFIED AGAINST SOURCE APERIO `.SVS` HEADERS  
**Core Governance Rule:** A SCANNER HEADER TAG DOES NOT ESTABLISH EXTERNAL METROLOGICAL ACCURACY  

---

## 1. OBJECTIVE & SCOPE

This audit independently verified the physical calibration provenance, native resolution, pyramid downsample factors, tile coordinate transformations, source-slide metadata linkage, and physical area calculations for all eight KPMP regions evaluated in Stage V3-F1 (`V3F1_KPMP_001..008`).

All eight source `.svs` whole-slide images were opened directly via `openslide.OpenSlide` (read-only) and cross-checked against `stage2A_audit/PHASEB_slide_audit.csv`, `stage2A_audit/PHASEB_region_manifest.csv`, `scripts/run_v3f1_evaluation.py`, and `V3F1_SAMPLE_MANIFEST.csv`.

---

## 2. SOURCE WSI METADATA & SLIDE-LINKAGE AUDIT (ALL 8 REGIONS)

### 2.1 Direct OpenSlide Verification vs. V3-F1 Manifest

| V3-F1 ID | Participant ID | V3-F1 Recorded Slide ID | **True Source Slide ID (OpenSlide / Phase B)** | Slide Match? | Native L0 Dims (W×H) | Native L0 MPP X/Y ($\mu\text{m}$) | Level | Exact L2 Downsample | L2 Dims (W×H) | V3-F1 `known_mpp` ($\mu\text{m}$) | **True L2 MPP ($\mu\text{m}$)** | **Effective Rescaled MPP ($\mu\text{m}$)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `34-10730` | `S-2209-009414` | `S-2209-009414` | **YES** | $25908 \times 26182$ | $0.2527 \times 0.2527$ | 2 | $16.003069\times$ | $1619 \times 1636$ | $4.043976$ | $4.043976$ | **$4.099264$** |
| `V3F1_KPMP_002` | `27-10157` | `S-2105-008148` | `S-2105-008148` | **YES** | $193319 \times 65323$ | $0.2527 \times 0.2527$ | 2 | $16.001637\times$ | $12082 \times 4082$ | $4.043614$ | $4.043614$ | **$4.098897$** |
| `V3F1_KPMP_003` | `33-10005` | `S-1908-009834` | `S-1908-009834` | **YES** | $45838 \times 35616$ | $0.2527 \times 0.2527$ | 2 | $16.002444\times$ | $2864 \times 2226$ | $4.043818$ | $4.043818$ | **$4.099104$** |
| `V3F1_KPMP_004` | `27-10262` | `S-2212-003370` | `S-2212-003370` | **YES** | $53810 \times 37605$ | $0.2527 \times 0.2527$ | 2 | $16.001361\times$ | $3363 \times 2350$ | $4.043544$ | $4.043544$ | **$4.098827$** |
| `V3F1_KPMP_005` | `29-10422` | `S-2010-008321` | **`S-2107-015180`** | **NO (MISMATCH)** | $101642 \times 29891$ | $0.2527 \times 0.2527$ | 2 | $16.001590\times$ | $6352 \times 1868$ | $4.043614$ | **$4.043602$** | **$4.098885$** |
| `V3F1_KPMP_006` | `28-12557` | `S-2109-005112` | **`S-2109-007005`** | **NO (MISMATCH)** | $71747 \times 40430$ | $0.2527 \times 0.2527$ | 2 | $16.003106\times$ | $4484 \times 2526$ | $4.043614$ | **$4.043985$** | **$4.099274$** |
| `V3F1_KPMP_007` | `31-10340` | `S-2104-001290` | **`S-2108-000599`** | **NO (MISMATCH)** | $57796 \times 29023$ | $0.2527 \times 0.2527$ | 2 | $16.004690\times$ | $3612 \times 1813$ | $4.043614$ | **$4.044385$** | **$4.099680$** |
| `V3F1_KPMP_008` | `31-10078` | `S-2011-006734` | **`S-2001-005361`** | **NO (MISMATCH)** | $71747 \times 54138$ | $0.2527 \times 0.2527$ | 2 | $16.001813\times$ | $4484 \times 3383$ | $4.043614$ | **$4.043658$** | **$4.098942$** |

### 2.2 Critical Calibration-to-Slide Provenance Defect Found on Regions 5–8
1. **Hardcoded Non-Existent Slide IDs:** In `scripts/run_v3f1_evaluation.py` (lines 174–228), `V3F1_KPMP_005..008` were manually entered with four slide IDs (`S-2010-008321`, `S-2109-005112`, `S-2104-001290`, `S-2011-006734`) that **do not exist** in `PHASEB_slide_audit.csv` or the local KPMP cohort.
2. **Copy-Pasted MPP from Region 2:** For all four regions `005..008`, `run_v3f1_evaluation.py` reused Region 2's Level 2 MPP (`4.043614 µm`) rather than reading each true source slide's OpenSlide Level 2 MPP (`4.043602`, `4.043985`, `4.044385`, `4.043658 µm`).
3. **Calibration Ownership Verdict:** Calibration metadata belonged to the exact source slide for only **4/8** KPMP rows (`V3F1_KPMP_001..004`) in `V3F1_SAMPLE_MANIFEST.csv`; rows `005..008` failed exact slide-to-metadata linkage until reconciled above against the actual `.svs` headers.

---

## 3. TILE COORDINATE TRANSFORMATION AUDIT (ALL 8 REGIONS)

In `stage2A_audit/PHASEB_select_regions.py`, each region is extracted from Pyramid Level 2 as a $519 \times 519$ pixel crop and then resized to $512 \times 512$ pixels to approximate the $4.1\ \mu\text{m/px}$ target spacing:

$$\text{L0 Origin} = \operatorname{round}\!\big((x_2, y_2) \times d_2\big), \qquad \text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times \frac{519}{512}$$

| V3-F1 ID | True Slide ID | L2 Origin $(x_2, y_2)$ | Exact $d_2$ | Recorded L0 Origin $(x_0, y_0)$ | Computed $\operatorname{round}(x_2 d_2, y_2 d_2)$ | Coord Verified? | Crop $\to$ Output (px) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `S-2209-009414` | $(0,\ 519)$ | $16.003069$ | $(0,\ 8306)$ | $(0,\ 8306)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_002` | `S-2105-008148` | $(5709,\ 2595)$ | $16.001637$ | $(91353,\ 41524)$ | $(91353,\ 41524)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_003` | `S-1908-009834` | $(0,\ 1557)$ | $16.002444$ | $(0,\ 24916)$ | $(0,\ 24916)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_004` | `S-2212-003370` | $(1557,\ 1038)$ | $16.001361$ | $(24914,\ 16609)$ | $(24914,\ 16609)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_005` | `S-2107-015180` | $(1557,\ 1038)$ | $16.001590$ | $(24914,\ 16610)$ | $(24914,\ 16610)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_006` | `S-2109-007005` | $(3114,\ 1557)$ | $16.003106$ | $(49834,\ 24917)$ | $(49834,\ 24917)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_007` | `S-2108-000599` | $(519,\ 1038)$ | $16.004690$ | $(8306,\ 16613)$ | $(8306,\ 16613)$ | **EXACT** | $519\times 519 \to 512\times 512$ |
| `V3F1_KPMP_008` | `S-2001-005361` | $(2595,\ 2076)$ | $16.001813$ | $(41525,\ 33220)$ | $(41525,\ 33220)$ | **EXACT** | $519\times 519 \to 512\times 512$ |

All 8/8 Level 2 $\to$ Level 0 tile coordinate transformations match exact integer pixel positions (`0 px` discrepancy).

---

## 4. PHYSICAL AREA AUDIT (ALL 8 REGIONS: V3-F1 UNRESCALED VS. TRUE RESCALED)

In `scripts/run_v3f1_evaluation.py` (lines 485–488), pixel area was calculated from the **pre-resize** Level 2 MPP (`spec.known_mpp`) rather than the **post-resize** effective MPP ($\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times 519/512 \approx 4.099\ \mu\text{m}$). Because $(519/512)^2 = 1.02753$, using unrescaled Level 2 MPP systematically underestimates every physical area by **$2.679\%$** (and up to **$2.716\%$** on `V3F1_KPMP_007` when combined with the copy-pasted MPP error):

| V3-F1 ID | Eligible Pixels | V3-F1 Tissue Area ($\text{mm}^2$) | **True Rescaled Tissue Area ($\text{mm}^2$)** | Area Underestimation | V3-F1 AI Fibrosis Area ($\text{mm}^2$) | **True Rescaled AI Fibrosis Area ($\text{mm}^2$)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | $259,700$ | $4.247067$ | **$4.363990$** | $-2.679\%$ | $0.000000$ | **$0.000000$** |
| `V3F1_KPMP_002` | $261,419$ | $4.274413$ | **$4.392090$** | $-2.679\%$ | $0.000000$ | **$0.000000$** |
| `V3F1_KPMP_003` | $260,372$ | $4.257724$ | **$4.374941$** | $-2.679\%$ | $0.041437$ | **$0.042578$** |
| `V3F1_KPMP_004` | $261,769$ | $4.279988$ | **$4.397819$** | $-2.679\%$ | $0.000000$ | **$0.000000$** |
| `V3F1_KPMP_005` | $260,299$ | $4.256101$ | **$4.373248$** | $-2.679\%$ | $0.846024$ | **$0.869310$** |
| `V3F1_KPMP_006` | $260,270$ | $4.255626$ | **$4.373589$** | $-2.697\%$ | $0.203420$ | **$0.209059$** |
| `V3F1_KPMP_007` | $259,159$ | $4.237461$ | **$4.355782$** | $-2.716\%$ | $0.429487$ | **$0.441479$** |
| `V3F1_KPMP_008` | $261,770$ | $4.280153$ | **$4.398084$** | $-2.681\%$ | $0.000000$ | **$0.000000$** |
| **Patient Mean ($N=8$)** | **$260,595$** | **$4.261067$** | **$4.378693$** | **$-2.686\%$** | **$0.190046$** | **$0.195303$** |

---

## 5. CRITICAL METROLOGICAL APPRAISAL

### Does an SVS Header Tag Establish External Metrological Accuracy?
**NO.** Even after correcting both the slide-ID linkage error (regions 5–8) and the $519 \to 512$ rescaling factor (all 8 regions):
1. **Nominal Optical Metadata vs. Calibrated Physical Standard:** The Aperio SVS tag (`openslide.mpp-x = openslide.mpp-y = 0.2527`) is a nominal scanner configuration parameter written by the slide scanner software, not an external physical measurement of the tissue section.
2. **Absence of Co-Mounted Stage Micrometer:** None of the KPMP whole slides include a NIST-traceable physical calibration target (e.g., $10\ \mu\text{m}$ reticle) scanned under the same optical conditions.
3. **Unquantified Histological & Optical Uncertainty:** Formalin fixation, paraffin processing, microtome sectioning compression/stretching, coverslip optics, and focal plane drift introduce uncalibrated dimensional variance beyond header nominal precision.
4. **Governance Conclusion:** Container-embedded MPP supports *exploratory physical scale standardization* once rescaling and exact slide linkage are verified, but **never constitutes certified external metrological ground truth**.
