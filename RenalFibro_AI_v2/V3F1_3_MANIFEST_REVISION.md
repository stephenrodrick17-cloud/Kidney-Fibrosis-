# RENALFIBRO-AI V3-F1.3 — SAMPLE MANIFEST REVISION & METHODOLOGICAL AUDIT

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Document ID:** `V3F1_3_MANIFEST_REVISION.md`  
**Associated Data File:** `V3F1_3_SAMPLE_MANIFEST_REVISION.csv` (20 image-level rows)  
**Execution Timestamp:** `2026-11-20T05:59:53Z` (`11:29:53+05:30`)  
**Rule Compliance:** Historical `V3F1_SAMPLE_MANIFEST.csv` preserved untouched; revisions recorded in a new versioned manifest.

---

## 1. PURPOSE & MOTIVATION OF MANIFEST REVISION

During the V3-F1.1 and V3-F1.2 forensic audits, three critical documentation and calculation issues were identified in the original V3-F1 evaluation manifest:
1. **Four Mistranscribed KPMP Slide IDs:** `V3F1_KPMP_005..008` carried copy-pasted or non-existent slide IDs in the evaluation runner script.
2. **Unrescaled Pixel Calibration Spacing:** KPMP physical areas were computed using raw Level 2 MPP ($\sim 4.044\ \mu\text{m/px}$) rather than the post-bicubic-resize effective spacing ($\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times 519/512 \approx 4.099\ \mu\text{m/px}$), causing a systematic $\sim 2.68\%$ underestimation of physical areas.
3. **OOD Discrepancy (Sample 7e638a91):** Divergence between canonical whole-canvas OOD calculation (`qc_engine.py`, Case A) and foreground-masked extraction (`run_v3f1_evaluation.py`, Case B).

The versioned file `V3F1_3_SAMPLE_MANIFEST_REVISION.csv` resolves all three issues while providing explicit dual-column reporting.

---

## 2. RECONCILIATION OF KPMP SLIDE IDENTIFIERS & PROVENANCE

All 8 KPMP whole-slide images (WSIs) were verified against their original OpenSlide `.svs` metadata in `D:\patent\stage2A_audit\PHASEB_slide_audit.csv` and local raw `.svs` files. The four mistranscribed slide IDs were corrected:

| Image Identifier | Participant ID | V3-F1 Erroneous Slide ID | **True Verified Slide ID** | OpenSlide Native MPP ($\mu\text{m}$) | Level 2 Downsample | Coordinate Match Error |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `34-10730` | `S-2209-009414` | `S-2209-009414` | 0.252726 | 16.0014× | 0 px |
| `V3F1_KPMP_002` | `27-10157` | `S-2105-008148` | `S-2105-008148` | 0.252726 | 16.0000× | 0 px |
| `V3F1_KPMP_003` | `33-10005` | `S-1908-009834` | `S-1908-009834` | 0.252739 | 16.0000× | 0 px |
| `V3F1_KPMP_004` | `27-10262` | `S-2212-003370` | `S-2212-003370` | 0.252721 | 16.0000× | 0 px |
| `V3F1_KPMP_005` | `29-10422` | *`S-2010-008321` (typo)* | **`S-2107-015180`** | 0.252725 | 16.0000× | 0 px |
| `V3F1_KPMP_006` | `28-12557` | *`S-2109-005112` (typo)* | **`S-2109-007005`** | 0.252749 | 16.0000× | 0 px |
| `V3F1_KPMP_007` | `31-10340` | *`S-2104-001290` (typo)* | **`S-2108-000599`** | 0.252774 | 16.0000× | 0 px |
| `V3F1_KPMP_008` | `31-10078` | *`S-2011-006734` (typo)* | **`S-2001-005361`** | 0.252728 | 16.0000× | 0 px |

---

## 3. PHYSICAL AREA RESCALING MATHEMATICS ($519 \to 512$ CROP RESIZING)

In `PHASEB_select_regions.py`, each tile was extracted from Level 2 at dimensions $519 \times 519$ to match nominal $4.1\ \mu\text{m/px}$, then bicubic-downsampled to $512 \times 512$ for U-Net compatibility:

$$\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times \frac{519}{512} \approx 4.0988\text{ to }4.0997\ \mu\text{m/px}$$

