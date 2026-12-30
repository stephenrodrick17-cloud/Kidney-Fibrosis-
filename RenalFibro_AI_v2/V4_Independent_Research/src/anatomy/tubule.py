"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Tubular compartment segmentation module interface and fail-safe execution.
"""

from __future__ import annotations

import cv2
import numpy as np

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from .base import BaseAnatomicalSegmentationModule
from .contracts import AnatomicalSegmentationResult, CoordinateSpace


class TubuleSegmentationModule(BaseAnatomicalSegmentationModule):
    """Modular segmentation engine for isolating renal proximal and distal tubules and lumina."""

    def __init__(
        self,
        module_version: str = "4.0.0-draft",
        model_checkpoint_path: str | None = None,
        model_id: str | None = None,
    ) -> None:
        super().__init__(module_version=module_version)
        self.model_checkpoint_path = model_checkpoint_path
        self.model_id = model_id or "unassigned_tubule_model"

    @property
    def module_id(self) -> str:
        return "tubule_segmentation_v4"

    @property
    def target_class(self) -> SemanticClass:
        return SemanticClass.TUBULE

    @property
    def supported_stains(self) -> tuple[str, ...]:
        return ("pas", "massons_trichrome", "he")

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
        parameters: dict | None = None,
    ) -> AnatomicalSegmentationResult:
        self.validate_input(image_rgb)
        h, w = image_rgb.shape[:2]

        # Case 1: External reference mask supplied
        if reference_mask is not None:
            if reference_mask.shape != (h, w):
                raise ValueError(f"reference_mask shape {reference_mask.shape} != image {(h, w)}")
            
            bin_mask = reference_mask.astype(bool)
            prob_map = bin_mask.astype(np.float32)

            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
                bin_mask.astype(np.uint8), connectivity=8
            )
            tubule_count = max(0, num_labels - 1)
            pos_pixels = int(bin_mask.sum())
            frac = float(pos_pixels) / float(h * w)

            mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
            area_mm2 = None
            if mpp_x and mpp_y and mpp_x > 0 and mpp_y > 0:
                area_mm2 = float(pos_pixels) * (mpp_x * 1e-3) * (mpp_y * 1e-3)

            return AnatomicalSegmentationResult(
                sample_id=sample_id,
                image_id=image_id,
                module_id=self.module_id,
                module_version=self.module_version,
                semantic_class=self.target_class,
                model_id="reference_annotation",
                provenance="EXTERNAL_REFERENCE_ANNOTATION",
                input_dimensions=(h, w),
                mask_dimensions=(h, w),
                coordinate_space=CoordinateSpace.TILE_PIXELS,
                pyramid_level=pyramid_level,
                tile_origin_level0=tile_origin_level0,
                mpp_x=mpp_x,
                mpp_y=mpp_y,
                probability_map=prob_map,
                binary_mask=bin_mask,
                availability_status=AnatomyAvailabilityStatus.AVAILABLE,
                confidence_status=ConfidenceStatus.HIGH,
                qc_status="PASS",
                region_count=tubule_count,
                positive_pixel_count=pos_pixels,
                positive_area_fraction=frac,
                positive_area_mm2=area_mm2,
                processing_parameters={"connected_components": tubule_count},
                notes=f"Tubular mask derived from external reference: {tubule_count} tubules identified ({pos_pixels:,} px).",
            )

        # Case 2: No trained weights
        reason = (
            "No validated tubular deep-learning segmentation model or checkpoint weights "
            "are currently resident in the workspace. Heuristic generation is prohibited."
        )
        return self.build_unavailable_result(
            sample_id=sample_id,
            image_id=image_id,
            reason=reason,
            status=AnatomyAvailabilityStatus.UNAVAILABLE,
            input_dimensions=(h, w),
            pixel_spacing_mpp=pixel_spacing_mpp,
            tile_origin_level0=tile_origin_level0,
            pyramid_level=pyramid_level,
        )
