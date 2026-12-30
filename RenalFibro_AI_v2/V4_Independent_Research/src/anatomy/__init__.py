"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Package initialization and public API exports.
"""

from __future__ import annotations

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from .base import BaseAnatomicalSegmentationModule
from .contracts import AnatomicalSegmentationResult, CoordinateSpace
from .glomerulus import GlomerulusSegmentationModule
from .tubule import TubuleSegmentationModule
from .vessel import VesselSegmentationModule
from .cortex_medulla import CortexMedullaSegmentationModule
from .tissue import TissueSegmentationModule
from .interstitium import (
    CandidateInterstitialResult,
    InterstitiumSegmentationModule,
    construct_candidate_interstitium,
)
from .mask_validation import (
    MaskValidationDiagnostic,
    perform_full_mask_validation,
    validate_mask_array,
    validate_probability_map,
)
from .anatomical_consistency import (
    AnatomicalConsistencyReport,
    check_anatomical_consistency,
)
from .model_registry import (
    AnatomicalModelRecord,
    AnatomicalModelRegistry,
    get_default_v4_anatomical_registry,
)

__all__ = [
    "AnatomyAvailabilityStatus",
    "ConfidenceStatus",
    "SemanticClass",
    "CoordinateSpace",
    "AnatomicalSegmentationResult",
    "BaseAnatomicalSegmentationModule",
    "TissueSegmentationModule",
    "GlomerulusSegmentationModule",
    "TubuleSegmentationModule",
    "VesselSegmentationModule",
    "CortexMedullaSegmentationModule",
    "InterstitiumSegmentationModule",
    "CandidateInterstitialResult",
    "construct_candidate_interstitium",
    "MaskValidationDiagnostic",
    "perform_full_mask_validation",
    "validate_mask_array",
    "validate_probability_map",
    "AnatomicalConsistencyReport",
    "check_anatomical_consistency",
    "AnatomicalModelRecord",
    "AnatomicalModelRegistry",
    "get_default_v4_anatomical_registry",
]
