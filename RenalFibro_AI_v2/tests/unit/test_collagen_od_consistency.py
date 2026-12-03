"""Unit tests for optical density histogram dynamic range and consistency."""

import numpy as np
import pytest

from collagen_quantification.quantifier import quantify_collagen_staining


def test_collagen_od_standard_dynamic_range():
    # Synthetic RGB image with bright collagen (high OD)
    # Trichrome: blue collagen has low red and green, high blue
    h, w = 64, 64
    rgb = np.full((h, w, 3), 220, dtype=np.uint8)  # Background light
    # Strong blue collagen region
    rgb[10:30, 10:30, 0] = 10   # Very low red -> high OD
    rgb[10:30, 10:30, 1] = 40   # Low green
    rgb[10:30, 10:30, 2] = 230  # High blue

    # Run default (standard_4_0 policy)
    res_std = quantify_collagen_staining(rgb, "massons_trichrome", od_measurement_policy="standard_4_0")
    assert res_std.status == "COMPLETED"
    assert res_std.od_measurement_policy == "standard_4_0"
    assert res_std.od_saturation_cap == 4.0
    assert len(res_std.od_histogram_bins) == 17  # 16 bins -> 17 edges
    assert len(res_std.od_histogram_counts) == 16
    assert res_std.max_collagen_od_in_tissue is not None
    assert res_std.max_collagen_od_in_tissue > 0.0

    # Ensure mean_collagen_od_in_positive is within the [0, 4.0] histogram dynamic range
    if res_std.mean_collagen_od_in_positive is not None:
        assert res_std.mean_collagen_od_in_positive <= 4.0
        # Total counts in histogram should equal the number of eligible tissue pixels
        tissue_pixel_count = int(np.sum(res_std.od_histogram_counts))
        assert tissue_pixel_count > 0

    # Run legacy policy for backward compatibility
    res_leg = quantify_collagen_staining(rgb, "massons_trichrome", od_measurement_policy="legacy_2_0")
    assert res_leg.status == "COMPLETED"
    assert res_leg.od_measurement_policy == "legacy_2_0"
    assert res_leg.od_saturation_cap == 2.0
    assert len(res_leg.od_histogram_bins) == 9  # 8 bins -> 9 edges
    assert len(res_leg.od_histogram_counts) == 8
