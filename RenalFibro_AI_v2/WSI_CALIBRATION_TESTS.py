"""Stage 3A WSI Calibration, Resolution Hierarchy & Cross-Pyramid Regression Tests.

Tests ONLY synthetic multi-level OpenSlide-compatible pyramidal TIFFs with known dimensions,
isotropic and anisotropic MPP, and deterministic geometry. Does not touch any KPMP/RENFAST files
whose reuse permissions remain unresolved.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import tifffile

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from application import pipeline as pipeline_module  # noqa: E402
from application.pipeline import run_analysis_pipeline  # noqa: E402
from fibrosis_segmentation.baseline_loader import (  # noqa: E402
    load_verified_baseline_unet,
    predict_probability_map,
)
from ingestion.loader import (  # noqa: E402
    SampleMetadata,
    ingest_image,
    iter_wsi_tile_records,
)
from preprocessing.tiling import verify_no_double_rescaling  # noqa: E402
from provenance import ValidationMode  # noqa: E402
from quality_control.qc_engine import evaluate_quality_control  # noqa: E402


def _make_synthetic_biopsy_level0(size: int = 2048) -> np.ndarray:
    """Create a 2048x2048 synthetic trichrome core on white glass with deterministic collagen bands."""
    img = np.full((size, size, 3), 252, dtype=np.uint8)
    # Central tissue square [256:1792, 256:1792] -> 1536 x 1536 px (56.25% of FOV)
    m = size // 8  # 256
    c1 = size - m  # 1792
    img[m:c1, m:c1] = [212, 118, 142]
    # Add prominent blue Aniline-Blue collagen stripes spanning known rectangles
    bw = size // 16  # 128 px
    img[int(size * 0.28) : int(size * 0.28) + bw, m + 32 : c1 - 32] = [42, 108, 212]
    img[int(size * 0.56) : int(size * 0.56) + bw, m + 32 : c1 - 32] = [38, 102, 206]
    img[m + 32 : c1 - 32, int(size * 0.45) : int(size * 0.45) + bw] = [44, 112, 216]
    return img


def _patch_pipeline_qc_as_in_distribution(monkeypatch: pytest.MonkeyPatch) -> None:
    def mark_in_distribution(report):
        return replace(
            report,
            image_quality_score=max(report.image_quality_score, 70.0),
            tissue_suitability="SUITABLE",
            rgb_ood_status="IN_RANGE",
            rgb_ood_z_scores={},
        )

    for name in ("evaluate_quality_control",):
        original = getattr(pipeline_module, name)

        def evaluate(*args, _original=original, **kwargs):
            return mark_in_distribution(_original(*args, **kwargs))

        monkeypatch.setattr(pipeline_module, name, evaluate)

    original_finalize = pipeline_module.TiledQcAccumulator.finalize

    def finalize(self, *args, **kwargs):
        return mark_in_distribution(original_finalize(self, *args, **kwargs))

    monkeypatch.setattr(pipeline_module.TiledQcAccumulator, "finalize", finalize)

def _write_lossless_pyramid(
    path: Path,
    base_img: np.ndarray,
    *,
    mpp_x: float,
    mpp_y: float,
    downsamples: tuple[int, ...] = (1, 4, 8),
) -> Path:
    res_x = 10_000.0 / float(mpp_x)  # px per cm
    res_y = 10_000.0 / float(mpp_y)
    with tifffile.TiffWriter(path, bigtiff=False) as tw:
        for idx, ds in enumerate(downsamples):
            if ds == 1:
                tw.write(
                    base_img,
                    tile=(256, 256),
                    compression=None,
                    resolution=(res_x, res_y),
                    resolutionunit="CENTIMETER",
                )
            else:
                # Block-averaged downsampling for anti-aliased multi-scale representation
                h, w, c = base_img.shape
                sub = (
                    base_img.reshape(h // ds, ds, w // ds, ds, c)
                    .mean(axis=(1, 3))
                    .round()
                    .astype(np.uint8)
                )
                tw.write(sub, subfiletype=1, tile=(256, 256), compression=None)
    return path


@pytest.fixture
def synthetic_iso_wsi_path(tmp_path: Path) -> Path:
    """Isotropic 3-level pyramid: L0=2048(0.55), L1=512(2.20), L2=256(4.40 um/px)."""
    img = _make_synthetic_biopsy_level0(2048)
    return _write_lossless_pyramid(tmp_path / "syn_iso_wsi.tif", img, mpp_x=0.55, mpp_y=0.55)


@pytest.fixture
def synthetic_aniso_wsi_path(tmp_path: Path) -> Path:
    """Anisotropic 3-level pyramid: L0=2048(0.55 x 1.10), L1=512(2.20 x 4.40), L2=256(4.40 x 8.80)."""
    img = _make_synthetic_biopsy_level0(2048)
    return _write_lossless_pyramid(tmp_path / "syn_aniso_wsi.tif", img, mpp_x=0.55, mpp_y=1.10)


def test_wsi_resolution_metadata_hierarchy_and_no_double_rescale(synthetic_iso_wsi_path: Path) -> None:
    meta = SampleMetadata(specimen_id="WSI_ISO_META", stain_type="massons_trichrome")

    # Auto-selects Level 2 (ds=8, 4.40 um/px) nearest target_mpp=4.1
    ing = ingest_image(synthetic_iso_wsi_path, metadata=meta)
    assert ing.is_wsi
    assert ing.width == 2048 and ing.height == 2048
    assert ing.preview_width == 256 and ing.preview_height == 256
    assert ing.selected_level == 2
    assert ing.level_downsample == pytest.approx(8.0)
    assert ing.level_downsample_x == pytest.approx(8.0)
    assert ing.level_downsample_y == pytest.approx(8.0)
    assert ing.native_mpp_x == pytest.approx(0.55, rel=1e-3)
    assert ing.native_mpp_y == pytest.approx(0.55, rel=1e-3)
    # CRITICAL INVARIANT: IngestedImage.mpp_x/y equals preview_mpp (4.40), NEVER level-0 native (0.55)
    assert ing.preview_mpp_x == pytest.approx(4.40, rel=1e-3)
    assert ing.mpp_x == pytest.approx(4.40, rel=1e-3)
    assert ing.mpp_y == pytest.approx(4.40, rel=1e-3)

    # Guard must reject a corrupt native/array mismatch if ever constructed
    with pytest.raises(ValueError, match="Double-rescale / MPP mismatch guard triggered"):
        verify_no_double_rescaling(
            0.55,
            0.55,
            native_mpp_x=0.55,
            native_mpp_y=0.55,
            level_downsample_x=8.0,
            level_downsample_y=8.0,
        )

    qc = evaluate_quality_control(ing, meta, allow_scratch_mode=False)
    assert qc.calibration_status == "VERIFIED"
    assert qc.scale_factor_x == pytest.approx(4.40 / 4.1, abs=1e-3)
    assert qc.mpp_scope == "preview_array"
    assert qc.native_mpp_x == pytest.approx(0.55, rel=1e-3)

    # Verify exact skip when array MPP matches target_mpp=4.1 AND single rescale when 4.40 != 4.1
    model, _, thresh, _ = load_verified_baseline_unet()
    pred_exact = predict_probability_map(
        ing.rgb_preview,
        model=model,
        source_mpp_x=4.1,
        source_mpp_y=4.1,
        target_mpp=4.1,
        threshold=thresh,
    )
    assert not pred_exact.did_rescale
    assert pred_exact.probability_map_target_mpp.shape == (256, 256)

    pred_l2 = predict_probability_map(
        ing.rgb_preview,
        model=model,
        source_mpp_x=qc.mpp_x,
        source_mpp_y=qc.mpp_y,
        target_mpp=4.1,
        threshold=thresh,
    )
    assert pred_l2.did_rescale
    assert pred_l2.probability_map_target_mpp.shape == (275, 275)  # round(256 * 4.40 / 4.1)

    # Explicit Level 1 (ds=4, 512x512, 2.20 um/px) -> single 0.5366x rescale (512 -> 275), NOT double-rescaled!
    ing_l1 = ingest_image(synthetic_iso_wsi_path, metadata=meta, wsi_level=1)
    assert ing_l1.mpp_x == pytest.approx(2.20, rel=1e-3)
    qc_l1 = evaluate_quality_control(ing_l1, meta, allow_scratch_mode=False)
    assert qc_l1.scale_factor_x == pytest.approx(2.20 / 4.1, abs=1e-3)
    pred_l1 = predict_probability_map(
        ing_l1.rgb_preview,
        model=model,
        source_mpp_x=qc_l1.mpp_x,
        source_mpp_y=qc_l1.mpp_y,
        target_mpp=4.1,
        threshold=thresh,
    )
    assert pred_l1.did_rescale
    assert pred_l1.probability_map_target_mpp.shape == (275, 275)


def test_wsi_strict_mode_refuses_level0_without_rescaling_flag(synthetic_iso_wsi_path: Path) -> None:
    meta = SampleMetadata(specimen_id="WSI_L0_REFUSE", stain_type="massons_trichrome")
    res = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=0,
        allow_scratch_mode=False,
        allow_wsi_level_rescaling=False,
    )
    assert res.mode == ValidationMode.REFUSED
    assert res.qc.calibration_status == "OUT_OF_SCALE_RANGE"
    assert res.qc.scale_factor_x == pytest.approx(0.55 / 4.1, abs=1e-3)
    assert res.measurements is None


def test_wsi_tiled_coordinate_mapping_and_tile_mpp(synthetic_iso_wsi_path: Path) -> None:
    # Level 0 (2048x2048, ds=1) with 512x512 tiles => 4x4 = 16 tiles
    tiles_l0 = list(iter_wsi_tile_records(synthetic_iso_wsi_path, tile_size=512, wsi_level=0))
    assert len(tiles_l0) == 16
    assert all(t.selected_level == 0 and t.tile_w == 512 and t.tile_h == 512 for t in tiles_l0)
    assert all(t.tile_mpp_x == pytest.approx(0.55, rel=1e-3) for t in tiles_l0)
    assert tiles_l0[5].level_x == 512 and tiles_l0[5].level_y == 512
    assert tiles_l0[5].level0_x == 512 and tiles_l0[5].level0_y == 512

    # Level 1 (512x512, ds=4) with 256x256 tiles => 2x2 = 4 tiles mapping back to level0 steps of 1024 px
    tiles_l1 = list(iter_wsi_tile_records(synthetic_iso_wsi_path, tile_size=256, wsi_level=1))
    assert len(tiles_l1) == 4
    assert tiles_l1[3].level_x == 256 and tiles_l1[3].level_y == 256
    assert tiles_l1[3].level0_x == 1024 and tiles_l1[3].level0_y == 1024
    assert tiles_l1[3].tile_mpp_x == pytest.approx(2.20, rel=1e-3)


def test_wsi_preview_vs_tiled_processing_separately(
    synthetic_iso_wsi_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_pipeline_qc_as_in_distribution(monkeypatch)
    meta = SampleMetadata(specimen_id="WSI_PREV_VS_TILE", stain_type="massons_trichrome")

    res_prev = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=1,
    )
    res_tile = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="tiled",
        wsi_level=1,
        wsi_tile_size=256,  # 4 explicit tiles over 512x512 Level 1
    )

    assert res_prev.payload["resolution_metadata"]["processing_mode"] == "preview"
    assert res_tile.payload["resolution_metadata"]["processing_mode"] == "tiled"
    assert len(res_tile.payload["resolution_metadata"]["tile_manifest"]) == 4

    assert res_prev.measurements is not None and res_tile.measurements is not None
    # True physical whole_image area = (2048 * 0.55 / 1000)^2 = 1.26877696 mm^2
    assert res_prev.measurements.denominators["whole_image"].denominator_area_mm2 == pytest.approx(1.26878, rel=1e-2)
    assert res_tile.measurements.denominators["whole_image"].denominator_area_mm2 == pytest.approx(1.26878, rel=1e-2)

    prev_tis = res_prev.measurements.denominators["eligible_tissue"].denominator_area_mm2
    tile_tis = res_tile.measurements.denominators["eligible_tissue"].denominator_area_mm2
    assert prev_tis is not None and tile_tis is not None
    assert abs(prev_tis - tile_tis) / prev_tis < 0.01

    prev_fib = res_prev.measurements.denominators["eligible_tissue"].fibrosis_area_percent.value
    tile_fib = res_tile.measurements.denominators["eligible_tissue"].fibrosis_area_percent.value
    assert prev_fib is not None and tile_fib is not None
    assert abs(prev_fib - tile_fib) < 6.0


def test_wsi_anisotropic_pyramid_calibration_and_out_of_range_gate(
    synthetic_aniso_wsi_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_pipeline_qc_as_in_distribution(monkeypatch)
    meta = SampleMetadata(specimen_id="WSI_ANISO", stain_type="massons_trichrome")

    # Level 1 (ds=4, 512x512) has (2.20, 4.40) um/px -> scale_x=0.5366, scale_y=1.0732 -> valid ANISOTROPIC_VERIFIED!
    res_l1 = run_analysis_pipeline(
        synthetic_aniso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=1,
    )
    assert res_l1.qc.calibration_status == "ANISOTROPIC_VERIFIED"
    assert res_l1.qc.scale_factor_x == pytest.approx(2.20 / 4.1, abs=1e-3)
    assert res_l1.qc.scale_factor_y == pytest.approx(4.40 / 4.1, abs=1e-3)
    assert res_l1.measurements is not None
    # Rectangular FOV: 1.1264 mm (X) * 2.2528 mm (Y) = 2.53755 mm^2
    whole_mm2 = res_l1.measurements.denominators["whole_image"].denominator_area_mm2
    assert whole_mm2 == pytest.approx(2.53755, rel=1e-2)

    # Level 2 (ds=8, 256x256) has (4.40, 8.80) um/px -> scale_y=2.1463 > 1.5 -> strict refusal without override!
    res_l2_strict = run_analysis_pipeline(
        synthetic_aniso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=2,
        allow_wsi_level_rescaling=False,
    )
    assert res_l2_strict.mode == ValidationMode.REFUSED
    assert res_l2_strict.qc.calibration_status == "OUT_OF_SCALE_RANGE"

    # Explicit multi-level rescaling permitted -> matches 2.53755 mm^2 physical FOV cleanly
    res_l2_rescaled = run_analysis_pipeline(
        synthetic_aniso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=2,
        allow_wsi_level_rescaling=True,
    )
    assert res_l2_rescaled.measurements is not None
    assert res_l2_rescaled.measurements.denominators["whole_image"].denominator_area_mm2 == pytest.approx(
        whole_mm2, rel=1e-2
    )


def test_cross_pyramid_level_physical_area_consistency(
    synthetic_iso_wsi_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify Level 0 (2048), Level 1 (512), and Level 2 (256) agree closely on physical mm^2 & %."""
    _patch_pipeline_qc_as_in_distribution(monkeypatch)
    meta = SampleMetadata(specimen_id="WSI_CROSS_LVL", stain_type="massons_trichrome")

    # Level 0 tiled (using auto-scaled full-FOV tile size + explicit rescaling allowed)
    res_l0 = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="tiled",
        wsi_level=0,
        allow_wsi_level_rescaling=True,
    )
    # Level 1 preview & tiled
    res_l1 = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=1,
    )
    # Level 2 preview
    res_l2 = run_analysis_pipeline(
        synthetic_iso_wsi_path,
        metadata=meta,
        wsi_processing_mode="preview",
        wsi_level=2,
    )

    for r in (res_l0, res_l1, res_l2):
        assert r.measurements is not None
        assert not r.measurements.denominators["eligible_cortex"].available
        assert not r.measurements.denominators["eligible_interstitium"].available

    # Known physical whole area: (2048 * 0.55)^2 / 1e6 = 1.26877696 mm^2
    # Known physical tissue core: (1536 * 0.55)^2 / 1e6 = 0.71368704 mm^2
    expected_whole = 1.26877696
    expected_tissue = 0.71368704

    whole_areas = [r.measurements.denominators["whole_image"].denominator_area_mm2 for r in (res_l0, res_l1, res_l2)]
    tissue_areas = [r.measurements.denominators["eligible_tissue"].denominator_area_mm2 for r in (res_l0, res_l1, res_l2)]
    fib_pcts = [r.measurements.denominators["eligible_tissue"].fibrosis_area_percent.value for r in (res_l0, res_l1, res_l2)]
    fib_areas = [r.measurements.denominators["eligible_tissue"].fibrosis_area_mm2 for r in (res_l0, res_l1, res_l2)]
    col_areas = [r.measurements.denominators["eligible_tissue"].collagen_area_mm2 for r in (res_l0, res_l1, res_l2)]

    for wa, ta in zip(whole_areas, tissue_areas):
        assert wa == pytest.approx(expected_whole, rel=0.005)
        assert ta == pytest.approx(expected_tissue, rel=0.02)

    assert max(fib_pcts) - min(fib_pcts) <= 3.5
    assert (max(fib_areas) - min(fib_areas)) / expected_tissue <= 0.035
    assert (max(col_areas) - min(col_areas)) / expected_tissue <= 0.025


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
