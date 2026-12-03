"""Tiled WSI and standard histology image loader preserving raw provenance & anisotropic MPP."""

from __future__ import annotations

import io
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import openslide
import tifffile
from PIL import Image, ImageOps, UnidentifiedImageError

from ingestion.calibration import (
    CalibrationSource,
    PhysicalCalibrationRecord,
    StageMicrometerCalibration,
    extract_ome_xml_mpp,
    extract_tiff_mpp_with_source,
    is_valid_mpp,
    resolve_physical_calibration,
)
from provenance import sha256_bytes, sha256_file

STANDARD_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}
WSI_EXTS = {".svs", ".ndpi", ".mrxs", ".scn", ".bif"}
PYRAMIDAL_TIFF_EXTS = {".tif", ".tiff"}
SUPPORTED_EXTS = STANDARD_IMAGE_EXTS | WSI_EXTS


@dataclass(frozen=True)
class SampleMetadata:
    specimen_id: str = ""
    stain_type: str = "unknown"
    scanner: str = ""
    magnification: str = ""
    user_mpp_x: float | None = None
    user_mpp_y: float | None = None
    section_info: str = ""
    acquisition_notes: str = ""
    stage_micrometer: StageMicrometerCalibration | None = None
    calibration_id: str | None = None
    calibrated_at_utc: str | None = None
    calibration_scope: str = ""


@dataclass(frozen=True)
class WsiTile:
    """Single tile extracted from a WSI pyramid level with full coordinate & MPP provenance."""

    tile_index: int
    selected_level: int
    level_downsample: float
    level_downsample_x: float
    level_downsample_y: float
    level_x: int
    level_y: int
    tile_w: int
    tile_h: int
    level0_x: int
    level0_y: int
    level0_w: int
    level0_h: int
    native_mpp_x: float | None
    native_mpp_y: float | None
    tile_mpp_x: float | None
    tile_mpp_y: float | None
    rgb_tile: np.ndarray

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "tile_index": self.tile_index,
            "selected_level": self.selected_level,
            "level_downsample": self.level_downsample,
            "level_downsample_x": self.level_downsample_x,
            "level_downsample_y": self.level_downsample_y,
            "level_x": self.level_x,
            "level_y": self.level_y,
            "tile_w": self.tile_w,
            "tile_h": self.tile_h,
            "level0_x": self.level0_x,
            "level0_y": self.level0_y,
            "level0_w": self.level0_w,
            "level0_h": self.level0_h,
            "native_mpp_x": self.native_mpp_x,
            "native_mpp_y": self.native_mpp_y,
            "tile_mpp_x": self.tile_mpp_x,
            "tile_mpp_y": self.tile_mpp_y,
        }


@dataclass(frozen=True)
class IngestedImage:
    source_name: str
    source_path: str | None
    input_sha256: str
    input_bytes: int
    image_format: str
    original_mode: str
    width: int  # native level-0 width
    height: int  # native level-0 height
    mpp_x: float | None  # actual X pixel spacing of rgb_preview (equals preview_mpp_x)
    mpp_y: float | None  # actual Y pixel spacing of rgb_preview (equals preview_mpp_y)
    mpp_source: str  # "header_openslide", "header_tiff", "user_supplied", "UNAVAILABLE"
    scanner_detected: str
    magnification_detected: str
    is_wsi: bool
    rgb_preview: np.ndarray | None
    notes: tuple[str, ...] = field(default_factory=tuple)
    # Explicit hierarchical resolution metadata separating level-0 vs selected preview array:
    native_mpp_x: float | None = None
    native_mpp_y: float | None = None
    selected_level: int | None = None
    level_downsample: float | None = None
    level_downsample_x: float | None = None
    level_downsample_y: float | None = None
    preview_mpp_x: float | None = None
    preview_mpp_y: float | None = None
    preview_width: int | None = None
    preview_height: int | None = None
    calibration_id: str | None = None
    calibrated_at_utc: str | None = None
    calibration_scope: str = ""
    calibration_uncertainty_rel: float | None = None
    calibration_invalid_reason: str | None = None

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "source_path": self.source_path,
            "input_sha256": self.input_sha256,
            "input_bytes": self.input_bytes,
            "image_format": self.image_format,
            "original_mode": self.original_mode,
            "width": self.width,
            "height": self.height,
            "preview_width": self.preview_width if self.preview_width is not None else self.width,
            "preview_height": self.preview_height if self.preview_height is not None else self.height,
            "mpp_x": self.mpp_x,
            "mpp_y": self.mpp_y,
            "native_mpp_x": self.native_mpp_x,
            "native_mpp_y": self.native_mpp_y,
            "selected_level": self.selected_level,
            "level_downsample": self.level_downsample,
            "level_downsample_x": self.level_downsample_x,
            "level_downsample_y": self.level_downsample_y,
            "preview_mpp_x": self.preview_mpp_x if self.preview_mpp_x is not None else self.mpp_x,
            "preview_mpp_y": self.preview_mpp_y if self.preview_mpp_y is not None else self.mpp_y,
            "mpp_source": self.mpp_source,
            "calibration_id": self.calibration_id,
            "calibrated_at_utc": self.calibrated_at_utc,
            "calibration_scope": self.calibration_scope,
            "calibration_uncertainty_rel": self.calibration_uncertainty_rel,
            "calibration_invalid_reason": self.calibration_invalid_reason,
            "scanner_detected": self.scanner_detected,
            "magnification_detected": self.magnification_detected,
            "is_wsi": self.is_wsi,
            "notes": list(self.notes),
        }


