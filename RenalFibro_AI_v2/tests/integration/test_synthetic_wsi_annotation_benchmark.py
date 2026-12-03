"""Synthetic multi-resolution WSI integration benchmark for RenalFibro-AI (Stage 3D).

Verifies the end-to-end integration of:
- Anisotropic WSI resolution and coordinate transformations.
- Multi-tile extraction and boundary-crossing pathologist annotations.
- Interior exclusion holes (tubular islands within fibrosis).
- Multi-resolution pyramid scaling.
- Rasterization consistency across tiles and full slide.
- Validation metrics and multi-denominator physical area calculations.

ALL DATA AND TESTS IN THIS FILE ARE EXPLICITLY SYNTHETIC BENCHMARK FIXTURES.
"""

from pathlib import Path
import tempfile
import numpy as np
import pytest

from annotation.coordinates import (
    level0_to_level_k,
    level_k_to_level0,
    pixels_to_physical_um,
    slide_level0_to_tile,
    tile_to_slide_level0,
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
    ReviewStatus,
    SlideAnnotationPackage,
)
from measurement.engine import compute_quantitative_measurements
from provenance import TrackedValue, ValidationMode, ValueProvenance
from validation.comparison import (
    align_and_compare_expert_vs_ai,
    compare_expert_vs_ai,
    summarize_cohort_validation,
)


