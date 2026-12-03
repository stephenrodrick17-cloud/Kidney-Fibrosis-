"""Unit tests for pathologist annotation models, coordinate engines, and I/O."""

from pathlib import Path
import tempfile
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
    export_to_raster_mask,
    import_from_geojson,
    import_from_raster_mask,
    rasterize_annotations_to_mask,
)
from annotation.models import (
    AnnotationClass,
    AnnotationGeometryType,
    CoordinateSpace,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)


def test_coordinate_transforms_and_physical_calibration():
    # 0.25 um/pixel native
    mpp_x, mpp_y = 0.25, 0.25
    x_px, y_px = 1000.0, 2000.0
    x_um, y_um = pixels_to_physical_um(x_px, y_px, mpp_x, mpp_y)
    assert x_um == pytest.approx(250.0)
    assert y_um == pytest.approx(500.0)

    # Round trip
    rx_px, ry_px = physical_um_to_pixels(x_um, y_um, mpp_x, mpp_y)
    assert rx_px == pytest.approx(x_px)
    assert ry_px == pytest.approx(y_px)

    # Tile to slide mapping
    tile_coords = [(10.0, 20.0), (50.0, 60.0)]
    slide_coords = tile_to_slide_level0(tile_coords, tile_origin_x=1000, tile_origin_y=2000, tile_downsample=2.0)
    assert slide_coords == [(1020.0, 2040.0), (1100.0, 2120.0)]

    # Slide to tile mapping round trip
    recovered_tile = slide_level0_to_tile(slide_coords, tile_origin_x=1000, tile_origin_y=2000, tile_downsample=2.0)
    assert recovered_tile[0] == pytest.approx((10.0, 20.0))
    assert recovered_tile[1] == pytest.approx((50.0, 60.0))

    # Downsample scaling (Level 0 to Level 2 with downsample 4.0)
    l0_pts = [(40.0, 80.0), (120.0, 200.0)]
    l2_pts = level0_to_level_k(l0_pts, downsample_k=4.0)
    assert l2_pts == [(10.0, 20.0), (30.0, 50.0)]

    l0_recovered = level_k_to_level0(l2_pts, downsample_k=4.0)
    assert l0_recovered == l0_pts


def test_polygon_geometry_validation():
    # Valid simple square
    valid_ring = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0), (0.0, 0.0)]
    is_valid, ring_out, msg = validate_polygon_geometry(valid_ring)
    assert is_valid is True
    assert len(ring_out) == 5

    # Auto-close open ring
    open_ring = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)]
    is_valid, ring_out, msg = validate_polygon_geometry(open_ring, allow_auto_close=True)
    assert is_valid is True
    assert ring_out[-1] == ring_out[0]

    # Reject negative coordinates
    neg_ring = [(-10.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)]
    is_valid, _, msg = validate_polygon_geometry(neg_ring)
    assert is_valid is False
    assert "negative" in msg.lower()

    # Reject out of bounds
    oob_ring = [(0.0, 0.0), (5000.0, 0.0), (5000.0, 5000.0), (0.0, 5000.0)]
    is_valid, _, msg = validate_polygon_geometry(oob_ring, max_width=4000.0)
    assert is_valid is False
    assert "exceeds maximum width" in msg.lower()

    # Reject self-intersecting polygon (figure 8)
    fig8_ring = [(0.0, 0.0), (100.0, 100.0), (0.0, 100.0), (100.0, 0.0), (0.0, 0.0)]
    is_valid, _, msg = validate_polygon_geometry(fig8_ring)
    assert is_valid is False
    assert "self-intersects" in msg.lower() or "invalid" in msg.lower()