def _extract_tiff_mpp(raw_bytes: bytes) -> tuple[float | None, float | None]:
    mx, my, _, _ = extract_tiff_mpp_with_source(raw_bytes)
    return mx, my


def _to_rgb_uint8(im: Image.Image) -> tuple[np.ndarray, list[str]]:
    notes: list[str] = []
    im_t = ImageOps.exif_transpose(im)
    mode = im_t.mode
    if mode == "RGBA":
        bg = Image.new("RGBA", im_t.size, (255, 255, 255, 255))
        im_rgb = Image.alpha_composite(bg, im_t).convert("RGB")
        notes.append("RGBA alpha-composited onto white background.")
    elif mode != "RGB":
        im_rgb = im_t.convert("RGB")
        notes.append(f"Converted mode {mode} to RGB.")
    else:
        im_rgb = im_t
    return np.asarray(im_rgb, dtype=np.uint8).copy(), notes


def _is_multilevel_wsi(path: Path, ext: str) -> bool:
    if ext in WSI_EXTS:
        return True
    if ext in PYRAMIDAL_TIFF_EXTS:
        try:
            with openslide.OpenSlide(str(path)) as slide:
                return slide.level_count > 1
        except Exception:
            return False
    return False


def ingest_image(
    source: str | Path | bytes,
    metadata: SampleMetadata | None = None,
    *,
    source_name: str | None = None,
    wsi_target_mpp: float = 4.1,
    wsi_level: int | None = None,
    max_preview_pixels: int = 16_000_000,
    load_preview: bool = True,
) -> IngestedImage:
    """Ingest a standard RGB/RGBA image or WSI pyramid safely without conflating level-0 vs preview MPP."""
    meta = metadata or SampleMetadata()
    notes: list[str] = []

    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Input image missing: {path}")
        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTS:
            raise ValueError(f"Unsupported image extension '{ext}'.")
        name = source_name or path.name

        if _is_multilevel_wsi(path, ext):
            file_hash = sha256_file(path)
            file_size = path.stat().st_size
            with openslide.OpenSlide(str(path)) as slide:
                w, h = slide.dimensions
                props = slide.properties
                mpp_x_raw = props.get("openslide.mpp-x")
                mpp_y_raw = props.get("openslide.mpp-y")
                header_x = float(mpp_x_raw) if mpp_x_raw is not None else None
                header_y = float(mpp_y_raw) if mpp_y_raw is not None else None
                header_src = CalibrationSource.HEADER_OPENSLIDE.value if header_x is not None else None
                header_err: str | None = None
                if header_x is None and ext in PYRAMIDAL_TIFF_EXTS:
                    ome_x, ome_y, ome_err = extract_ome_xml_mpp(path)
                    if ome_x is not None and ome_y is not None:
                        header_x, header_y = ome_x, ome_y
                        header_src = CalibrationSource.HEADER_OME_XML.value
                    else:
                        header_err = ome_err
                scanner = str(props.get("aperio.ScanScope ID") or props.get("openslide.vendor") or "")
                mag = str(props.get("openslide.objective-power") or "")

                cal = resolve_physical_calibration(
                    header_x=header_x,
                    header_y=header_y,
                    header_source=header_src,
                    header_invalid_reason=header_err,
                    stage_micrometer=meta.stage_micrometer,
                    user_mpp_x=meta.user_mpp_x,
                    user_mpp_y=meta.user_mpp_y,
                    calibration_id=meta.calibration_id,
                    calibrated_at_utc=meta.calibrated_at_utc,
                    calibration_scope=meta.calibration_scope or "wsi_level0_header",
                )
                native_x, native_y, mpp_src = cal.mpp_x, cal.mpp_y, cal.calibration_source
                best_level = _select_wsi_level(
                    slide,
                    native_x,
                    native_y,
                    wsi_target_mpp,
                    max_preview_pixels,
                    requested_level=wsi_level,
                )
                lw, lh = slide.level_dimensions[best_level]
                ds_nom = float(slide.level_downsamples[best_level])
                ds_x = float(w) / float(lw)
                ds_y = float(h) / float(lh)
                preview_mpp_x = native_x * ds_x if native_x is not None else None
                preview_mpp_y = native_y * ds_y if native_y is not None else None

                if load_preview:
                    if lw * lh > max_preview_pixels:
                        raise ValueError(
                            f"Selected WSI level {best_level} ({lw}x{lh}={lw*lh} px) exceeds "
                            f"max_preview_pixels={max_preview_pixels}; use tiled WSI processing instead."
                        )
                    region = slide.read_region((0, 0), best_level, (lw, lh)).convert("RGB")
                    rgb_preview: np.ndarray | None = np.asarray(region, dtype=np.uint8).copy()
                    notes.append(
                        f"WSI preview read from pyramid level {best_level} ({lw}x{lh}, ds=({ds_x:.4f}, {ds_y:.4f}))."
                    )
                else:
                    rgb_preview = None
                    notes.append(
                        f"WSI header-only ingest for tiled level {best_level} ({lw}x{lh}, ds=({ds_x:.4f}, {ds_y:.4f}))."
                    )

                return IngestedImage(
                    source_name=name,
                    source_path=str(path),
                    input_sha256=file_hash,
                    input_bytes=file_size,
                    image_format=ext.lstrip(".").upper(),
                    original_mode="RGB",
                    width=int(w),
                    height=int(h),
                    mpp_x=preview_mpp_x,
                    mpp_y=preview_mpp_y,
                    mpp_source=mpp_src,
                    scanner_detected=scanner,
                    magnification_detected=mag,
                    is_wsi=True,
                    rgb_preview=rgb_preview,
                    notes=tuple(notes),
                    native_mpp_x=native_x,
                    native_mpp_y=native_y,
                    selected_level=best_level,
                    level_downsample=ds_nom,
                    level_downsample_x=ds_x,
                    level_downsample_y=ds_y,
                    preview_mpp_x=preview_mpp_x,
                    preview_mpp_y=preview_mpp_y,
                    preview_width=int(lw),
                    preview_height=int(lh),
                    calibration_id=cal.calibration_id,
                    calibrated_at_utc=cal.calibrated_at_utc,
                    calibration_scope=cal.calibration_scope,
                    calibration_uncertainty_rel=cal.relative_area_uncertainty,
                    calibration_invalid_reason=cal.invalid_reason,
                )

        raw_bytes = path.read_bytes()
    else:
        raw_bytes = source
        name = source_name or "uploaded_image"

    input_hash = sha256_bytes(raw_bytes)
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            fmt = (im.format or "UNKNOWN").upper()
            orig_mode = im.mode
            w, h = im.size
            if w <= 0 or h <= 0:
                raise ValueError("Invalid image dimensions.")
            im.load()
            rgb, conv_notes = _to_rgb_uint8(im)
            notes.extend(conv_notes)
    except (OSError, UnidentifiedImageError) as exc:
        raise ValueError(f"Unreadable or corrupt image: {exc}") from exc

    if fmt == "TIFF":
        hx, hy, hsrc, herr = extract_tiff_mpp_with_source(raw_bytes)
    else:
        hx, hy, hsrc, herr = None, None, None, None
    cal = resolve_physical_calibration(
        header_x=hx,
        header_y=hy,
        header_source=hsrc,
        header_invalid_reason=herr,
        stage_micrometer=meta.stage_micrometer,
        user_mpp_x=meta.user_mpp_x,
        user_mpp_y=meta.user_mpp_y,
        calibration_id=meta.calibration_id,
        calibrated_at_utc=meta.calibrated_at_utc,
        calibration_scope=meta.calibration_scope or ("embedded_tiff_header" if hsrc else ""),
    )
    mpp_x, mpp_y, mpp_src = cal.mpp_x, cal.mpp_y, cal.calibration_source
    return IngestedImage(
        source_name=name,
        source_path=str(source) if isinstance(source, (str, Path)) else None,
        input_sha256=input_hash,
        input_bytes=len(raw_bytes),
        image_format=fmt,
        original_mode=orig_mode,
        width=int(w),
        height=int(h),
        mpp_x=mpp_x,
        mpp_y=mpp_y,
        mpp_source=mpp_src,
        scanner_detected=meta.scanner,
        magnification_detected=meta.magnification,
        is_wsi=False,
        rgb_preview=rgb,
        notes=tuple(notes),
        native_mpp_x=mpp_x,
        native_mpp_y=mpp_y,
        selected_level=0,
        level_downsample=1.0,
        level_downsample_x=1.0,
        level_downsample_y=1.0,
        preview_mpp_x=mpp_x,
        preview_mpp_y=mpp_y,
        preview_width=int(w),
        preview_height=int(h),
        calibration_id=cal.calibration_id,
        calibrated_at_utc=cal.calibrated_at_utc,
        calibration_scope=cal.calibration_scope,
        calibration_uncertainty_rel=cal.relative_area_uncertainty,
        calibration_invalid_reason=cal.invalid_reason,
    )


