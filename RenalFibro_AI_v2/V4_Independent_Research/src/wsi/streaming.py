"""
RenalFibro-AI V4 - WSI Streaming Processor & Baseline Model Adapter
Stage 2.2B Independent Research Implementation
"""

import gc
import os
import sys
import tracemalloc
from typing import Generator, List, Dict, Any, Optional, Tuple, Callable
import numpy as np
import torch
import torch.nn as nn

from .extractor import TileExtractor, ExtractedTile, TileExtractorConfig
from .reconstruction import WSIPredictionReconstructor
from .manifest import TileManifest


class FrozenBaselineWSIAdapter:
    """
    Adapter to run the frozen baseline U-Net model on streamed WSI tiles.
    Strictly preserves frozen checkpoint weights and Stage 2.1.1 preprocessing:
    - Input normalization: [0, 1] RGB float tensor
    - Output: Sigmoid probability map float32 [0, 1]
    - Zero modification or fine-tuning of model parameters
    """

    def __init__(self, checkpoint_path: str, device: str = "cpu"):
        self.checkpoint_path = checkpoint_path
        self.device = torch.device(device)
        self.model = self._load_frozen_model()

    def _load_frozen_model(self) -> nn.Module:
        """Load frozen U-Net model from verified checkpoint."""
        if not os.path.exists(self.checkpoint_path):
            raise FileNotFoundError(f"Checkpoint not found: {self.checkpoint_path}")

        # Ensure V3/V4 model definition importable
        try:
            from fibrosis_segmentation.architectures import UNetBaseline
        except ImportError:
            sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../src")))
            from fibrosis_segmentation.architectures import UNetBaseline

        model = UNetBaseline(dropout_p=0.0).to(self.device)
        state = torch.load(self.checkpoint_path, map_location=self.device, weights_only=True)

        if isinstance(state, dict) and "model_state" in state:
            state_dict = state["model_state"]
        elif isinstance(state, dict) and "model_state_dict" in state:
            state_dict = state["model_state_dict"]
        else:
            state_dict = state

        model.load_state_dict(state_dict)
        model.to(self.device)
        model.eval()

        # Strict parameter freezing
        for param in model.parameters():
            param.requires_grad = False

        return model

    @torch.no_grad()
    def predict_tile(self, tile_img_rgb: np.ndarray) -> np.ndarray:
        """
        Predict single tile.
        Args:
            tile_img_rgb: uint8 array (H, W, 3) in [0, 255]
        Returns:
            probability array (H, W) in [0.0, 1.0]
        """
        # Normalization matching Stage 2.1.1 baseline: [0, 255] -> [0.0, 1.0]
        tensor = torch.from_numpy(tile_img_rgb).float().permute(2, 0, 1) / 255.0
        tensor = tensor.unsqueeze(0).to(self.device)  # (1, 3, H, W)

        logits = self.model(tensor)
        probs = torch.sigmoid(logits).squeeze().cpu().numpy()  # (H, W)
        return probs.astype(np.float32)

    @torch.no_grad()
    def predict_batch(self, batch_tiles_rgb: List[np.ndarray]) -> List[np.ndarray]:
        """Predict batch of tiles."""
        if not batch_tiles_rgb:
            return []

        tensors = [torch.from_numpy(t).float().permute(2, 0, 1) / 255.0 for t in batch_tiles_rgb]
        batch_tensor = torch.stack(tensors, dim=0).to(self.device)

        logits = self.model(batch_tensor)
        probs = torch.sigmoid(logits).squeeze(1).cpu().numpy()  # (B, H, W)
        return [probs[i].astype(np.float32) for i in range(probs.shape[0])]


class WSIStreamingPipeline:
    """
    High-level memory-bounded streaming executor for WSI tile extraction,
    inference, and stitched probability reconstruction.
    """

    def __init__(
        self,
        extractor: TileExtractor,
        reconstructor: Optional[WSIPredictionReconstructor] = None,
        batch_size: int = 1
    ):
        self.extractor = extractor
        self.batch_size = max(1, batch_size)

        if reconstructor is not None:
            self.reconstructor = reconstructor
        else:
            lvl = self.extractor.config.target_level
            w_lvl, h_lvl = self.extractor.metadata.level_dimensions[lvl]
            self.reconstructor = WSIPredictionReconstructor(
                canvas_shape=(h_lvl, w_lvl),
                blend_mode="cosine",
                tile_size=self.extractor.config.tile_size
            )

    def run_streaming_inference(
        self,
        inference_fn: Callable[[np.ndarray], np.ndarray],
        on_tile_done: Optional[Callable[[int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        Execute full lazy streaming pipeline with tracemalloc memory profiling.

        Args:
            inference_fn: Callable taking tile uint8 (H, W, 3) and returning (H, W) float prob
            on_tile_done: Optional progress callback (current_tile_idx, total_tiles)
        """
        tracemalloc.start()
        start_mem_current, start_mem_peak = tracemalloc.get_traced_memory()

        total = self.extractor.total_tiles
        processed = 0

        # Lazy stream tiles
        for tile in self.extractor.stream_tiles(include_image=True):
            pred = inference_fn(tile.image)
            self.reconstructor.add_tile_prediction(tile.to_dict(), pred)
            processed += 1

            if on_tile_done:
                on_tile_done(processed, total)

            # Explicit memory reclamation
            del tile
            del pred
            if processed % 10 == 0:
                gc.collect()

        current_mem, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Check coverage
        unvisited, unvisited_ratio = self.reconstructor.check_zero_weight_holes()

        return {
            "total_tiles": total,
            "processed_tiles": processed,
            "peak_memory_mb": peak_mem / (1024 * 1024),
            "current_memory_mb": current_mem / (1024 * 1024),
            "unvisited_pixels": unvisited,
            "unvisited_ratio": unvisited_ratio,
        }
