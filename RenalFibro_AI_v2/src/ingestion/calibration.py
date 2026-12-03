"""Dedicated Physical Optical Calibration Subsystem for RenalFibro-AI (Stage 5A).

Supports traceable physical pixel-spacing calibration (um/px) and exact unit conversions
from pixels -> um2 -> mm2 without ever silently substituting default MPP values:
- Valid scanner-provided MPP metadata (OpenSlide SVS/NDPI/MRXS/SCN/BIF).
- OME-XML PhysicalSizeX and PhysicalSizeY (with unit normalization to um).
- Classic TIFF XResolution / YResolution / ResolutionUnit tags.
- Stage-micrometer calibration measurements with propagated uncertainty.
- Explicit user-provided calibration with mandatory source and scope recording.
"""

from __future__ import annotations

import io
import math
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import tifffile


class CalibrationSource(str, Enum):
    HEADER_OPENSLIDE = "header_openslide"
    HEADER_OME_XML = "header_ome_xml"
    HEADER_TIFF = "header_tiff"
    STAGE_MICROMETER = "stage_micrometer"
    USER_SUPPLIED = "user_supplied"
    UNAVAILABLE = "UNAVAILABLE"


_OME_UNIT_TO_UM: dict[str, float] = {
    "µm": 1.0,
    "μm": 1.0,
    "um": 1.0,
    "micrometer": 1.0,
    "micrometre": 1.0,
    "mm": 1000.0,
    "millimeter": 1000.0,
    "millimetre": 1000.0,
    "cm": 10000.0,
    "m": 1_000_000.0,
    "nm": 1e-3,
    "nanometer": 1e-3,
    "nanometre": 1e-3,
}

# Physical plausibility bounds for brightfield/histopathology optical pixel spacing (um/px)
MIN_VALID_MPP_UM = 1e-4
MAX_VALID_MPP_UM = 1000.0


def is_valid_mpp(value: float | int | None) -> bool:
    """Return True iff `value` is a finite, strictly positive, physically plausible MPP (um/px)."""
    if value is None or isinstance(value, bool):
        return False
    try:
        v = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v) and (MIN_VALID_MPP_UM <= v <= MAX_VALID_MPP_UM)


@dataclass(frozen=True)
class StageMicrometerCalibration:
    """Traceable external optical calibration derived from a physical stage micrometer."""

    calibration_id: str
    known_distance_x_um: float
    measured_pixels_x: tuple[float, ...]
    known_distance_y_um: float | None = None
    measured_pixels_y: tuple[float, ...] | None = None
    calibrated_at_utc: str = ""
    micrometer_image_sha256: str | None = None
    instrument_id: str = ""
    objective_label: str = ""
    pixel_reading_tolerance_px: float = 0.5
    known_distance_tolerance_rel: float = 0.005  # 0.5% NIST/stage-slide ruling tolerance
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.calibration_id or not self.calibration_id.strip():
            raise ValueError("StageMicrometerCalibration requires a non-empty calibration_id.")
        if not math.isfinite(self.known_distance_x_um) or self.known_distance_x_um <= 0:
            raise ValueError(f"known_distance_x_um must be positive and finite, got {self.known_distance_x_um}.")
        if not self.measured_pixels_x:
            raise ValueError("measured_pixels_x must contain at least one positive pixel-span measurement.")
        for px in self.measured_pixels_x:
            if not math.isfinite(px) or px <= 0:
                raise ValueError(f"All measured_pixels_x must be positive and finite, got {px}.")
        if self.measured_pixels_y is not None:
            if not self.measured_pixels_y:
                raise ValueError("measured_pixels_y cannot be empty when supplied.")
            for py in self.measured_pixels_y:
                if not math.isfinite(py) or py <= 0:
                    raise ValueError(f"All measured_pixels_y must be positive and finite, got {py}.")
            ky = self.known_distance_y_um if self.known_distance_y_um is not None else self.known_distance_x_um
            if not math.isfinite(ky) or ky <= 0:
                raise ValueError(f"known_distance_y_um must be positive and finite, got {ky}.")


