"""
RenalFibro-AI V4 - WSI Tile Manifest Generator & Serialization
Stage 2.2B Independent Research Implementation
"""

import os
import json
import csv
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from .metadata import WSIMetadata
from .extractor import TileExtractor, ExtractedTile


TILE_MANIFEST_JSON_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "RenalFibro_WSI_Tile_Manifest_Schema_v4",
    "type": "object",
    "required": [
        "schema_version",
        "slide_id",
        "slide_path",
        "source_format",
        "level_0_dimensions",
        "target_level",
        "target_dimensions",
        "downsample_factor",
        "mpp_x_microns",
        "mpp_y_microns",
        "tile_size_px",
        "stride_px",
        "overlap_px",
        "total_tiles",
        "grid_rows",
        "grid_cols",
        "tiles"
    ],
    "properties": {
        "schema_version": {"type": "string", "enum": ["4.0.0"]},
        "slide_id": {"type": "string"},
        "slide_path": {"type": "string"},
        "source_format": {"type": "string"},
        "level_0_dimensions": {
            "type": "array",
            "items": {"type": "integer"},
            "minItems": 2,
            "maxItems": 2
        },
        "target_level": {"type": "integer", "minimum": 0},
        "target_dimensions": {
            "type": "array",
            "items": {"type": "integer"},
            "minItems": 2,
            "maxItems": 2
        },
        "downsample_factor": {"type": "number", "minimum": 1.0},
        "mpp_x_microns": {"type": ["number", "null"]},
        "mpp_y_microns": {"type": ["number", "null"]},
        "tile_size_px": {"type": "integer", "minimum": 1},
        "stride_px": {"type": "integer", "minimum": 1},
        "overlap_px": {"type": "integer", "minimum": 0},
        "total_tiles": {"type": "integer", "minimum": 0},
        "grid_rows": {"type": "integer", "minimum": 0},
        "grid_cols": {"type": "integer", "minimum": 0},
        "tiles": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "tile_id",
                    "tile_idx",
                    "grid_row",
                    "grid_col",
                    "level",
                    "x_l0",
                    "y_l0",
                    "width_l0",
                    "height_l0",
                    "x_level",
                    "y_level",
                    "width_level",
                    "height_level",
                    "is_padded",
                    "pad_bottom",
                    "pad_right"
                ],
                "properties": {
                    "tile_id": {"type": "string"},
                    "tile_idx": {"type": "integer"},
                    "grid_row": {"type": "integer"},
                    "grid_col": {"type": "integer"},
                    "level": {"type": "integer"},
                    "x_l0": {"type": "integer"},
                    "y_l0": {"type": "integer"},
                    "width_l0": {"type": "integer"},
                    "height_l0": {"type": "integer"},
                    "x_level": {"type": "integer"},
                    "y_level": {"type": "integer"},
                    "width_level": {"type": "integer"},
                    "height_level": {"type": "integer"},
                    "is_padded": {"type": "boolean"},
                    "pad_bottom": {"type": "integer"},
                    "pad_right": {"type": "integer"}
                }
            }
        }
    }
}


@dataclass
class TileManifest:
    """Complete manifest of planned/extracted tiles for a WSI."""
    schema_version: str = "4.0.0"
    slide_id: str = ""
    slide_path: str = ""
    source_format: str = ""
    level_0_dimensions: List[int] = field(default_factory=lambda: [0, 0])
    target_level: int = 0
    target_dimensions: List[int] = field(default_factory=lambda: [0, 0])
    downsample_factor: float = 1.0
    mpp_x_microns: Optional[float] = None
    mpp_y_microns: Optional[float] = None
    tile_size_px: int = 1024
    stride_px: int = 896
    overlap_px: int = 128
    total_tiles: int = 0
    grid_rows: int = 0
    grid_cols: int = 0
    tiles: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_extractor(cls, extractor: TileExtractor) -> "TileManifest":
        """Build manifest directly from planned extractor grid."""
        meta = extractor.metadata
        cfg = extractor.config
        lvl = cfg.target_level
        w_lvl, h_lvl = meta.level_dimensions[lvl]

        grid_rows = max([t["grid_row"] for t in extractor.grid]) + 1 if extractor.grid else 0
        grid_cols = max([t["grid_col"] for t in extractor.grid]) + 1 if extractor.grid else 0

        manifest = cls(
            schema_version="4.0.0",
            slide_id=meta.slide_id,
            slide_path=meta.slide_path,
            source_format=meta.source_format,
            level_0_dimensions=[meta.width_l0, meta.height_l0],
            target_level=lvl,
            target_dimensions=[w_lvl, h_lvl],
            downsample_factor=meta.level_downsamples[lvl],
            mpp_x_microns=meta.mpp_x,
            mpp_y_microns=meta.mpp_y,
            tile_size_px=cfg.tile_size,
            stride_px=cfg.stride,
            overlap_px=cfg.overlap,
            total_tiles=len(extractor.grid),
            grid_rows=grid_rows,
            grid_cols=grid_cols,
            tiles=[t for t in extractor.grid]
        )
        return manifest

    def to_dict(self) -> Dict[str, Any]:
        """Convert manifest to dict matching JSON schema."""
        return {
            "schema_version": self.schema_version,
            "slide_id": self.slide_id,
            "slide_path": self.slide_path,
            "source_format": self.source_format,
            "level_0_dimensions": self.level_0_dimensions,
            "target_level": self.target_level,
            "target_dimensions": self.target_dimensions,
            "downsample_factor": self.downsample_factor,
            "mpp_x_microns": self.mpp_x_microns,
            "mpp_y_microns": self.mpp_y_microns,
            "tile_size_px": self.tile_size_px,
            "stride_px": self.stride_px,
            "overlap_px": self.overlap_px,
            "total_tiles": self.total_tiles,
            "grid_rows": self.grid_rows,
            "grid_cols": self.grid_cols,
            "tiles": self.tiles
        }

    def save_json(self, output_path: str, indent: int = 2) -> None:
        """Export manifest to formatted JSON file."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=indent)

    def save_csv(self, output_path: str) -> None:
        """Export per-tile manifest to tabular CSV file."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        if not self.tiles:
            return

        headers = list(self.tiles[0].keys())
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            for tile in self.tiles:
                writer.writerow(tile)

    @classmethod
    def load_json(cls, input_path: str) -> "TileManifest":
        """Load manifest from JSON file."""
        with open(input_path, "r", encoding="utf-8") as f:
            d = json.load(f)
        return cls(**d)
