"""Stage 3D unit tests for annotation coordinates, metric edge cases, and collagen policies."""

from pathlib import Path
import numpy as np
import pytest

from annotation.coordinates import (
    level0_to_level_k,
    level_k_to_level0,
    physical_um_to_pixels,
    pixels_to_physical_um,
    scale_coordinates_by_downsample,
    slide_level0_to_tile,
    tile_to_slide_level0,
    validate_polygon_geometry,
)
from annotation.io import (
    export_to_geojson,
    import_from_geojson,
    rasterize_annotations_to_mask,
)
from annotation.models import (
    AnnotationClass,
    AnnotationGeometryType,
    PathologistAnnotation,
    SlideAnnotationPackage,
)
from collagen_quantification.quantifier import quantify_collagen_staining
from validation.comparison import (
    ClassValidationResult,
    CohortValidationSummary,
    align_and_compare_expert_vs_ai,
    compare_expert_vs_ai,
    summarize_cohort_validation,
)


# =====================================================================
# 1. Coordinate Conventions & Anisotropic Transformations
# =====================================================================

def test_anisotropic_coordinate_transformations():
    # Anisotropic MPP: 0.25 um in X, 0.30 um in Y
    mpp_x, mpp_y = 0.25, 0.30
    pts_px = [(400.0, 500.0), (800.0, 1000.0)]
    pts_um = [pixels_to_physical_um(x, y, mpp_x, mpp_y) for x, y in pts_px]
    assert pts_um[0] == pytest.approx((100.0, 150.0))
    assert pts_um[1] == pytest.approx((200.0, 300.0))

    # Round trip
    rec_px = [physical_um_to_pixels(x, y, mpp_x, mpp_y) for x, y in pts_um]
    assert rec_px[0] == pytest.approx(pts_px[0])
    assert rec_px[1] == pytest.approx(pts_px[1])

    # Anisotropic tile downsampling: ds_x = 2.0, ds_y = 2.5
    tile_coords = [(50.0, 40.0), (100.0, 80.0)]
    slide_coords = tile_to_slide_level0(
        tile_coords,
        tile_origin_x=1000,
        tile_origin_y=2000,
        tile_downsample_x=2.0,
        tile_downsample_y=2.5,
    )
    # level0_x = 1000 + 50*2 = 1100, level0_y = 2000 + 40*2.5 = 2100
    assert slide_coords[0] == (1100.0, 2100.0)
    # level0_x = 1000 + 100*2 = 1200, level0_y = 2000 + 80*2.5 = 2200
    assert slide_coords[1] == (1200.0, 2200.0)

    # Invert back to tile
    rec_tile = slide_level0_to_tile(
        slide_coords,
        tile_origin_x=1000,
        tile_origin_y=2000,
        tile_downsample_x=2.0,
        tile_downsample_y=2.5,
    )
    assert rec_tile[0] == pytest.approx((50.0, 40.0))
    assert rec_tile[1] == pytest.approx((100.0, 80.0))

    # Anisotropic pyramid level scaling: Level 0 to Level 1 (ds_x=2.0, ds_y=4.0)
    l0_pts = [(100.0, 200.0), (300.0, 400.0)]
    l1_pts = level0_to_level_k(l0_pts, downsample_k_x=2.0, downsample_k_y=4.0)
    assert l1_pts == [(50.0, 50.0), (150.0, 100.0)]

    l0_rec = level_k_to_level0(l1_pts, downsample_k_x=2.0, downsample_k_y=4.0)
    assert l0_rec == l0_pts


