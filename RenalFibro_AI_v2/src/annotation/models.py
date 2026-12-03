"""Pathologist annotation data models and schemas for RenalFibro-AI.

Supports multi-class renal compartment and lesion annotations with strict
provenance, spatial coordinate systems, and multi-tier review statuses.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple
import numpy as np


class AnnotationClass(str, Enum):
    """Hierarchical pathologist annotation classes for renal histopathology (v3 taxonomy)."""
    # Macro-anatomical classes
    CORTEX = "cortex"
    MEDULLA = "medulla"
    CAPSULE_PERIRENAL = "capsule_perirenal"
    EXCLUDED_OR_ARTEFACTUAL = "excluded_or_artefactual"
    # Micro-anatomical classes
    INTERSTITIUM = "interstitium"
    GLOMERULI = "glomeruli"
    TUBULES = "tubules"
    VESSELS = "vessels"
    OTHER_RENAL_STRUCTURE = "other_renal_structure"
    # Pathological & tissue-level classes
    RENAL_TISSUE = "renal_tissue"
    FIBROSIS_POSITIVE = "fibrosis_positive"
    COLLAGEN_POSITIVE = "collagen_positive"


HIERARCHICAL_TAXONOMY: Dict[str, Tuple[AnnotationClass, ...]] = {
    "macro_anatomical": (
        AnnotationClass.CORTEX,
        AnnotationClass.MEDULLA,
        AnnotationClass.CAPSULE_PERIRENAL,
        AnnotationClass.EXCLUDED_OR_ARTEFACTUAL,
    ),
    "micro_anatomical": (
        AnnotationClass.INTERSTITIUM,
        AnnotationClass.GLOMERULI,
        AnnotationClass.TUBULES,
        AnnotationClass.VESSELS,
        AnnotationClass.OTHER_RENAL_STRUCTURE,
    ),
    "pathological": (
        AnnotationClass.FIBROSIS_POSITIVE,
        AnnotationClass.COLLAGEN_POSITIVE,
        AnnotationClass.RENAL_TISSUE,
    ),
}


class ReviewStatus(str, Enum):
    """Review lifecycle status for pathologist annotations."""
    DRAFT = "draft"
    REVIEWED = "reviewed"
    ADJUDICATED = "adjudicated"
    CONSENSUS = "consensus"


class AnnotationGeometryType(str, Enum):
    """Supported geometry primitives for annotations."""
    POLYGON = "polygon"
    MULTIPOLYGON = "multipolygon"
    RASTER_MASK = "raster_mask"


class CoordinateSpace(str, Enum):
    """Coordinate space in which polygon coordinates are expressed."""
    LEVEL_0 = "level_0"
    TILE = "tile"
    SELECTED_LEVEL = "selected_level"


@dataclass
class PathologistAnnotation:
    """Individual pathologist annotation object with full metadata and spatial bounds.
    
    Coordinates for polygons are represented as a sequence of rings:
    - coordinates[0] is the exterior boundary ring: [(x0, y0), (x1, y1), ...].
    - coordinates[1:] are optional interior boundary rings (holes).
    For multipolygons, coordinates is a list of polygons.
    """
    annotation_id: str
    study_id: str
    patient_id: str
    slide_id: str
    image_id: str
    annotator_id: str  # Pseudonymous or institutional identifier
    annotation_timestamp: str  # ISO 8601 formatted timestamp
    stain: str
    native_mpp_x: float
    native_mpp_y: float
    annotation_class: AnnotationClass
    geometry_type: AnnotationGeometryType
    coordinates: List[List[Tuple[float, float]]] = field(default_factory=list)
    coordinate_space: CoordinateSpace = CoordinateSpace.LEVEL_0
    selected_level: int = 0
    selected_level_mpp_x: float = 0.0
    selected_level_mpp_y: float = 0.0
    tile_origin_xy: Optional[Tuple[int, int]] = None  # (x, y) at level 0 if coordinate_space is TILE
    raster_mask: Optional[np.ndarray] = None  # 2D boolean array if geometry_type is RASTER_MASK
    raster_origin_xy: Optional[Tuple[int, int]] = None  # (x, y) origin at level 0
    raster_shape_hw: Optional[Tuple[int, int]] = None  # (height, width)
    annotation_version: str = "1.0"
    review_status: ReviewStatus = ReviewStatus.DRAFT
    confidence_score: Optional[float] = None  # Pathologist diagnostic confidence [0.0 - 1.0]
    quality_notes: str = ""

    def __post_init__(self) -> None:
        if self.native_mpp_x <= 0 or self.native_mpp_y <= 0:
            raise ValueError(
                f"native_mpp_x and native_mpp_y must be strictly positive, got ({self.native_mpp_x}, {self.native_mpp_y})"
            )
        if self.selected_level_mpp_x <= 0:
            self.selected_level_mpp_x = self.native_mpp_x
        if self.selected_level_mpp_y <= 0:
            self.selected_level_mpp_y = self.native_mpp_y
        if isinstance(self.annotation_class, str):
            self.annotation_class = AnnotationClass(self.annotation_class)
        if isinstance(self.geometry_type, str):
            self.geometry_type = AnnotationGeometryType(self.geometry_type)
        if isinstance(self.review_status, str):
            self.review_status = ReviewStatus(self.review_status)
        if isinstance(self.coordinate_space, str):
            self.coordinate_space = CoordinateSpace(self.coordinate_space)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize annotation metadata to dictionary (raster mask excluded)."""
        return {
            "annotation_id": self.annotation_id,
            "study_id": self.study_id,
            "patient_id": self.patient_id,
            "slide_id": self.slide_id,
            "image_id": self.image_id,
            "annotator_id": self.annotator_id,
            "annotation_timestamp": self.annotation_timestamp,
            "stain": self.stain,
            "native_mpp_x": self.native_mpp_x,
            "native_mpp_y": self.native_mpp_y,
            "selected_level": self.selected_level,
            "selected_level_mpp_x": self.selected_level_mpp_x,
            "selected_level_mpp_y": self.selected_level_mpp_y,
            "annotation_class": self.annotation_class.value,
            "geometry_type": self.geometry_type.value,
            "coordinate_space": self.coordinate_space.value,
            "tile_origin_xy": self.tile_origin_xy,
            "raster_origin_xy": self.raster_origin_xy,
            "raster_shape_hw": self.raster_shape_hw,
            "annotation_version": self.annotation_version,
            "review_status": self.review_status.value,
            "confidence_score": self.confidence_score,
            "quality_notes": self.quality_notes,
            "coordinates": self.coordinates,
        }