$$\text{Area Rescaling Factor} = \left(\frac{519}{512}\right)^2 = \frac{269361}{262144} \approx 1.02753258\ (+2.753\%)$$

Omitting this factor in V3-F1 caused physical areas ($\text{mm}^2$) to be underestimated by:
$$1 - \frac{1}{1.02753258} \approx 2.679\%$$

### 3.1 Unrescaled vs. True Rescaled Physical Areas ($N=8$ Verified Patients)

| V3-F1 ID | True Slide ID | Unrescaled Fibrosis ($\text{mm}^2$) | **True Rescaled Fibrosis ($\text{mm}^2$)** | Unrescaled Tissue ($\text{mm}^2$) | **True Rescaled Tissue ($\text{mm}^2$)** | Area Delta |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `V3F1_KPMP_001` | `S-2209-009414` | 0.000000 | **0.000000** | 4.247067 | **4.363990** | +0.1169 mm² |
| `V3F1_KPMP_002` | `S-2105-008148` | 0.000000 | **0.000000** | 4.274413 | **4.392090** | +0.1177 mm² |
| `V3F1_KPMP_003` | `S-1908-009834` | 0.041437 | **0.042578** | 4.257724 | **4.374941** | +0.1172 mm² |
| `V3F1_KPMP_004` | `S-2212-003370` | 0.000000 | **0.000000** | 4.279988 | **4.397819** | +0.1178 mm² |
| `V3F1_KPMP_005` | `S-2107-015180` | 0.846024 | **0.869310** | 4.256101 | **4.373248** | +0.1171 mm² |
| `V3F1_KPMP_006` | `S-2109-007005` | 0.203420 | **0.209059** | 4.255626 | **4.373589** | +0.1180 mm² |
| `V3F1_KPMP_007` | `S-2108-000599` | 0.429487 | **0.441479** | 4.237461 | **4.355782** | +0.1183 mm² |
| `V3F1_KPMP_008` | `S-2001-005361` | 0.000000 | **0.000000** | 4.280153 | **4.398084** | +0.1179 mm² |

---

## 4. OOD RECONCILIATION: CASE A (CANONICAL) VS. CASE B (HISTORICAL)

To eliminate ambiguity regarding sample `7e638a91` (`V3F1_USER_001`), `V3F1_3_SAMPLE_MANIFEST_REVISION.csv` includes both computations:
- **Case A (Canonical Whole-Canvas):** Evaluates all canvas pixels against the Phase C reference statistics.
  - `V3F1_USER_001`: Blue mean $z = +3.0860 > 3.0 \implies \mathbf{UNUSUAL}$.
  - Overall Cohort: $11/20$ flagged `UNUSUAL` (`USER_001`, `USER_002`, `USER_004`, `KPMP_001..008`), $9/20$ `IN_RANGE`.
- **Case B (Historical Foreground-Masked):** Evaluates only foreground-masked pixels against the Phase C reference statistics.
  - `V3F1_USER_001`: Blue mean $z = +2.8787 \le 3.0 \implies \mathbf{IN\_RANGE}$.
  - Overall Cohort: $8/20$ flagged `UNUSUAL` (`KPMP_001..008`), $12/20$ `IN_RANGE`.

Under **both** cases, `V3F1_USER_001` is strictly **REJECTED** because physical calibration is unavailable and algorithmic disagreement is $26.34\ \text{pp} > 15.0\ \text{pp}$.

---

## 5. COHORT CATEGORIZATION & REFERENCE MASK PROVENANCE

In accordance with scientific integrity guidelines:
1. **User Scratch Biopsies ($N=4$):** Categorized as `EXPLORATORY_UNKNOWN_IMAGE_LEVEL`. No verified patient or slide identities exist. Uncalibrated.
2. **KPMP Biopsies ($N=8$):** Categorized as `VERIFIED_PATIENT_LEVEL`. Sourced from 8 distinct patients with verified Aperio WSI provenance. However, all 8 exhibit significant RGB color distribution shifts ($|z|_{\max} > 3.7$) and are rejected for clinical use.
3. **RENFAST Biopsies ($N=8$):** Categorized as `UNVERIFIED_FILENAME_FAMILY_CLUSTER`. Patient independence is unknown. Stored masks are labeled `REFERENCE_MASK_UNVERIFIED_PATHOLOGIST_PROVENANCE` because independent pathologist credential audits are unavailable.