def test_geojson_explicit_cartesian_metadata(tmp_path: Path):
    geojson_path = tmp_path / "test_convention.geojson"
    pkg = SlideAnnotationPackage(
        study_id="STUDY_CONVENTION",
        patient_id="PAT_001",
        slide_id="SLIDE_001",
        image_id="IMG_001",
        stain="massons_trichrome",
        native_mpp_x=0.25,
        native_mpp_y=0.28,
        slide_width_level0=10000,
        slide_height_level0=8000,
    )
    poly = [(100.0, 100.0), (500.0, 100.0), (500.0, 500.0), (100.0, 500.0), (100.0, 100.0)]
    ann = PathologistAnnotation(
        annotation_id="ann_1",
        study_id=pkg.study_id,
        patient_id=pkg.patient_id,
        slide_id=pkg.slide_id,
        image_id=pkg.image_id,
        annotator_id="PATH_01",
        annotation_timestamp="2026-11-19T10:00:00Z",
        stain=pkg.stain,
        native_mpp_x=pkg.native_mpp_x,
        native_mpp_y=pkg.native_mpp_y,
        annotation_class=AnnotationClass.CORTEX,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[poly],
    )
    pkg.add_annotation(ann)
    export_to_geojson(pkg, geojson_path)

    import json
    with open(geojson_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["coordinate_convention"] == "WSI_CARTESIAN_LEVEL0_PIXELS"
    assert data["coordinate_axes"]["origin"] == "top-left (0, 0) of Level 0 WSI"
    assert "NOT geographic longitude/latitude" in data["crs"]["properties"]["notes"]


# =====================================================================
# 2. Geometry Edge Cases
# =====================================================================

def test_geometry_edge_cases():
    # Empty annotation ring
    is_valid, _, msg = validate_polygon_geometry([])
    assert is_valid is False
    assert "at least 3 vertices" in msg.lower()

    # Out of bounds coordinates (exceeding slide width)
    oob_ring = [(0.0, 0.0), (12000.0, 0.0), (12000.0, 500.0), (0.0, 500.0)]
    is_valid, _, msg = validate_polygon_geometry(oob_ring, max_width=10000.0)
    assert is_valid is False
    assert "exceeds maximum width" in msg.lower()

    # Self-intersecting bowtie / figure-8
    bowtie = [(0.0, 0.0), (100.0, 100.0), (100.0, 0.0), (0.0, 100.0), (0.0, 0.0)]
    is_valid, _, msg = validate_polygon_geometry(bowtie)
    assert is_valid is False


# =====================================================================
# 3. Metric Edge Cases
# =====================================================================

def test_metric_edge_cases_empty_and_one_sided():
    tissue = np.ones((50, 50), dtype=bool)

    # 1. Both masks empty
    p_empty = np.zeros((50, 50), dtype=bool)
    r_empty = np.zeros((50, 50), dtype=bool)
    res_both_empty = compare_expert_vs_ai(p_empty, r_empty, "fibrosis_positive", tissue_mask=tissue)
    assert res_both_empty.dice == 1.0
    assert res_both_empty.iou == 1.0
    assert res_both_empty.precision == 1.0
    assert res_both_empty.recall == 1.0
    assert res_both_empty.area_fraction_bias == 0.0

    # 2. AI mask empty, reference nonempty
    r_pos = np.zeros((50, 50), dtype=bool)
    r_pos[10:20, 10:20] = True  # 100 pixels
    res_ai_empty = compare_expert_vs_ai(p_empty, r_pos, "fibrosis_positive", tissue_mask=tissue)
    assert res_ai_empty.dice == 0.0
    assert res_ai_empty.iou == 0.0
    assert res_ai_empty.recall == 0.0
    assert res_ai_empty.reference_area_fraction == pytest.approx(4.0)  # 100/2500 = 4%
    assert res_ai_empty.predicted_area_fraction == 0.0
    assert res_ai_empty.area_fraction_bias == pytest.approx(-4.0)

    # 3. Reference mask empty, AI nonempty
    p_pos = np.zeros((50, 50), dtype=bool)
    p_pos[10:20, 10:20] = True
    res_ref_empty = compare_expert_vs_ai(p_pos, r_empty, "fibrosis_positive", tissue_mask=tissue)
    assert res_ref_empty.dice == 0.0
    assert res_ref_empty.iou == 0.0
    assert res_ref_empty.precision == 0.0
    assert res_ref_empty.reference_area_fraction == 0.0
    assert res_ref_empty.predicted_area_fraction == pytest.approx(4.0)
    assert res_ref_empty.area_fraction_bias == pytest.approx(4.0)


def test_metric_missing_patient_identifiers():
    # Samples with None as patient_id should not collapse into a single distorted patient
    r1 = ClassValidationResult(
        class_name="cortex",
        available=True,
        status="EVALUATED",
        patient_id=None,
        slide_id=None,
        dice=0.80,
        iou=0.667,
        reference_area_fraction=30.0,
        predicted_area_fraction=28.0,
    )
    r2 = ClassValidationResult(
        class_name="cortex",
        available=True,
        status="EVALUATED",
        patient_id=None,
        slide_id=None,
        dice=0.60,
        iou=0.428,
        reference_area_fraction=40.0,
        predicted_area_fraction=44.0,
    )
    cohort = summarize_cohort_validation([r1, r2], class_name="cortex")
    assert cohort.n_evaluated_samples == 2
    # Image macro dice: (0.8 + 0.6) / 2 = 0.70
    assert cohort.image_macro_dice == pytest.approx(0.70)
    # Each sample was treated as its own observational unit: patient macro also 0.70
    assert cohort.patient_macro_dice == pytest.approx(0.70)


def test_multi_resolution_alignment_and_refusal():
    # Pred mask 100x100, Ref mask 200x200
    pred = np.zeros((100, 100), dtype=bool)
    pred[20:40, 20:40] = True  # 20x20 = 400 pixels (4%)

    ref = np.zeros((200, 200), dtype=bool)
    ref[40:80, 40:80] = True  # 40x40 = 1600 pixels (4%)

    # When allow_resampling=False, cleanly refuses without raising unhandled exception
    res_refused = align_and_compare_expert_vs_ai(
        pred, ref, "fibrosis_positive", allow_resampling=False
    )
    assert res_refused.status == "REFUSED_SHAPE_MISMATCH"
    assert "allow_resampling is False" in res_refused.notes

    # When allow_resampling=True, nearest-neighbor resamples ref to pred
    res_aligned = align_and_compare_expert_vs_ai(
        pred, ref, "fibrosis_positive", allow_resampling=True
    )
    assert res_aligned.status == "EVALUATED"
    assert res_aligned.dice == pytest.approx(1.0, abs=0.01)
    assert "Resampled reference from (200, 200) to (100, 100)" in res_aligned.notes


# =====================================================================
# 4. Collagen OD Versioning
# =====================================================================

def test_collagen_od_policy_isolation():
    # Synthetic image with dense stain
    rgb = np.full((64, 64, 3), 200, dtype=np.uint8)
    rgb[10:30, 10:30, 0] = 5   # very high optical density aniline blue
    rgb[10:30, 10:30, 1] = 20
    rgb[10:30, 10:30, 2] = 240

    res_std = quantify_collagen_staining(rgb, "massons_trichrome", od_measurement_policy="standard_4_0")
    assert res_std.od_measurement_policy == "standard_4_0"
    assert res_std.od_saturation_cap == 4.0
    assert len(res_std.od_histogram_counts) == 16
    summary_std = res_std.to_summary_dict()
    assert summary_std["od_measurement_policy"] == "standard_4_0"

    res_leg = quantify_collagen_staining(rgb, "massons_trichrome", od_measurement_policy="legacy_2_0")
    assert res_leg.od_measurement_policy == "legacy_2_0"
    assert res_leg.od_saturation_cap == 2.0
    assert len(res_leg.od_histogram_counts) == 8
    summary_leg = res_leg.to_summary_dict()
    assert summary_leg["od_measurement_policy"] == "legacy_2_0"
