# RENALFIBRO-AI V3-F1.1 — COHORT IDENTITY FORENSIC RECONCILIATION AUDIT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_1_COHORT_IDENTITY_AUDIT.md`  
**Audit Date (UTC):** `2026-11-19T15:15:00Z`  
**Status:** COMPLETE AND INDEPENDENTLY RECONCILED  
**Core Governance Rule:** NEVER EQUATE FILENAME-FAMILY CLUSTERS WITH VERIFIED PATIENTS  

---

## 1. OBJECTIVE & RECONCILIATION SCOPE

This audit investigates the cohort identity structure of the 20 biopsy image records evaluated in Stage V3-F1 (`V3F1_SAMPLE_MANIFEST.csv`).

The goal is to determine the exact level of biological and statistical independence across all 20 samples, establishing:
1. Verified patient identity availability.
2. Whole-slide image (WSI) identity availability.
3. Filename-family cluster identity.
4. Whether multiple images originate from the same patient or slide.
5. Whether patient-level statistical independence can be scientifically asserted.

### Standardized Identity Taxonomy
Per strict regulatory and epidemiological standards, every sample in this audit is classified into one of four mutually exclusive identity tiers:
- **`Verified patient-level sample`:** Legally and clinically de-identified patient ID is structurally verified in source repository records, and exactly one sample from this patient is included.
- **`Filename-family cluster`:** Multiple image crops sharing a common numerical filename prefix from an external repository (e.g. Mendeley), where participant-level and slide-level linkage were omitted by the dataset creators.
- **`Image-level sample (Unknown identity)`:** Unregistered ad-hoc image files with zero institutional provenance, patient metadata, or scanner provenance.
- **`Correlated sub-sample`:** Multiple image regions originating from the same verified patient or glass slide.

---

## 2. 20-IMAGE COHORT FORENSIC BREAKDOWN TABLE

