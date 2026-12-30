"""Authoritative WSI Coordinate Systems & Transformations for RenalFibro-AI V4.

Coordinates are strictly anchored to Level 0 Cartesian Image Coordinates:
- Origin (0, 0) is at the Top-Left of the slide.
- X axis is column index (left-to-right, 0 to Width).
- Y axis is row index (top-to-bottom, 0 to Height).
- Explicit pixel edge ([x, x+1] x [y, y+1]) vs. pixel center (x+0.5, y+0.5) conventions.
- Handles isotropic and anisotropic physical scaling (microns per pixel).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math


class CoordinateConvention(str, Enum):
    PIXEL_EDGE = "PIXEL_EDGE"      # Discrete integer coordinates index bounding box [x0, x1]
    PIXEL_CENTER = "PIXEL_CENTER"  # Continuous coordinates index pixel center (x + 0.5, y + 0.5)


@dataclass(frozen=True)
class Point2D:
    x: float
    y: float

    def to_int_tuple(self) -> tuple[int, int]:
        return int(round(self.x)), int(round(self.y))

    def to_float_tuple(self) -> tuple[float, float]:
        return float(self.x), float(self.y)


@dataclass(frozen=True)
class Rect2D:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.y1 - self.y0)

    def to_int_bbox(self) -> tuple[int, int, int, int]:
        return int(math.floor(self.x0)), int(math.floor(self.y0)), int(math.ceil(self.x1)), int(math.ceil(self.y1))


class CoordinateTransformEngine:
    """Rigorous coordinate transformation engine connecting Level 0, pyramids, tiles, and physical microns."""

    @staticmethod
    def level0_to_pyramid_level(
        pt0: Point2D,
        downsample: float,
        convention: CoordinateConvention = CoordinateConvention.PIXEL_EDGE,
    ) -> Point2D:
        """Convert Level 0 point to pyramid level coordinates."""
        if downsample <= 0:
            raise ValueError(f"Downsample factor must be positive, got {downsample}")

        if convention == CoordinateConvention.PIXEL_EDGE:
            return Point2D(x=pt0.x / downsample, y=pt0.y / downsample)
        else:
            # Pixel center convention: (x0 - 0.5) / d + 0.5
            return Point2D(x=((pt0.x - 0.5) / downsample) + 0.5, y=((pt0.y - 0.5) / downsample) + 0.5)

    @staticmethod
    def pyramid_level_to_level0(
        pt_l: Point2D,
        downsample: float,
        convention: CoordinateConvention = CoordinateConvention.PIXEL_EDGE,
    ) -> Point2D:
        """Convert pyramid level point to Level 0 coordinates."""
        if downsample <= 0:
            raise ValueError(f"Downsample factor must be positive, got {downsample}")

        if convention == CoordinateConvention.PIXEL_EDGE:
            return Point2D(x=pt_l.x * downsample, y=pt_l.y * downsample)
        else:
            return Point2D(x=((pt_l.x - 0.5) * downsample) + 0.5, y=((pt_l.y - 0.5) * downsample) + 0.5)

    @staticmethod
    def level0_to_tile_local(
        pt0: Point2D,
        tile_origin_x0: float,
        tile_origin_y0: float,
    ) -> Point2D:
        """Convert Level 0 point to local pixel coordinates within a tile."""
        return Point2D(x=pt0.x - tile_origin_x0, y=pt0.y - tile_origin_y0)

    @staticmethod
    def tile_local_to_level0(
        pt_local: Point2D,
        tile_origin_x0: float,
        tile_origin_y0: float,
    ) -> Point2D:
        """Convert local tile coordinates to Level 0 coordinates."""
        return Point2D(x=pt_local.x + tile_origin_x0, y=pt_local.y + tile_origin_y0)

    @staticmethod
    def pixel_to_physical_microns(
        pt_px: Point2D,
        mpp_x: float | None,
        mpp_y: float | None,
    ) -> Point2D:
        """Convert pixel coordinates to physical micrometers (um).

        Raises ValueError if MPP calibration is unavailable.
        """
        if mpp_x is None or mpp_y is None or mpp_x <= 0 or mpp_y <= 0:
            raise ValueError(f"Valid physical calibration required: mpp_x={mpp_x}, mpp_y={mpp_y}")
        return Point2D(x=pt_px.x * mpp_x, y=pt_px.y * mpp_y)

    @staticmethod
    def physical_microns_to_pixel(
        pt_um: Point2D,
        mpp_x: float | None,
        mpp_y: float | None,
    ) -> Point2D:
        """Convert physical micrometers (um) to pixel coordinates."""
        if mpp_x is None or mpp_y is None or mpp_x <= 0 or mpp_y <= 0:
            raise ValueError(f"Valid physical calibration required: mpp_x={mpp_x}, mpp_y={mpp_y}")
        return Point2D(x=pt_um.x / mpp_x, y=pt_um.y / mpp_y)

    @staticmethod
    def grid_indices_to_level0_origin(
        row: int,
        col: int,
        stride: int,
    ) -> tuple[int, int]:
        """Convert grid (row, col) indices and stride to Level 0 (x0, y0) origin."""
        if row < 0 or col < 0 or stride <= 0:
            raise ValueError(f"Invalid row ({row}), col ({col}), or stride ({stride})")
        return col * stride, row * stride

    @staticmethod
    def round_trip_check(
        pt0: Point2D,
        downsample: float,
        convention: CoordinateConvention = CoordinateConvention.PIXEL_EDGE,
        tolerance: float = 1e-6,
    ) -> bool:
        """Verify that forward and inverse transforms satisfy identity within tolerance."""
        pt_l = CoordinateTransformEngine.level0_to_pyramid_level(pt0, downsample, convention)
        pt_reconstructed = CoordinateTransformEngine.pyramid_level_to_level0(pt_l, downsample, convention)
        dx = abs(pt0.x - pt_reconstructed.x)
        dy = abs(pt0.y - pt_reconstructed.y)
        return dx <= tolerance and dy <= tolerance


class WSICoordinateSystem:
    """Convenience wrapper binding a WSIMetadata instance to CoordinateTransformEngine."""

    def __init__(self, metadata: Any):
        self.metadata = metadata

    def level0_to_level(self, pt: tuple[float, float], target_level: int) -> tuple[float, float]:
        downsample = self.metadata.level_downsamples[target_level]
        p = CoordinateTransformEngine.level0_to_pyramid_level(Point2D(pt[0], pt[1]), downsample)
        return p.x, p.y

    def level_to_level0(self, pt: tuple[float, float], from_level: int) -> tuple[float, float]:
        downsample = self.metadata.level_downsamples[from_level]
        p = CoordinateTransformEngine.pyramid_level_to_level0(Point2D(pt[0], pt[1]), downsample)
        return p.x, p.y

    def pixel_to_microns(self, pt: tuple[float, float], level: int = 0) -> tuple[float, float]:
        mpp_x = self.metadata.mpp_x
        mpp_y = self.metadata.mpp_y
        if level > 0:
            downsample = self.metadata.level_downsamples[level]
            mpp_x = mpp_x * downsample if mpp_x else None
            mpp_y = mpp_y * downsample if mpp_y else None
        p = CoordinateTransformEngine.pixel_to_physical_microns(Point2D(pt[0], pt[1]), mpp_x, mpp_y)
        return p.x, p.y

    def microns_to_pixel(self, pt: tuple[float, float], level: int = 0) -> tuple[float, float]:
        mpp_x = self.metadata.mpp_x
        mpp_y = self.metadata.mpp_y
        if level > 0:
            downsample = self.metadata.level_downsamples[level]
            mpp_x = mpp_x * downsample if mpp_x else None
            mpp_y = mpp_y * downsample if mpp_y else None
        p = CoordinateTransformEngine.physical_microns_to_pixel(Point2D(pt[0], pt[1]), mpp_x, mpp_y)
        return p.x, p.y