@dataclass(frozen=True)
class PhysicalCalibrationRecord:
    """Canonical physical calibration descriptor preserved through ingestion, QC, and reporting."""

    valid: bool
    mpp_x: float | None
    mpp_y: float | None
    calibration_source: str  # CalibrationSource value
    calibration_id: str | None = None
    calibrated_at_utc: str | None = None
    calibration_scope: str = "UNAVAILABLE"
    mpp_x_uncertainty_um: float | None = None
    mpp_y_uncertainty_um: float | None = None
    relative_area_uncertainty: float | None = None
    is_anisotropic: bool = False
    invalid_reason: str | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def calibrate_from_stage_micrometer(
    micrometer: StageMicrometerCalibration,
    *,
    scope: str = "external_stage_micrometer",
) -> PhysicalCalibrationRecord:
    """Compute anisotropic/isotropic MPP and propagated uncertainty from stage-micrometer readings."""
    px_arr = np.asarray(micrometer.measured_pixels_x, dtype=np.float64)
    mpp_x_vals = float(micrometer.known_distance_x_um) / px_arr
    mpp_x = float(np.mean(mpp_x_vals))
    mean_px_x = float(np.mean(px_arr))

    # Type A (repeatability) + Type B (reading tolerance & ruling tolerance) uncertainty
    rel_type_a_x = float(np.std(mpp_x_vals, ddof=1) / math.sqrt(len(mpp_x_vals))) / mpp_x if len(mpp_x_vals) > 1 else 0.0
    rel_read_x = float(micrometer.pixel_reading_tolerance_px) / max(1e-9, mean_px_x)
    rel_dist_x = max(0.0, float(micrometer.known_distance_tolerance_rel))
    rel_u_x = math.sqrt(rel_type_a_x**2 + rel_read_x**2 + rel_dist_x**2)
    u_x = mpp_x * rel_u_x

    if micrometer.measured_pixels_y is not None:
        ky = float(micrometer.known_distance_y_um if micrometer.known_distance_y_um is not None else micrometer.known_distance_x_um)
        py_arr = np.asarray(micrometer.measured_pixels_y, dtype=np.float64)
        mpp_y_vals = ky / py_arr
        mpp_y = float(np.mean(mpp_y_vals))
        mean_px_y = float(np.mean(py_arr))
        rel_type_a_y = float(np.std(mpp_y_vals, ddof=1) / math.sqrt(len(mpp_y_vals))) / mpp_y if len(mpp_y_vals) > 1 else 0.0
        rel_read_y = float(micrometer.pixel_reading_tolerance_px) / max(1e-9, mean_px_y)
        rel_u_y = math.sqrt(rel_type_a_y**2 + rel_read_y**2 + rel_dist_x**2)
        u_y = mpp_y * rel_u_y
    else:
        mpp_y = mpp_x
        rel_u_y = rel_u_x
        u_y = u_x

    if not (is_valid_mpp(mpp_x) and is_valid_mpp(mpp_y)):
        return PhysicalCalibrationRecord(
            valid=False,
            mpp_x=None,
            mpp_y=None,
            calibration_source=CalibrationSource.UNAVAILABLE.value,
            calibration_id=micrometer.calibration_id,
            calibrated_at_utc=micrometer.calibrated_at_utc or None,
            calibration_scope=scope,
            invalid_reason=f"Derived stage-micrometer MPP ({mpp_x}, {mpp_y}) is outside valid optical bounds.",
        )

    rel_area_u = math.sqrt(rel_u_x**2 + rel_u_y**2)
    cal_ts = micrometer.calibrated_at_utc or datetime.now(timezone.utc).isoformat()
    aniso = abs(mpp_x - mpp_y) > 1e-4

    return PhysicalCalibrationRecord(
        valid=True,
        mpp_x=round(mpp_x, 6),
        mpp_y=round(mpp_y, 6),
        calibration_source=CalibrationSource.STAGE_MICROMETER.value,
        calibration_id=micrometer.calibration_id,
        calibrated_at_utc=cal_ts,
        calibration_scope=scope,
        mpp_x_uncertainty_um=round(u_x, 6),
        mpp_y_uncertainty_um=round(u_y, 6),
        relative_area_uncertainty=round(rel_area_u, 6),
        is_anisotropic=aniso,
        notes=(
            f"Stage micrometer calibration '{micrometer.calibration_id}' "
            f"(instrument={micrometer.instrument_id or 'unspecified'}, "
            f"objective={micrometer.objective_label or 'unspecified'}, "
            f"n_x={len(px_arr)}, rel_area_u={rel_area_u*100:.2f}%)."
        ),
    )


