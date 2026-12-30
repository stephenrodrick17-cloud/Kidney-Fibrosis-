"""Tests for anatomical geometry, coordinate spaces, anisotropic MPP, and mask validation."""

import sys
from pathlib import Path
import pytest
import numpy as np

v4_src = Path(__file__).resolve().parents[1] / "src"
if str(v4_src) not in sys.path:
    sys.path.insert(0, str(v4_src))

from anatomy.contracts import CoordinateSpace
from anatomy.tissue import TissueSegmentationModule
from anatomy.mask_validation import (
    perform_full_mask_validation,
    validate_mask_array,
    validate_probability_map,
)


def test_anisotropic_mpp_and_physical_area():
    """Verify that independent anisotropic pixel spacing (mpp_x != mpp_y) correctly computes mm2."""
    module = TissueSegmentationModule()
    img = np.full((100, 200, 3), 100, dtype=np.uint8)  # Full tissue 100x200 = 20,000 px

    mpp_x = 0.25  # 0.25 um/px in X
    mpp_y = 0.50  # 0.50 um/px in Y

    res = module.segment(img, pixel_spacing_mpp=(mpp_x, mpp_y))
    assert res.mpp_x == 0.25
    assert res.mpp_y == 0.50

    # Area = 20000 * (0.25e-3) * (0.50e-3) = 20000 * 1.25e-7 = 0.0025 mm2
    expected_mm2 = 20000 * (0.25 * 1e-3) * (0.50 * 1e-3)
    assert res.positive_area_mm2 is not None
    assert abs(res.positive_area_mm2 - expected_mm2) < 1e-9


def test_missing_mpp_withholds_physical_area():
    """Verify that uncalibrated images (mpp=None) safely withhold physical area as None."""
    module = TissueSegmentationModule()
    img = np.full((100, 100, 3), 100, dtype=np.uint8)

    res = module.segment(img, pixel_spacing_mpp=None)
    assert res.mpp_x is None
    assert res.mpp_y is None
    assert res.positive_area_mm2 is None
    assert res.positive_pixel_count is not None


def test_mask_validation_detects_structural_and_geometric_errors():
    """Verify that perform_full_mask_validation catches shape mismatches, NaNs, and out-of-range probabilities."""
    shape = (256, 256)
    valid_tissue = np.ones(shape, dtype=bool)

    # 1. Shape mismatch
    mismatched_glom = np.ones((128, 128), dtype=bool)
    diag1 = perform_full_mask_validation(
        image_shape_hw=shape,
        tissue_mask=valid_tissue,
        glomerulus_mask=mismatched_glom,
    )
    assert not diag1.is_valid
    assert any("shape (128, 128) != expected (256, 256)" in s for s in diag1.geometric_inconsistencies)

    # 2. Probability map with NaNs or out-of-bounds
    bad_prob = np.full(shape, 0.5, dtype=np.float32)
    bad_prob[10, 10] = np.nan
    bad_prob[20, 20] = 1.5

    errs = validate_probability_map(bad_prob, shape)
    assert any("contains NaN values" in e for e in errs)
    assert any("values out of bounds" in e for e in errs)


def test_tile_origin_level0_tracking():
    """Verify that tile_origin_level0 and pyramid_level are preserved faithfully in output contracts."""
    module = TissueSegmentationModule()
    img = np.full((100, 100, 3), 100, dtype=np.uint8)

    res = module.segment(img, tile_origin_level0=(1024, 2048), pyramid_level=2)
    assert res.tile_origin_level0 == (1024, 2048)
    assert res.pyramid_level == 2
    assert res.coordinate_space == CoordinateSpace.TILE_PIXELS
