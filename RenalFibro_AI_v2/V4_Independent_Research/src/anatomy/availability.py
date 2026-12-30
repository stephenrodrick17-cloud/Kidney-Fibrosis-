"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Core availability statuses, confidence definitions, and semantic classes.
"""

from __future__ import annotations

from enum import Enum


class AnatomyAvailabilityStatus(str, Enum):
    """Authoritative availability state for an anatomical segmentation module."""

    AVAILABLE = "AVAILABLE"
    EXPERIMENTAL = "EXPERIMENTAL"
    UNAVAILABLE = "UNAVAILABLE"
    BLOCKED_BY_DATA = "BLOCKED_BY_DATA"
    BLOCKED_BY_LICENCE = "BLOCKED_BY_LICENCE"
    REJECTED_BY_QC = "REJECTED_BY_QC"
    OUT_OF_DISTRIBUTION = "OUT_OF_DISTRIBUTION"


class ConfidenceStatus(str, Enum):
    """Reliability assessment of an anatomical segmentation output."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    UNASSESSED = "UNASSESSED"
    FAILED_QC = "FAILED_QC"


class SemanticClass(str, Enum):
    """Distinct anatomical semantic classes for renal tissue segmentation."""

    BACKGROUND = "background"
    GENERAL_TISSUE = "general_tissue"
    GLOMERULUS = "glomerulus"
    TUBULE = "tubule"
    VESSEL = "vessel"
    CANDIDATE_INTERSTITIUM = "candidate_interstitium"
    ARTEFACT = "artefact"
    UNKNOWN = "unknown"
    CORTEX = "cortex"
    MEDULLA = "medulla"
