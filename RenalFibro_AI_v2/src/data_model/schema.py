"""Unified Pseudonymous Data Model & Privacy / Sample-Pairing Guards for RenalFibro-AI v3.

Connects all 15 research entities:
1. CaseRecord (patient/case)
2. TissueSampleRecord (explicit histology / molecular / paired sample linkage)
3. SlideRecord
4. ImageRecord
5. WsiTileRecord
6. CalibrationRecord
7. AnnotationRecordDB
8. ModelInferenceRecord
9. PhysicalMeasurementRecord
10. MolecularSampleRecord
11. GeneExpressionRecord
12. SpatialSpotRecord
13. HistologyMolecularAssociationRecord
14. IntegratedReportRecord
15. ExecutionProvenanceRecord
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping

# Direct PHI/PII keys strictly disallowed in pseudonymous metadata dictionaries
FORBIDDEN_PII_KEYS: frozenset[str] = frozenset(
    {
        "patient_name",
        "full_name",
        "first_name",
        "last_name",
        "name",
        "mrn",
        "medical_record_number",
        "dob",
        "date_of_birth",
        "birth_date",
        "ssn",
        "social_security_number",
        "email",
        "phone",
        "telephone",
        "address",
        "street_address",
        "national_id",
        "aadhaar",
    }
)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def assert_no_direct_pii(metadata: Mapping[str, Any] | None, *, context: str = "record") -> None:
    """Reject direct patient identifiers (names, MRNs, DOBs, emails, SSNs) in metadata."""
    if not metadata:
        return
    for raw_k, val in metadata.items():
        key_norm = str(raw_k).strip().lower().replace(" ", "_")
        if key_norm in FORBIDDEN_PII_KEYS:
            raise ValueError(
                f"Direct identifier key '{raw_k}' is prohibited in pseudonymous {context}. "
                "Use pseudonymous case_id/sample_id only."
            )
        if isinstance(val, str):
            if _EMAIL_RE.search(val):
                raise ValueError(f"Email-like direct identifier detected in {context} field '{raw_k}'.")
            if _SSN_RE.search(val):
                raise ValueError(f"SSN-like direct identifier detected in {context} field '{raw_k}'.")
        elif isinstance(val, Mapping):
            assert_no_direct_pii(val, context=f"{context}.{raw_k}")


def verify_explicit_sample_pairing(
    *,
    histology_case_id: str | None,
    histology_sample_id: str | None,
    molecular_case_id: str | None,
    molecular_sample_id: str | None,
    pairing_provenance: str | None = None,
) -> tuple[bool, str]:
    """Verify explicit, documented provenance linking a histology slide and molecular sample.

    Never assumes two datasets belong to the same patient based on filename similarity.
    """
    if not histology_case_id or not molecular_case_id:
        return False, "Missing pseudonymous case_id on histology or molecular sample."
    if histology_case_id.strip() != molecular_case_id.strip():
        return (
            False,
            f"Case ID mismatch: histology='{histology_case_id}' vs molecular='{molecular_case_id}'.",
        )
    if histology_sample_id and molecular_sample_id:
        if histology_sample_id.strip() != molecular_sample_id.strip() and not (pairing_provenance or "").strip():
            return (
                False,
                f"Sample IDs differ ('{histology_sample_id}' vs '{molecular_sample_id}') without explicit pairing_provenance.",
            )
    if not (pairing_provenance or "").strip():
        if not (histology_sample_id and molecular_sample_id and histology_sample_id.strip() == molecular_sample_id.strip()):
            return (
                False,
                "Explicit pairing_provenance or identical verified sample_id is required to link modalities.",
            )
    return True, pairing_provenance.strip() if (pairing_provenance or "").strip() else "identical_verified_case_and_sample_id"


@dataclass(frozen=True)
class CaseRecord:
    case_id: str  # Pseudonymous patient/case identifier
    study_id: str = "UNSPECIFIED_STUDY"
    cohort_label: str = ""
    created_at_utc: str = field(default_factory=_utc_now)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TissueSampleRecord:
    sample_id: str
    case_id: str
    modality_scope: str  # histology_only, molecular_only, paired_same_biopsy, paired_same_case_adjacent
    tissue_type: str = "kidney_biopsy"
    pairing_provenance: str = ""
    linked_sample_id: str | None = None
    created_at_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SlideRecord:
    slide_id: str
    sample_id: str
    case_id: str
    stain: str = "unknown"
    scanner: str = ""
    magnification: str = ""
    section_info: str = ""
    created_at_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ImageRecord:
    image_id: str
    slide_id: str
    source_name: str
    input_sha256: str
    image_format: str
    width_px: int
    height_px: int
    is_wsi: bool
    pyramid_levels: int = 1
    created_at_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CalibrationRecordDB:
    calibration_id: str
    image_id: str
    mpp_x: float | None
    mpp_y: float | None
    native_mpp_x: float | None
    native_mpp_y: float | None
    calibration_source: str
    verified: bool
    relative_uncertainty: float | None = None
    invalid_reason: str | None = None
    calibrated_at_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MolecularSampleRecord:
    mol_sample_id: str
    sample_id: str
    case_id: str
    assay_type: str  # bulk_rnaseq, spatial_visium, expression_table
    expression_scale: str  # raw_counts, tpm, fpkm, log_normalized
    normalization_method: str
    n_genes: int
    n_observations: int
    qc_status: str
    input_sha256: str
    source_name: str
    created_at_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
