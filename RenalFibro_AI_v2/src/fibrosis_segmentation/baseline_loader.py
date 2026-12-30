"""Read-only SHA-256 verified loader & tiled inference for frozen baseline U-Net checkpoints."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
import yaml
from PIL import Image

from fibrosis_segmentation.architectures import UNetBaseline
from preprocessing.tiling import (
    compute_rescaled_effective_mpp,
    generate_tile_grid,
    rescale_to_target_mpp,
    stitch_tile_probabilities,
)
from provenance import sha256_file

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass(frozen=True)
class BaselineInferenceResult:
    probability_map_target_mpp: np.ndarray  # float32 (Ht, Wt)
    binary_mask_target_mpp: np.ndarray  # bool (Ht, Wt)
    probability_map_preview: np.ndarray  # float32 (Hp, Wp) matching preview grid
    binary_mask_preview: np.ndarray  # bool (Hp, Wp)
    checkpoint_path: str
    checkpoint_sha256: str
    threshold: float
    target_mpp: float
    tile_count: int
    mean_probability: float
    notes: str
    source_array_mpp_x: float | None = None
    source_array_mpp_y: float | None = None
    rescaled_mpp_x: float | None = None
    rescaled_mpp_y: float | None = None
    did_rescale: bool = False


def load_verified_baseline_unet(
    checkpoint_path: str | Path | None = None,
    *,
    expected_sha256: str | None = None,
    device: str = "cpu",
    dropout_p: float = 0.0,
) -> tuple[UNetBaseline, str, float, Path]:
    """Load frozen baseline U-Net strictly read-only after verifying SHA-256 checksum."""
    model_cfg = yaml.safe_load((CONFIG_DIR / "model_config.yaml").read_text(encoding="utf-8"))
    base_cfg = model_cfg["baseline_checkpoint"]

    ckpt = Path(checkpoint_path or base_cfg["path"])
    if not ckpt.is_file():
        raise FileNotFoundError(f"Frozen baseline checkpoint not found: {ckpt}")

    actual_sha = sha256_file(ckpt)
    expected = expected_sha256 if expected_sha256 is not None else base_cfg.get("expected_sha256")
    if expected and actual_sha.lower() != str(expected).lower():
        raise ValueError(
            f"Frozen baseline checkpoint SHA-256 mismatch for {ckpt}: "
            f"expected {expected}, got {actual_sha}."
        )

    payload = torch.load(ckpt, map_location=device, weights_only=True)
    if isinstance(payload, dict) and "model_state" in payload:
        state_dict = payload["model_state"]
        threshold = float(payload.get("threshold", base_cfg.get("threshold", 0.5)))
    elif isinstance(payload, dict) and "model_state_dict" in payload:
        state_dict = payload["model_state_dict"]
        threshold = float(payload.get("threshold", base_cfg.get("threshold", 0.5)))
    else:
        state_dict = payload
        threshold = float(base_cfg.get("threshold", 0.5))

    model = UNetBaseline(dropout_p=dropout_p).to(device)
    model.load_state_dict(state_dict, strict=True)
    model.eval()
    return model, actual_sha, threshold, ckpt


def load_verified_baseline_unet_with_integrity(
    *,
    device: str = "cpu",
    dropout_p: float = 0.0,
) -> tuple[UNetBaseline, str, float, Path, str | None]:
    """Load the configured baseline and return the exact configured digest checked."""
    model_cfg = yaml.safe_load((CONFIG_DIR / "model_config.yaml").read_text(encoding="utf-8"))
    raw_expected_sha256 = model_cfg["baseline_checkpoint"].get("expected_sha256")
    if raw_expected_sha256 is not None and not isinstance(raw_expected_sha256, str):
        raise TypeError("Configured baseline expected_sha256 must be a string.")
    expected_sha256 = raw_expected_sha256
    model, actual_sha, threshold, path = load_verified_baseline_unet(
        expected_sha256=expected_sha256,
        device=device,
        dropout_p=dropout_p,
    )
    return model, actual_sha, threshold, path, expected_sha256


def load_ensemble_unets(device: str = "cpu") -> list[tuple[UNetBaseline, str, str]]:
    """Load the frozen baseline U-Net plus its two verified Phase-C seed checkpoints."""
    model_cfg = yaml.safe_load((CONFIG_DIR / "model_config.yaml").read_text(encoding="utf-8"))
    loaded: list[tuple[UNetBaseline, str, str]] = []

    m0, sha0, _, path0 = load_verified_baseline_unet(device=device)
    loaded.append((m0, str(path0.name), sha0))

    for item in model_cfg.get("ensemble_checkpoints", []):
        m, sha, _, path = load_verified_baseline_unet(
            checkpoint_path=item["path"],
            expected_sha256=item.get("expected_sha256"),
            device=device,
        )
        loaded.append((m, str(path.name), sha))
    return loaded


def predict_probability_map(
    rgb_preview: np.ndarray,
    *,
    model: torch.nn.Module | None = None,
    checkpoint_path: str | Path | None = None,
    expected_sha256: str | None = None,
    source_mpp_x: float | None = None,
    source_mpp_y: float | None = None,
    target_mpp: float = 4.1,
    threshold: float = 0.5,
    tile_size: int = 512,
    overlap: int = 0,
    device: str = "cpu",
    checkpoint_sha256_override: str = "",
) -> BaselineInferenceResult:
    """Run tiled U-Net probability prediction on an image, preserving calibrated MPP geometry."""
    hp, wp = rgb_preview.shape[:2]

    if model is None:
        model, ckpt_sha, ckpt_thresh, ckpt = load_verified_baseline_unet(
            checkpoint_path=checkpoint_path,
            expected_sha256=expected_sha256,
            device=device,
        )
        used_thresh = ckpt_thresh if threshold is None else float(threshold)
        ckpt_str = str(ckpt)
    else:
        ckpt_sha = checkpoint_sha256_override or "caller-supplied-model"
        used_thresh = float(threshold)
        ckpt_str = str(checkpoint_path or "in-memory-model")

    if source_mpp_x is not None and source_mpp_y is not None:
        sx_f, sy_f = float(source_mpp_x), float(source_mpp_y)
        if abs(sx_f - target_mpp) <= 1e-4 and abs(sy_f - target_mpp) <= 1e-4:
            scaled_rgb = rgb_preview.copy()
            rescaled_mpp_x, rescaled_mpp_y = sx_f, sy_f
            did_rescale = False
            scale_note = f"No rescaling needed: array MPP ({sx_f:.4f}, {sy_f:.4f}) already matches {target_mpp} um/px."
        else:
            scaled_rgb, _, _ = rescale_to_target_mpp(
                rgb_preview,
                mpp_x=sx_f,
                mpp_y=sy_f,
                target_mpp=float(target_mpp),
            )
            rescaled_mpp_x, rescaled_mpp_y = compute_rescaled_effective_mpp(
                wp, hp, scaled_rgb.shape[1], scaled_rgb.shape[0], source_mpp_x=sx_f, source_mpp_y=sy_f
            )
            did_rescale = scaled_rgb.shape[:2] != rgb_preview.shape[:2]
            scale_note = (
                f"Single-pass LANCZOS rescale from array MPP ({sx_f:.4f}, {sy_f:.4f}) "
                f"to effective ({rescaled_mpp_x:.4f}, {rescaled_mpp_y:.4f}) um/px (target {target_mpp})."
            )
    else:
        scaled_rgb = rgb_preview.copy()
        rescaled_mpp_x = rescaled_mpp_y = None
        did_rescale = False
        scale_note = "UNSCALED / NO PHYSICAL MPP APPLIED (scratch or pre-scaled patch)."

    ht, wt = scaled_rgb.shape[:2]
    tile_preds: list[tuple[Any, np.ndarray]] = []
    model.eval()
    with torch.no_grad():
        for spec, tile_rgb in generate_tile_grid(
            scaled_rgb,
            tile_size=tile_size,
            overlap=overlap,
            pad_value=255,
            array_mpp_x=rescaled_mpp_x,
            array_mpp_y=rescaled_mpp_y,
        ):
            inp = (
                torch.from_numpy(tile_rgb.astype(np.float32) / 255.0)
                .permute(2, 0, 1)
                .unsqueeze(0)
                .to(device)
            )
            prob = torch.sigmoid(model(inp)).squeeze(0).squeeze(0).cpu().numpy().astype(np.float32)
            tile_preds.append((spec, prob))

    prob_target = stitch_tile_probabilities(ht, wt, tile_preds)
    mask_target = prob_target >= used_thresh

    if (ht, wt) == (hp, wp):
        prob_preview = prob_target
        mask_preview = mask_target
    else:
        prob_preview_pil = Image.fromarray(prob_target, mode="F").resize((wp, hp), Image.Resampling.BILINEAR)
        prob_preview = np.asarray(prob_preview_pil, dtype=np.float32)
        mask_preview = prob_preview >= used_thresh

    return BaselineInferenceResult(
        probability_map_target_mpp=prob_target,
        binary_mask_target_mpp=mask_target,
        probability_map_preview=prob_preview,
        binary_mask_preview=mask_preview,
        checkpoint_path=ckpt_str,
        checkpoint_sha256=ckpt_sha,
        threshold=used_thresh,
        target_mpp=float(target_mpp),
        tile_count=len(tile_preds),
        mean_probability=float(prob_target.mean()),
        notes=scale_note,
        source_array_mpp_x=source_mpp_x,
        source_array_mpp_y=source_mpp_y,
        rescaled_mpp_x=rescaled_mpp_x,
        rescaled_mpp_y=rescaled_mpp_y,
        did_rescale=did_rescale,
    )
