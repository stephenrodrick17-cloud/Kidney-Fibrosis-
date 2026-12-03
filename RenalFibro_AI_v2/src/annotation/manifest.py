"""Pilot Dataset Manifest schema and governance validator for RenalFibro-AI.

Enforces strict research ethics governance and de-identification:
- Retains case, slide, scanner, physical calibration, and protocol references.
- Controlled annotator pseudonyms only (no real clinician names).
- Zero personally identifiable information (PII) / protected health information (PHI).
- Exportable to both CSV and JSON formats with schema validation.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union


class InclusionStatus(str, Enum):
    INCLUDED = "INCLUDED"
    EXCLUDED = "EXCLUDED"


# Common PII indicators to actively reject (matches standalone words and underscore-delimited tokens)
FORBIDDEN_PII_PATTERNS = [
    re.compile(r"(patient_name|first_name|last_name|full_name|(?:\b|_)name(?:\b|_))", re.IGNORECASE),
    re.compile(r"((?:\b|_)mrn(?:\b|_)|medical_record|(?:\b|_)ssn(?:\b|_)|social_security|nhs_number)", re.IGNORECASE),
    re.compile(r"((?:\b|_)dob(?:\b|_)|birth_date|date_of_birth)", re.IGNORECASE),
    re.compile(r"((?:\b|_)phone(?:\b|_)|telephone|(?:\b|_)email(?:\b|_)|home_address|postal_code)", re.IGNORECASE),
]


# Strict allowlist of permitted metadata keys to prevent free-text information leakage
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


@dataclass
class PilotCaseManifest:
    """Individual case metadata entry in the controlled pathologist pilot manifest."""
    pseudonymous_case_id: str
    slide_id: str
    tissue_type: str  # e.g., "kidney_biopsy_native", "kidney_allograft"
    stain_type: str  # e.g., "massons_trichrome", "sirius_red", "pas"
    scanner_manufacturer_model: str  # e.g., "Aperio_GT450", "Hamamatsu_NanoZoomer_S360"
    native_mpp_x: float
    native_mpp_y: float
    pyramid_dimensions_hw: List[Tuple[int, int]]  # Level dimensions [(H0, W0), (H1, W1), ...]
    target_tissue_compartment: str  # e.g., "cortex", "medulla", "cortex_and_medulla"
    annotation_status: str  # "PENDING_RATERS", "RATER_1_DONE", "BOTH_RATERS_DONE", "ADJUDICATED", "CONSENSUS_READY"
    rater_1_pseudonym: Optional[str]
    rater_2_pseudonym: Optional[str]
    adjudicator_pseudonym: Optional[str]
    ethics_approval_reference: str  # e.g., "IRB_PROTOCOL_2026_09A"
    data_use_permission_reference: str  # e.g., "DUA_ACADEMIC_CONSORTIUM_2026_01"
    image_id: Optional[str] = None  # Explicit separation between slide and image/crop
    inclusion_status: str = "INCLUDED"
    exclusion_reason: Optional[str] = None
    custom_metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.native_mpp_x <= 0 or self.native_mpp_y <= 0:
            raise ValueError(
                f"Native MPP values must be positive, got ({self.native_mpp_x}, {self.native_mpp_y})"
            )
        self.validate_no_pii()
        self.validate_allowlist()

    def validate_allowlist(self) -> None:
        """Enforce strict allowlisting of custom metadata keys to prevent covert data channels."""
        for k in self.custom_metadata.keys():
            if k not in ALLOWED_CUSTOM_METADATA_KEYS:
                raise ValueError(
                    f"Unallowlisted metadata key '{k}' rejected. Manifest schema prohibits arbitrary free-text fields."
                )

    def validate_no_pii(self) -> None:
        """Scan all string fields and metadata values for PII/PHI markers."""
        all_text = (
            f"{self.pseudonymous_case_id} {self.slide_id} {self.image_id or ''} "
            f"{self.rater_1_pseudonym or ''} {self.rater_2_pseudonym or ''} "
            f"{self.adjudicator_pseudonym or ''} {self.exclusion_reason or ''}"
        )
        for pat in FORBIDDEN_PII_PATTERNS:
            if pat.search(all_text):
                raise ValueError(f"PII/PHI violation detected matching pattern '{pat.pattern}' in manifest entry.")

        for k, v in self.custom_metadata.items():
            for pat in FORBIDDEN_PII_PATTERNS:
                if pat.search(k) or pat.search(str(v)):
                    raise ValueError(f"PII/PHI violation detected in custom_metadata['{k}'] matching '{pat.pattern}'.")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PilotCohortManifest:
    """Cohort-level collection of pilot cases with governance and export capabilities."""
    study_id: str
    manifest_version: str = "1.0"
    ethics_approval_reference: str = ""
    governing_institution: str = ""
    cases: List[PilotCaseManifest] = field(default_factory=list)

    def add_case(self, case: PilotCaseManifest) -> None:
        case.validate_no_pii()
        self.cases.append(case)

    def get_case(self, case_id: str) -> Optional[PilotCaseManifest]:
        for c in self.cases:
            if c.pseudonymous_case_id == case_id:
                return c
        return None

    def export_to_json(self, file_path: Union[str, Path], indent: int = 2) -> Path:
        out = Path(file_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        doc = {
            "study_id": self.study_id,
            "manifest_version": self.manifest_version,
            "ethics_approval_reference": self.ethics_approval_reference,
            "governing_institution": self.governing_institution,
            "total_cases": len(self.cases),
            "cases": [c.to_dict() for c in self.cases],
        }
        with open(out, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=indent)
        return out

    @classmethod
    def import_from_json(cls, file_path: Union[str, Path]) -> PilotCohortManifest:
        path = Path(file_path)
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)

        manifest = cls(
            study_id=doc.get("study_id", "unknown_study"),
            manifest_version=doc.get("manifest_version", "1.0"),
            ethics_approval_reference=doc.get("ethics_approval_reference", ""),
            governing_institution=doc.get("governing_institution", ""),
        )
        for c in doc.get("cases", []):
            case = PilotCaseManifest(
                pseudonymous_case_id=c["pseudonymous_case_id"],
                slide_id=c["slide_id"],
                tissue_type=c["tissue_type"],
                stain_type=c["stain_type"],
                scanner_manufacturer_model=c["scanner_manufacturer_model"],
                native_mpp_x=float(c["native_mpp_x"]),
                native_mpp_y=float(c["native_mpp_y"]),
                pyramid_dimensions_hw=[tuple(d) for d in c["pyramid_dimensions_hw"]],
                target_tissue_compartment=c["target_tissue_compartment"],
                annotation_status=c["annotation_status"],
                rater_1_pseudonym=c.get("rater_1_pseudonym"),
                rater_2_pseudonym=c.get("rater_2_pseudonym"),
                adjudicator_pseudonym=c.get("adjudicator_pseudonym"),
                ethics_approval_reference=c["ethics_approval_reference"],
                data_use_permission_reference=c["data_use_permission_reference"],
                image_id=c.get("image_id"),
                inclusion_status=c.get("inclusion_status", "INCLUDED"),
                exclusion_reason=c.get("exclusion_reason"),
                custom_metadata=c.get("custom_metadata", {}),
            )
            manifest.add_case(case)
        return manifest

    def export_to_csv(self, file_path: Union[str, Path]) -> Path:
        out = Path(file_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        headers = [
            "pseudonymous_case_id",
            "slide_id",
            "image_id",
            "tissue_type",
            "stain_type",
            "scanner_manufacturer_model",
            "native_mpp_x",
            "native_mpp_y",
            "target_tissue_compartment",
            "annotation_status",
            "rater_1_pseudonym",
            "rater_2_pseudonym",
            "adjudicator_pseudonym",
            "ethics_approval_reference",
            "data_use_permission_reference",
            "inclusion_status",
            "exclusion_reason",
        ]
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            for c in self.cases:
                d = c.to_dict()
                row = {k: d.get(k, "") for k in headers}
                writer.writerow(row)
        return out
