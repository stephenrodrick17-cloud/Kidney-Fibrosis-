"""Stain-specific optical density colour deconvolution & tissue/artefact masking."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass(frozen=True)
class StainDeconvolutionResult:
    stain_type: str
    collagen_target_channel_index: int
    channel_names: tuple[str, ...]
    concentrations: np.ndarray  # float32 (H, W, 3) optical density concentration maps
    collagen_od_map: np.ndarray  # float32 (H, W)
    hematoxylin_od_map: np.ndarray  # float32 (H, W)
    matrix_used: tuple[tuple[float, ...], ...]
    notes: str


def _load_stain_config(stain_config_path: Path | None = None) -> dict[str, Any]:
    cfg_path = stain_config_path or (CONFIG_DIR / "stain_config.yaml")
    return yaml.safe_load(cfg_path.read_text(encoding="utf-8"))["stains"]


def compute_tissue_and_artefact_masks(
    rgb: np.ndarray,
    *,
    tissue_rgb_mean_threshold: float = 245.0,
) -> dict[str, np.ndarray]:
    """Separate glass background, foreground tissue, and likely folds/ink/burnout artefacts.

    Uses conservative, deterministic thresholds rather than morphological guessing:
    - background: mean RGB >= tissue_rgb_mean_threshold
    - ink_or_fold_artefact: dark smudge (mean RGB < 38) or saturated green/black marker ink
    - tissue_eligible_mask: foreground tissue excluding background & severe artefacts
    """
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f"Expected RGB image (H, W, 3), got shape {rgb.shape}.")

    rgb_f = rgb.astype(np.float32)
    mean_rgb = rgb_f.mean(axis=2)
    background_mask = mean_rgb >= float(tissue_rgb_mean_threshold)
    foreground_mask = ~background_mask

    very_dark = mean_rgb < 38.0
    r, g, b = rgb_f[:, :, 0], rgb_f[:, :, 1], rgb_f[:, :, 2]
    # Bright surgical/marker green or yellow highlighter rarely belongs to Masson's Trichrome / Sirius Red parenchyma
    green_ink = (g > r + 35.0) & (g > b + 35.0) & foreground_mask
    artefact_mask = (very_dark | green_ink) & foreground_mask
    tissue_eligible_mask = foreground_mask & (~artefact_mask)

    return {
        "background_mask": background_mask,
        "foreground_mask": foreground_mask,
        "artefact_mask": artefact_mask,
        "tissue_eligible_mask": tissue_eligible_mask,
    }


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    return matrix / norms


def deconvolve_stain_od(
    rgb: np.ndarray,
    stain_type: str,
    *,
    stain_config_path: Path | None = None,
) -> StainDeconvolutionResult:
    """Perform Ruifrok-Johnston optical-density colour deconvolution for supported collagen stains.

    Supported stains in `config/stain_config.yaml`: `massons_trichrome` and `sirius_red`.
    Unsupported stains raise `ValueError` so wrong-stain matrices are never silently applied.
    """
    stains = _load_stain_config(stain_config_path)
    if stain_type not in stains:
        raise ValueError(f"Unknown stain key '{stain_type}'.")
    entry = stains[stain_type]
    if not entry.get("collagen_quantification_supported", False) or "stain_matrix" not in entry:
        raise ValueError(
            f"Stain '{stain_type}' is not supported for collagen OD deconvolution: {entry.get('notes', '')}"
        )

    matrix = np.asarray(entry["stain_matrix"], dtype=np.float64)
    if matrix.shape != (3, 3):
        raise ValueError(f"Expected 3x3 stain matrix for '{stain_type}', got {matrix.shape}.")
    matrix = _normalize_rows(matrix)
    inv_matrix = np.linalg.inv(matrix)

    rgb_clipped = np.clip(rgb.astype(np.float64), 1.0, 255.0)
    od = -np.log10(rgb_clipped / 255.0)
    h, w, _ = od.shape
    conc = od.reshape(-1, 3) @ inv_matrix
    conc = np.clip(conc, 0.0, None).reshape(h, w, 3).astype(np.float32)

    if stain_type == "massons_trichrome":
        # Rows in stain_config.yaml: [Red/Ponceau-AcidFuchsin, Blue/AnilineBlue, Hematoxylin/Nuclei]
        collagen_idx = 1
        hema_idx = 2
        names = ("ponceau_acid_fuchsin", "aniline_blue_collagen", "hematoxylin")
    elif stain_type == "sirius_red":
        # Rows in stain_config.yaml: [Sirius Red collagen, Fast Green/background, Hematoxylin]
        collagen_idx = 0
        hema_idx = 2
        names = ("sirius_red_collagen", "fast_green_counterstain", "hematoxylin")
    else:
        collagen_idx = 0
        hema_idx = 2
        names = ("channel_0", "channel_1", "channel_2")

    return StainDeconvolutionResult(
        stain_type=stain_type,
        collagen_target_channel_index=collagen_idx,
        channel_names=names,
        concentrations=conc,
        collagen_od_map=conc[:, :, collagen_idx],
        hematoxylin_od_map=conc[:, :, hema_idx],
        matrix_used=tuple(tuple(float(x) for x in row) for row in matrix.tolist()),
        notes=str(entry.get("notes", "")),
    )


def normalize_reinhard(
    rgb: np.ndarray,
    *,
    target_means_lab: tuple[float, float, float] = (180.0, 134.0, 124.0),
    target_stds_lab: tuple[float, float, float] = (32.0, 12.0, 10.0),
) -> np.ndarray:
    """Optional Reinhard Lab stain normalization (must be explicitly requested, never implicit)."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    out = np.empty_like(lab)
    for c in range(3):
        ch = lab[:, :, c]
        mu = float(ch.mean())
        sd = max(float(ch.std()), 1e-5)
        out[:, :, c] = (ch - mu) * (float(target_stds_lab[c]) / sd) + float(target_means_lab[c])
    out = np.clip(out, 0.0, 255.0).astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_LAB2RGB)
