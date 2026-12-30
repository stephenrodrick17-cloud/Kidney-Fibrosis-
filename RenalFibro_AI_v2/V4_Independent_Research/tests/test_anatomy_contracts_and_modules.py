"""Tests for V4 anatomical segmentation contracts, module interfaces, and fail-safe behaviors."""

import sys
from pathlib import Path
import pytest
import numpy as np

# Ensure V4 src is on sys.path
v4_src = Path(__file__).resolve().parents[1] / "src"
if str(v4_src) not in sys.path:
    sys.path.insert(0, str(v4_src))

from anatomy.availability import AnatomyAvailabilityStatus, ConfidenceStatus, SemanticClass
from anatomy.contracts import AnatomicalSegmentationResult, CoordinateSpace
from anatomy.tissue import TissueSegmentationModule
from anatomy.glomerulus import GlomerulusSegmentationModule
from anatomy.tubule import TubuleSegmentationModule
from anatomy.vessel import VesselSegmentationModule
from anatomy.cortex_medulla import CortexMedullaSegmentationModule
from anatomy.interstitium import InterstitiumSegmentationModule


@pytest.fixture
def synthetic_rgb_tile() -> np.ndarray:
    """Deterministic synthetic RGB test tile (512x512x3) with simulated tissue and white background."""
    img = np.full((512, 512, 3), 250, dtype=np.uint8)  # White glass background
    # Central tissue region (pinkish/trichrome tone)
    img[64:448, 64:448, 0] = 180  # R
    img[64:448, 64:448, 1] = 120  # G
    img[64:448, 64:448, 2] = 160  # B
    # Simulated dark ink artefact
    img[100:120, 100:120, :] = 10
    return img


def test_tissue_segmentation_module_execution(synthetic_rgb_tile: np.ndarray):
    """Test that TissueSegmentationModule successfully segments tissue, background, and artefacts."""
    module = TissueSegmentationModule()
    res = module.segment(synthetic_rgb_tile, sample_id="S001", image_id="IMG001", pixel_spacing_mpp=(0.5, 0.5))

    assert isinstance(res, AnatomicalSegmentationResult)
    assert res.availability_status == AnatomyAvailabilityStatus.AVAILABLE
    assert res.binary_mask is not None
    assert res.probability_map is not None
    assert res.binary_mask.shape == (512, 512)
    assert res.probability_map.shape == (512, 512)
    assert np.all((res.probability_map >= 0.0) & (res.probability_map <= 1.0))

    # Tissue should be positive in central block, negative outside
    assert res.binary_mask[256, 256] == True
    assert res.binary_mask[10, 10] == False  # glass background

    # Check physical area calculation
    assert res.positive_area_mm2 is not None
    expected_mm2 = float(res.positive_pixel_count) * (0.5 * 1e-3) * (0.5 * 1e-3)
    assert abs(res.positive_area_mm2 - expected_mm2) < 1e-6


def test_unweighted_compartment_modules_fail_safely(synthetic_rgb_tile: np.ndarray):
    """Verify that glomerulus, tubule, vessel, and cortex modules return UNAVAILABLE without trained weights."""
    glom_mod = GlomerulusSegmentationModule()
    tub_mod = TubuleSegmentationModule()
    vess_mod = VesselSegmentationModule()
    cm_mod = CortexMedullaSegmentationModule()

    # Glomerulus without weights
    res_g = glom_mod.segment(synthetic_rgb_tile, sample_id="S001", image_id="IMG001")
    assert res_g.availability_status == AnatomyAvailabilityStatus.UNAVAILABLE
    assert res_g.binary_mask is None
    assert res_g.probability_map is None
    assert res_g.positive_pixel_count is None
    assert "No validated glomerular deep-learning segmentation model" in res_g.warnings[0]

    # Tubule without weights
    res_t = tub_mod.segment(synthetic_rgb_tile)
    assert res_t.availability_status == AnatomyAvailabilityStatus.UNAVAILABLE
    assert res_t.binary_mask is None

    # Vessel without weights
    res_v = vess_mod.segment(synthetic_rgb_tile)
    assert res_v.availability_status == AnatomyAvailabilityStatus.UNAVAILABLE
    assert res_v.binary_mask is None

    # Cortex/Medulla (experimental)
    res_cm = cm_mod.segment(synthetic_rgb_tile)
    assert res_cm.availability_status == AnatomyAvailabilityStatus.UNAVAILABLE


def test_compartment_modules_with_reference_masks(synthetic_rgb_tile: np.ndarray):
    """Verify that when a verified reference mask is supplied, modules evaluate it accurately."""
    glom_mod = GlomerulusSegmentationModule()
    ref_glom = np.zeros((512, 512), dtype=bool)
    ref_glom[150:200, 150:200] = True  # Glomerulus 1
    ref_glom[300:350, 300:350] = True  # Glomerulus 2

    res = glom_mod.segment(synthetic_rgb_tile, reference_mask=ref_glom, pixel_spacing_mpp=(0.5, 0.5))
    assert res.availability_status == AnatomyAvailabilityStatus.AVAILABLE
    assert res.binary_mask is not None
    assert res.positive_pixel_count == (50 * 50 * 2)
    assert res.region_count == 2
    assert res.provenance == "EXTERNAL_REFERENCE_ANNOTATION"


def test_invalid_input_rejection():
    """Verify that non-RGB or invalid datatype inputs raise proper TypeError / ValueError."""
    module = TissueSegmentationModule()
    with pytest.raises(TypeError):
        module.segment("not_an_array")  # type: ignore

    with pytest.raises(ValueError):
        module.segment(np.zeros((512, 512), dtype=np.uint8))  # 2D instead of 3D

    with pytest.raises(TypeError):
        module.segment(np.zeros((512, 512, 3), dtype=np.float32))  # float instead of uint8