| Record ID | Source Dataset | Image Filename | Standardized Sample Classification | Verified Patient ID | Verified Slide ID | Filename-Family Cluster | Independence Status |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `V3F1_USER_001` | User Scratch | `media_..._7e638a91.jpg` | **Image-level sample (Unknown identity)** | `UNAVAILABLE` | `UNAVAILABLE` | `7e638a91` | **UNVERIFIED** (Unknown origin) |
| `V3F1_USER_002` | User Scratch | `media_..._3dedb409.jpg` | **Image-level sample (Unknown identity)** | `UNAVAILABLE` | `UNAVAILABLE` | `3dedb409` | **UNVERIFIED** (Unknown origin) |
| `V3F1_USER_003` | User Scratch | `media_..._a39fd53a.jpg` | **Image-level sample (Unknown identity)** | `UNAVAILABLE` | `UNAVAILABLE` | `a39fd53a` | **UNVERIFIED** (Unknown origin) |
| `V3F1_USER_004` | User Scratch | `media_..._654f179b.jpg` | **Image-level sample (Unknown identity)** | `UNAVAILABLE` | `UNAVAILABLE` | `654f179b` | **UNVERIFIED** (Unknown origin) |
| `V3F1_KPMP_001` | KPMP WSI | `PHASEB_region_001_input.png` | **Verified patient-level sample** | `34-10730` | `S-2209-009414` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_002` | KPMP WSI | `PHASEB_region_002_input.png` | **Verified patient-level sample** | `27-10157` | `S-2105-008148` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_003` | KPMP WSI | `PHASEB_region_003_input.png` | **Verified patient-level sample** | `33-10005` | `S-1908-009834` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_004` | KPMP WSI | `PHASEB_region_004_input.png` | **Verified patient-level sample** | `27-10262` | `S-2212-003370` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_005` | KPMP WSI | `PHASEB_region_005_input.png` | **Verified patient-level sample** | `29-10422` | `S-2107-015180` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_006` | KPMP WSI | `PHASEB_region_006_input.png` | **Verified patient-level sample** | `28-12557` | `S-2109-007005` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_007` | KPMP WSI | `PHASEB_region_007_input.png` | **Verified patient-level sample** | `31-10340` | `S-2108-000599` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_KPMP_008` | KPMP WSI | `PHASEB_region_008_input.png` | **Verified patient-level sample** | `31-10078` | `S-2001-005361` | N/A (WSI Region) | **VERIFIED INDEPENDENT** |
| `V3F1_RENFAST_001` | RENFAST | `1004762.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004762` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_002` | RENFAST | `1004764_2.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004764` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_003` | RENFAST | `1004766.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004766` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_004` | RENFAST | `1004768_10.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004768` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_005` | RENFAST | `1004774.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004774` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_006` | RENFAST | `1004780.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004780` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_007` | RENFAST | `1004784_2.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004784` | **CLUSTER-SEPARATED ONLY** |
| `V3F1_RENFAST_008` | RENFAST | `1004790_2.png` | **Filename-family cluster** | `UNAVAILABLE` | `UNAVAILABLE` | `1004790` | **CLUSTER-SEPARATED ONLY** |

---

## 3. AUDIT FINDINGS BY SUB-COHORT

### 3.1 Sub-Cohort A: User Upload Scratch Images ($N=4$)
- **Data Source:** User uploads submitted during ad-hoc scratch testing.
- **Provenance Deficit:** These images possess no DICOM, TIFF, or Aperio metadata tags. No institutional source, patient identifier, tissue block identifier, or slide registration number is available.
- **Statistical Independence:** **Cannot be established.** It is impossible to prove whether `USER_001` and `USER_002` originate from different patients, the same patient, or even different fields of view from the same histological section.
- **Scientific Status:** Strictly classified as **`Image-level sample (Unknown identity)`**. Reporting these as independent clinical patients is scientifically inadmissible.

### 3.2 Sub-Cohort B: KPMP Whole-Slide Biopsy Regions ($N=8$)
- **Data Source:** KPMP Kidney Tissue Atlas (open catalog development cohort).
- **Provenance Verification:**
  - Every region is derived from an Aperio ScanScope whole-slide image with verified SVS container metadata.
  - De-identified participant IDs (`34-10730`, `27-10157`, `33-10005`, `27-10262`, `29-10422`, `28-12557`, `31-10340`, `31-10078`) are recorded in the central KPMP clinical registry.
  - Slide IDs (`S-2209-009414`, `S-2105-008148`, `S-1908-009834`, `S-2212-003370`, `S-2107-015180`, `S-2109-007005`, `S-2108-000599`, `S-2001-005361`) were directly verified against the local Aperio `.svs` files, `stage2A_audit/PHASEB_slide_audit.csv`, and `stage2A_audit/PHASEB_region_manifest.csv`. (Note: In `scripts/run_v3f1_evaluation.py` and `V3F1_SAMPLE_MANIFEST.csv`, regions `V3F1_KPMP_005..008` contained four mistranscribed slide IDs — `S-2010-008321`, `S-2109-005112`, `S-2104-001290`, `S-2011-006734` — which do not exist in `PHASEB_slide_audit.csv`; all four are reconciled in `V3F1_1_CALIBRATION_AUDIT.md`.)
- **Statistical Independence:** **Independently established.** In this 8-sample selection, exactly **one** region per participant was selected from **eight distinct** whole slides.
- **Scientific Status:** Strictly classified as **`Verified patient-level sample`**. Patient-level statistical aggregation (mean, median, SD, IQR) is scientifically valid for this sub-cohort alone.

### 3.3 Sub-Cohort C: RENFAST Benchmark Images ($N=8$)
- **Data Source:** Mendeley Data open benchmark repository (`10.17632/m2t49zf6xr.1`).
- **Provenance Deficit:**
  - As documented in `stage2A_audit/DATASET_AUDIT.md`, the Mendeley archive contains 300 unique patches, but **omits all participant, patient, hospital, and slide metadata**.
  - The filenames contain numerical prefixes (e.g., `1004768`, `1004768_10`, `1004768_11`, etc.).
  - Filename-family clustering groups all patches sharing the prefix `1004768`. Selecting 8 distinct families guarantees that no two patches share the same filename stem.
- **Statistical Independence:** **Cannot be established at the patient level.** A filename family merely indicates that images share a naming convention. The 8 families could originate from 8 patients, or they could represent 8 slides from 2 patients. Equating a filename prefix with a human subject violates clinical epidemiology standards.
- **Scientific Status:** Strictly classified as **`Filename-family cluster`**. Patient-level aggregation is strictly blocked.

---

## 4. FORMAL SYNTHESIS

```
Total Evaluated Image Canvases: N = 20
├── Verified Patient-Level Samples:                  8 (40.0%) [KPMP Cohort]
├── Filename-Family Clusters (Patient ID Unknown):   8 (40.0%) [RENFAST Test Set]
└── Image-Level Samples (Unknown Identity):          4 (20.0%) [User Scratch Uploads]
```

### Actionable Directives
1. **Never claim "20 independent patients":** The evaluation dataset contains exactly **8 verified patients**, 8 family clusters, and 4 unverified image samples.
2. **Strictly isolate patient-level statistics:** Mean patient-level fibrosis and inter-participant variance may be calculated **only** on the 8 KPMP verified participants.
3. **Manifest Governance:** In `V3F1_SAMPLE_MANIFEST.csv`, rename patient ID labels from pseudo-patient tags to their exact epidemiological categories (`UNKNOWN_IDENTITY` and `FILENAME_FAMILY_CLUSTER`).