def _parse_ome_xml_string(xml_text: str) -> tuple[float | None, float | None, str | None]:
    """Parse OME-XML Pixels/@PhysicalSizeX and @PhysicalSizeY into micrometres per pixel."""
    if not xml_text or "PhysicalSizeX" not in xml_text:
        return None, None, None
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return None, None, f"Malformed OME-XML metadata: {exc}"

    pixels_el = None
    for el in root.iter():
        tag_local = el.tag.split("}")[-1]
        if tag_local == "Pixels":
            pixels_el = el
            break
    if pixels_el is None:
        return None, None, None

    raw_x = pixels_el.attrib.get("PhysicalSizeX")
    raw_y = pixels_el.attrib.get("PhysicalSizeY")
    unit_x = (pixels_el.attrib.get("PhysicalSizeXUnit") or "µm").strip()
    unit_y = (pixels_el.attrib.get("PhysicalSizeYUnit") or unit_x).strip()

    if raw_x is None and raw_y is None:
        return None, None, None

    mult_x = _OME_UNIT_TO_UM.get(unit_x) or _OME_UNIT_TO_UM.get(unit_x.lower())
    mult_y = _OME_UNIT_TO_UM.get(unit_y) or _OME_UNIT_TO_UM.get(unit_y.lower())
    if mult_x is None or mult_y is None:
        return None, None, f"Unsupported OME-XML PhysicalSize unit: ({unit_x}, {unit_y})."

    try:
        vx = float(raw_x) * mult_x if raw_x is not None else None
        vy = float(raw_y) * mult_y if raw_y is not None else vx
    except ValueError:
        return None, None, f"Non-numeric OME-XML PhysicalSize values: ({raw_x}, {raw_y})."

    if not (is_valid_mpp(vx) and is_valid_mpp(vy)):
        return None, None, f"Invalid OME-XML PhysicalSize (<=0 or out of bounds): ({vx}, {vy})."
    return float(vx), float(vy), None


def extract_ome_xml_mpp(source: bytes | str | Path) -> tuple[float | None, float | None, str | None]:
    """Extract physical pixel spacing (um/px) from OME-TIFF OME-XML metadata if present."""
    try:
        buf: Any = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else str(source)
        with tifffile.TiffFile(buf) as tf:
            ome_xml = tf.ome_metadata
            if ome_xml:
                return _parse_ome_xml_string(ome_xml)
            # Fallback: inspect page 0 ImageDescription if it contains an OME block
            if tf.pages:
                desc = tf.pages[0].description or ""
                if "<OME" in desc and "PhysicalSizeX" in desc:
                    return _parse_ome_xml_string(desc)
    except Exception:
        return None, None, None
    return None, None, None


def extract_tiff_mpp_with_source(raw_bytes: bytes) -> tuple[float | None, float | None, str | None, str | None]:
    """Extract `(mpp_x, mpp_y, source_name, invalid_reason)` from OME-XML or classic TIFF tags."""
    ome_x, ome_y, ome_err = extract_ome_xml_mpp(raw_bytes)
    if ome_x is not None and ome_y is not None:
        return ome_x, ome_y, CalibrationSource.HEADER_OME_XML.value, None
    if ome_err is not None:
        return None, None, None, ome_err

    try:
        with tifffile.TiffFile(io.BytesIO(raw_bytes)) as tf:
            if not tf.pages:
                return None, None, None, None
            page = tf.pages[0]
            xres = page.tags.get("XResolution")
            yres = page.tags.get("YResolution")
            unit = page.tags.get("ResolutionUnit")
            if xres is None or unit is None:
                return None, None, None, None
            uval = int(unit.value)
            # TIFF ResolutionUnit: 2=inch (25400 um), 3=cm (10000 um)
            if uval == 2:
                um_per_unit = 25400.0
            elif uval == 3:
                um_per_unit = 10000.0
            else:
                return None, None, None, f"Unsupported TIFF ResolutionUnit={uval} (expected 2=inch or 3=cm)."

            def _ratio(v: Any) -> float:
                if isinstance(v, tuple):
                    if len(v) < 2 or float(v[1]) == 0.0:
                        return float("nan")
                    return float(v[0]) / float(v[1])
                return float(v)

            rx = _ratio(xres.value)
            ry = _ratio(yres.value) if yres is not None else rx
            if not (math.isfinite(rx) and math.isfinite(ry) and rx > 0 and ry > 0):
                return None, None, None, f"Invalid TIFF X/YResolution values: ({rx}, {ry})."

            mx = um_per_unit / rx
            my = um_per_unit / ry
            if not (is_valid_mpp(mx) and is_valid_mpp(my)):
                return None, None, None, f"TIFF-derived MPP ({mx}, {my}) is outside valid optical bounds."
            return mx, my, CalibrationSource.HEADER_TIFF.value, None
    except Exception as exc:
        return None, None, None, f"Failed to parse TIFF resolution tags: {exc}"


