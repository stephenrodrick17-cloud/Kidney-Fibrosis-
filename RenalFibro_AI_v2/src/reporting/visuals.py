"""Module H Visuals — Banner-stamped research overlays preventing mode misinterpretation."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from provenance import ValidationMode


def _add_banner(img: Image.Image, banner_text: str, *, bg_rgb: tuple[int, int, int]) -> Image.Image:
    w, h = img.size
    banner_h = max(28, int(h * 0.045))
    canvas = Image.new("RGB", (w, h + banner_h), bg_rgb)
    canvas.paste(img, (0, banner_h))
    draw = ImageDraw.Draw(canvas)
    draw.text((8, max(4, (banner_h - 12) // 2)), banner_text[:120], fill=(255, 255, 255))
    return canvas


def render_mask_overlay(
    rgb: np.ndarray,
    mask: np.ndarray | None,
    *,
    color: tuple[int, int, int] = (230, 50, 50),
    alpha: float = 0.42,
    mode: ValidationMode = ValidationMode.EXPLORATORY,
    title: str = "Mask Overlay",
) -> Image.Image:
    """Create a blended RGB overlay with a permanent top warning banner."""
    base = rgb.astype(np.float32).copy()
    if mask is not None and mask.shape == rgb.shape[:2] and mask.any():
        overlay_col = np.array(color, dtype=np.float32)
        m = mask.astype(bool)
        base[m] = (1.0 - alpha) * base[m] + alpha * overlay_col
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))

    if mode == ValidationMode.SCRATCH_VISUALIZATION:
        banner = f"RESEARCH VISUALIZATION ONLY - UNCALIBRATED SCRATCH - NOT VALIDATED | {title}"
        bg = (160, 40, 20)
    elif mode == ValidationMode.STRICT:
        banner = f"RESEARCH USE ONLY - STRICT CALIBRATED INPUT (NOT CLINICAL DX) | {title}"
        bg = (25, 65, 110)
    else:
        banner = f"RESEARCH USE ONLY - {mode.value} | {title}"
        bg = (90, 65, 20)
    return _add_banner(img, banner, bg_rgb=bg)


def render_uncertainty_overlay(
    rgb: np.ndarray,
    uncertainty_map: np.ndarray | None,
    *,
    mode: ValidationMode = ValidationMode.EXPLORATORY,
) -> Image.Image:
    """Visualize pixel-wise predictive entropy/uncertainty heatmap blended over histology."""
    if uncertainty_map is None or uncertainty_map.shape != rgb.shape[:2]:
        return _add_banner(Image.fromarray(rgb), f"UNCERTAINTY UNAVAILABLE | {mode.value}", bg_rgb=(80, 80, 80))

    u = np.clip(uncertainty_map.astype(np.float32), 0.0, 1.0)
    # Amber -> red colormap weighted by u
    heat = np.zeros_like(rgb, dtype=np.float32)
    heat[:, :, 0] = 255.0 * u
    heat[:, :, 1] = 165.0 * u * (1.0 - 0.6 * u)
    heat[:, :, 2] = 30.0 * (1.0 - u)
    blend = (1.0 - 0.5 * u[:, :, None]) * rgb.astype(np.float32) + (0.5 * u[:, :, None]) * heat
    img = Image.fromarray(np.clip(blend, 0, 255).astype(np.uint8))
    return _add_banner(img, f"UNCERTAINTY HEATMAP (RESEARCH ONLY) | {mode.value}", bg_rgb=(95, 55, 15))


def render_summary_panel(
    raw_rgb: np.ndarray,
    fibrosis_mask: np.ndarray | None,
    collagen_mask: np.ndarray | None,
    uncertainty_map: np.ndarray | None,
    *,
    mode: ValidationMode,
) -> Image.Image:
    """Create a 2x2 research visualization contact sheet."""
    h, w = raw_rgb.shape[:2]
    target_w = min(640, w)
    target_h = max(1, int(round(h * (target_w / float(w)))))

    def _fit(im: Image.Image) -> Image.Image:
        return im.resize((target_w, target_h), Image.Resampling.BILINEAR)

    p1 = _fit(_add_banner(Image.fromarray(raw_rgb), f"INPUT PREVIEW | {mode.value}", bg_rgb=(40, 40, 40)))
    p2 = _fit(render_mask_overlay(raw_rgb, fibrosis_mask, color=(220, 40, 40), mode=mode, title="AI Fibrosis U-Net"))
    p3 = _fit(
        render_mask_overlay(raw_rgb, collagen_mask, color=(20, 120, 230), mode=mode, title="Collagen Staining")
    )
    p4 = _fit(render_uncertainty_overlay(raw_rgb, uncertainty_map, mode=mode))

    pw, ph = p1.size
    canvas = Image.new("RGB", (pw * 2 + 12, ph * 2 + 12), (245, 245, 245))
    canvas.paste(p1, (0, 0))
    canvas.paste(p2, (pw + 12, 0))
    canvas.paste(p3, (0, ph + 12))
    canvas.paste(p4, (pw + 12, ph + 12))
    return canvas
