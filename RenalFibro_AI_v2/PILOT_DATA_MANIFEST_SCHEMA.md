# PILOT DATASET MANIFEST SCHEMA AND DE-IDENTIFICATION SPECIFICATION
## RenalFibro-AI (v2) Data Governance Standard

**Document Version:** 1.0  
**Status:** Specified & Implemented  
**Date:** 2026-11-19  
**System Location:** `src/annotation/manifest.py`  
**Compliance Standards:** HIPAA Safe Harbor (45 CFR § 164.514), GDPR Article 4(5) Pseudonymisation, STARD-AI  

---

## 1. Overview and Core De-Identification Rule

The Pilot Dataset Manifest defines the mandatory schema for recording case-level, slide-level, scanner, and governance metadata for every renal biopsy evaluated in a pilot study.

### Mandatory Prohibition of Identifiers
The manifest engine enforces the following rule:
> **Zero direct identifiers may be stored.** Patient names, medical record numbers (MRNs), national identity numbers (SSN/NHS), dates of birth (DOBs), addresses, telephone numbers, and email addresses are strictly prohibited.
> The software automatically scans all fields and metadata keys and raises a fatal exception if any PII pattern is detected.

---

## 2. Field Specifications: `PilotCaseManifest`

| Field Identifier | Type | Required | Example | Specification & Permitted Values |
| :--- | :--- | :---: | :--- | :--- |
| `pseudonymous_case_id` | `str` | Yes | `CASE_PILOT_001` | Unique random or sequential study code |
| `slide_id` | `str` | Yes | `SLIDE_P001_TRI` | Physical or digital slide scan identifier |
| `tissue_type` | `str` | Yes | `kidney_biopsy_native` | `kidney_biopsy_native`, `kidney_allograft`, `resection` |
| `stain_type` | `str` | Yes | `massons_trichrome` | `massons_trichrome`, `sirius_red`, `pas`, `h_and_e` |
| `scanner_manufacturer_model` | `str` | Yes | `Hamamatsu_NanoZoomer_S360`| Scanner hardware manufacturer and model |
| `native_mpp_x` | `float` | Yes | `0.25` | Level 0 native pixel spacing in X ($\mu\text{m/px}$) |
| `native_mpp_y` | `float` | Yes | `0.25` | Level 0 native pixel spacing in Y ($\mu\text{m/px}$) |
| `pyramid_dimensions_hw` | `list` | Yes | `[(35000, 25000), ...]` | Array of $(H, W)$ dimensions across pyramid levels |
| `target_tissue_compartment` | `str` | Yes | `cortex` | Target histological region evaluated |
| `annotation_status` | `str` | Yes | `PENDING_RATERS` | `PENDING_RATERS`, `BOTH_RATERS_DONE`, `ADJUDICATED` |
| `rater_1_pseudonym` | `str` | No | `PATH_PILOT_A` | Controlled pseudonym for Observer 1 |
| `rater_2_pseudonym` | `str` | No | `PATH_PILOT_B` | Controlled pseudonym for Observer 2 |
| `adjudicator_pseudonym` | `str` | No | `ADJ_PILOT_SENIOR` | Controlled pseudonym for Adjudicator |
| `ethics_approval_reference` | `str` | Yes | `IRB_2026_0192_APPROVED` | Institutional ethics protocol reference |
| `data_use_permission_reference`| `str` | Yes | `DUA_CONSORTIUM_2026` | Legal data transfer / use agreement number |
| `inclusion_status` | `str` | Yes | `INCLUDED` | `INCLUDED` or `EXCLUDED` |
| `exclusion_reason` | `str` | No | `None` / `Artefact > 30%` | Mandatory clinical/technical reason if excluded |

---

## 3. Serialization Formats: CSV and JSON

1. **JSON Cohort Manifest:**
   Root object containing study header, ethics reference, governing institution, total case count, and array of case dictionaries.
2. **CSV Cohort Manifest:**
   Flat tabular representation matching the 16 core headers above, designed for auditing and cross-platform ingestion.

---

## 4. Verification Evidence

- `test_pilot_manifest_and_pii_rejection`: Confirms that attempts to insert names, MRNs, or PII keys trigger immediate `ValueError` rejection.
- Bidirectional serialization verified across JSON and CSV exports.
