"""Stage 5A Comprehensive Regression, Streaming WSI, Physical Calibration & Provenance Tests."""

from __future__ import annotations

import ast
import csv
import math
import sys
import typing
from pathlib import Path

import numpy as np
import pytest
import tifffile
import torch
import yaml
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from annotation.coordinates import tile_to_slide_level0
from annotation.io import rasterize_annotations_to_mask
from annotation.models import (
    AnnotationClass,
    AnnotationGeometryType,
    CoordinateSpace,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)
from annotation.wsi_format import (
    WSI_IMAGE_FORMAT_VERSION,
    export_to_wsi_image_format,
    import_from_wsi_image_format,
)
from application.pipeline import run_analysis_pipeline
from ingestion.calibration import (
    CalibrationSource,
    StageMicrometerCalibration,
    _parse_ome_xml_string,
    calibrate_from_stage_micrometer,
    compute_physical_area,
    extract_ome_xml_mpp,
    is_valid_mpp,
)
from ingestion.loader import SampleMetadata, ingest_image
from measurement.engine import (
    aggregate_tiled_measurements,
    compute_quantification_agreement,
    compute_quantitative_measurements,
)
from provenance import ValidationMode, ValueProvenance
from quality_control.qc_engine import TiledQcAccumulator, evaluate_quality_control, evaluate_tiled_quality_control
from reporting.exporter import export_analysis_outputs
from tissue_segmentation.compartments import COMPARTMENT_CLASSES, segment_compartments
from uncertainty.reliability import ReliabilityTier, assess_prediction_reliability
from validation.comparison import (
    ClassValidationResult,
    compute_lin_ccc,
    summarize_cohort_validation,
)


