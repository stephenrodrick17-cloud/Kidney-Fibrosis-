"""
RenalFibro-AI V4 - Multi-Scale WSI Tile Extractor Module
Stage 2.2B Independent Research Implementation
"""

import math
from dataclasses import dataclass
from typing import List, Tuple, Optional, Generator, Dict, Any, Union
import numpy as np
from PIL import Image

try:
    import openslide
    HAS_OPENSLIDE = True
except (ImportError, Exception):
    HAS_OPENSLIDE = False

from .metadata import WSIMetadata, WSIMetadataInspector
from .coordinates import WSICoordinateSystem


@dataclass
class TileExtractorConfig:
    """Configuration for WSI tile extraction."""
    tile_size: int = 1024
    stride: int = 896
    overlap: int = 128
    target_level: int = 0
    padding_color: Tuple[int, int, int] = (255, 255, 255)
    pad_mode: str = "constant"  # "constant", "edge", "reflect"

    def __post_init__(self):
        if self.stride <= 0:
            raise ValueError(f"Stride must be positive, got {self.stride}")
        if self.tile_size <= 0:
            raise ValueError(f"Tile size must be positive, got {self.tile_size}")
        if self.tile_size - self.stride != self.overlap:
            # Reconcile overlap
            self.overlap = self.tile_size - self.stride
        if self.stride > self.tile_size:
            raise ValueError(f"Stride ({self.stride}) cannot exceed tile_size ({self.tile_size})")


@dataclass
class ExtractedTile:
    """Metadata and image payload for an extracted tile."""
    tile_id: str
    slide_id: str
    level: int
    x_l0: int
    y_l0: int
    width_l0: int
    height_l0: int
    x_level: int
    y_level: int
    width_level: int
    height_level: int
    tile_idx: int
    grid_row: int
    grid_col: int
    is_padded: bool
    pad_bottom: int
    pad_right: int
    image: Optional[np.ndarray] = None  # RGB uint8 (H, W, 3)

    def to_dict(self) -> Dict[str, Any]:
        """Convert tile metadata to dictionary representation."""
        return {
            "tile_id": self.tile_id,
            "slide_id": self.slide_id,
            "level": self.level,
            "x_l0": self.x_l0,
            "y_l0": self.y_l0,
            "width_l0": self.width_l0,
            "height_l0": self.height_l0,
            "x_level": self.x_level,
            "y_level": self.y_level,
            "width_level": self.width_level,
            "height_level": self.height_level,
            "tile_idx": self.tile_idx,
            "grid_row": self.grid_row,
            "grid_col": self.grid_col,
            "is_padded": self.is_padded,
            "pad_bottom": self.pad_bottom,
            "pad_right": self.pad_right,
        }