def _resolve_mpp(
    header_x: float | None,
    header_y: float | None,
    meta: SampleMetadata,
    *,
    tiff_header: bool = False,
) -> tuple[float | None, float | None, str]:
    cal = resolve_physical_calibration(
        header_x=header_x,
        header_y=header_y,
        header_source=(CalibrationSource.HEADER_TIFF.value if tiff_header else CalibrationSource.HEADER_OPENSLIDE.value),
        stage_micrometer=meta.stage_micrometer,
        user_mpp_x=meta.user_mpp_x,
        user_mpp_y=meta.user_mpp_y,
        calibration_id=meta.calibration_id,
        calibrated_at_utc=meta.calibrated_at_utc,
        calibration_scope=meta.calibration_scope,
    )
    return cal.mpp_x, cal.mpp_y, cal.calibration_source


def _select_wsi_level(
    slide: openslide.OpenSlide,
    base_mpp_x: float | None,
    base_mpp_y: float | None,
    target_mpp: float,
    max_pixels: int,
    *,
    requested_level: int | None = None,
) -> int:
    if requested_level is not None:
        if not (0 <= requested_level < slide.level_count):
            raise ValueError(
                f"Requested WSI level {requested_level} out of bounds [0, {slide.level_count - 1}]."
            )
        return requested_level

    candidates = []
    for lvl, (lw, lh) in enumerate(slide.level_dimensions):
        if lw * lh <= max_pixels:
            candidates.append(lvl)
    if not candidates:
        return slide.level_count - 1
    if base_mpp_x is None or base_mpp_x <= 0:
        return candidates[-1]
    by = base_mpp_y if (base_mpp_y and base_mpp_y > 0) else base_mpp_x
    geom_base_mpp = math.sqrt(base_mpp_x * by)
    target_ds = max(1.0, target_mpp / geom_base_mpp)
    return min(candidates, key=lambda lvl: abs(float(slide.level_downsamples[lvl]) - target_ds))


