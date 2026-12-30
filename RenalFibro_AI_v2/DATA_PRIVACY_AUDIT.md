# DATA PRIVACY AND DE-IDENTIFICATION AUDIT
**RenalFibro-AI v2 — Manifest Schema & Privacy Safeguards**  
**Audit Date:** 2026-11-19  
**Status:** COMPLETE — HARDENED & VERIFIED  

---

## 1. Executive Summary & Scope

Biomedical image analysis pipelines are subject to stringent patient privacy regulations (such as the HIPAA Privacy Rule in the United States and the General Data Protection Regulation [GDPR] in the European Union). In digital histopathology, whole-slide image headers and metadata manifests frequently present risk vectors for accidental Protected Health Information (PHI) or Personally Identifiable Information (PII) leakage.

This audit evaluated the privacy, allowlisting, and de-identification infrastructure implemented in `src/annotation/manifest.py`.

---

## 2. Threat Modeling & Vulnerability Analysis

### Threat Vector 1: Arbitrary Free-Text Metadata Smuggling (Covert Channels)
- **Vulnerability:** Unconstrained dictionary structures (`custom_metadata: Dict[str, Any]`) allow arbitrary key-value pairs (e.g., `{"clinical_notes": "Patient admitted on 2026-05-12..."}`). Free text is notoriously difficult to sanitize automatically and is a primary source of data breaches.
- **Remediation:** Enforced a strict metadata key allowlist:
  ```python
  ALLOWED_CUSTOM_METADATA_KEYS = {
      "biopsy_core_length_mm",
      "fixation_time_hours",
      "scanner_software_version",
      "embedding_medium",
      "staining_batch_id",
      "section_thickness_um",
      "stain_protocol_version",
      "fixture_type",
  }
  ```
  Attempting to add unallowlisted keys (e.g., `{"arbitrary_clinical_notes": "..."}`) triggers an immediate `ValueError`.
- **Classification:** `PASS`

### Threat Vector 2: Embedded PII in Metadata Keys or Values
- **Vulnerability:** Even within allowlisted fields (such as `staining_batch_id`), an operator could embed patient identifiers (e.g., `{"staining_batch_id": "BATCH_01_mrn_998231"}`). Furthermore, standard word boundary regexes (`\bmrn\b`) fail to detect tokens delimited by underscores (`_`) because python regex considers underscores to be word characters.
- **Remediation:** Updated regex patterns to explicitly check word boundaries and underscore tokens:
  ```python
  FORBIDDEN_PII_PATTERNS = [
      re.compile(r"(patient_name|first_name|last_name|full_name|(?:\b|_)name(?:\b|_))", re.IGNORECASE),
      re.compile(r"((?:\b|_)mrn(?:\b|_)|medical_record|(?:\b|_)ssn(?:\b|_)|social_security|nhs_number)", re.IGNORECASE),
      re.compile(r"((?:\b|_)dob(?:\b|_)|birth_date|date_of_birth)", re.IGNORECASE),
      re.compile(r"((?:\b|_)phone(?:\b|_)|telephone|(?:\b|_)email(?:\b|_)|home_address|postal_code)", re.IGNORECASE),
  ]
  ```
  Both keys and values of `custom_metadata` are scanned during initialization.
- **Classification:** `PASS`

### Threat Vector 3: Conflation of Slide Identifiers and Image Crops
- **Vulnerability:** When multiple regions-of-interest (ROIs) or tiles are extracted from a single biopsy slide, using a single identifier causes metadata collisions and potential linking back to source accession numbers.
- **Remediation:** Explicitly separated `slide_id` from `image_id` in `PilotCaseManifest`, ensuring that crop-level provenance is tracked independently from physical glass slide IDs.
- **Classification:** `PASS`

---

## 3. Regulatory Limitations & Boundaries

> [!WARNING]
> **Regulatory Disclaimer:** Software pattern-matching rules and allowlists provide programmatic defense-in-depth, but **DO NOT constitute legal HIPAA Safe Harbor de-identification or GDPR anonymization certification**.

1. **HIPAA Safe Harbor (45 CFR § 164.514(b)(2)):** Requires the removal of 18 specific categories of identifiers. Regex scanning provides heuristic rejection of overt identifiers, but true de-identification requires institutional oversight, removal of slide label macro images, and scrubbing of TIFF EXIF/IPTC image headers before ingestion.
2. **Data Use Agreements (DUA):** Every real dataset ingested into RenalFibro-AI must be backed by an executed DUA and IRB protocol reference (tracked in `PilotCaseManifest.ethics_approval_reference` and `data_use_permission_reference`).
3. **Re-identification Risk:** In rare disease cohorts, high-dimensional metadata (such as exact fixation time, age, and clinical stage) could theoretically enable re-identification. Clinical deployments must enforce formal k-anonymity protocols.
- **Classification:** `PASS WITH LIMITATIONS`

---

## 4. Verification Test Matrix

| Test Scenario | Input Trigger | Expected System Behavior | Actual Result |
|---|---|---|---|
| Unallowlisted Metadata Key | `custom_metadata={"notes": "..."}` | Throws `ValueError: Unallowlisted metadata key` | **PASS** |
| Underscore-Delimited MRN | `custom_metadata={"staining_batch_id": "BATCH_01_mrn_998231"}` | Throws `ValueError: PII/PHI violation detected` | **PASS** |
| Embedded Patient Name | `pseudonymous_case_id="CASE_patient_name_John"` | Throws `ValueError: PII/PHI violation detected` | **PASS** |
| Valid Technical Metadata | `custom_metadata={"section_thickness_um": 3.0}` | Successfully instantiated & validated | **PASS** |
