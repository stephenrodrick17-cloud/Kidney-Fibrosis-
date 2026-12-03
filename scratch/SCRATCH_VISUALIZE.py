from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import PIL
import torch
from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

sys.dont_write_bytecode = True

ROOT = Path(r"D:\patent")
PROTO_ROOT = ROOT / "prototype"
SCRATCH_ROOT = ROOT / "scratch"

# Import read-only strict validation & frozen U-Net loader from prototype without modifying it
sys.path.insert(0, str(PROTO_ROOT))
import PROTO_QUANTIFY as quantify
import PROTO_VALIDATE as validate

MODE_NAME = "SCRATCH_VISUALIZATION"
PROMINENT_WARNING = "RESEARCH VISUALIZATION ONLY — NOT VALIDATED"
ASSUMED_SCALE_LABEL = "ASSUMED — UNCALIBRATED"
ASSUMED_MPP = 4.1
TILE_SIZE = 512
MAX_INPUT_BYTES = 100 * 1024 * 1024
MAX_INPUT_PIXELS = 100_000_000


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def safe_stem(value: str) -> str:
    stem = Path(value).stem
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    return safe[:80] or "image"


def run_strict_validation_check(
    image_bytes: bytes,
    source_name: str,
    input_mpp: float | None,
) -> dict[str, Any]:
    """Run existing STRICT VALIDATION unchanged to record whether it accepts or refuses the input."""
    try:
        assessment = validate.validate_image(image_bytes, input_mpp, source_name)
        return {
            "strict_validation_passed": True,
            "strict_validation_status": assessment.status,
            "strict_validation_message": "Accepted by PROTO_VALIDATE.",
        }
    except (OSError, ValueError) as exc:
        return {
            "strict_validation_passed": False,
            "strict_validation_status": "REFUSED",
            "strict_validation_message": str(exc),
        }


def compute_rgb_screen(rgb: np.ndarray) -> tuple[str, dict[str, float], dict[str, float], str]:
    """Compute the 6 full-image RGB mean/SD features against training-only reference statistics."""
    stats, stats_sha256 = validate._read_ood_stats()
    channels = np.moveaxis(rgb.astype(np.float64), 2, 0)
    values = np.asarray(
        [channel.mean() for channel in channels] + [channel.std() for channel in channels],
        dtype=np.float64,
    )
    means = np.asarray(stats["mean"], dtype=np.float64)
    deviations = np.asarray(stats["sd"], dtype=np.float64)
    z_values = (values - means) / deviations
    feature_names = [str(name) for name in stats["feature_names"]]
    features = {k: float(v) for k, v in zip(feature_names, values)}
    z_scores = {k: float(v) for k, v in zip(feature_names, z_values)}
    unusual = [k for k, v in z_scores.items() if abs(v) > 3.0]
    status = "UNUSUAL" if unusual else "IN RANGE"
    return status, features, z_scores, stats_sha256


