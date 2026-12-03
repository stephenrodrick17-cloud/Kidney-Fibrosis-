"""Anisotropic MPP rescaling, 512x512 tiling, white-canvas padding, and seamless stitching."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class TileSpec:
    tile_index: int
    y0: int
    x0: int
    valid_h: int
    valid_w: int
    tile_size: int
    level_x: int | None = None
    level_y: int | None = None
    level0_x: int | None = None
    level0_y: int | None = None
    tile_mpp_x: float | None = None
    tile_mpp_y: float | None = None


def verify_no_double_rescaling(
    array_mpp_x: float | None,
    array_mpp_y: float | None,
    *,
    native_mpp_x: float | None,
    native_mpp_y: float | None,
    level_downsample_x: float | None,
    level_downsample_y: float | None,
    rel_tol: float = 0.02,
) -> None:
    """Guard ensuring downsampled pyramid arrays carry downsampled MPP (never native level-0 MPP)."""
    if (
        array_mpp_x is None
        or array_mpp_y is None
        or native_mpp_x is None
        or native_mpp_y is None
        or level_downsample_x is None
        or level_downsample_y is None
    ):
        return
    expected_x = float(native_mpp_x) * float(level_downsample_x)
    expected_y = float(native_mpp_y) * float(level_downsample_y)
    if abs(float(array_mpp_x) - expected_x) > rel_tol * max(expected_x, 1e-6) or (
        abs(float(array_mpp_y) - expected_y) > rel_tol * max(expected_y, 1e-6)
    ):
        raise ValueError(
            f"Double-rescale / MPP mismatch guard triggered: array MPP=({array_mpp_x}, {array_mpp_y}) "
            f"!= native*ds=({expected_x:.4f}, {expected_y:.4f})."
        )


def compute_rescaled_effective_mpp(
    orig_w: int,
    orig_h: int,
    new_w: int,
    new_h: int,
    *,
    source_mpp_x: float,
    source_mpp_y: float,
) -> tuple[float, float]:
    """Compute exact post-resampling pixel spacing after integer pixel rounding."""
    actual_sx = float(new_w) / max(1.0, float(orig_w))
    actual_sy = float(new_h) / max(1.0, float(orig_h))
    return float(source_mpp_x) / actual_sx, float(source_mpp_y) / actual_sy


def rescale_to_target_mpp(
    rgb: np.ndarray,
    *,
    mpp_x: float,
    mpp_y: float,
    target_mpp: float = 4.1,
) -> tuple[np.ndarray, float, float]:
    """Rescale image with potentially anisotropic pixel spacing to `target_mpp` (um/px).

    Preserves exact calibration ratio (`scale_x = mpp_x / target_mpp`, `scale_y = mpp_y / target_mpp`).
    Returns `(rescaled_rgb, actual_scale_x, actual_scale_y)`.
    """
    if mpp_x <= 0 or mpp_y <= 0 or target_mpp <= 0:
        raise ValueError(f"Physical MPP and target_mpp must be positive: {mpp_x}, {mpp_y}, {target_mpp}.")

    h, w = rgb.shape[:2]
    scale_x = float(mpp_x) / float(target_mpp)
    scale_y = float(mpp_y) / float(target_mpp)

    new_w = max(1, int(round(w * scale_x)))
    new_h = max(1, int(round(h * scale_y)))

    if new_w == w and new_h == h:
        return rgb.copy(), 1.0, 1.0

    pil_img = Image.fromarray(rgb)
    resized = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    return np.asarray(resized, dtype=np.uint8), new_w / float(w), new_h / float(h)


def generate_tile_grid(
    image: np.ndarray,
    *,
    tile_size: int = 512,
    overlap: int = 0,
    pad_value: int = 255,
    array_mpp_x: float | None = None,
    array_mpp_y: float | None = None,
) -> Iterator[tuple[TileSpec, np.ndarray]]:
    """Yield `(TileSpec, padded_tile_rgb)` covering `(H, W, 3)` with deterministic white padding."""
    if tile_size <= 0:
        raise ValueError("tile_size must be positive.")
    if not (0 <= overlap < tile_size):
        raise ValueError("overlap must satisfy 0 <= overlap < tile_size.")

    h, w, c = image.shape
    stride = tile_size - overlap

    ys = list(range(0, max(1, h - overlap), stride))
    xs = list(range(0, max(1, w - overlap), stride))
    if not ys:
        ys = [0]
    if not xs:
        xs = [0]

    idx = 0
    for y0 in ys:
        y1 = min(h, y0 + tile_size)
        for x0 in xs:
            x1 = min(w, x0 + tile_size)
            valid_h = y1 - y0
            valid_w = x1 - x0
            canvas = np.full((tile_size, tile_size, c), pad_value, dtype=image.dtype)
            canvas[:valid_h, :valid_w] = image[y0:y1, x0:x1]
            yield TileSpec(
                tile_index=idx,
                y0=y0,
                x0=x0,
                valid_h=valid_h,
                valid_w=valid_w,
                tile_size=tile_size,
                level_x=x0,
                level_y=y0,
                level0_x=x0,
                level0_y=y0,
                tile_mpp_x=array_mpp_x,
                tile_mpp_y=array_mpp_y,
            ), canvas
            idx += 1


def stitch_tile_probabilities(
    height: int,
    width: int,
    tile_predictions: list[tuple[TileSpec, np.ndarray]],
) -> np.ndarray:
    """Average overlapping `(tile_size, tile_size)` float probability predictions back to `(height, width)`."""
    acc = np.zeros((height, width), dtype=np.float64)
    counts = np.zeros((height, width), dtype=np.float64)
    for spec, prob in tile_predictions:
        if prob.shape != (spec.tile_size, spec.tile_size):
            raise ValueError(f"Tile probability shape {prob.shape} != {(spec.tile_size, spec.tile_size)}.")
        acc[spec.y0 : spec.y0 + spec.valid_h, spec.x0 : spec.x0 + spec.valid_w] += prob[
            : spec.valid_h, : spec.valid_w
        ]
        counts[spec.y0 : spec.y0 + spec.valid_h, spec.x0 : spec.x0 + spec.valid_w] += 1.0
    counts = np.where(counts < 1e-8, 1.0, counts)
    return (acc / counts).astype(np.float32)
