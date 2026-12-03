"""Pytest collector shim executing Stage 3A WSI_CALIBRATION_TESTS.py inside main testpaths."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from WSI_CALIBRATION_TESTS import (  # noqa: E402, F401
    synthetic_aniso_wsi_path,
    synthetic_iso_wsi_path,
    test_cross_pyramid_level_physical_area_consistency,
    test_wsi_anisotropic_pyramid_calibration_and_out_of_range_gate,
    test_wsi_preview_vs_tiled_processing_separately,
    test_wsi_resolution_metadata_hierarchy_and_no_double_rescale,
    test_wsi_strict_mode_refuses_level0_without_rescaling_flag,
    test_wsi_tiled_coordinate_mapping_and_tile_mpp,
)