def load_image_for_scratch(
    source: str | Path | bytes,
    source_name: str | None = None,
) -> tuple[np.ndarray, dict[str, Any], bytes, str]:
    """Load PNG/JPEG/TIFF, handling RGBA/grayscale conversion non-destructively while preserving original bytes."""
    if isinstance(source, bytes):
        raw_bytes = source
        name = source_name or "input_image"
    else:
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Input image is missing: {path}")
        raw_bytes = path.read_bytes()
        name = source_name or path.name

    if len(raw_bytes) > MAX_INPUT_BYTES:
        raise ValueError("Input file exceeds 100 MB limit.")

    with Image.open(io.BytesIO(raw_bytes)) as raw_im:
        orig_format = (raw_im.format or "UNKNOWN").upper()
        orig_mode = raw_im.mode
        orig_size = raw_im.size  # (W, H)
        info_keys = sorted(str(k) for k in raw_im.info.keys())
        dpi_meta = raw_im.info.get("dpi")
        exif_dict = dict(raw_im.getexif()) if raw_im.getexif() else {}

        im = ImageOps.exif_transpose(raw_im)
        transposed_size = im.size
        if transposed_size[0] * transposed_size[1] > MAX_INPUT_PIXELS:
            raise ValueError("Input exceeds 100 megapixel limit.")

        compatibility_notes: list[str] = []
        if orig_mode == "RGBA":
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            rgb_im = Image.alpha_composite(bg, im).convert("RGB")
            compatibility_notes.append("Converted RGBA to RGB by compositing alpha channel onto white background.")
        elif orig_mode != "RGB":
            rgb_im = im.convert("RGB")
            compatibility_notes.append(f"Converted mode {orig_mode} to RGB.")
        else:
            rgb_im = im

        rgb = np.asarray(rgb_im, dtype=np.uint8).copy()

    if orig_size[0] % TILE_SIZE != 0 or orig_size[1] % TILE_SIZE != 0:
        compatibility_notes.append(
            f"Input dimensions {orig_size[0]}x{orig_size[1]} are not a multiple of {TILE_SIZE}; "
            "white-padded bottom/right per 512x512 tile and cropped back to original dimensions."
        )

    meta = {
        "input_format": orig_format,
        "original_mode": orig_mode,
        "original_dimensions_wh": [int(orig_size[0]), int(orig_size[1])],
        "oriented_dimensions_wh": [int(transposed_size[0]), int(transposed_size[1])],
        "has_exif": bool(exif_dict),
        "info_keys": info_keys,
        "dpi_metadata": list(dpi_meta) if isinstance(dpi_meta, tuple) else dpi_meta,
        "physical_mpp_metadata_present": False,
        "compatibility_notes": compatibility_notes,
    }
    return rgb, meta, raw_bytes, name


def _get_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = ["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf"]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def draw_warning_banner(
    overlay_rgb: np.ndarray,
    scale_label: str,
    rgb_status: str,
) -> Image.Image:
    """Burn a prominent non-removable RESEARCH VISUALIZATION ONLY banner onto the top of the overlay."""
    im = Image.fromarray(overlay_rgb, mode="RGB")
    w, h = im.size
    draw = ImageDraw.Draw(im)
    text = f"{PROMINENT_WARNING}  |  SCALE: {scale_label}  |  RGB SCREEN: {rgb_status}"
    font_size = 20
    font = _get_font(font_size, bold=True)
    while font_size > 10 and draw.textlength(text, font=font) > (w - 20):
        font_size -= 1
        font = _get_font(font_size, bold=True)
    banner_h = font_size + 16
    draw.rectangle([0, 0, w, banner_h], fill=(150, 20, 20))
    draw.text((10, 7), text, fill=(255, 255, 255), font=font)
    return im


def make_comparison_panel(
    original_rgb: np.ndarray,
    unet_overlay_rgb: np.ndarray,
    colour_mask: np.ndarray,
    scale_label: str,
    rgb_status: str,
) -> Image.Image:
    """Create a labelled side-by-side comparison figure with header warning banner."""
    h, w = original_rgb.shape[:2]
    colour_ov = original_rgb.astype(np.float32).copy()
    colour_ov[colour_mask] = 0.55 * colour_ov[colour_mask] + 0.45 * np.asarray([40, 120, 255], dtype=np.float32)
    colour_ov_u8 = np.clip(colour_ov, 0, 255).astype(np.uint8)

    banner_font = _get_font(22, bold=True)
    sub_font = _get_font(18, bold=True)
    header_h = 84
    gap = 12
    canvas = Image.new("RGB", (w * 3 + gap * 2, h + header_h), (248, 249, 250))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([0, 0, canvas.width, 46], fill=(150, 20, 20))
    draw.text(
        (14, 11),
        f"{PROMINENT_WARNING}  |  MODE: {MODE_NAME}  |  SCALE: {scale_label}  |  RGB SCREEN: {rgb_status}",
        fill=(255, 255, 255),
        font=banner_font,
    )
    labels = [
        ("Original Input (Unmodified Pixels)", 0),
        ("Frozen U-Net Overlay (Red) — NOT VALIDATED", w + gap),
        ("Colour Baseline B-R>=2 (Blue) — NOT VALIDATED", (w + gap) * 2),
    ]
    for txt, x_off in labels:
        draw.text((x_off + 8, 54), txt, fill=(20, 20, 20), font=sub_font)

    canvas.paste(Image.fromarray(original_rgb, mode="RGB"), (0, header_h))
    canvas.paste(Image.fromarray(unet_overlay_rgb, mode="RGB"), (w + gap, header_h))
    canvas.paste(Image.fromarray(colour_ov_u8, mode="RGB"), ((w + gap) * 2, header_h))
    return canvas


