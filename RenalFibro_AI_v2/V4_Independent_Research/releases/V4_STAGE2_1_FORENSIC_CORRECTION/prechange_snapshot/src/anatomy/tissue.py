"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Deterministic tissue, background, and artefact segmentation module.
"""

from __future__ import annotations

import cv2
import numpy as np

from .availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from .base import BaseAnatomicalSegmentationModule
from .contracts import AnatomicalSegmentationResult, CoordinateSpace


class TissueSegmentationModule(BaseAnatomicalSegmentationModule):
    """Deterministic segmentation module identifying foreground tissue, glass background, and foreign artefacts."""

    @property
    def module_id(self) -> str:
        return "tissue_segmentation_v4"

    @property
    def target_class(self) -> SemanticClass:
        return SemanticClass.GENERAL_TISSUE

    @property
    def supported_stains(self) -> tuple[str, ...]:
        return ("massons_trichrome", "pas", "he", "sirius_red", "toluidine_blue", "unknown")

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
        total_pixels = h * w

        params = parameters or {}
        intensity_thresh = float(params.get("tissue_intensity_threshold", 242.0))
        sat_thresh = float(params.get("tissue_saturation_threshold", 12.0))
        dark_artefact_thresh = float(params.get("dark_artefact_threshold", 25.0))

        # Optical space transformations
        gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2HSV)
        sat = hsv[:, :, 1].astype(np.float32)

        # 1. Background vs Tissue Foreground
        # Non-glass tissue has lower brightness than white glass OR sufficient dye saturation
        tissue_mask = (gray < intensity_thresh) | (sat > sat_thresh)

        # Clean small speckles via morphological closing
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        tissue_mask = cv2.morphologyEx(tissue_mask.astype(np.uint8), cv2.MORPH_CLOSE, kernel).astype(bool)

        background_mask = ~tissue_mask

        # 2. Foreign Artefact Mask (e.g. glass pen marks, intense edge carbon, surgical soot)
        artefact_mask = (gray < dark_artefact_thresh) & tissue_mask

        # 3. Eligible Tissue (Tissue minus Foreign Artefacts)
        eligible_tissue_mask = tissue_mask & (~artefact_mask)

        # 4. Unclassified tissue (pixels where foreground confidence is ambiguous)
        # Defined as pixels with high intensity (230-242) and very low saturation (<=12)
        unclassified_mask = (gray >= 230) & (gray < intensity_thresh) & (sat <= sat_thresh) & tissue_mask

        tissue_pixels = int(tissue_mask.sum())
        eligible_pixels = int(eligible_tissue_mask.sum())
        tissue_fraction = float(tissue_pixels) / float(total_pixels)
        eligible_fraction = float(eligible_pixels) / float(total_pixels)

        # Calculate physical area if calibration is supplied
        mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
        area_mm2 = None
        if mpp_x is not None and mpp_y is not None and mpp_x > 0 and mpp_y > 0:
            pixel_area_mm2 = (mpp_x * 1e-3) * (mpp_y * 1e-3)
            area_mm2 = float(tissue_pixels) * pixel_area_mm2

        warnings: list[str] = []
        if tissue_fraction < 0.20:
            warnings.append(f"Low tissue coverage: {tissue_fraction:.3f} < 0.20")
        if float(artefact_mask.sum()) / float(max(tissue_pixels, 1)) > 0.20:
            warnings.append("Elevated foreign artefact fraction detected in tissue")

        # Probability map: normalized saturation + darkness inverted
        norm_dark = np.clip((255.0 - gray.astype(np.float32)) / 255.0, 0.0, 1.0)
        norm_sat = np.clip(sat / 255.0, 0.0, 1.0)
        prob_map = np.clip(0.6 * norm_dark + 0.4 * norm_sat, 0.0, 1.0)
        prob_map[background_mask] = 0.0

        return AnatomicalSegmentationResult(
            sample_id=sample_id,
            image_id=image_id,
            module_id=self.module_id,
            module_version=self.module_version,
            semantic_class=self.target_class,
            input_dimensions=(h, w),
            mask_dimensions=(h, w),
            coordinate_space=CoordinateSpace.TILE_PIXELS,
            pyramid_level=pyramid_level,
            tile_origin_level0=tile_origin_level0,
            mpp_x=mpp_x,
            mpp_y=mpp_y,
            probability_map=prob_map.astype(np.float32),
            binary_mask=tissue_mask,
            availability_status=AnatomyAvailabilityStatus.AVAILABLE,
            confidence_status=ConfidenceStatus.HIGH if not warnings else ConfidenceStatus.MODERATE,
            qc_status="PASS" if not warnings else "FLAGGED",
            provenance="DETERMINISTIC_COLOR_SPACE_THRESHOLDING",
            region_count=1,
            positive_pixel_count=tissue_pixels,
            positive_area_fraction=tissue_fraction,
            positive_area_mm2=area_mm2,
            processing_parameters={
                "tissue_intensity_threshold": intensity_thresh,
                "tissue_saturation_threshold": sat_thresh,
                "dark_artefact_threshold": dark_artefact_thresh,
                "background_pixel_count": int(background_mask.sum()),
                "artefact_pixel_count": int(artefact_mask.sum()),
                "eligible_tissue_pixel_count": eligible_pixels,
                "eligible_tissue_fraction": eligible_fraction,
                "unclassified_pixel_count": int(unclassified_mask.sum()),
            },
            warnings=warnings,
            notes=f"Tissue segmentation completed: {tissue_pixels:,} tissue pixels ({tissue_fraction*100:.1f}% coverage).",
        )