def resolve_physical_calibration(
    *,
    header_x: float | None = None,
    header_y: float | None = None,
    header_source: str | None = None,
    header_invalid_reason: str | None = None,
    stage_micrometer: StageMicrometerCalibration | None = None,
    user_mpp_x: float | None = None,
    user_mpp_y: float | None = None,
    calibration_id: str | None = None,
    calibrated_at_utc: str | None = None,
    calibration_scope: str = "",
) -> PhysicalCalibrationRecord:
    """Resolve physical pixel spacing with strict validation and explicit provenance (no silent defaults)."""
    # 1. Valid scanner/file header metadata
    if header_x is not None:
        hy_eff = header_y if header_y is not None else header_x
        if is_valid_mpp(header_x) and is_valid_mpp(hy_eff):
            mx, my = float(header_x), float(hy_eff)
            return PhysicalCalibrationRecord(
                valid=True,
                mpp_x=mx,
                mpp_y=my,
                calibration_source=header_source or CalibrationSource.HEADER_OPENSLIDE.value,
                calibration_id=calibration_id,
                calibrated_at_utc=calibrated_at_utc,
                calibration_scope=calibration_scope or "embedded_file_header",
                is_anisotropic=abs(mx - my) > 1e-4,
                notes="Resolved from verified embedded file header metadata.",
            )
        header_invalid_reason = (
            header_invalid_reason
            or f"Embedded header MPP ({header_x}, {header_y}) is invalid (zero, negative, NaN, or out of bounds)."
        )

    # 2. Traceable stage-micrometer external calibration
    if stage_micrometer is not None:
        return calibrate_from_stage_micrometer(
            stage_micrometer,
            scope=calibration_scope or "external_stage_micrometer",
        )

    # 3. Explicit user-supplied MPP (strictly validated; source & scope recorded)
    if user_mpp_x is not None or user_mpp_y is not None:
        ux = user_mpp_x if user_mpp_x is not None else user_mpp_y
        uy = user_mpp_y if user_mpp_y is not None else user_mpp_x
        if is_valid_mpp(ux) and is_valid_mpp(uy):
            mx, my = float(ux), float(uy)
            return PhysicalCalibrationRecord(
                valid=True,
                mpp_x=mx,
                mpp_y=my,
                calibration_source=CalibrationSource.USER_SUPPLIED.value,
                calibration_id=calibration_id,
                calibrated_at_utc=calibrated_at_utc,
                calibration_scope=calibration_scope or "user_supplied_explicit",
                is_anisotropic=abs(mx - my) > 1e-4,
                notes="Explicit user-supplied physical calibration; external optical verification recommended.",
            )
        return PhysicalCalibrationRecord(
            valid=False,
            mpp_x=None,
            mpp_y=None,
            calibration_source=CalibrationSource.UNAVAILABLE.value,
            calibration_id=calibration_id,
            calibrated_at_utc=calibrated_at_utc,
            calibration_scope="UNAVAILABLE",
            invalid_reason=f"User-supplied MPP ({user_mpp_x}, {user_mpp_y}) is invalid (must be finite and > 0).",
        )

    # 4. Missing or invalid calibration -> UNAVAILABLE (never invent default MPP)
    return PhysicalCalibrationRecord(
        valid=False,
        mpp_x=None,
        mpp_y=None,
        calibration_source=CalibrationSource.UNAVAILABLE.value,
        calibration_id=calibration_id,
        calibrated_at_utc=calibrated_at_utc,
        calibration_scope="UNAVAILABLE",
        invalid_reason=header_invalid_reason or "No valid embedded, stage-micrometer, or user-supplied physical MPP found.",
    )


def compute_physical_area(
    pixel_count: int | None,
    mpp_x: float | None,
    mpp_y: float | None,
    *,
    relative_area_uncertainty: float | None = None,
) -> tuple[float | None, float | None, float | None]:
    """Compute `(area_um2, area_mm2, area_uncertainty_mm2)` strictly from positive valid MPP."""
    if pixel_count is None or not (is_valid_mpp(mpp_x) and is_valid_mpp(mpp_y)):
        return None, None, None
    area_um2 = float(pixel_count) * float(mpp_x) * float(mpp_y)
    area_mm2 = area_um2 / 1_000_000.0
    if relative_area_uncertainty is not None and math.isfinite(relative_area_uncertainty) and relative_area_uncertainty >= 0:
        unc_mm2: float | None = area_mm2 * float(relative_area_uncertainty)
    else:
        unc_mm2 = None
    return area_um2, area_mm2, unc_mm2


def get_software_provenance() -> tuple[str, str]:
    """Return `(software_version, git_commit_short)` safely without failing outside a Git tree."""
    version = "2.1.0-stage5a"
    repo_root = Path(__file__).resolve().parents[2]
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=3,
        )
        commit = proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else "UNAVAILABLE"
    except Exception:
        commit = "UNAVAILABLE"
    return version, commit