@dataclass
class SlideAnnotationPackage:
    """Encapsulates all pathologist annotations for a single renal biopsy slide or image."""
    study_id: str
    patient_id: str
    slide_id: str
    image_id: str
    stain: str
    native_mpp_x: float
    native_mpp_y: float
    slide_width_level0: int
    slide_height_level0: int
    annotations: List[PathologistAnnotation] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    package_version: str = "1.0"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.native_mpp_x <= 0 or self.native_mpp_y <= 0:
            raise ValueError("Native MPP values must be positive.")
        if self.slide_width_level0 <= 0 or self.slide_height_level0 <= 0:
            raise ValueError("Slide dimensions must be positive.")

    @property
    def available_classes(self) -> List[AnnotationClass]:
        """List unique classes present in this annotation package."""
        classes = sorted(list({a.annotation_class for a in self.annotations}), key=lambda c: c.value)
        return classes

    def has_class(self, annotation_class: AnnotationClass | str) -> bool:
        """Check if a specific class is annotated."""
        target = AnnotationClass(annotation_class) if isinstance(annotation_class, str) else annotation_class
        return any(a.annotation_class == target for a in self.annotations)

    def get_annotations_by_class(self, annotation_class: AnnotationClass | str) -> List[PathologistAnnotation]:
        """Filter annotations by class."""
        target = AnnotationClass(annotation_class) if isinstance(annotation_class, str) else annotation_class
        return [a for a in self.annotations if a.annotation_class == target]

    def add_annotation(self, annotation: PathologistAnnotation) -> None:
        """Add an annotation with slide ID verification."""
        if annotation.slide_id != self.slide_id and self.slide_id != "unknown":
            raise ValueError(
                f"Slide ID mismatch: annotation has {annotation.slide_id}, package has {self.slide_id}"
            )
        self.annotations.append(annotation)
