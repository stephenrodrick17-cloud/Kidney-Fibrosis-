# RENALFIBRO-AI V3-F1.1 — RENFAST REFERENCE-MASK PROVENANCE & GOVERNANCE AUDIT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_1_REFERENCE_MASK_PROVENANCE.md`  
**Audit Date (UTC):** `2026-11-20T05:10:00Z`  
**Status:** COMPLETE AND FORMALLY RECLASSIFIED  
**Mandatory Directive:** RECLASSIFY "PATHOLOGIST GROUND TRUTH" TO `REFERENCE_MASK`  

---

## 1. OBJECTIVE & REGULATORY CONTEXT

In medical device software and clinical artificial intelligence (SaMD / FDA / CE-MDR), a reference standard cannot be designated as "pathologist ground truth" or "expert reference" without an independently documented clinical provenance trail.

This audit inspected the available local provenance evidence for the binary masks stored in `MANUAL_FIBROSIS` within the RENFAST benchmark archive (`D:\patent\m2t49zf6xr-1.zip`, SHA-256 `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e`, extracted mirror `D:\patent\working\m2t49zf6xr-1\`, Mendeley Data DOI `10.17632/m2t49zf6xr.1`):

1. Original dataset documentation and prior local permission/dataset audits (`stage2A_audit/DATASET_AUDIT.md`, `STAGE3B_DATA_PERMISSION_AUDIT.md`).
2. Annotation methodology documented in the local archive.
3. Annotator identity and professional certification (e.g., named board-certified renal pathologist vs. resident vs. engineering researcher).
4. Multi-observer blinding, rater count, and adjudication records.
5. Inter-rater reliability metrics (Cohen's kappa, Fleiss' kappa, inter-rater Dice, ICC).

---

## 2. FORENSIC AUDIT OF RENFAST PROVENANCE EVIDENCE

### 2.1 Primary Repository Records (Mendeley Data DOI `10.17632/m2t49zf6xr.1`)
- **Dataset Authors / Institution (per `STAGE3B_DATA_PERMISSION_AUDIT.md`):** Massimo Salvi, Alessandro Mogetta, Kristen M. Meiburger, Alessandro Gambella, Luca Molinaro, Antonella Barreca, Mauro Papotti, and Filippo Molinari (Politecnico di Torino & AOU Città della Salute e della Scienza / University of Turin; *Electronics* 2020).
- **Archive Structure (`stage2A_audit/DATASET_AUDIT.md`, lines 17–20):** 2,350 archive entries spanning 300 unique Masson's trichrome (`TRIC`) fibrosis basenames (250 train + 50 test, with 250 extra colliding train entries whose content identity remains unverified) and 350 periodic acid-Schiff (`PAS`) vessel basenames. Contains `MANUAL_FIBROSIS` and `MANUAL_TISSUE` mask folders, plus `0` licence, README, or protocol text files inside the ZIP archive.
- **Physical Resolution:** Neither the Mendeley record nor the local archive documents physical pixel spacing (`MPP`) or calibrated magnification.
- **Licence / Reuse Terms:** Conflicted and locally unarchived (`STAGE3B_DATA_PERMISSION_AUDIT.md`: classified `PERMISSION_REQUIRED` due to zero licence files in the archive, blank local permission registers, and conflict between live Mendeley `CC BY 4.0` notice and an unarchived non-redistribution note in `PREREG_RENFAST_BASELINE.md`).

### 2.2 Annotation Methodology, Annotator Identity & Pathologist Involvement
- **Local Archive Evidence:** The archive supplies raw image/mask pairs (`IMAGES/*.png`, `MANUAL_FIBROSIS/*.tif`, `MANUAL_TISSUE/*.tif`) with **zero accompanying annotation protocol, case-level attribution, or sign-off metadata**.
- **Per-Mask Annotator Identity:** No per-image annotator identifier, professional credential, or board-certified renal pathologist sign-off is stored in the archive or local documentation. While the associated publication includes pathology co-authors, the dataset archive does not document which individuals delineated each specific `MANUAL_FIBROSIS` mask, whether annotations were drawn strictly by board-certified renal pathologists or assisted by trainees/algorithmic pre-segmentation, or what boundary/compartment inclusion criteria were enforced.
- **Status:** **UNVERIFIED AT THE DATASET/ARCHIVE LEVEL.**

### 2.3 Multi-Observer Review, Blinding & Adjudication Records
- **Rater Count:** Exactly **one** binary mask per image is supplied (`MANUAL_FIBROSIS/<id>.tif`). No multi-rater masks (`Rater_1`, `Rater_2`, etc.) are included.
- **Blinding & Adjudication:** Zero blinding protocol, consensus panel log, or adjudication trail is present in the dataset archive or project audit records.
- **Inter-Rater Reliability:** No Cohen's kappa, Fleiss' kappa, ICC, or inter-observer Dice score is available for the dataset masks.

### 2.4 Direct Corroboration from Prior Project Audits
`D:\patent\stage2A_audit\DATASET_AUDIT.md` (lines 17–23, 40) explicitly recorded:
> *"The Mendeley record describes 300 Masson's trichrome (`TRIC`) images for renal fibrosis detection... The local archive has manual fibrosis and tissue masks (`MANUAL_FIBROSIS`, `MANUAL_TISSUE`) for the fibrosis task... The Mendeley record does not state a patient count; participant identities/linkage to KPMP are not reported... The Mendeley record does not state physical pixel spacing or magnification... The Mendeley page's licence field is blank, and the local archive contains no README/licence/terms file... Therefore, there is currently no dataset that can be designated both usable under verified terms and supported by the required expert-mask provenance."*

---

## 3. MANDATORY RECLASSIFICATION OF VALIDATION TERMINOLOGY

Because independent expert-annotation provenance (named board-certified annotator attribution per mask, multi-observer blinding, adjudication records, and inter-rater reliability) cannot be demonstrated from the dataset archive and local audit evidence, reporting RENFAST `MANUAL_FIBROSIS` comparisons as "pathologist ground truth" or "expert-reference performance" is scientifically inadmissible.

Effective immediately, the validation category is renamed to **`REFERENCE_MASK`**:

| Previous Terminology (V3-F1) | Mandatory Reclassified Terminology (V3-F1.1) |
| :--- | :--- |
| Pathologist Ground Truth (GT) | **`REFERENCE_MASK`** (Dataset-Supplied Binary Mask) |
| Pathologist Reference Dice (`pathologist_ref_dice`) | **`REFERENCE_MASK` Dice** ($\text{Dice}_{\text{ref}}$) |
| Pathologist Reference IoU (`pathologist_ref_iou`) | **`REFERENCE_MASK` IoU** ($\text{IoU}_{\text{ref}}$) |
| Pathologist Reference Precision | **`REFERENCE_MASK` Precision** |
| Pathologist Reference Recall | **`REFERENCE_MASK` Recall** |
| Expert-Reference Validation | **`REFERENCE_MASK` Benchmark Agreement** |

### Governance Rules for Reporting
1. **No Claims of Certified Pathologist Ground Truth:** All future tables, manuscripts, and outputs must explicitly state that RENFAST metrics evaluate agreement with dataset-supplied `REFERENCE_MASK` files (`MANUAL_FIBROSIS`), not independently adjudicated multi-pathologist clinical ground truth.
2. **Preserve Historical Column Names Without Altering Past Records:** Existing CSV column names (`pathologist_ref_*`) in historical `V3F1_SAMPLE_MANIFEST.csv` are preserved read-only for audit traceability, but all V3-F1.1+ scientific reporting reclassifies those metrics strictly under **Category A: AI versus `REFERENCE_MASK` Agreement**.
