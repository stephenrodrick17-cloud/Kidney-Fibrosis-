"""
RenalFibro-AI V4 - Multi-Scale WSI Prediction Stitching and Seam-Aware Blending
Stage 2.2B Independent Research Implementation
"""

import math
from typing import Dict, Any, Optional, Tuple, Union
import numpy as np


class BlendingWindow:
    """Generates 2D spatial weighting windows for seamless tile blending."""

    @staticmethod
    def uniform(tile_size: int) -> np.ndarray:
        """Uniform weighting (no blending / hard boxcar)."""
        return np.ones((tile_size, tile_size), dtype=np.float32)

    @staticmethod
    def hann(tile_size: int, eps: float = 1e-4) -> np.ndarray:
        """
        2D Hann (raised cosine) window with boundary regularizer.
        w(n) = 0.5 * (1 - cos(2 * pi * (n + 0.5) / N)) + eps
        """
        n = np.arange(tile_size, dtype=np.float32) + 0.5
        w1d = 0.5 * (1.0 - np.cos(2.0 * math.pi * n / float(tile_size)))
        w1d = np.clip(w1d, eps, 1.0)
        w2d = np.outer(w1d, w1d)
        return w2d.astype(np.float32)

    @staticmethod
    def cosine(tile_size: int, eps: float = 1e-4) -> np.ndarray:
        """
        2D Cosine window (sinusoidal bell).
        w(n) = sin(pi * (n + 0.5) / N) + eps
        """
        n = np.arange(tile_size, dtype=np.float32) + 0.5
        w1d = np.sin(math.pi * n / float(tile_size))
        w1d = np.clip(w1d, eps, 1.0)
        w2d = np.outer(w1d, w1d)
        return w2d.astype(np.float32)

    @classmethod
    def get_window(cls, mode: str, tile_size: int) -> np.ndarray:
        """Factory method for blending windows."""
        mode_lower = mode.lower().strip()
        if mode_lower in ("none", "uniform", "boxcar"):
            return cls.uniform(tile_size)
        elif mode_lower in ("hann", "hanning"):
            return cls.hann(tile_size)
        elif mode_lower in ("cosine", "sine", "cos"):
            return cls.cosine(tile_size)
        else:
            raise ValueError(f"Unknown blending window mode '{mode}'. Supported: 'uniform', 'hann', 'cosine'.")