class _ConstantFibrosisModel(torch.nn.Module):
    """Deterministic model predicting constant positive probability on tissue-like non-white pixels."""

    def __init__(self, logit_val: float = 2.5) -> None:
        super().__init__()
        self.logit_val = logit_val

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, 3, H, W] normalized RGB; mark top half positive so fibrosis % is strictly non-trivial
        b, _, h, w = x.shape
        out = torch.full((b, 1, h, w), -3.0, dtype=x.dtype, device=x.device)
        out[:, :, : h // 2, :] = self.logit_val
        return out


def _make_synthetic_trichrome_rgb(h: int, w: int) -> np.ndarray:
    """Create a synthetic Masson Trichrome-like RGB tissue tile with blue collagen stripes and white border."""
    img = np.full((h, w, 3), 248, dtype=np.uint8)
    # Tissue region covering interior (80% of frame)
    y0, y1 = h // 10, h - h // 10
    x0, x1 = w // 10, w - w // 10
    # Reddish-pink cytoplasm base
    img[y0:y1, x0:x1] = np.array([185, 85, 110], dtype=np.uint8)
    # Blue collagen band in left half of tissue
    mid_x = (x0 + x1) // 2
    img[y0:y1, x0:mid_x] = np.array([45, 95, 195], dtype=np.uint8)
    # Add deterministic subtle texture so blur variance is high (passes sharpness QC)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    noise = (((yy * 7 + xx * 13) % 19) - 9).astype(np.int16)
    img[y0:y1, x0:x1] = np.clip(img[y0:y1, x0:x1].astype(np.int16) + noise[:, :, None], 0, 255).astype(np.uint8)
    return img


def _write_pyramidal_tiff(
    path: Path,
    base_rgb: np.ndarray,
    *,
    mpp_x: float | None = 0.5,
    mpp_y: float | None = 0.5,
    tile_size: int = 256,
    levels: int = 2,
    use_ome_xml: bool = False,
) -> Path:
    """Write a synthetic multi-level tiled pyramidal TIFF with TIFF resolution tags or OME-XML."""
    subres_imgs: list[np.ndarray] = []
    cur = base_rgb
    for _ in range(1, levels):
        nh = max(64, cur.shape[0] // 2)
        nw = max(64, cur.shape[1] // 2)
        cur = np.array(Image.fromarray(cur).resize((nw, nh), Image.Resampling.BILINEAR))
        subres_imgs.append(cur)

    resolution = None
    resolutionunit = None
    description = None
    if use_ome_xml and mpp_x is not None and mpp_y is not None:
        description = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<OME xmlns="http://www.openmicroscopy.org/Schemas/OME/2016-06">'
            '<Image ID="Image:0"><Pixels ID="Pixels:0" '
            f'PhysicalSizeX="{mpp_x}" PhysicalSizeXUnit="um" '
            f'PhysicalSizeY="{mpp_y}" PhysicalSizeYUnit="um" '
            f'SizeX="{base_rgb.shape[1]}" SizeY="{base_rgb.shape[0]}" SizeZ="1" SizeC="3" SizeT="1" '
            'DimensionOrder="XYCZT" Type="uint8"/></Image></OME>'
        )
    elif mpp_x is not None and mpp_y is not None:
        # ResolutionUnit=3 (CENTIMETER): px_per_cm = 10_000 / mpp
        resolution = (10_000.0 / float(mpp_x), 10_000.0 / float(mpp_y))
        resolutionunit = "CENTIMETER"

    with tifffile.TiffWriter(path, bigtiff=False) as tif:
        write_kwargs: dict[str, object] = dict(
            tile=(tile_size, tile_size),
            photometric="rgb",
            compression=None,
        )
        if resolution is not None:
            write_kwargs["resolution"] = resolution
            write_kwargs["resolutionunit"] = resolutionunit
        if description is not None:
            write_kwargs["description"] = description
        tif.write(base_rgb, **write_kwargs)
        for sub in subres_imgs:
            th = max(16, (min(tile_size, sub.shape[0]) // 16) * 16)
            tw = max(16, (min(tile_size, sub.shape[1]) // 16) * 16)
            tif.write(
                sub,
                subfiletype=1,
                tile=(th, tw),
                photometric="rgb",
                compression=None,
            )
    return path


# =============================================================================
# PART 1 — REGRESSION TESTS FOR ALL 11 CONFIRMED DEFECTS (BUG-01 .. BUG-11)
# =============================================================================


def test_bug01_export_outputs_when_measurements_none(tmp_path: Path) -> None:
    """BUG-01: export_analysis_outputs must not raise NameError(ValueProvenance) when measurements=None."""
    rgb = _make_synthetic_trichrome_rgb(128, 128)
    payload = {
        "run_id": "test_refused_bug01",
        "timestamp_utc": "2026-11-19T00:00:00+00:00",
        "software_version": "2.1.0-stage5a",
        "git_commit": "abcdef123456",
        "mode": ValidationMode.REFUSED.value,
        "ingestion": {
            "source_name": "refused_sample.png",
            "input_sha256": "a" * 64,
            "image_format": "PNG",
            "width": 128,
            "height": 128,
            "preview_width": 128,
            "preview_height": 128,
            "original_mode": "RGB",
            "mpp_source": "UNAVAILABLE",
        },
        "quality_control": {
            "stain_type": "H&E",
            "stain_compatibility_status": "UNSUPPORTED_STAIN",
            "native_mpp_x": None,
            "native_mpp_y": None,
            "mpp_x": None,
            "mpp_y": None,
            "analysed_level": 0,
            "calibration_status": "UNAVAILABLE",
            "image_quality_score": 45.0,
            "tissue_fraction": 0.5,
            "rgb_ood_status": "OOD",
        },
        "fibrosis": {"status": "NOT_RUN", "checkpoint_sha256": None, "threshold": 0.5},
        "measurements": None,
        "reliability": {
            "tier": ReliabilityTier.REFUSED.value,
            "rejection_recommended": True,
            "reasons": ["Unsupported stain"],
        },
    }
    exported = export_analysis_outputs(
        payload,
        raw_rgb=rgb,
        fibrosis_mask=None,
        collagen_mask=None,
        uncertainty_map=None,
        output_dir=tmp_path / "out_bug01",
    )
    assert Path(exported["csv"]).is_file()
    assert Path(exported["pdf"]).is_file()
    with Path(exported["csv"]).open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["fibrosis_provenance"] == ValueProvenance.UNAVAILABLE.value
    assert rows[0]["rejection_recommended"] == "True"


def test_bug02_tiled_scratch_mode_retains_pixel_fractions_and_blocks_mm2(tmp_path: Path) -> None:
    """BUG-02: Tiled WSI in SCRATCH_VISUALIZATION retains dimensionless pixel % while blocking mm²."""
    rgb = _make_synthetic_trichrome_rgb(512, 512)
    tif_path = _write_pyramidal_tiff(tmp_path / "uncal_wsi.tif", rgb, mpp_x=None, mpp_y=None, levels=2)

    res = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        allow_scratch_mode=True,
        wsi_processing_mode="tiled",
        wsi_level=0,
        wsi_tile_size=256,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res.mode == ValidationMode.SCRATCH_VISUALIZATION
    assert res.measurements is not None
    et = res.measurements.denominators["eligible_tissue"]
    assert et.available is True
    assert et.fibrosis_area_percent.value is not None
    assert et.fibrosis_area_percent.provenance == ValueProvenance.SCRATCH_UNCALIBRATED
    assert et.denominator_area_mm2 is None
    assert et.fibrosis_area_mm2 is None


def test_bug03_and_bug04_streaming_tiled_large_wsi_without_full_canvas_not_falsely_refused(tmp_path: Path) -> None:
    """BUG-03 & BUG-04: Streaming tiled branch uses O(1)-tile iteration and does not falsely REFUSE when full canvas is omitted."""
    # AST check: _run_wsi_tiled_branch must NOT wrap iter_wsi_tile_records in list(...)
    pipeline_src = (SRC_DIR / "application" / "pipeline.py").read_text(encoding="utf-8")
    assert "list(iter_wsi_tile_records(" not in pipeline_src

    rgb = _make_synthetic_trichrome_rgb(512, 512)
    tif_path = _write_pyramidal_tiff(tmp_path / "cal_wsi_stream.tif", rgb, mpp_x=0.5, mpp_y=0.5, levels=2)

    # Force max_canvas_pixels < 512*512 so full probability canvas is omitted
    res = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="tiled",
        wsi_level=0,
        wsi_tile_size=256,
        max_canvas_pixels=64 * 64,
        allow_wsi_level_rescaling=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res.fibrosis_prob_map is None
    assert res.payload["fibrosis"]["streaming_mode"] is True
    assert res.payload["fibrosis"]["full_canvas_built"] is False
    assert res.measurements is not None
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_mm2 is not None
    # Must NOT be falsely REFUSED due to omitted full probability canvas
    assert res.payload["reliability"]["tier"] != ReliabilityTier.REFUSED.value
    assert "No fibrosis probability map was generated" not in " ".join(res.payload["reliability"]["reasons"])


def test_bug05_no_duplicate_evaluate_quality_control_and_streaming_qc_parity(tmp_path: Path) -> None:
    """BUG-05: qc_engine.py defines evaluate_quality_control once; TiledQcAccumulator matches evaluate_tiled_quality_control."""
    qc_path = SRC_DIR / "quality_control" / "qc_engine.py"
    tree = ast.parse(qc_path.read_text(encoding="utf-8"))
    fn_names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert fn_names.count("evaluate_quality_control") == 1

    rgb = _make_synthetic_trichrome_rgb(512, 512)
    tif_path = _write_pyramidal_tiff(tmp_path / "qc_parity.tif", rgb, mpp_x=4.0, mpp_y=4.0, levels=2)
    meta = SampleMetadata(stain_type="Masson Trichrome")
    ing = ingest_image(tif_path, meta, wsi_level=0, load_preview=False)

    tile1 = rgb[:256, :256]
    tile2 = rgb[256:, 256:]
    acc = TiledQcAccumulator()
    acc.update(tile1)
    acc.update(tile2)
    q_stream = acc.finalize(ing, meta)
    q_list = evaluate_tiled_quality_control(ing, [tile1, tile2], meta)
    assert q_stream.image_quality_score == pytest.approx(q_list.image_quality_score, abs=1e-6)
    assert q_stream.tissue_fraction == pytest.approx(q_list.tissue_fraction, abs=1e-6)


def test_bug06_scn_and_bif_formats_registered() -> None:
    """BUG-06: .scn and .bif are present in config/quality_control.yaml and streamlit_app.py."""
    qc_cfg = yaml.safe_load((PROJECT_ROOT / "config" / "quality_control.yaml").read_text(encoding="utf-8"))
    exts = set(qc_cfg["quality_control"]["allowed_extensions"])
    assert ".scn" in exts
    assert ".bif" in exts
    app_src = (SRC_DIR / "application" / "streamlit_app.py").read_text(encoding="utf-8")
    assert '"scn"' in app_src or "'scn'" in app_src
    assert '"bif"' in app_src or "'bif'" in app_src


def test_bug07_medullary_tubules_excluded_from_eligible_cortex() -> None:
    """BUG-07: Medullary tubules/vessels must NOT be counted inside eligible_cortex."""
    # COMPARTMENT_CLASSES: 0=background, 1=cortex, 2=medulla, 3=glomeruli, 4=tubules, 5=blood_vessels
    # Left half (x=4..29): CORTEX with embedded TUBULE at [10:20, 10:20]
    # Gap (x=30..34): BACKGROUND
    # Right half (x=35..59): MEDULLA with embedded TUBULE at [10:20, 42:52] and VESSEL at [25:35, 42:52]
    cmap = np.zeros((64, 64), dtype=np.int32)
    cmap[4:60, 4:30] = 1  # cortex
    cmap[10:20, 10:20] = 4  # cortical tubule
    cmap[4:60, 35:60] = 2  # medulla
    cmap[10:20, 42:52] = 4  # medullary tubule
    cmap[25:35, 42:52] = 5  # medullary blood_vessel

    rgb = np.full((64, 64, 3), 120, dtype=np.uint8)
    res = segment_compartments(rgb, reference_compartment_mask=cmap)
    assert res.eligible_cortex_mask is not None
    assert COMPARTMENT_CLASSES[1] == "cortex"
    # Cortical tubule is included in eligible_cortex
    assert bool(res.eligible_cortex_mask[15, 15]) is True
    # Medullary tubule & medullary vessel MUST be excluded from eligible_cortex
    assert bool(res.eligible_cortex_mask[15, 47]) is False
    assert bool(res.eligible_cortex_mask[30, 47]) is False
    # Exact cortical area = 56 * 26 = 1456 pixels
    assert int(res.eligible_cortex_mask.sum()) == 56 * 26


def test_bug08_wsi_image_format_multipolygon_import(tmp_path: Path) -> None:
    """BUG-08: import_from_wsi_image_format cleanly imports 4D MULTIPOLYGON coordinates."""
    pkg = SlideAnnotationPackage(
        study_id="STUDY-5A",
        patient_id="PT-001",
        slide_id="SLD-001",
        image_id="IMG-001",
        stain="Masson Trichrome",
        native_mpp_x=0.5,
        native_mpp_y=0.5,
        slide_width_level0=2000,
        slide_height_level0=2000,
        annotations=[
            PathologistAnnotation(
                annotation_id="ann-mp-1",
                study_id="STUDY-5A",
                patient_id="PT-001",
                slide_id="SLD-001",
                image_id="IMG-001",
                annotator_id="PATH-A",
                annotation_timestamp="2026-11-19T00:00:00+00:00",
                stain="Masson Trichrome",
                native_mpp_x=0.5,
                native_mpp_y=0.5,
                selected_level=0,
                selected_level_mpp_x=0.5,
                selected_level_mpp_y=0.5,
                annotation_class=AnnotationClass.FIBROSIS_POSITIVE,
                geometry_type=AnnotationGeometryType.MULTIPOLYGON,
                coordinates=[
                    [[(10.0, 10.0), (50.0, 10.0), (50.0, 50.0), (10.0, 50.0), (10.0, 10.0)]],
                    [[(100.0, 100.0), (140.0, 100.0), (140.0, 140.0), (100.0, 140.0), (100.0, 100.0)]],
                ],
                coordinate_space=CoordinateSpace.LEVEL_0,
            )
        ],
    )
    out_file = export_to_wsi_image_format(pkg, tmp_path / "mp_ann.json")
    loaded = import_from_wsi_image_format(out_file)
    assert len(loaded.annotations) == 1
    ann = loaded.annotations[0]
    assert ann.geometry_type == AnnotationGeometryType.MULTIPOLYGON
    assert len(ann.coordinates) == 2
    assert ann.coordinates[1][0][0] == (100.0, 100.0)


def test_bug09_rasterize_tile_and_selected_level_coordinates() -> None:
    """BUG-09: rasterize_annotations_to_mask translates TILE and SELECTED_LEVEL coords to Level-0 first."""
    # Level-1 annotation (selected_level_mpp=1.0, native_mpp=0.5 -> ds=2.0)
    # tile_origin_xy=(200, 200) in Level-0 pixels; tile-local square [10..30, 10..30]
    # -> Level-0 = [200 + 20 .. 200 + 60] = [220..260, 220..260]
    ann_tile = PathologistAnnotation(
        annotation_id="tile-ann-1",
        study_id="S1",
        patient_id="P1",
        slide_id="SL1",
        image_id="IM1",
        annotator_id="A1",
        annotation_timestamp="2026-11-19T00:00:00+00:00",
        stain="Masson Trichrome",
        native_mpp_x=0.5,
        native_mpp_y=0.5,
        selected_level=1,
        selected_level_mpp_x=1.0,
        selected_level_mpp_y=1.0,
        annotation_class=AnnotationClass.FIBROSIS_POSITIVE,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[[(10.0, 10.0), (30.0, 10.0), (30.0, 30.0), (10.0, 30.0), (10.0, 10.0)]],
        coordinate_space=CoordinateSpace.TILE,
        tile_origin_xy=(200, 200),
    )
    # Also test SELECTED_LEVEL: [50..70, 50..70] at ds=2.0 -> Level-0 [100..140, 100..140]
    ann_lvl = PathologistAnnotation(
        annotation_id="lvl-ann-1",
        study_id="S1",
        patient_id="P1",
        slide_id="SL1",
        image_id="IM1",
        annotator_id="A1",
        annotation_timestamp="2026-11-19T00:00:00+00:00",
        stain="Masson Trichrome",
        native_mpp_x=0.5,
        native_mpp_y=0.5,
        selected_level=1,
        selected_level_mpp_x=1.0,
        selected_level_mpp_y=1.0,
        annotation_class=AnnotationClass.FIBROSIS_POSITIVE,
        geometry_type=AnnotationGeometryType.POLYGON,
        coordinates=[[(50.0, 50.0), (70.0, 50.0), (70.0, 70.0), (50.0, 70.0), (50.0, 50.0)]],
        coordinate_space=CoordinateSpace.SELECTED_LEVEL,
    )
    pkg = SlideAnnotationPackage(
        study_id="S1",
        patient_id="P1",
        slide_id="SL1",
        image_id="IM1",
        stain="Masson Trichrome",
        native_mpp_x=0.5,
        native_mpp_y=0.5,
        slide_width_level0=500,
        slide_height_level0=500,
        annotations=[ann_tile, ann_lvl],
    )
    mask = rasterize_annotations_to_mask(
        pkg,
        (500, 500),
        0.5,
        0.5,
        AnnotationClass.FIBROSIS_POSITIVE,
    )
    assert bool(mask[240, 240]) is True
    assert bool(mask[20, 20]) is False
    assert bool(mask[120, 120]) is True
    assert bool(mask[60, 60]) is False


def test_bug10_coordinates_get_type_hints_succeeds() -> None:
    """BUG-10: typing.get_type_hints(tile_to_slide_level0) must resolve Optional without NameError."""
    hints = typing.get_type_hints(tile_to_slide_level0)
    assert "tile_downsample_x" in hints
    assert "tile_downsample_y" in hints


def test_bug11_tie_aware_spearman_and_aligned_lin_ccc() -> None:
    """BUG-11: Spearman uses average ranks for ties; Lin's CCC matches measurement/engine.py (ddof=0)."""
    a = [0.10, 0.20, 0.20, 0.40]
    b = [0.10, 0.20, 0.30, 0.40]
    results = [
        ClassValidationResult(
            class_name="fibrosis",
            available=True,
            status="EVALUATED",
            patient_id=f"P{i}",
            slide_id=f"S{i}",
            dice=0.9,
            iou=0.82,
            precision=0.9,
            recall=0.9,
            reference_area_fraction=a[i],
            predicted_area_fraction=b[i],
        )
        for i in range(4)
    ]
    summary = summarize_cohort_validation(results, class_name="fibrosis")
    # Exact tie-adjusted Spearman for ranks [1, 2.5, 2.5, 4] vs [1, 2, 3, 4] is 3 / sqrt(10) = 0.948683298...
    assert summary.spearman_rho is not None
    assert summary.spearman_rho == pytest.approx(round(3.0 / math.sqrt(10.0), 4), abs=1e-4)

    x = np.array([10.0, 20.0, 30.0, 40.0], dtype=np.float64)
    y = np.array([12.0, 18.0, 33.0, 39.0], dtype=np.float64)
    ccc_cmp = compute_lin_ccc(x, y)
    eng_stats = compute_quantification_agreement(x, y)
    assert ccc_cmp is not None and eng_stats.lins_ccc is not None
    assert ccc_cmp == pytest.approx(eng_stats.lins_ccc, abs=1e-9)


# =============================================================================
# PART 2 — SECTION 5: ALL 10 CONTROLLED PHYSICAL CALIBRATION TESTS
# =============================================================================


def test_cal01_known_isotropic_pixel_spacing_independent_of_ai() -> None:
    """Cal-01: Known isotropic spacing (0.5 um/px) with deterministic mask area independent of AI."""
    h, w = 200, 200
    rgb = _make_synthetic_trichrome_rgb(h, w)
    comp = segment_compartments(rgb)
    eligible_tissue = np.ones((h, w), dtype=bool)
    # Exact known fibrosis mask: 100x100 = 10,000 pixels inside whole image
    fib_mask = np.zeros((h, w), dtype=bool)
    fib_mask[50:150, 50:150] = True
    meas = compute_quantitative_measurements(
        (h, w),
        eligible_tissue_mask=eligible_tissue,
        compartments=comp,
        fibrosis_mask=fib_mask,
        collagen_mask=None,
        mpp_x=0.5,
        mpp_y=0.5,
        calibration_verified=True,
        fibrosis_provenance=ValueProvenance.AI_ESTIMATE,
        collagen_provenance=ValueProvenance.UNAVAILABLE,
    )
    whole = meas.denominators["whole_image"]
    # 10,000 px * (0.5 * 0.5) um2/px = 2,500 um2 = 0.0025 mm2
    assert whole.fibrosis_positive_pixels == 10_000
    assert whole.fibrosis_area_um2 == pytest.approx(2_500.0, abs=1e-9)
    assert whole.fibrosis_area_mm2 == pytest.approx(0.0025, abs=1e-9)
    # Whole image: 40,000 px * 0.25 = 10,000 um2 = 0.01 mm2
    assert whole.denominator_area_um2 == pytest.approx(10_000.0, abs=1e-9)
    assert whole.denominator_area_mm2 == pytest.approx(0.01, abs=1e-9)


def test_cal02_known_anisotropic_pixel_spacing() -> None:
    """Cal-02: Known anisotropic spacing (mpp_x=0.5, mpp_y=1.25 -> pixel_area=0.625 um2)."""
    area_um2, area_mm2, unc_mm2 = compute_physical_area(8_000, 0.5, 1.25)
    assert area_um2 == pytest.approx(5_000.0, abs=1e-9)
    assert area_mm2 == pytest.approx(0.005, abs=1e-9)
    assert unc_mm2 is None

    agg = aggregate_tiled_measurements(
        whole_pixels=20_000,
        eligible_tissue_pixels=16_000,
        fibrosis_pixels_whole=8_000,
        fibrosis_pixels_tissue=8_000,
        collagen_pixels_whole=None,
        collagen_pixels_tissue=None,
        overlap_intersection_tissue_px=0,
        tile_mpp_x=0.5,
        tile_mpp_y=1.25,
        calibration_verified=True,
        fibrosis_provenance=ValueProvenance.AI_ESTIMATE,
        collagen_provenance=ValueProvenance.UNAVAILABLE,
    )
    assert agg.pixel_area_um2 == pytest.approx(0.625, abs=1e-9)
    assert agg.denominators["eligible_tissue"].fibrosis_area_um2 == pytest.approx(5_000.0, abs=1e-9)
    assert agg.denominators["eligible_tissue"].fibrosis_area_mm2 == pytest.approx(0.005, abs=1e-9)
    assert agg.denominators["eligible_tissue"].denominator_area_mm2 == pytest.approx(0.01, abs=1e-9)


def test_cal03_missing_mpp_blocks_physical_area_without_default_substitution(tmp_path: Path) -> None:
    """Cal-03: Missing MPP strictly marks physical areas UNAVAILABLE (None) without defaulting to 0.5 or 4.1."""
    img_path = tmp_path / "no_mpp.png"
    Image.fromarray(_make_synthetic_trichrome_rgb(160, 160)).save(img_path)

    res = run_analysis_pipeline(
        img_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        allow_scratch_mode=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res.qc.mpp_x is None
    assert res.qc.mpp_y is None
    assert res.qc.calibration_status == "UNAVAILABLE"
    assert res.measurements is not None
    assert res.measurements.calibration_verified is False
    assert res.measurements.denominators["eligible_tissue"].denominator_area_mm2 is None
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_mm2 is None
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_um2 is None
    # Dimensionless pixel fraction still reported with SCRATCH_UNCALIBRATED provenance
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_percent.value is not None
    assert res.measurements.denominators["eligible_tissue"].fibrosis_area_percent.provenance == ValueProvenance.SCRATCH_UNCALIBRATED


@pytest.mark.parametrize(
    "bad_x,bad_y",
    [
        (0.0, 0.5),
        (-0.5, 0.5),
        (float("nan"), 0.5),
        (float("inf"), 0.5),
        (1e-6, 0.5),    # below MIN_VALID_MPP_UM (1e-4)
        (2000.0, 0.5),  # above MAX_VALID_MPP_UM (1000.0)
    ],
)
def test_cal04_invalid_zero_negative_nan_mpp_rejected(bad_x: float, bad_y: float, tmp_path: Path) -> None:
    """Cal-04: Invalid / zero / negative / NaN / out-of-bounds MPP yields UNAVAILABLE + reason."""
    assert is_valid_mpp(bad_x) is False

    img_path = tmp_path / "bad_mpp.png"
    Image.fromarray(_make_synthetic_trichrome_rgb(128, 128)).save(img_path)
    ing = ingest_image(
        img_path,
        SampleMetadata(stain_type="Masson Trichrome", user_mpp_x=bad_x, user_mpp_y=bad_y),
    )
    assert ing.mpp_source == CalibrationSource.UNAVAILABLE.value
    assert ing.mpp_x is None
    assert ing.mpp_y is None
    assert ing.calibration_invalid_reason is not None


def test_cal05_ome_xml_physical_size_extraction_and_unit_conversion(tmp_path: Path) -> None:
    """Cal-05: OME-XML PhysicalSizeX/Y extracted correctly with unit conversion (um, mm, nm)."""
    xml_nm = (
        '<OME><Image><Pixels PhysicalSizeX="500" PhysicalSizeXUnit="nm" '
        'PhysicalSizeY="1000" PhysicalSizeYUnit="nm"/></Image></OME>'
    )
    mx, my, err = _parse_ome_xml_string(xml_nm)
    assert err is None
    assert mx == pytest.approx(0.5, abs=1e-9)
    assert my == pytest.approx(1.0, abs=1e-9)

    xml_mm = (
        '<OME><Image><Pixels PhysicalSizeX="0.00025" PhysicalSizeXUnit="mm" '
        'PhysicalSizeY="0.00025" PhysicalSizeYUnit="mm"/></Image></OME>'
    )
    mx2, my2, err2 = _parse_ome_xml_string(xml_mm)
    assert err2 is None
    assert mx2 == pytest.approx(0.25, abs=1e-9)
    assert my2 == pytest.approx(0.25, abs=1e-9)

    # Full ingestion from pyramidal OME-TIFF
    rgb = _make_synthetic_trichrome_rgb(256, 256)
    ome_path = _write_pyramidal_tiff(
        tmp_path / "sample.ome.tif",
        rgb,
        mpp_x=0.45,
        mpp_y=0.90,
        levels=1,
        use_ome_xml=True,
    )
    ex, ey, eerr = extract_ome_xml_mpp(ome_path)
    assert eerr is None
    assert ex == pytest.approx(0.45, abs=1e-6)
    assert ey == pytest.approx(0.90, abs=1e-6)

    ing = ingest_image(ome_path, SampleMetadata(stain_type="Masson Trichrome"))
    assert ing.native_mpp_x == pytest.approx(0.45, abs=1e-6)
    assert ing.native_mpp_y == pytest.approx(0.90, abs=1e-6)
    assert ing.mpp_source == CalibrationSource.HEADER_OME_XML.value


def test_cal06_stage_micrometer_external_calibration_and_uncertainty(tmp_path: Path) -> None:
    """Cal-06: Stage-micrometer calibration derives MPP and propagates relative area uncertainty."""
    sm = StageMicrometerCalibration(
        calibration_id="MICROMETER-2026-01",
        known_distance_x_um=100.0,
        measured_pixels_x=(200.0, 200.0, 200.0),  # 0.50 um/px
        known_distance_y_um=100.0,
        measured_pixels_y=(125.0, 125.0, 125.0),  # 0.80 um/px
        pixel_reading_tolerance_px=2.0,           # rel_read_x=0.01, rel_read_y=0.016
        known_distance_tolerance_rel=0.0,         # isolate pixel reading tolerance for exact check
        calibrated_at_utc="2026-11-19T09:00:00+00:00",
        objective_label="20x",
    )
    rec = calibrate_from_stage_micrometer(sm)
    assert rec.valid is True
    assert rec.mpp_x == pytest.approx(0.50, abs=1e-6)
    assert rec.mpp_y == pytest.approx(0.80, abs=1e-6)
    assert rec.calibration_source == CalibrationSource.STAGE_MICROMETER.value
    # Area uncertainty: sqrt(0.01^2 + 0.016^2) * A
    expected_rel = math.hypot(0.01, 0.016)
    assert rec.relative_area_uncertainty == pytest.approx(expected_rel, abs=1e-5)
    area_um2, area_mm2, unc_mm2 = compute_physical_area(
        10_000,
        rec.mpp_x,
        rec.mpp_y,
        relative_area_uncertainty=rec.relative_area_uncertainty,
    )
    assert area_um2 == pytest.approx(4_000.0, abs=1e-6)
    assert area_mm2 == pytest.approx(0.004, abs=1e-9)
    assert unc_mm2 == pytest.approx(0.004 * expected_rel, abs=1e-7)

    # End-to-end pipeline with stage micrometer (4x objective inside RENFAST strict range) on an uncalibrated PNG
    sm_e2e = StageMicrometerCalibration(
        calibration_id="MICROMETER-2026-01",
        known_distance_x_um=400.0,
        measured_pixels_x=(100.0, 100.0, 100.0),  # 4.00 um/px
        known_distance_y_um=320.0,
        measured_pixels_y=(100.0, 100.0, 100.0),  # 3.20 um/px
        pixel_reading_tolerance_px=1.0,
        calibrated_at_utc="2026-11-19T09:00:00+00:00",
        objective_label="4x",
    )
    png_path = tmp_path / "microscope_snap.png"
    Image.fromarray(_make_synthetic_trichrome_rgb(256, 256)).save(png_path)
    res = run_analysis_pipeline(
        png_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome", stage_micrometer=sm_e2e),
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res.measurements is not None
    assert res.measurements.calibration_verified is True
    assert res.measurements.calibration_source == CalibrationSource.STAGE_MICROMETER.value
    assert res.measurements.calibration_id == "MICROMETER-2026-01"
    et = res.measurements.denominators["eligible_tissue"]
    assert et.fibrosis_area_mm2 is not None and et.fibrosis_area_mm2 > 0
    assert et.fibrosis_area_uncertainty_mm2 is not None and et.fibrosis_area_uncertainty_mm2 > 0


def test_cal07_cross_pyramid_level_physical_area_invariance(tmp_path: Path) -> None:
    """Cal-07: Physical area (mm2) is invariant across WSI pyramid levels 0 and 1."""
    rgb = _make_synthetic_trichrome_rgb(512, 512)
    tif_path = _write_pyramidal_tiff(tmp_path / "pyramid_inv.tif", rgb, mpp_x=0.5, mpp_y=0.5, levels=2)

    res_l0 = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="tiled",
        wsi_level=0,
        wsi_tile_size=256,
        allow_wsi_level_rescaling=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    res_l1 = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="tiled",
        wsi_level=1,
        wsi_tile_size=256,
        allow_wsi_level_rescaling=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res_l0.measurements is not None and res_l1.measurements is not None
    # Level 0: 512x512 @ 0.5 um/px -> 0.065536 mm2
    # Level 1: 256x256 @ 1.0 um/px -> 0.065536 mm2
    w0 = res_l0.measurements.denominators["whole_image"]
    w1 = res_l1.measurements.denominators["whole_image"]
    assert w0.denominator_area_mm2 == pytest.approx(0.065536, abs=1e-6)
    assert w1.denominator_area_mm2 == pytest.approx(0.065536, abs=1e-6)
    assert w0.fibrosis_area_mm2 == pytest.approx(w1.fibrosis_area_mm2, rel=0.05)


def test_cal08_tile_boundaries_and_partial_edge_tiles(tmp_path: Path) -> None:
    """Cal-08: Non-multiple dimensions (600x530, tile_size=256) preserve exact pixel count with zero overlap/loss."""
    h, w = 530, 600
    rgb = _make_synthetic_trichrome_rgb(h, w)
    tif_path = _write_pyramidal_tiff(tmp_path / "partial_edges.tif", rgb, mpp_x=0.5, mpp_y=0.5, levels=2)

    res = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="tiled",
        wsi_level=0,
        wsi_tile_size=256,
        allow_wsi_level_rescaling=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    assert res.measurements is not None
    whole = res.measurements.denominators["whole_image"]
    assert whole.denominator_pixels == h * w
    expected_mm2 = (h * w * 0.5 * 0.5) / 1_000_000.0
    assert whole.denominator_area_mm2 == pytest.approx(expected_mm2, abs=1e-9)
    # 3 cols (256, 256, 88) x 3 rows (256, 256, 18) = 9 tiles
    assert res.payload["fibrosis"]["tile_count"] == 9


def test_cal09_preview_vs_streaming_tiled_measurement_agreement(tmp_path: Path) -> None:
    """Cal-09: Preview mode and streaming tiled mode produce consistent physical areas and fractions."""
    rgb = _make_synthetic_trichrome_rgb(512, 512)
    tif_path = _write_pyramidal_tiff(tmp_path / "parity_wsi.tif", rgb, mpp_x=0.5, mpp_y=0.5, levels=2)
    model = _ConstantFibrosisModel()

    res_prev = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="preview",
        wsi_level=0,
        allow_wsi_level_rescaling=True,
        fibrosis_model=model,
    )
    res_tiled = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(stain_type="Masson Trichrome"),
        wsi_processing_mode="tiled",
        wsi_level=0,
        wsi_tile_size=256,
        allow_wsi_level_rescaling=True,
        fibrosis_model=model,
    )
    assert res_prev.measurements is not None and res_tiled.measurements is not None
    wp = res_prev.measurements.denominators["whole_image"]
    wt = res_tiled.measurements.denominators["whole_image"]
    assert wp.denominator_pixels == wt.denominator_pixels
    assert wp.denominator_area_mm2 == pytest.approx(wt.denominator_area_mm2, abs=1e-9)
    ep = res_prev.measurements.denominators["eligible_tissue"]
    et = res_tiled.measurements.denominators["eligible_tissue"]
    assert ep.denominator_area_mm2 == pytest.approx(et.denominator_area_mm2, rel=0.05)


def test_cal10_exact_unit_conversion_pixels_um2_mm2() -> None:
    """Cal-10: Exact formula um2 = pixels * mpp_x * mpp_y and mm2 = um2 / 1_000_000."""
    for px, mx, my in [
        (1, 1.0, 1.0),
        (1_000_000, 1.0, 1.0),
        (250_000, 0.25, 0.50),
        (123_456, 0.465, 0.465),
    ]:
        um2, mm2, _ = compute_physical_area(px, mx, my)
        assert um2 == pytest.approx(px * mx * my, abs=1e-12)
        assert mm2 == pytest.approx((px * mx * my) / 1_000_000.0, abs=1e-15)


# =============================================================================
# PART 3 — SECTION 6: MEASUREMENT PROVENANCE & EXPORT COMPLETENESS
# =============================================================================


def test_section6_full_provenance_in_json_csv_pdf(tmp_path: Path) -> None:
    """Verify all Section 6 provenance metadata fields are recorded in JSON, CSV, and PDF."""
    rgb = _make_synthetic_trichrome_rgb(256, 256)
    tif_path = _write_pyramidal_tiff(tmp_path / "prov_slide.ome.tif", rgb, mpp_x=4.0, mpp_y=4.0, levels=1, use_ome_xml=True)
    res = run_analysis_pipeline(
        tif_path,
        metadata=SampleMetadata(
            stain_type="Masson Trichrome",
            specimen_id="SLIDE-PROV-001",
            calibration_id="OME-CAL-01",
            calibrated_at_utc="2026-11-19T10:00:00+00:00",
        ),
        allow_wsi_level_rescaling=True,
        fibrosis_model=_ConstantFibrosisModel(),
    )
    p = res.payload
    assert p["software_version"]
    assert "git_commit" in p
    assert "preprocessing_config" in p
    assert p["ingestion"]["input_sha256"]
    assert p["measurements"]["calibration_source"] == CalibrationSource.HEADER_OME_XML.value
    assert p["measurements"]["mpp_x"] == pytest.approx(4.0, abs=1e-6)
    assert p["measurements"]["mpp_y"] == pytest.approx(4.0, abs=1e-6)
    assert p["reliability"]["tier"] in {t.value for t in ReliabilityTier}

    exported = export_analysis_outputs(
        p,
        raw_rgb=res.rgb_preview,
        fibrosis_mask=res.fibrosis_mask,
        collagen_mask=res.collagen_mask,
        uncertainty_map=res.uncertainty_heatmap,
        output_dir=tmp_path / "prov_exports",
    )
    with Path(exported["csv"]).open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4
    et_row = next(r for r in rows if r["denominator"] == "eligible_tissue")
    assert float(et_row["fibrosis_area_um2"]) > 0
    assert float(et_row["fibrosis_area_mm2"]) > 0
    assert et_row["calibration_source"] == CalibrationSource.HEADER_OME_XML.value
    assert Path(exported["pdf"]).stat().st_size > 1000
