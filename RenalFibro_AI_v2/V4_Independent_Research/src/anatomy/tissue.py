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
        lumen_intensity_thresh = float(params.get("lumen_intensity_threshold", 220.0))
        lumen_sat_thresh = float(params.get("lumen_saturation_threshold", 25.0))
        rgb_white_thresh = float(params.get("rgb_white_threshold", 215.0))
        dark_artefact_thresh = float(params.get("dark_artefact_threshold", 25.0))

        # Optical space transformations
        gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2HSV)
        sat = hsv[:, :, 1].astype(np.float32)
        r, g, b = image_rgb[:, :, 0], image_rgb[:, :, 1], image_rgb[:, :, 2]

        # 1. Foreign Artefact Mask (dark dust specks, severe folds, edge carbon)
        artefact_mask = (gray < dark_artefact_thresh)

        # 2. Background, Luminal Void & Glass Detection
        # High brightness combined with low dye saturation represents open glass or empty tubular/vascular lumen
        is_lumen_glass = (gray >= lumen_intensity_thresh) & (sat <= lumen_sat_thresh)
        is_lumen_rgb = (r >= rgb_white_thresh) & (g >= rgb_white_thresh) & (b >= rgb_white_thresh)
        lumen_void_mask = (~artefact_mask) & (is_lumen_glass | is_lumen_rgb)

        # 3. Candidate Tissue Field before morphological filtering
        tissue_raw = (~artefact_mask) & (~lumen_void_mask)

        # Gentle opening with minimal 3x3 structuring element removes single-pixel optical noise
        # while strictly preserving anatomical lumina (e.g. tubular lumen, Bowman's space)
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        tissue_mask = cv2.morphologyEx(tissue_raw.astype(np.uint8), cv2.MORPH_OPEN, kernel_open).astype(bool)

        # 4. Unclassified / Boundary Transition Pixels
        # Pixels in tissue_raw pruned by morphological opening; intermediate optical properties
        unclassified_mask = (~tissue_mask) & (~lumen_void_mask) & (~artefact_mask)

        # Strict mathematical invariant: all 4 whole-field partitions are mutually exclusive and exhaustive
        tissue_pixels = int(tissue_mask.sum())
        void_pixels = int(lumen_void_mask.sum())
        artefact_pixels = int(artefact_mask.sum())
        unclassified_pixels = int(unclassified_mask.sum())

        partition_sum = tissue_pixels + void_pixels + artefact_pixels + unclassified_pixels
        assert partition_sum == total_pixels, f"Partition sum {partition_sum} != total {total_pixels}"

        background_mask = ~tissue_mask
        background_pixels = int(background_mask.sum())

        tissue_fraction = float(tissue_pixels) / float(total_pixels)
        background_fraction = float(background_pixels) / float(total_pixels)
        void_fraction = float(void_pixels) / float(total_pixels)
        artefact_fraction = float(artefact_pixels) / float(total_pixels)
        unclassified_fraction = float(unclassified_pixels) / float(total_pixels)

        # Calculate physical area if calibration is supplied
        mpp_x, mpp_y = pixel_spacing_mpp if pixel_spacing_mpp else (None, None)
        area_mm2 = None
        if mpp_x is not None and mpp_y is not None and mpp_x > 0 and mpp_y > 0:
            pixel_area_mm2 = (mpp_x * 1e-3) * (mpp_y * 1e-3)
            area_mm2 = float(tissue_pixels) * pixel_area_mm2

        warnings: list[str] = []
        if tissue_fraction < 0.20:
            warnings.append(f"Low tissue coverage: {tissue_fraction:.3f} < 0.20")
        if float(artefact_pixels) / float(max(tissue_pixels, 1)) > 0.20:
            warnings.append("Elevated foreign artefact fraction detected in field")

        # Probability map: normalized saturation + darkness inverted
        norm_dark = np.clip((255.0 - gray.astype(np.float32)) / 255.0, 0.0, 1.0)
        norm_sat = np.clip(sat / 255.0, 0.0, 1.0)
        prob_map = np.clip(0.6 * norm_dark + 0.4 * norm_sat, 0.0, 1.0)
        prob_map[background_mask] = 0.0

        return AnatomicalSegmentationResult(
            sample_id=sample_id,
            image_id=image_id,
            module_id=self.module_id,
            module_version="4.1.0",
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
                "lumen_intensity_threshold": lumen_intensity_thresh,
                "lumen_saturation_threshold": lumen_sat_thresh,
                "rgb_white_threshold": rgb_white_thresh,
                "dark_artefact_threshold": dark_artefact_thresh,
                "total_pixels": total_pixels,
                "detected_tissue_pixel_count": tissue_pixels,
                "background_pixel_count": background_pixels,
                "void_pixel_count": void_pixels,
                "artefact_pixel_count": artefact_pixels,
                "unclassified_pixel_count": unclassified_pixels,
                "partition_sum": partition_sum,
                "tissue_fraction_whole_image": tissue_fraction,
                "background_fraction_whole_image": background_fraction,
                "void_fraction_whole_image": void_fraction,
                "artefact_fraction_whole_image": artefact_fraction,
                "unclassified_fraction_whole_image": unclassified_fraction,
            },
            warnings=warnings,
            notes=(
                f"Tissue segmentation completed: {tissue_pixels:,} tissue pixels ({tissue_fraction*100:.2f}% coverage), "
                f"{void_pixels:,} void/lumen pixels ({void_fraction*100:.2f}%), {artefact_pixels:,} artefacts ({artefact_fraction*100:.4f}%), "
                f"{unclassified_pixels:,} unclassified/boundary pixels ({unclassified_fraction*100:.2f}%)."
            ),
        )