class WSIPredictionReconstructor:
    """
    Assembles multi-tile predictions into coherent slide-level probability maps.
    Handles continuous probabilities, binary masks, and multi-class predictions
    with seam-aware spatial blending and edge-padding masking.
    """

    def __init__(
        self,
        canvas_shape: Tuple[int, int],  # (height, width) at target resolution
        num_classes: int = 1,
        blend_mode: str = "cosine",
        tile_size: int = 1024,
        dtype: np.dtype = np.float32
    ):
        self.height = canvas_shape[0]
        self.width = canvas_shape[1]
        self.num_classes = num_classes
        self.blend_mode = blend_mode
        self.tile_size = tile_size
        self.dtype = dtype

        # Precompute window
        self.window = BlendingWindow.get_window(blend_mode, tile_size)

        # Allocate internal accumulation buffers
        # Shape: (height, width, num_classes) or (height, width) if num_classes == 1
        if self.num_classes == 1:
            self.prob_accumulator = np.zeros((self.height, self.width), dtype=self.dtype)
        else:
            self.prob_accumulator = np.zeros((self.height, self.width, self.num_classes), dtype=self.dtype)

        self.weight_accumulator = np.zeros((self.height, self.width), dtype=self.dtype)
        self.tiles_accumulated = 0

    def add_tile_prediction(
        self,
        tile_info: Dict[str, Any],
        tile_prediction: np.ndarray
    ) -> None:
        """
        Accumulate a single tile prediction into the canvas.

        Args:
            tile_info: Dictionary containing extraction metadata:
                       'x_level', 'y_level', 'width_level', 'height_level',
                       'pad_bottom', 'pad_right'
            tile_prediction: Array of shape (H_tile, W_tile) or (H_tile, W_tile, C)
        """
        x_lvl = tile_info["x_level"]
        y_lvl = tile_info["y_level"]
        w_extract = tile_info["width_level"]
        h_extract = tile_info["height_level"]
        pad_bottom = tile_info.get("pad_bottom", 0)
        pad_right = tile_info.get("pad_right", 0)

        # Truncate any padding in the prediction and window
        pred_valid = tile_prediction[:h_extract, :w_extract]
        win_valid = self.window[:h_extract, :w_extract]

        # Calculate bounding coordinates within canvas
        y_end = min(self.height, y_lvl + h_extract)
        x_end = min(self.width, x_lvl + w_extract)
        actual_h = y_end - y_lvl
        actual_w = x_end - x_lvl

        if actual_h <= 0 or actual_w <= 0:
            return

        pred_crop = pred_valid[:actual_h, :actual_w]
        win_crop = win_valid[:actual_h, :actual_w]

        # Accumulate
        if self.num_classes == 1:
            if pred_crop.ndim == 3 and pred_crop.shape[-1] == 1:
                pred_crop = pred_crop.squeeze(-1)
            weighted_pred = pred_crop * win_crop
            self.prob_accumulator[y_lvl:y_end, x_lvl:x_end] += weighted_pred
        else:
            # Multi-class: broadcast 2D window over classes
            weighted_pred = pred_crop * win_crop[:, :, np.newaxis]
            self.prob_accumulator[y_lvl:y_end, x_lvl:x_end, :] += weighted_pred

        self.weight_accumulator[y_lvl:y_end, x_lvl:x_end] += win_crop
        self.tiles_accumulated += 1

    def finalize_probabilities(self) -> np.ndarray:
        """
        Finalize and normalize accumulated probabilities by spatial weight sum.
        Identifies and handles unvisited or zero-weight regions.
        """
        valid_mask = self.weight_accumulator > 0

        if self.num_classes == 1:
            normalized = np.zeros_like(self.prob_accumulator)
            np.divide(
                self.prob_accumulator,
                self.weight_accumulator,
                out=normalized,
                where=valid_mask
            )
            return np.clip(normalized, 0.0, 1.0)
        else:
            normalized = np.zeros_like(self.prob_accumulator)
            np.divide(
                self.prob_accumulator,
                self.weight_accumulator[:, :, np.newaxis],
                out=normalized,
                where=valid_mask[:, :, np.newaxis]
            )
            return np.clip(normalized, 0.0, 1.0)

    def finalize_binary_mask(self, threshold: float = 0.5) -> np.ndarray:
        """
        Threshold finalized continuous probabilities into a binary mask uint8 {0, 1}.
        """
        probs = self.finalize_probabilities()
        if self.num_classes > 1:
            raise ValueError("finalize_binary_mask only supports num_classes == 1")
        return (probs >= threshold).astype(np.uint8)

    def finalize_multiclass_mask(self) -> np.ndarray:
        """
        Convert multi-class probabilities into integer class index map via argmax.
        """
        probs = self.finalize_probabilities()
        if self.num_classes <= 1:
            raise ValueError("finalize_multiclass_mask requires num_classes > 1")
        return np.argmax(probs, axis=-1).astype(np.uint16)

    def get_coverage_map(self) -> np.ndarray:
        """
        Return binary mask (height, width) indicating which pixels received coverage.
        """
        return (self.weight_accumulator > 0).astype(np.uint8)

    def check_zero_weight_holes(self) -> Tuple[int, float]:
        """
        Count unvisited pixels and proportion of zero-weight pixels.
        Returns: (unvisited_pixel_count, unvisited_ratio)
        """
        unvisited = np.sum(self.weight_accumulator == 0)
        total = self.height * self.width
        ratio = float(unvisited) / float(total) if total > 0 else 0.0
        return int(unvisited), ratio