class TileExtractor:
    """
    Multi-resolution deterministic tile extraction engine.
    Supports OpenSlide objects, PIL Image objects, or file paths.
    """

    def __init__(
        self,
        slide_source: Any,
        metadata: Optional[WSIMetadata] = None,
        config: Optional[TileExtractorConfig] = None
    ):
        self.config = config or TileExtractorConfig()
        self.slide_source = slide_source

        # Resolve metadata
        if metadata is not None:
            self.metadata = metadata
        elif isinstance(slide_source, str):
            self.metadata = WSIMetadataInspector.inspect(slide_source)
        else:
            self.metadata = WSIMetadataInspector.inspect(slide_source)

        self.coord_system = WSICoordinateSystem(self.metadata)
        self.grid = self._plan_grid()

    def _plan_grid(self) -> List[Dict[str, Any]]:
        """Calculate complete deterministic grid of tiles covering target level."""
        level = self.config.target_level
        if level < 0 or level >= self.metadata.level_count:
            raise ValueError(f"Target level {level} out of bounds (0..{self.metadata.level_count - 1})")

        w_lvl, h_lvl = self.metadata.level_dimensions[level]
        tile_size = self.config.tile_size
        stride = self.config.stride
        downsample = self.metadata.level_downsamples[level]

        # Calculate grid positions
        x_positions = list(range(0, w_lvl, stride))
        y_positions = list(range(0, h_lvl, stride))

        # Ensure full coverage if not exact multiple
        if not x_positions:
            x_positions = [0]
        if not y_positions:
            y_positions = [0]

        planned_tiles = []
        tile_idx = 0

        for r_idx, y_lvl in enumerate(y_positions):
            for c_idx, x_lvl in enumerate(x_positions):
                # Calculate actual unpadded extraction size at current level
                w_extract = min(tile_size, w_lvl - x_lvl)
                h_extract = min(tile_size, h_lvl - y_lvl)

                pad_right = tile_size - w_extract
                pad_bottom = tile_size - h_extract
                is_padded = (pad_right > 0) or (pad_bottom > 0)

                # Map coordinates to Level 0
                x_l0 = int(round(x_lvl * downsample))
                y_l0 = int(round(y_lvl * downsample))
                w_l0 = int(round(w_extract * downsample))
                h_l0 = int(round(h_extract * downsample))

                # Deterministic tile identifier
                tile_id = f"{self.metadata.slide_id}_L{level}_x{x_l0:06d}_y{y_l0:06d}_tile{tile_idx:06d}"

                planned_tiles.append({
                    "tile_id": tile_id,
                    "slide_id": self.metadata.slide_id,
                    "level": level,
                    "x_l0": x_l0,
                    "y_l0": y_l0,
                    "width_l0": w_l0,
                    "height_l0": h_l0,
                    "x_level": x_lvl,
                    "y_level": y_lvl,
                    "width_level": w_extract,
                    "height_level": h_extract,
                    "tile_idx": tile_idx,
                    "grid_row": r_idx,
                    "grid_col": c_idx,
                    "is_padded": is_padded,
                    "pad_bottom": pad_bottom,
                    "pad_right": pad_right,
                })
                tile_idx += 1

        return planned_tiles

    @property
    def total_tiles(self) -> int:
        return len(self.grid)

    def extract_tile(self, tile_info: Dict[str, Any], include_image: bool = True) -> ExtractedTile:
        """Extract a single tile with padding if necessary."""
        x_l0 = tile_info["x_l0"]
        y_l0 = tile_info["y_l0"]
        level = tile_info["level"]
        w_extract = tile_info["width_level"]
        h_extract = tile_info["height_level"]
        pad_bottom = tile_info["pad_bottom"]
        pad_right = tile_info["pad_right"]
        is_padded = tile_info["is_padded"]

        img_rgb = None
        if include_image:
            if HAS_OPENSLIDE and isinstance(self.slide_source, openslide.OpenSlide):
                # OpenSlide read_region expects (x_l0, y_l0, level, (w_lvl, h_lvl))
                region = self.slide_source.read_region((x_l0, y_l0), level, (w_extract, h_extract))
                raw_np = np.array(region.convert("RGB"))
            elif isinstance(self.slide_source, Image.Image):
                # PIL Image source: crop using level coordinates
                x_lvl = tile_info["x_level"]
                y_lvl = tile_info["y_level"]
                box = (x_lvl, y_lvl, x_lvl + w_extract, y_lvl + h_extract)
                region = self.slide_source.crop(box)
                raw_np = np.array(region.convert("RGB"))
            elif isinstance(self.slide_source, np.ndarray):
                # NumPy array source (H, W, 3) or (H, W)
                x_lvl = tile_info["x_level"]
                y_lvl = tile_info["y_level"]
                cropped = self.slide_source[y_lvl:y_lvl + h_extract, x_lvl:x_lvl + w_extract]
                if cropped.ndim == 2:
                    raw_np = np.stack([cropped] * 3, axis=-1)
                else:
                    raw_np = cropped[:, :, :3]
            elif isinstance(self.slide_source, str):
                # Open slide and read
                if HAS_OPENSLIDE:
                    try:
                        oslide = openslide.OpenSlide(self.slide_source)
                        region = oslide.read_region((x_l0, y_l0), level, (w_extract, h_extract))
                        raw_np = np.array(region.convert("RGB"))
                        oslide.close()
                    except Exception:
                        pil_img = Image.open(self.slide_source)
                        box = (tile_info["x_level"], tile_info["y_level"],
                               tile_info["x_level"] + w_extract, tile_info["y_level"] + h_extract)
                        region = pil_img.crop(box)
                        raw_np = np.array(region.convert("RGB"))
                        pil_img.close()
                else:
                    pil_img = Image.open(self.slide_source)
                    box = (tile_info["x_level"], tile_info["y_level"],
                           tile_info["x_level"] + w_extract, tile_info["y_level"] + h_extract)
                    region = pil_img.crop(box)
                    raw_np = np.array(region.convert("RGB"))
                    pil_img.close()
            else:
                raise TypeError(f"Unsupported slide source type: {type(self.slide_source)}")

            # Apply padding if tile is on boundary
            if is_padded:
                target_size = self.config.tile_size
                pad_color = self.config.padding_color
                if self.config.pad_mode == "constant":
                    padded = np.full((target_size, target_size, 3), pad_color, dtype=np.uint8)
                    padded[:raw_np.shape[0], :raw_np.shape[1], :] = raw_np
                    img_rgb = padded
                elif self.config.pad_mode == "edge":
                    pad_w = ((0, pad_bottom), (0, pad_right), (0, 0))
                    img_rgb = np.pad(raw_np, pad_w, mode='edge')
                else:
                    pad_w = ((0, pad_bottom), (0, pad_right), (0, 0))
                    img_rgb = np.pad(raw_np, pad_w, mode='reflect')
            else:
                img_rgb = raw_np

        return ExtractedTile(
            tile_id=tile_info["tile_id"],
            slide_id=tile_info["slide_id"],
            level=tile_info["level"],
            x_l0=tile_info["x_l0"],
            y_l0=tile_info["y_l0"],
            width_l0=tile_info["width_l0"],
            height_l0=tile_info["height_l0"],
            x_level=tile_info["x_level"],
            y_level=tile_info["y_level"],
            width_level=tile_info["width_level"],
            height_level=tile_info["height_level"],
            tile_idx=tile_info["tile_idx"],
            grid_row=tile_info["grid_row"],
            grid_col=tile_info["grid_col"],
            is_padded=is_padded,
            pad_bottom=pad_bottom,
            pad_right=pad_right,
            image=img_rgb
        )

    def stream_tiles(self, include_image: bool = True) -> Generator[ExtractedTile, None, None]:
        """Stream tiles lazily to maintain strict constant memory footprint."""
        for tile_info in self.grid:
            yield self.extract_tile(tile_info, include_image=include_image)
