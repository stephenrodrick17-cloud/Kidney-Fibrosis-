"""Coordinate systems and spatial transformation engine for pathologist annotations.

Enforces physical-calibration preservation, tile-to-slide mapping, downsample scaling,
and geometric validation (ring closure, boundary bounds, and non-self-intersection).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple
import numpy as np
from shapely.geometry import Polygon as ShapelyPolygon


def pixels_to_physical_um(
    x_px: float,
    y_px: float,
    mpp_x: float,
    mpp_y: float,
) -> Tuple[float, float]:
    """Convert pixel coordinates to physical micrometers (um)."""
    if mpp_x <= 0 or mpp_y <= 0:
        raise ValueError("MPP values must be strictly positive.")
    return float(x_px * mpp_x), float(y_px * mpp_y)


def physical_um_to_pixels(
    x_um: float,
    y_um: float,
    mpp_x: float,
    mpp_y: float,
) -> Tuple[float, float]:
    """Convert physical micrometers (um) to pixel coordinates."""
    if mpp_x <= 0 or mpp_y <= 0:
        raise ValueError("MPP values must be strictly positive.")
    return float(x_um / mpp_x), float(y_um / mpp_y)


def tile_to_slide_level0(
    coords: Sequence[Tuple[float, float]],
    tile_origin_x: int,
    tile_origin_y: int,
    tile_downsample: float = 1.0,
    *,
    tile_downsample_x: Optional[float] = None,
    tile_downsample_y: Optional[float] = None,
) -> List[Tuple[float, float]]:
    """Convert tile-local coordinates to WSI level-0 slide coordinates.
    
    level0_x = tile_origin_x + tile_x * tile_downsample_x
    level0_y = tile_origin_y + tile_y * tile_downsample_y
    Supports isotropic or anisotropic tile downsample factors.
    """
    ds_x = tile_downsample_x if tile_downsample_x is not None else tile_downsample
    ds_y = tile_downsample_y if tile_downsample_y is not None else (
        tile_downsample_x if tile_downsample_x is not None else tile_downsample
    )

    if ds_x <= 0 or ds_y <= 0:
        raise ValueError(f"Tile downsample factors must be strictly positive: ({ds_x}, {ds_y}).")
    if tile_origin_x < 0 or tile_origin_y < 0:
        raise ValueError("Tile origins cannot be negative.")

    slide_coords = []
    for x, y in coords:
        sx = float(tile_origin_x + (x * ds_x))
        sy = float(tile_origin_y + (y * ds_y))
        slide_coords.append((sx, sy))
    return slide_coords


def slide_level0_to_tile(
    coords: Sequence[Tuple[float, float]],
    tile_origin_x: int,
    tile_origin_y: int,
    tile_downsample: float = 1.0,
    *,
    tile_downsample_x: Optional[float] = None,
    tile_downsample_y: Optional[float] = None,
) -> List[Tuple[float, float]]:
    """Convert WSI level-0 slide coordinates to tile-local coordinates.
    
    tile_x = (level0_x - tile_origin_x) / tile_downsample_x
    tile_y = (level0_y - tile_origin_y) / tile_downsample_y
    Supports isotropic or anisotropic tile downsample factors.
    """
    ds_x = tile_downsample_x if tile_downsample_x is not None else tile_downsample
    ds_y = tile_downsample_y if tile_downsample_y is not None else (
        tile_downsample_x if tile_downsample_x is not None else tile_downsample
    )

    if ds_x <= 0 or ds_y <= 0:
        raise ValueError(f"Tile downsample factors must be strictly positive: ({ds_x}, {ds_y}).")
    if tile_origin_x < 0 or tile_origin_y < 0:
        raise ValueError("Tile origins cannot be negative.")

    tile_coords = []
    for sx, sy in coords:
        tx = float((sx - tile_origin_x) / ds_x)
        ty = float((sy - tile_origin_y) / ds_y)
        tile_coords.append((tx, ty))
    return tile_coords


def scale_coordinates_by_downsample(
    coords: Sequence[Tuple[float, float]],
    from_downsample: float = 1.0,
    to_downsample: float = 1.0,
    *,
    from_downsample_x: Optional[float] = None,
    from_downsample_y: Optional[float] = None,
    to_downsample_x: Optional[float] = None,
    to_downsample_y: Optional[float] = None,
) -> List[Tuple[float, float]]:
    """Scale coordinates between pyramid levels preserving spatial registration.
    
    coord_target_x = coord_source_x * (from_downsample_x / to_downsample_x)
    coord_target_y = coord_source_y * (from_downsample_y / to_downsample_y)
    Supports both isotropic and anisotropic scaling across levels.
    """
    from_x = from_downsample_x if from_downsample_x is not None else from_downsample
    from_y = from_downsample_y if from_downsample_y is not None else (
        from_downsample_x if from_downsample_x is not None else from_downsample
    )
    to_x = to_downsample_x if to_downsample_x is not None else to_downsample
    to_y = to_downsample_y if to_downsample_y is not None else (
        to_downsample_x if to_downsample_x is not None else to_downsample
    )

    if from_x <= 0 or from_y <= 0 or to_x <= 0 or to_y <= 0:
        raise ValueError("Downsample factors must be strictly positive.")
    factor_x = from_x / to_x
    factor_y = from_y / to_y
    return [(float(x * factor_x), float(y * factor_y)) for x, y in coords]


def level0_to_level_k(
    coords: Sequence[Tuple[float, float]],
    downsample_k: float = 1.0,
    *,
    downsample_k_x: Optional[float] = None,
    downsample_k_y: Optional[float] = None,
) -> List[Tuple[float, float]]:
    """Convert level-0 coordinates to level-k coordinates (isotropic or anisotropic)."""
    return scale_coordinates_by_downsample(
        coords,
        from_downsample=1.0,
        to_downsample=downsample_k,
        to_downsample_x=downsample_k_x,
        to_downsample_y=downsample_k_y,
    )


def level_k_to_level0(
    coords: Sequence[Tuple[float, float]],
    downsample_k: float = 1.0,
    *,
    downsample_k_x: Optional[float] = None,
    downsample_k_y: Optional[float] = None,
) -> List[Tuple[float, float]]:
    """Convert level-k coordinates to level-0 coordinates (isotropic or anisotropic)."""
    return scale_coordinates_by_downsample(
        coords,
        from_downsample=downsample_k,
        to_downsample=1.0,
        from_downsample_x=downsample_k_x,
        from_downsample_y=downsample_k_y,
    )



def validate_polygon_geometry(
    ring: Sequence[Tuple[float, float]],
    max_width: Optional[float] = None,
    max_height: Optional[float] = None,
    allow_auto_close: bool = True,
) -> Tuple[bool, List[Tuple[float, float]], str]:
    """Validate polygon ring coordinates.
    
    Checks:
    1. At least 3 distinct vertices (4 points if closed).
    2. Non-negative coordinates.
    3. Within max_width and max_height if specified.
    4. Closed loop (first point equals last point). Auto-closes if allow_auto_close is True.
    5. Non-self-intersecting (valid simple polygon according to OGC standards via Shapely).
    
    Returns:
        (is_valid, validated_ring, error_message)
    """
    if not ring or len(ring) < 3:
        return False, [], "Ring must have at least 3 vertices."

    ring_list = list(ring)

    # Check non-negative
    for x, y in ring_list:
        if x < 0 or y < 0:
            return False, [], f"Polygon coordinate contains negative values: ({x}, {y})"
        if max_width is not None and x > max_width:
            return False, [], f"Polygon X coordinate {x} exceeds maximum width {max_width}"
        if max_height is not None and y > max_height:
            return False, [], f"Polygon Y coordinate {y} exceeds maximum height {max_height}"

    # Check closure
    if ring_list[0] != ring_list[-1]:
        if allow_auto_close:
            ring_list.append(ring_list[0])
        else:
            return False, [], "Polygon ring is not closed (first vertex != last vertex)."

    if len(ring_list) < 4:
        return False, [], "Closed polygon ring must contain at least 4 coordinates (3 distinct vertices + closing point)."

    # Check self-intersection via Shapely
    try:
        poly = ShapelyPolygon(ring_list)
        if not poly.is_valid:
            # Check reason
            return False, [], f"Polygon self-intersects or is invalid: {poly.is_valid}"
        if poly.area <= 0:
            return False, [], "Polygon area is zero or degenerate (collinear vertices)."
    except Exception as exc:
        return False, [], f"Geometric validation exception: {str(exc)}"

    return True, ring_list, "Valid"
