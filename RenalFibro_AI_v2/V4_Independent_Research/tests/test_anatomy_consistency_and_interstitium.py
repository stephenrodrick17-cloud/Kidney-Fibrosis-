"""Tests for anatomical consistency checks, overlap reporting, and candidate interstitial construction."""

import sys
from pathlib import Path
import pytest
import numpy as np

v4_src = Path(__file__).resolve().parents[1] / "src"
if str(v4_src) not in sys.path:
    sys.path.insert(0, str(v4_src))

from anatomy.availability import AnatomyAvailabilityStatus
from anatomy.interstitium import (
    CandidateInterstitialResult,
    InterstitiumSegmentationModule,
    construct_candidate_interstitium,
)
from anatomy.anatomical_consistency import check_anatomical_consistency


@pytest.fixture
def test_canvas_masks():
    """Synthetic multi-compartment test setup on a 200x200 canvas."""
    shape = (200, 200)
    tissue = np.zeros(shape, dtype=bool)
    tissue[20:180, 20:180] = True  # 160x160 = 25,600 tissue px

    # Glomerulus (circle/square at [40:70, 40:70] = 30x30 = 900 px)
    glom = np.zeros(shape, dtype=bool)
    glom[40:70, 40:70] = True

    # Tubule (strip at [80:120, 40:160] = 40x120 = 4,800 px)
    tubule = np.zeros(shape, dtype=bool)
    tubule[80:120, 40:160] = True

    # Vessel (square at [130:160, 40:70] = 30x30 = 900 px)
    vessel = np.zeros(shape, dtype=bool)
    vessel[130:160, 40:70] = True

    # Unknown region (square at [130:150, 130:150] = 20x20 = 400 px)
    unknown = np.zeros(shape, dtype=bool)
    unknown[130:150, 130:150] = True

    # Foreign artefact (strip at [25:35, 25:35] = 10x10 = 100 px)
    artefact = np.zeros(shape, dtype=bool)
    artefact[25:35, 25:35] = True

    return {
        "tissue": tissue,
        "glom": glom,
        "tubule": tubule,
        "vessel": vessel,
        "unknown": unknown,
        "artefact": artefact,
    }


def test_candidate_interstitium_construction(test_canvas_masks):
    """Verify that candidate interstitium strictly excludes structural compartments and preserves unknown regions."""
    masks = test_canvas_masks
    res = construct_candidate_interstitium(
        tissue_mask=masks["tissue"],
        glomerulus_mask=masks["glom"],
        tubule_mask=masks["tubule"],
        vessel_mask=masks["vessel"],
        artefact_mask=masks["artefact"],
        unknown_mask=masks["unknown"],
    )

    assert isinstance(res, CandidateInterstitialResult)
    cand_mask = res.candidate_interstitium_mask
    exc_mask = res.excluded_mask

    # Critical Safeguard 1: Structural compartments MUST NOT be in candidate interstitium
    assert not np.any(cand_mask & masks["glom"])
    assert not np.any(cand_mask & masks["tubule"])
    assert not np.any(cand_mask & masks["vessel"])
    assert not np.any(cand_mask & masks["artefact"])

    # Critical Safeguard 2: Unknown tissue MUST NOT be silently absorbed into candidate interstitium
    assert not np.any(cand_mask & masks["unknown"])

    # Verify quantitative decomposition
    # Tissue = 25,600
    # Glom = 900, Tubule = 4,800, Vessel = 900, Artefact = 100, Unknown = 400
    # Expected candidate px = 25,600 - (900 + 4,800 + 900 + 100 + 400) = 18,500
    assert res.candidate_pixel_count == 18500
    assert res.unknown_pixel_count == 400
    assert res.excluded_pixel_count == (900 + 4800 + 900 + 100)


def test_interstitium_module_fails_when_compartments_missing():
    """Verify that InterstitiumSegmentationModule returns UNAVAILABLE when no compartment masks exist."""
    mod = InterstitiumSegmentationModule()
    img = np.full((100, 100, 3), 120, dtype=np.uint8)

    # Calling segment without compartment masks
    res = mod.segment(img)
    assert res.availability_status == AnatomyAvailabilityStatus.UNAVAILABLE
    assert "at least one verified compartment mask" in res.warnings[0]


def test_anatomical_consistency_catches_overlaps(test_canvas_masks):
    """Verify that check_anatomical_consistency flags glom-tubule or glom-vessel contradictions."""
    masks = test_canvas_masks

    # Create deliberate overlap between glomerulus and tubule
    overlapping_tubule = masks["tubule"].copy()
    overlapping_tubule[50:60, 50:60] = True  # 100 px overlap with glomerulus

    comp_dict = {
        "glomerulus": masks["glom"],
        "tubule": overlapping_tubule,
        "vessel": masks["vessel"],
    }

    report = check_anatomical_consistency(comp_dict, tissue_mask=masks["tissue"])
    assert not report.is_consistent
    assert any("Glomerulus and Tubule overlap" in c for c in report.contradictions_detected)
    assert report.overlap_matrix["glomerulus"]["tubule"] == 100