def write_png_with_metadata(path: Path, im: Image.Image, meta_tags: dict[str, str]) -> None:
    pnginfo = PngImagePlugin.PngInfo()
    for k, v in meta_tags.items():
        pnginfo.add_text(k, v)
    im.save(path, format="PNG", pnginfo=pnginfo)


def run_scratch_visualization(
    source: str | Path | bytes,
    *,
    source_name: str | None = None,
    input_mpp: float | None = None,
    output_dir: str | Path | None = None,
    tag: str | None = None,
) -> dict[str, Any]:
    started = time.monotonic()
    out_dir = Path(output_dir) if output_dir is not None else SCRATCH_ROOT
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Verify frozen checkpoint SHA-256 without modifying weights
    ckpt_sha256 = validate.verify_checkpoint_hash()

    # 2. Load image permissively for scratch visualization (never overwriting original)
    rgb, img_meta, raw_bytes, name = load_image_for_scratch(source, source_name)
    input_sha256 = sha256_bytes(raw_bytes)

    # 3. Record STRICT VALIDATION outcome explicitly
    strict_res = run_strict_validation_check(raw_bytes, name, input_mpp)

    # 4. Determine scale label (never silently assume 4.1 um/px)
    if input_mpp is None:
        scale_status = ASSUMED_SCALE_LABEL
        inference_mpp = ASSUMED_MPP
        scale_note = (
            "Physical pixel spacing metadata was NOT provided. Inference ran at 1:1 original pixel "
            "resolution under an explicitly ASSUMED — UNCALIBRATED 4.1 um/px placeholder solely for "
            "scratch visual inspection."
        )
    else:
        scale_status = f"USER_SUPPLIED_{float(input_mpp):.4g}_UM_PX"
        inference_mpp = float(input_mpp)
        scale_note = f"User-supplied spacing {inference_mpp} um/px."

    # 5. Run RGB colour screen on original RGB pixels
    rgb_status, rgb_features, rgb_z, stats_sha256 = compute_rgb_screen(rgb)
    unusual_features = [k for k, v in rgb_z.items() if abs(v) > 3.0]

    # 6. Load frozen U-Net and run inference at original image dimensions
    model, device, loaded_hash = quantify.load_frozen_model()
    if loaded_hash != ckpt_sha256:
        raise RuntimeError("Frozen checkpoint hash mismatch during load.")

    deadline = started + quantify.MAX_RUNTIME_SECONDS
    unet_mask = quantify.run_unet(model, rgb, device, deadline)
    colour_mask = (rgb[:, :, 2].astype(np.int16) - rgb[:, :, 0].astype(np.int16)) >= quantify.COLOUR_THRESHOLD
    tissue_heuristic = rgb.mean(axis=2) < 245.0

    # 7. Generate RGB segmentation overlay at exact original image dimensions
    ov_arr = rgb.astype(np.float32).copy()
    ov_arr[unet_mask] = 0.55 * ov_arr[unet_mask] + 0.45 * np.asarray([255, 40, 40], dtype=np.float32)
    ov_u8 = np.clip(ov_arr, 0, 255).astype(np.uint8)

    overlay_with_warning = draw_warning_banner(ov_u8, scale_status, rgb_status)
    comparison_panel = make_comparison_panel(rgb, ov_u8, colour_mask, scale_status, rgb_status)

    stem = safe_stem(tag or name)
    overlay_path = out_dir / f"SCRATCH_{stem}_OVERLAY.png"
    comparison_path = out_dir / f"SCRATCH_{stem}_COMPARISON.png"
    meta_path = out_dir / f"SCRATCH_{stem}_METADATA.json"

    png_tags = {
        "MODE": MODE_NAME,
        "WARNING": PROMINENT_WARNING,
        "SCALE_STATUS": scale_status,
        "STRICT_VALIDATION": strict_res["strict_validation_status"],
        "RGB_SCREEN": rgb_status,
    }
    write_png_with_metadata(overlay_path, overlay_with_warning, png_tags)
    write_png_with_metadata(comparison_path, comparison_panel, png_tags)

    runtime_sec = round(time.monotonic() - started, 3)

    metadata: dict[str, Any] = {
        "mode": MODE_NAME,
        "warning": PROMINENT_WARNING,
        "not_for_strict_validation": True,
        "scale_status": scale_status,
        "assumed_micrometres_per_pixel_for_inference": inference_mpp if input_mpp is None else None,
        "actual_micrometres_per_pixel": "NOT AVAILABLE" if input_mpp is None else float(input_mpp),
        "scale_note": scale_note,
        "strict_validation": strict_res,
        "input_name": name,
        "input_sha256": input_sha256,
        "original_input_preserved": True,
        "image_properties": img_meta,
        "rgb_screening": {
            "status": rgb_status,
            "unusual_features_abs_z_gt_3": unusual_features,
            "features": rgb_features,
            "z_scores": rgb_z,
            "training_rgb_stats_sha256": stats_sha256,
        },
        "model_execution": {
            "checkpoint_path": str(validate.CHECKPOINT),
            "checkpoint_sha256": ckpt_sha256,
            "device": str(device),
            "probability_threshold": quantify.PROBABILITY_THRESHOLD,
            "inference_dimensions_wh": [int(rgb.shape[1]), int(rgb.shape[0])],
            "overlay_dimensions_wh": list(overlay_with_warning.size),
            "raw_unet_mask_pixels": int(unet_mask.sum()),
            "raw_colour_mask_pixels": int(colour_mask.sum()),
            "raw_tissue_heuristic_pixels": int(tissue_heuristic.sum()),
            "total_image_pixels": int(unet_mask.size),
            "runtime_seconds": runtime_sec,
        },
        "outputs": {
            "overlay_path": str(overlay_path),
            "comparison_path": str(comparison_path),
            "metadata_path": str(meta_path),
        },
        "prohibited_claims_omitted": {
            "validated_fibrosis_percentage": "NOT PRODUCED — OFF-SCALE SCRATCH VISUALIZATION ONLY",
            "gene_predictions": "NOT PRODUCED",
            "clinical_interpretation": "NONE — RESEARCH VISUALIZATION ONLY — NOT VALIDATED",
        },
        "software_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pillow": PIL.__version__,
            "pytorch": torch.__version__,
        },
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return metadata


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Off-scale SCRATCH_VISUALIZATION mode (research visualization only).")
    parser.add_argument("--image", required=True, help="Path to input image (PNG, JPEG, or TIFF).")
    parser.add_argument("--mpp", type=float, default=None, help="Optional measured um/px; if omitted, uses ASSUMED — UNCALIBRATED.")
    parser.add_argument("--output-dir", default=str(SCRATCH_ROOT), help="Scratch output directory.")
    parser.add_argument("--tag", default=None, help="Optional output filename stem.")
    args = parser.parse_args(argv)

    print(f"*** {PROMINENT_WARNING} ***")
    meta = run_scratch_visualization(
        args.image,
        input_mpp=args.mpp,
        output_dir=args.output_dir,
        tag=args.tag,
    )
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