def select_wsi_level_for_target_mpp(
    wsi_path: str | Path,
    *,
    target_mpp: float = 4.1,
    requested_level: int | None = None,
    user_mpp_x: float | None = None,
    user_mpp_y: float | None = None,
    stage_micrometer: StageMicrometerCalibration | None = None,
) -> tuple[int, tuple[int, int], tuple[int, int], float, float, float, float | None, float | None]:
    """Return `(level, native_dims, level_dims, ds_nom, ds_x, ds_y, native_mpp_x, native_mpp_y)` without pixel load."""
    wsi_p = Path(wsi_path)
    with openslide.OpenSlide(str(wsi_p)) as slide:
        w0, h0 = slide.dimensions
        props = slide.properties
        hx = float(props.get("openslide.mpp-x")) if props.get("openslide.mpp-x") is not None else None
        hy = float(props.get("openslide.mpp-y")) if props.get("openslide.mpp-y") is not None else None
        hsrc = CalibrationSource.HEADER_OPENSLIDE.value if hx is not None else None
        if hx is None and wsi_p.suffix.lower() in PYRAMIDAL_TIFF_EXTS:
            ox, oy, _ = extract_ome_xml_mpp(wsi_p)
            if ox is not None and oy is not None:
                hx, hy, hsrc = ox, oy, CalibrationSource.HEADER_OME_XML.value
        cal = resolve_physical_calibration(
            header_x=hx,
            header_y=hy,
            header_source=hsrc,
            stage_micrometer=stage_micrometer,
            user_mpp_x=user_mpp_x,
            user_mpp_y=user_mpp_y,
        )
        nx, ny = cal.mpp_x, cal.mpp_y

        if requested_level is not None:
            if not (0 <= requested_level < slide.level_count):
                raise ValueError(
                    f"Requested WSI level {requested_level} out of bounds [0, {slide.level_count - 1}]."
                )
            lvl = requested_level
        elif nx and nx > 0:
            geom_base = math.sqrt(nx * (ny if ny and ny > 0 else nx))
            desired_ds = max(1.0, target_mpp / geom_base)
            lvl = min(range(slide.level_count), key=lambda l: abs(float(slide.level_downsamples[l]) - desired_ds))
        else:
            lvl = slide.level_count - 1

        lw, lh = slide.level_dimensions[lvl]
        ds_nom = float(slide.level_downsamples[lvl])
        ds_x = float(w0) / float(lw)
        ds_y = float(h0) / float(lh)
        return lvl, (int(w0), int(h0)), (int(lw), int(lh)), ds_nom, ds_x, ds_y, nx, ny


