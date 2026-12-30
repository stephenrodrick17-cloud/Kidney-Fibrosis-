"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Standardized output contracts, result schemas, and coordinate descriptors.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

import numpy as np

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass


class CoordinateSpace(str, Enum):
    """Coordinate frame of reference for masks and geometric measurements."""

    TILE_PIXELS = "TILE_PIXELS"
    LEVEL_PIXELS = "LEVEL_PIXELS"
    LEVEL0_PIXELS = "LEVEL0_PIXELS"
    PHYSICAL_MICRONS = "PHYSICAL_MICRONS"


@dataclass(frozen=True)
class AnatomicalSegmentationResult:
    """Standardized result schema for all V4 anatomical segmentation modules.
    
    Guarantees consistent provenance, metadata traceability, and fail-safe nullable outputs.
    """

    sample_id: str
    image_id: str
    module_id: str
    module_version: str
    semantic_class: SemanticClass

    # Model and provenance tracking
    model_id: str | None = None
    checkpoint_sha256: str | None = None
    provenance: str = "UNAVAILABLE"

    # Dimensionality and spatial coordinate tracking
    input_dimensions: tuple[int, int] = (0, 0)  # (Height, Width)
    mask_dimensions: tuple[int, int] = (0, 0)   # (Height, Width)
    coordinate_space: CoordinateSpace = CoordinateSpace.TILE_PIXELS
    pyramid_level: int = 0
    tile_origin_level0: tuple[int, int] | None = None
    mpp_x: float | None = None
    mpp_y: float | None = None

    # Quantitative spatial predictions (nullable when UNAVAILABLE)
    probability_map: np.ndarray | None = None  # float32 in [0.0, 1.0]
    binary_mask: np.ndarray | None = None       # bool (H, W)

    # Operational statuses
    availability_status: AnatomyAvailabilityStatus = AnatomyAvailabilityStatus.UNAVAILABLE
    confidence_status: ConfidenceStatus = ConfidenceStatus.UNASSESSED
    qc_status: str = "NOT_EVALUATED"
    ood_status: str = "NOT_EVALUATED"

    # Region diagnostics
    region_count: int | None = None
    positive_pixel_count: int | None = None
    positive_area_fraction: float | None = None
    positive_area_mm2: float | None = None

    # Processing metadata and audit notes
    processing_parameters: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    notes: str = ""

    def is_available(self) -> bool:
        """Return True iff module executed successfully and generated valid predictions."""
        return (
            self.availability_status == AnatomyAvailabilityStatus.AVAILABLE
            and self.binary_mask is not None
        )

    def to_summary_dict(self) -> dict[str, Any]:
        """Return JSON-serializable dictionary without raw large numpy arrays."""
        return {
            "sample_id": self.sample_id,
            "image_id": self.image_id,
            "module_id": self.module_id,
            "module_version": self.module_version,
            "semantic_class": self.semantic_class.value,
            "model_id": self.model_id,
            "checkpoint_sha256": self.checkpoint_sha256,
            "provenance": self.provenance,
            "input_dimensions": list(self.input_dimensions),
            "mask_dimensions": list(self.mask_dimensions),
            "coordinate_space": self.coordinate_space.value,
            "pyramid_level": self.pyramid_level,
            "tile_origin_level0": list(self.tile_origin_level0) if self.tile_origin_level0 else None,
            "mpp_x": self.mpp_x,
            "mpp_y": self.mpp_y,
            "has_probability_map": self.probability_map is not None,
            "has_binary_mask": self.binary_mask is not None,
            "availability_status": self.availability_status.value,
            "confidence_status": self.confidence_status.value,
            "qc_status": self.qc_status,
            "ood_status": self.ood_status,
            "region_count": self.region_count,
            "positive_pixel_count": self.positive_pixel_count,
            "positive_area_fraction": self.positive_area_fraction,
            "positive_area_mm2": self.positive_area_mm2,
            "processing_parameters": self.processing_parameters,
            "warnings": self.warnings,
            "notes": self.notes,
        }