def test_geojson_roundtrip_and_rasterization():
    with tempfile.TemporaryDirectory() as tmpdir:
        geojson_file = Path(tmpdir) / "annotations_slide_001.geojson"

        # Create slide package
        pkg = SlideAnnotationPackage(
            study_id="STUDY_KPMP_01",
            patient_id="PAT_9921",
            slide_id="SLIDE_C01",
            image_id="IMG_C01_TRI",
            stain="massons_trichrome",
            native_mpp_x=0.25,
            native_mpp_y=0.25,
            slide_width_level0=2000,
            slide_height_level0=2000,
        )

        # Add Glomerulus annotation
        glom_ring = [(100.0, 100.0), (300.0, 100.0), (300.0, 300.0), (100.0, 300.0), (100.0, 100.0)]
        ann_glom = PathologistAnnotation(
            annotation_id="ann_glom_01",
            study_id=pkg.study_id,
            patient_id=pkg.patient_id,
            slide_id=pkg.slide_id,
            image_id=pkg.image_id,
            annotator_id="PATHOLOGIST_BOARD_CERT_A",
            annotation_timestamp="2026-11-19T10:00:00Z",
            stain=pkg.stain,
            native_mpp_x=pkg.native_mpp_x,
            native_mpp_y=pkg.native_mpp_y,
            annotation_class=AnnotationClass.GLOMERULI,
            geometry_type=AnnotationGeometryType.POLYGON,
            coordinates=[glom_ring],
            review_status=ReviewStatus.CONSENSUS,
            confidence_score=0.98,
            quality_notes="Definitive normal glomerulus with intact Bowman's capsule.",
        )
        pkg.add_annotation(ann_glom)

        # Add Fibrosis positive annotation with a hole
        fib_outer = [(500.0, 500.0), (900.0, 500.0), (900.0, 900.0), (500.0, 900.0), (500.0, 500.0)]
        fib_hole = [(600.0, 600.0), (800.0, 600.0), (800.0, 800.0), (600.0, 800.0), (600.0, 600.0)]
        ann_fib = PathologistAnnotation(
            annotation_id="ann_fib_01",
            study_id=pkg.study_id,
            patient_id=pkg.patient_id,
            slide_id=pkg.slide_id,
            image_id=pkg.image_id,
            annotator_id="PATHOLOGIST_BOARD_CERT_A",
            annotation_timestamp="2026-11-19T10:05:00Z",
            stain=pkg.stain,
            native_mpp_x=pkg.native_mpp_x,
            native_mpp_y=pkg.native_mpp_y,
            annotation_class=AnnotationClass.FIBROSIS_POSITIVE,
            geometry_type=AnnotationGeometryType.POLYGON,
            coordinates=[fib_outer, fib_hole],
            review_status=ReviewStatus.REVIEWED,
            confidence_score=0.92,
            quality_notes="Interstitial expansion with collagen deposition, preserving tubular island in hole.",
        )
        pkg.add_annotation(ann_fib)

        # Export to GeoJSON
        export_to_geojson(pkg, geojson_file)
        assert geojson_file.exists()

        # Import back
        loaded_pkg = import_from_geojson(geojson_file)
        assert loaded_pkg.study_id == "STUDY_KPMP_01"
        assert loaded_pkg.patient_id == "PAT_9921"
        assert loaded_pkg.slide_id == "SLIDE_C01"
        assert loaded_pkg.native_mpp_x == 0.25
        assert len(loaded_pkg.annotations) == 2
        assert loaded_pkg.has_class(AnnotationClass.GLOMERULI)
        assert loaded_pkg.has_class(AnnotationClass.FIBROSIS_POSITIVE)
        assert not loaded_pkg.has_class(AnnotationClass.TUBULES)

        # Rasterize annotations to mask
        # Render fibrosis at level 0 (native MPP 0.25)
        fib_mask = rasterize_annotations_to_mask(
            loaded_pkg,
            target_shape_hw=(1000, 1000),
            target_mpp_x=0.25,
            target_mpp_y=0.25,
            target_class=AnnotationClass.FIBROSIS_POSITIVE,
        )
        assert fib_mask.shape == (1000, 1000)
        # Inside outer ring (550, 550) should be positive (True)
        assert bool(fib_mask[550, 550]) is True
        # Inside hole (700, 700) should be False
        assert bool(fib_mask[700, 700]) is False
        # Outside (100, 100) should be False
        assert bool(fib_mask[100, 100]) is False

        # Export and import raster mask
        mask_path = Path(tmpdir) / "fib_mask.png"
        export_to_raster_mask(fib_mask, mask_path, metadata={"class": "fibrosis_positive"})
        assert mask_path.exists()

        imported_mask, meta = import_from_raster_mask(mask_path)
        assert np.array_equal(fib_mask, imported_mask)
        assert meta.get("class") == "fibrosis_positive"
