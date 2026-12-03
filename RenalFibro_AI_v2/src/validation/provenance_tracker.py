"""Provenance tracker and tag enforcement for validation outputs.

Ensures absolute separation between ground-truth pathologist annotations,
AI inference estimates, classical chromophore estimates, and unvalidated outputs.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional


class ValidationTag(str, Enum):
    """Rigorous classification tags for validation data elements."""
    EXPERT_REFERENCE = "EXPERT_REFERENCE"
    AI_ESTIMATE = "AI_ESTIMATE"
    CLASSICAL_ESTIMATE = "CLASSICAL_ESTIMATE"
    MEASURED_METADATA = "MEASURED_METADATA"
    EXPERIMENTAL_OUTPUT = "EXPERIMENTAL_OUTPUT"
    UNAVAILABLE_OUTPUT = "UNAVAILABLE_OUTPUT"


def tag_value(
    value: Any,
    tag: ValidationTag,
    description: str,
    source: str,
    units: Optional[str] = None,
) -> Dict[str, Any]:
    """Tag an output value with its epistemic provenance and scientific metadata."""
    return {
        "value": value,
        "tag": tag.value if isinstance(tag, ValidationTag) else str(tag),
        "description": description,
        "source": source,
        "units": units,
        "is_ground_truth": tag == ValidationTag.EXPERT_REFERENCE,
        "is_ai_derived": tag == ValidationTag.AI_ESTIMATE,
        "is_classical_derived": tag == ValidationTag.CLASSICAL_ESTIMATE,
    }
