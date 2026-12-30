"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Abstract Base Class for all anatomical segmentation modules.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from .contracts import AnatomicalSegmentationResult, CoordinateSpace


class BaseAnatomicalSegmentationModule(ABC):
    """Abstract interface defining the operational contract for anatomical segmentation."""

    def __init__(self, module_version: str = "4.0.0-draft") -> None:
        self.module_version = module_version

    @property
    @abstractmethod
    def module_id(self) -> str:
        """Unique identifier of the segmentation module."""
        pass

    @property
    @abstractmethod
    def target_class(self) -> SemanticClass:
        """Target anatomical semantic class handled by this module."""
        pass

    @property
    @abstractmethod
    def supported_stains(self) -> tuple[str, ...]:
        """Stains supported by this segmentation module (e.g. ('pas', 'massons_trichrome'))."""
        pass

    @abstractmethod
    def segment(
        self,
        image_rgb: np.ndarray,
        *,
        sample_id: str = "SAMPLE_UNKNOWN",
        image_id: str = "IMG_UNKNOWN",
        stain_type: str = "unknown",
        pixel_spacing_mpp: tuple[float, float] | None = None,
        tile_origin_level0: tuple[int, int] | None = None,
        pyramid_level: int = 0,
        reference_mask: np.ndarray | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> AnatomicalSegmentationResult:
        """Perform segmentation on the supplied image array or fail safely with structured diagnostics.
        
        Args:
            image_rgb: (H, W, 3) uint8 RGB image array.
            sample_id: Unique patient or sample identifier.
            image_id: Unique image or tile identifier.
            stain_type: Staining modality (e.g. 'massons_trichrome', 'pas').
            pixel_spacing_mpp: Optional (mpp_x, mpp_y) physical pixel spacing in um/px.
            tile_origin_level0: Optional (x, y) origin coordinates at WSI Level 0.
            pyramid_level: Pyramid level of the extracted tile.
            reference_mask: Optional verified external reference mask for evaluation/comparison.
            parameters: Optional module-specific hyperparameter overrides.
        """
        pass

    def validate_input(self, image_rgb: np.ndarray) -> None:
        """Verify that the input image array satisfies standard computational requirements."""
        if not isinstance(image_rgb, np.ndarray):
            raise TypeError(f"Expected numpy.ndarray, got {type(image_rgb)}")
        if image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise ValueError(f"Expected (H, W, 3) RGB image, got shape {image_rgb.shape}")
        if image_rgb.dtype != np.uint8:
            raise TypeError(f"Expected uint8 image, got dtype {image_rgb.dtype}")
        if image_rgb.shape[0] < 16 or image_rgb.shape[1] < 16:
            raise ValueError(f"Image dimensions {image_rgb.shape[:2]} too small for anatomical analysis")

    def build_unavailable_result(
        self,
        *,
        sample_id: str,
        image_id: str,
        reason: str,
        status: AnatomyAvailabilityStatus = AnatomyAvailabilityStatus.UNAVAILABLE,
        input_dimensions: tuple[int, int] = (0, 0),
        pixel_spacing_mpp: tuple[float, float] | None = None,
        tile_origin_level0: tuple[int, int] | None = None,
        pyramid_level: int = 0,
    ) -> AnatomicalSegmentationResult:
        """Construct a standardized, fail-safe result object when segmentation is unavailable."""
        mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
        return AnatomicalSegmentationResult(
            sample_id=sample_id,
            image_id=image_id,
            module_id=self.module_id,
            module_version=self.module_version,
            semantic_class=self.target_class,
            input_dimensions=input_dimensions,
            mask_dimensions=input_dimensions,
            coordinate_space=CoordinateSpace.TILE_PIXELS,
            pyramid_level=pyramid_level,
            tile_origin_level0=tile_origin_level0,
            mpp_x=mpp_x,
            mpp_y=mpp_y,
            probability_map=None,
            binary_mask=None,
            availability_status=status,
            confidence_status=ConfidenceStatus.UNASSESSED,
            provenance="UNAVAILABLE",
            warnings=[reason],
            notes=f"{self.module_id} unavailable: {reason}",
        )