def iter_wsi_tile_records(
    wsi_path: str | Path,
    *,
    tile_size: int = 512,
    target_mpp: float = 4.1,
    wsi_level: int | None = None,
    user_mpp_x: float | None = None,
    user_mpp_y: float | None = None,
    stage_micrometer: StageMicrometerCalibration | None = None,
) -> Iterator[WsiTile]:
    """Yield `WsiTile` objects carrying level coordinates, level-0 coordinates, and exact `(tile_mpp_x, tile_mpp_y)`."""
    lvl, (w0, h0), (lw, lh), ds_nom, ds_x, ds_y, nx, ny = select_wsi_level_for_target_mpp(
        wsi_path,
        target_mpp=target_mpp,
        requested_level=wsi_level,
        user_mpp_x=user_mpp_x,
        user_mpp_y=user_mpp_y,
        stage_micrometer=stage_micrometer,
    )
    tile_mpp_x = (nx * ds_x) if is_valid_mpp(nx) else None
    tile_mpp_y = (ny * ds_y) if is_valid_mpp(ny) else None

    idx = 0
    with openslide.OpenSlide(str(wsi_path)) as slide:
        for top in range(0, lh, tile_size):
            for left in range(0, lw, tile_size):
                tw = min(tile_size, lw - left)
                th = min(tile_size, lh - top)
                l0_x = int(round(left * ds_x))
                l0_y = int(round(top * ds_y))
                l0_w = int(round(tw * ds_x))
                l0_h = int(round(th * ds_y))
                reg = slide.read_region((l0_x, l0_y), lvl, (tw, th)).convert("RGB")
                yield WsiTile(
                    tile_index=idx,
                    selected_level=lvl,
                    level_downsample=ds_nom,
                    level_downsample_x=ds_x,
                    level_downsample_y=ds_y,
                    level_x=left,
                    level_y=top,
                    tile_w=tw,
                    tile_h=th,
                    level0_x=l0_x,
                    level0_y=l0_y,
                    level0_w=l0_w,
                    level0_h=l0_h,
                    native_mpp_x=nx,
                    native_mpp_y=ny,
                    tile_mpp_x=tile_mpp_x,
                    tile_mpp_y=tile_mpp_y,
                    rgb_tile=np.asarray(reg, dtype=np.uint8).copy(),
                )
                idx += 1


def iter_wsi_tiles(
    wsi_path: str | Path,
    tile_size: int = 512,
    target_mpp: float = 4.1,
    *,
    wsi_level: int | None = None,
) -> Iterator[tuple[int, int, int, int, np.ndarray, tuple[float, float]]]:
    """Yield `(level_x, level_y, tw, th, rgb_tile, (tile_mpp_x, tile_mpp_y))` without full-slide RAM load."""
    for wt in iter_wsi_tile_records(wsi_path, tile_size=tile_size, target_mpp=target_mpp, wsi_level=wsi_level):
        mx = wt.tile_mpp_x if wt.tile_mpp_x is not None else float("nan")
        my = wt.tile_mpp_y if wt.tile_mpp_y is not None else float("nan")
        yield wt.level_x, wt.level_y, wt.tile_w, wt.tile_h, wt.rgb_tile, (mx, my)
