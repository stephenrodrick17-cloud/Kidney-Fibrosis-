"""
RenalFibro-AI V4 - Stage 2.2B WSI Engine Comprehensive Test Suite
Verification of all Phase 8 invariants: coverage, reconstruction fidelity,
overlap weights, coordinates, manifests, edge tiles, streaming, and adapter compatibility.
"""

import os
import sys
import tempfile
import numpy as np
import pytest

# Ensure source directories are in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(BASE_DIR, "src")
V3_SRC_DIR = os.path.abspath(os.path.join(BASE_DIR, "../src"))
for p in [SRC_DIR, V3_SRC_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from wsi.metadata import WSIMetadata, WSIMetadataInspector, WSILevelInfo
from wsi.coordinates import WSICoordinateSystem
from wsi.extractor import TileExtractor, TileExtractorConfig
from wsi.manifest import TileManifest, TILE_MANIFEST_JSON_SCHEMA
from wsi.reconstruction import BlendingWindow, WSIPredictionReconstructor
from wsi.storage import MemmapCanvasManager
from wsi.streaming import FrozenBaselineWSIAdapter, WSIStreamingPipeline
from wsi.synthetic import SyntheticWSIGenerator


class TestStage2_2B_WSIEngine:
    """Test suite for WSI multi-scale infrastructure."""

    def test_coordinate_round_trip(self):
        """Test 1: Bidirectional coordinate transformations and physical conversions."""
        meta = WSIMetadata(
            slide_id="COORD_TEST",
            source_path="test.svs",
            file_format="SVS",
            file_size_bytes=1024,
            sha256_checksum="DUMMY_CHECKSUM",
            level0_dimensions=(4096, 2048),
            level_count=3,
            level_dimensions=((4096, 2048), (2048, 1024), (1024, 512)),
            level_downsamples=(1.0, 2.0, 4.0),
            levels=(
                WSILevelInfo(0, (4096, 2048), 1.0, 0.25, 0.25),
                WSILevelInfo(1, (2048, 1024), 2.0, 0.50, 0.50),
                WSILevelInfo(2, (1024, 512), 4.0, 1.00, 1.00),
            ),
            native_mpp_x=0.25,
            native_mpp_y=0.25,
            is_anisotropic=False,
            objective_magnification=40.0,
            vendor="TestVendor",
            color_mode="RGB",
            tile_width=512,
            tile_height=512,
            is_valid=True,
            calibration_status="VERIFIED",
            notes="Coordinate test",
            vendor_properties={}
        )
        coord = WSICoordinateSystem(meta)

        # Level 0 to Level 1
        x_l0, y_l0 = 1000, 500
        x_l1, y_l1 = coord.level0_to_level((x_l0, y_l0), target_level=1)
        assert x_l1 == 500.0 and y_l1 == 250.0

        # Level 1 to Level 0
        x_rt, y_rt = coord.level_to_level0((x_l1, y_l1), from_level=1)
        assert x_rt == 1000.0 and y_rt == 500.0

        # Physical microns
        ux, uy = coord.pixel_to_microns((x_l0, y_l0), level=0)
        assert ux == 250.0 and uy == 125.0

        px, py = coord.microns_to_pixel((ux, uy), level=0)
        assert px == 1000.0 and py == 500.0

    def test_full_geometric_coverage(self):
        """Test 2: Complete geometric coverage with zero uncovered pixels."""
        # Non-multiple dimensions to stress boundary tiling
        width, height = 2100, 1500
        rgb, gt, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="checkerboard", tile_size=512
        )

        cfg = TileExtractorConfig(tile_size=512, stride=448, overlap=64)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)
        pipeline = WSIStreamingPipeline(extractor, batch_size=1)

        # Identity inference fn returning constant 1.0
        results = pipeline.run_streaming_inference(lambda img: np.ones((512, 512), dtype=np.float32))

        assert results["unvisited_pixels"] == 0
        assert results["unvisited_ratio"] == 0.0

        cov_map = pipeline.reconstructor.get_coverage_map()
        assert cov_map.shape == (height, width)
        assert np.all(cov_map == 1)

    def test_reconstruction_fidelity_checkerboard(self):
        """Test 3: Continuous prediction reconstruction fidelity with cosine blending."""
        width, height = 1200, 800
        rgb, gt_prob, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="gradient", tile_size=256
        )

        cfg = TileExtractorConfig(tile_size=256, stride=224, overlap=32)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)

        reconstructor = WSIPredictionReconstructor(
            canvas_shape=(height, width),
            blend_mode="cosine",
            tile_size=256
        )

        # Provide exact ground truth patches
        for tile in extractor.stream_tiles(include_image=False):
            # Extract matching GT patch
            x = tile.x_level
            y = tile.y_level
            w = tile.width_level
            h = tile.height_level
            gt_patch = np.zeros((256, 256), dtype=np.float32)
            gt_patch[:h, :w] = gt_prob[y:y+h, x:x+w]
            reconstructor.add_tile_prediction(tile.to_dict(), gt_patch)

        reconstructed_prob = reconstructor.finalize_probabilities()
        assert reconstructed_prob.shape == (height, width)

        # MAE between ground truth and reconstructed probability
        mae = float(np.mean(np.abs(reconstructed_prob - gt_prob)))
        assert mae < 1e-4, f"Reconstruction fidelity failed, MAE = {mae}"

    def test_overlap_weights_non_zero(self):
        """Test 4: Overlap weights must be strictly positive everywhere on the canvas."""
        width, height = 1025, 1025  # Odd dimension just over tile_size
        rgb, gt, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="solid", tile_size=512
        )

        cfg = TileExtractorConfig(tile_size=512, stride=400, overlap=112)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)

        recon = WSIPredictionReconstructor(
            canvas_shape=(height, width),
            blend_mode="hann",
            tile_size=512
        )

        for tile in extractor.stream_tiles(include_image=False):
            recon.add_tile_prediction(tile.to_dict(), np.ones((512, 512), dtype=np.float32))

        assert np.all(recon.weight_accumulator > 0.0), "Found zero-weight pixels in canvas"

    def test_edge_padding_and_truncation(self):
        """Test 5: Partial edge tiles must be correctly padded and truncated without boundary distortion."""
        width, height = 700, 500
        rgb, gt, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="checkerboard", tile_size=512
        )

        cfg = TileExtractorConfig(tile_size=512, stride=400, overlap=112)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)

        padded_tiles = [t for t in extractor.grid if t["is_padded"]]
        assert len(padded_tiles) > 0, "Expected boundary edge tiles to be flagged as padded"

        # Check an edge tile
        last_tile_info = extractor.grid[-1]
        tile = extractor.extract_tile(last_tile_info, include_image=True)
        assert tile.image.shape == (512, 512, 3)
        assert tile.pad_bottom > 0 or tile.pad_right > 0

    def test_tile_manifest_export_and_schema(self):
        """Test 6: Tile manifest generation, JSON serialization, and schema compliance."""
        width, height = 1000, 1000
        rgb, gt, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="solid", tile_size=512
        )

        cfg = TileExtractorConfig(tile_size=512, stride=450, overlap=62)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)
        manifest = TileManifest.from_extractor(extractor)

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "manifest.json")
            csv_path = os.path.join(tmpdir, "manifest.csv")

            manifest.save_json(json_path)
            manifest.save_csv(csv_path)

            assert os.path.exists(json_path)
            assert os.path.exists(csv_path)

            # Reload and verify
            loaded = TileManifest.load_json(json_path)
            assert loaded.total_tiles == manifest.total_tiles
            assert loaded.slide_id == manifest.slide_id
            assert len(loaded.tiles) == manifest.total_tiles

    def test_streaming_memory_bounded(self):
        """Test 7: Lazy streaming maintains bounded peak memory."""
        width, height = 3000, 2000
        rgb, gt, meta = SyntheticWSIGenerator.create_synthetic_slide(
            width=width, height=height, pattern="grid", tile_size=512
        )

        cfg = TileExtractorConfig(tile_size=512, stride=448, overlap=64)
        extractor = TileExtractor(rgb, metadata=meta, config=cfg)
        pipeline = WSIStreamingPipeline(extractor, batch_size=1)

        result = pipeline.run_streaming_inference(lambda img: np.ones((512, 512), dtype=np.float32) * 0.5)
        assert result["processed_tiles"] == result["total_tiles"]
        # Peak memory for a 3000x2000 canvas in float32 should be modest (< 300 MB)
        assert result["peak_memory_mb"] < 300.0

    def test_memmap_canvas_manager(self):
        """Test 8: Out-of-core memory-mapped canvas creation, read, write, flush, cleanup."""
        shape = (1000, 1000)
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = MemmapCanvasManager(shape=shape, dtype=np.float32, storage_dir=tmpdir)
            view = manager.get_view()
            view[10:50, 10:50] = 0.85
            manager.flush()

            assert np.allclose(view[10:50, 10:50], 0.85)
            file_path = manager.file_path
            assert os.path.exists(file_path)

            del view
            manager.cleanup()
            assert not os.path.exists(file_path)

    def test_frozen_baseline_adapter_smoke(self):
        """Test 9: Frozen baseline U-Net adapter loads without error and executes tile inference."""
        ckpt_candidates = [
            r"D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt",
            os.path.abspath(os.path.join(BASE_DIR, "../checkpoints/checkpoint_best.pt"))
        ]
        ckpt_path = None
        for c in ckpt_candidates:
            if os.path.exists(c):
                ckpt_path = c
                break

        if ckpt_path is None:
            pytest.skip("Baseline checkpoint not found")

        adapter = FrozenBaselineWSIAdapter(ckpt_path, device="cpu")

        # Verify weights are strictly frozen
        for p in adapter.model.parameters():
            assert not p.requires_grad, "Frozen baseline adapter parameter requires_grad must be False"

        # Run inference on dummy tile
        dummy_tile = np.full((1024, 1024, 3), 200, dtype=np.uint8)
        prob = adapter.predict_tile(dummy_tile)
        assert prob.shape == (1024, 1024)
        assert prob.dtype == np.float32
        assert 0.0 <= np.min(prob) <= np.max(prob) <= 1.0
