"""
RenalFibro-AI V4 - Synthetic WSI Test Fixture & Geometric Generator
Stage 2.2B Independent Research Implementation
"""

import math
from typing import Tuple, Optional, Dict, Any
import numpy as np
from PIL import Image, ImageDraw

from .metadata import WSIMetadata, WSILevelInfo


class SyntheticWSIGenerator:
    """
    Generates deterministic synthetic whole-slide images and ground-truth patterns
    for unit testing, geometry verification, and seam-artifact auditing.
    """

    @staticmethod
    def create_synthetic_slide(
        width: int,
        height: int,
        pattern: str = "checkerboard",
        tile_size: int = 1024,
        mpp: float = 0.5,
        slide_id: str = "SYNTH_WSI_TEST"
    ) -> Tuple[np.ndarray, np.ndarray, WSIMetadata]:
        """
        Generate a synthetic RGB slide image and known ground-truth continuous probability map.

        Args:
            width: Width in pixels
            height: Height in pixels
            pattern: 'checkerboard', 'circles', 'gradient', 'solid', 'grid'
            tile_size: Reference tile size
            mpp: Microns per pixel
            slide_id: Synthetic slide ID

        Returns:
            Tuple of (rgb_image_uint8, ground_truth_prob_float32, metadata)
        """
        rgb_img = np.full((height, width, 3), 245, dtype=np.uint8)  # Off-white background
        gt_prob = np.zeros((height, width), dtype=np.float32)

        if pattern == "checkerboard":
            # Distinct checker blocks
            block_size = tile_size // 4
            for y in range(0, height, block_size):
                for x in range(0, width, block_size):
                    if ((x // block_size) + (y // block_size)) % 2 == 1:
                        y_end = min(height, y + block_size)
                        x_end = min(width, x + block_size)
                        # Dark blue / purple tissue-like color
                        rgb_img[y:y_end, x:x_end] = [30, 80, 160]
                        gt_prob[y:y_end, x:x_end] = 1.0

        elif pattern == "circles":
            # Draw synthetic glomerulus-like circular structures
            pil_rgb = Image.fromarray(rgb_img)
            draw_rgb = ImageDraw.Draw(pil_rgb)

            r = min(width, height) // 8
            centers = [
                (width // 4, height // 4),
                (3 * width // 4, height // 4),
                (width // 4, 3 * height // 4),
                (3 * width // 4, 3 * height // 4),
                (width // 2, height // 2)
            ]
            for cx, cy in centers:
                bbox = [cx - r, cy - r, cx + r, cy + r]
                draw_rgb.ellipse(bbox, fill=(180, 50, 80), outline=(100, 20, 40))
                # Update ground truth
                y_coords, x_coords = np.ogrid[:height, :width]
                dist_from_center = np.sqrt((x_coords - cx) ** 2 + (y_coords - cy) ** 2)
                gt_prob[dist_from_center <= r] = 1.0

            rgb_img = np.array(pil_rgb)

        elif pattern == "gradient":
            # Smooth 2D spatial gradient
            gx = np.linspace(0.0, 1.0, width, dtype=np.float32)
            gy = np.linspace(0.0, 1.0, height, dtype=np.float32)
            gt_prob = np.outer(gy, gx)
            rgb_img[:, :, 0] = (gt_prob * 255).astype(np.uint8)
            rgb_img[:, :, 1] = ((1.0 - gt_prob) * 200).astype(np.uint8)
            rgb_img[:, :, 2] = 180

        elif pattern == "solid":
            gt_prob[:] = 0.75
            rgb_img[:, :, :] = [100, 150, 200]

        elif pattern == "grid":
            # Grid lines crossing tile boundaries
            for x in range(0, width, 64):
                rgb_img[:, max(0, x - 1):min(width, x + 2)] = [20, 20, 20]
                gt_prob[:, max(0, x - 1):min(width, x + 2)] = 1.0
            for y in range(0, height, 64):
                rgb_img[max(0, y - 1):min(height, y + 2), :] = [20, 20, 20]
                gt_prob[max(0, y - 1):min(height, y + 2), :] = 1.0

        metadata = WSIMetadata(
            slide_id=slide_id,
            source_path=f"synthetic://{slide_id}",
            file_format="SYNTHETIC",
            file_size_bytes=rgb_img.nbytes,
            sha256_checksum="SYNTHETIC_IMAGE_BUFFER",
            level0_dimensions=(width, height),
            level_count=1,
            level_dimensions=((width, height),),
            level_downsamples=(1.0,),
            levels=(WSILevelInfo(0, (width, height), 1.0, mpp, mpp),),
            native_mpp_x=mpp,
            native_mpp_y=mpp,
            is_anisotropic=False,
            objective_magnification=40.0,
            vendor="SyntheticGenerator",
            color_mode="RGB",
            tile_width=tile_size,
            tile_height=tile_size,
            is_valid=True,
            calibration_status="VERIFIED" if mpp else "UNCALIBRATED",
            notes=f"Synthetic test slide pattern={pattern}",
            vendor_properties={"synthetic": "true", "pattern": pattern}
        )

        return rgb_img, gt_prob, metadata
