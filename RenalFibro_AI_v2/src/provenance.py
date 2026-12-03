"""Shared provenance, value-tracking, and safety-tag definitions for RenalFibro-AI v2."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class ValueProvenance(str, Enum):
    MEASURED = "MEASURED"
    AI_ESTIMATE = "AI_ESTIMATE"
    CLASSICAL_ESTIMATE = "CLASSICAL_ESTIMATE"
    REFERENCE_ANNOTATION = "REFERENCE_ANNOTATION"
    USER_CLINICAL_REPORT = "USER_CLINICAL_REPORT"
    STATISTICALLY_ASSOCIATED = "STATISTICALLY_ASSOCIATED"
    AI_PREDICTED_MOLECULAR_EXPERIMENTAL = "AI_PREDICTED_MOLECULAR_EXPERIMENTAL"
    UNAVAILABLE = "UNAVAILABLE"
    EXPERIMENTAL = "EXPERIMENTAL"
    SCRATCH_UNCALIBRATED = "SCRATCH_UNCALIBRATED"


class FeatureReadinessState(str, Enum):
    """Four-state capability governance badge required across RenalFibro-AI v3."""

    IMPLEMENTED_AND_TESTED = "IMPLEMENTED AND TESTED"
    IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED = "IMPLEMENTED BUT NOT BIOLOGICALLY VALIDATED"
    UNAVAILABLE = "UNAVAILABLE"
    BLOCKED = "BLOCKED"


class ValidationMode(str, Enum):
    STRICT = "STRICT_CALIBRATED"
    EXPLORATORY = "EXPLORATORY"
    SCRATCH_VISUALIZATION = "SCRATCH_VISUALIZATION"
    REFUSED = "REFUSED"


RESEARCH_DISCLAIMER = (
    "Research-use software. Image-derived measurements are experimental unless validated "
    "for the specified tissue, stain, acquisition conditions and reference standard. This "
    "system does not replace a qualified renal pathologist or provide an independent "
    "clinical diagnosis."
)


@dataclass(frozen=True)
class TrackedValue:
    name: str
    value: Any
    unit: str
    provenance: ValueProvenance
    source: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["provenance"] = self.provenance.value
        return payload


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