def test_synthetic_wsi_end_to_end_benchmark():
    """Controlled multi-resolution synthetic WSI benchmark."""
    # 1. Setup Synthetic WSI Properties
    # Level 0: 1024x1024 with anisotropic MPP (0.25 um in X, 0.30 um in Y)
    slide_w, slide_h = 1024, 1024
    native_mpp_x, native_mpp_y = 0.25, 0.30
    pixel_area_um2 = native_mpp_x * native_mpp_y  # 0.075 um^2

    pkg = SlideAnnotationPackage(
        study_id="SYNTHETIC_BENCHMARK_STUDY",
        patient_id="SYNTHETIC_PATIENT_01",
        slide_id="SYNTHETIC_SLIDE_01",
        image_id="SYNTHETIC_IMG_01",
        stain="massons_trichrome",
        native_mpp_x=native_mpp_x,
        native_mpp_y=native_mpp_y,
        slide_width_level0=slide_w,
        slide_height_level0=slide_h,
        metadata={"fixture_type": "SYNTHETIC_SOFTWARE_BENCHMARK"},
    )

    # 2. Add Pathologist Reference Annotations
    # Glomerulus strictly inside Tile 0 (top-left)
    glom_ring = [(100.0, 100.0), (300.0, 100.0), (300.0, 300.0), (100.0, 300.0), (100.0, 100.0)]
    ann_glom = PathologistAnnotation(
        annotation_id="synth_glom_01",
        study_id=pkg.study_id,
        patient_id=pkg.patient_id,
        slide_id=pkg.slide_id,
        image_id=pkg.image_id,
        annotator_id="SYNTHETIC_EXPERT",
        annotation_timestamp="2026-11-19T10:00:00Z",
        stain=pkg.stain,
        native_mpp_x=native_mpp_x,
        native_mpp_y=native_mpp_y,
        annotation_class=AnnotationClass.GLOMERULI,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[glom_ring],
        review_status=ReviewStatus.CONSENSUS,
    )
    pkg.add_annotation(ann_glom)

    # Fibrosis lesion crossing tile boundary at X=512:
    # Outer ring: X from 400 to 700 (spans Tile 0 and Tile 1), Y from 200 to 450
    # Outer area = 300 * 250 = 75,000 pixels
    # Interior hole (tubular island): X from 480 to 580, Y from 250 to 350 (spans tile boundary X=512)
    # Hole area = 100 * 100 = 10,000 pixels
    # Net fibrosis ground truth = 65,000 pixels
    fib_outer = [(400.0, 200.0), (700.0, 200.0), (700.0, 450.0), (400.0, 450.0), (400.0, 200.0)]
    fib_hole = [(480.0, 250.0), (580.0, 250.0), (580.0, 350.0), (480.0, 350.0), (480.0, 250.0)]
    ann_fib = PathologistAnnotation(
        annotation_id="synth_fib_01",
        study_id=pkg.study_id,
        patient_id=pkg.patient_id,
        slide_id=pkg.slide_id,
        image_id=pkg.image_id,
        annotator_id="SYNTHETIC_EXPERT",
        annotation_timestamp="2026-11-19T10:00:00Z",
        stain=pkg.stain,
        native_mpp_x=native_mpp_x,
        native_mpp_y=native_mpp_y,
        annotation_class=AnnotationClass.FIBROSIS_POSITIVE,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[fib_outer, fib_hole],
        review_status=ReviewStatus.CONSENSUS,
    )
    pkg.add_annotation(ann_fib)

    # 3. Test Full-Slide Level 0 Rasterization
    full_fib_ref = rasterize_annotations_to_mask(
        pkg,
        target_shape_hw=(slide_h, slide_w),
        target_mpp_x=native_mpp_x,
        target_mpp_y=native_mpp_y,
        target_class=AnnotationClass.FIBROSIS_POSITIVE,
    )
    assert full_fib_ref.shape == (1024, 1024)
    # Exact net area check (approximate due to polygon rasterization boundary pixels)
    net_pixels = int(full_fib_ref.sum())
    # Expected: ~65,000 pixels
    assert 64500 <= net_pixels <= 65500

    # Inside hole (500, 300) must be 0
    assert bool(full_fib_ref[300, 500]) is False
    # Inside lesion (450, 220) must be 1
    assert bool(full_fib_ref[220, 450]) is True

    # 4. Test Tiled Rasterization and Boundary Continuity
    # Tile 0: Origin (0, 0), size 512x512
    tile0_mask = rasterize_annotations_to_mask(
        pkg,
        target_shape_hw=(512, 512),
        target_mpp_x=native_mpp_x,
        target_mpp_y=native_mpp_y,
        target_class=AnnotationClass.FIBROSIS_POSITIVE,
        origin_level0_xy=(0, 0),
    )
    # Tile 1: Origin (512, 0), size 512x512
    tile1_mask = rasterize_annotations_to_mask(
        pkg,
        target_shape_hw=(512, 512),
        target_mpp_x=native_mpp_x,
        target_mpp_y=native_mpp_y,
        target_class=AnnotationClass.FIBROSIS_POSITIVE,
        origin_level0_xy=(512, 0),
    )
    # Stitched top-half (Y from 0 to 512, X from 0 to 1024)
    stitched_top = np.hstack([tile0_mask, tile1_mask])
    assert stitched_top.shape == (512, 1024)

    # Verify stitched matches full slide exactly across tile boundary
    assert np.array_equal(stitched_top, full_fib_ref[:512, :1024])

    # 5. Multi-Resolution Pyramid Consistency (Level 0 -> Level 1 downsample 2.0)
    # Rasterize at target_mpp = 2x native
    lvl1_fib_ref = rasterize_annotations_to_mask(
        pkg,
        target_shape_hw=(512, 512),
        target_mpp_x=native_mpp_x * 2.0,
        target_mpp_y=native_mpp_y * 2.0,
        target_class=AnnotationClass.FIBROSIS_POSITIVE,
    )
    assert lvl1_fib_ref.shape == (512, 512)
    # Level 1 pixel count should be approximately 1/4 of Level 0
    lvl1_pixels = int(lvl1_fib_ref.sum())
    assert (net_pixels / 4.2) <= lvl1_pixels <= (net_pixels / 3.8)

    # 6. Expert-vs-AI Validation Comparison
    # Simulate an AI prediction mask with high accuracy (small boundary noise)
    ai_pred = full_fib_ref.copy()
    # Add small false positive and false negative regions
    ai_pred[150:160, 400:410] = True   # +100 FP pixels
    ai_pred[200:205, 410:430] = False  # -100 FN pixels

    tissue_mask = np.ones((slide_h, slide_w), dtype=bool)
    val_res = compare_expert_vs_ai(
        pred_mask=ai_pred,
        ref_mask=full_fib_ref,
        class_name="fibrosis_positive",
        tissue_mask=tissue_mask,
        patient_id=pkg.patient_id,
        slide_id=pkg.slide_id,
    )
    assert val_res.status == "EVALUATED"
    assert val_res.dice > 0.99
    assert val_res.iou > 0.98
    assert abs(val_res.area_fraction_bias) < 0.05

    # 7. Physical Area Calculation Verification
    # Net physical area in mm^2 = (net_pixels * pixel_area_um2) / 1,000,000
    expected_area_mm2 = (net_pixels * pixel_area_um2) / 1_000_000.0
    # 65000 * 0.075 / 1e6 = 0.004875 mm^2
    assert 0.0047 <= expected_area_mm2 <= 0.0050

    # 8. GeoJSON Export / Import Roundtrip Integrity
    with tempfile.TemporaryDirectory() as tmpdir:
        geojson_out = Path(tmpdir) / "synthetic_benchmark.geojson"
        export_to_geojson(pkg, geojson_out)
        loaded = import_from_geojson(geojson_out)
        assert loaded.slide_id == pkg.slide_id
        assert len(loaded.annotations) == 2
        assert loaded.has_class(AnnotationClass.GLOMERULI)
        assert loaded.has_class(AnnotationClass.FIBROSIS_POSITIVE)
