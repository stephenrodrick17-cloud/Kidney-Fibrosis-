"""Module A — Comprehensive 15-check Image Quality Control & Stain Compatibility System."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml

from ingestion.loader import IngestedImage, SampleMetadata
from preprocessing.tiling import verify_no_double_rescaling
from provenance import ValidationMode

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass(frozen=True)
class QualityControlReport:
    image_quality_score: float  # 0 to 100
    stain_type: str
    stain_compatibility_status: str  # COMPATIBLE, EXPLORATORY_STAIN, UNSUPPORTED_STAIN
    collagen_quantification_allowed: bool
    unet_baseline_allowed: bool
    calibration_status: str  # VERIFIED, ANISOTROPIC_VERIFIED, OUT_OF_SCALE_RANGE, UNAVAILABLE
    mpp_x: float | None  # actual pixel spacing of analysed array
    mpp_y: float | None  # actual pixel spacing of analysed array
    scale_factor_x: float | None
    scale_factor_y: float | None
    tissue_suitability: str  # SUITABLE, LOW_TISSUE, UNSUITABLE
    tissue_fraction: float
    blur_laplacian_variance: float
    mean_brightness: float
    contrast_std: float
    mean_saturation: float
    overexposed_fraction: float
    underexposed_fraction: float
    artefact_fraction: float
    rgb_ood_status: str  # IN_RANGE, UNUSUAL, UNAVAILABLE
    rgb_ood_z_scores: dict[str, float]
    artefact_warnings: tuple[str, ...]
    processing_eligibility: ValidationMode
    refusal_reasons: tuple[str, ...]
    native_mpp_x: float | None = None
    native_mpp_y: float | None = None
    analysed_level: int | None = None
    level_downsample_x: float | None = None
    level_downsample_y: float | None = None
    mpp_scope: str = "native_single_level"  # native_single_level, preview_array, tiled_pyramid_level

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["processing_eligibility"] = self.processing_eligibility.value
        return payload


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def normalize_stain_key(raw_stain: str | None) -> str:
    if not raw_stain:
        return "unknown"
    s = raw_stain.strip().lower().replace("-", " ").replace("_", " ")
    if "masson" in s or s == "tric":
        return "massons_trichrome"
    if "sirius" in s or "picrosirius" in s:
        return "sirius_red"
    if "pas" in s or "periodic acid" in s:
        return "pas"
    if "h&e" in s or "he" == s or "hematoxylin" in s:
        return "he"
    if "tol" in s or "toluidine" in s:
        return "toluidine_blue"
    if "if" == s or "shg" in s or "fluores" in s or "codex" in s or "imc" in s:
        return "if_fluorescence"
    return "unknown"


def _finalize_qc_report(
    *,
    meta: SampleMetadata,
    ingested: IngestedImage,
    qc_cfg: dict[str, Any],
    stain_cfg: dict[str, Any],
    model_cfg: dict[str, Any],
    tissue_fraction: float,
    lap_var: float,
    mean_bright: float,
    contrast_std: float,
    mean_sat: float,
    overexp: float,
    underexp: float,
    artefact_frac: float,
    rgb_vals_6: np.ndarray,
    warnings_list: list[str],
    allow_scratch_mode: bool,
    allow_wsi_level_rescaling: bool,
    mpp_scope: str,
) -> QualityControlReport:
    refusals: list[str] = []

    if ingested.original_mode != "RGB":
        warnings_list.append(f"Input mode was '{ingested.original_mode}', converted to RGB.")

    # Verify the array carries actual downsampled MPP rather than level-0 native MPP on downsampled levels
    verify_no_double_rescaling(
        ingested.mpp_x,
        ingested.mpp_y,
        native_mpp_x=ingested.native_mpp_x,
        native_mpp_y=ingested.native_mpp_y,
        level_downsample_x=ingested.level_downsample_x,
        level_downsample_y=ingested.level_downsample_y,
    )

    if tissue_fraction < float(qc_cfg["min_tissue_fraction"]):
        tissue_suit = "LOW_TISSUE"
        refusals.append(f"Tissue fraction {tissue_fraction:.3f} is below minimum {qc_cfg['min_tissue_fraction']:.2f}.")
    else:
        tissue_suit = "SUITABLE"

    if lap_var < float(qc_cfg["min_laplacian_variance"]):
        warnings_list.append(f"Low focus heuristic (Laplacian variance {lap_var:.1f} < {qc_cfg['min_laplacian_variance']}).")
    if mean_bright < float(qc_cfg["min_mean_brightness"]):
        warnings_list.append(f"Image is very dark (mean brightness {mean_bright:.1f}).")
    if mean_bright > float(qc_cfg["max_mean_brightness"]):
        warnings_list.append(f"Image is very bright (mean brightness {mean_bright:.1f}).")
    if overexp > float(qc_cfg["max_overexposed_fraction"]):
        warnings_list.append(f"High white/overexposed area fraction ({overexp:.2f}).")
    if underexp > float(qc_cfg["max_underexposed_fraction"]):
        warnings_list.append(f"High dark/underexposed area fraction ({underexp:.2f}).")
    if contrast_std < float(qc_cfg["min_contrast_std"]):
        warnings_list.append(f"Low contrast (std {contrast_std:.1f}).")
    if artefact_frac > float(qc_cfg["max_artefact_fraction"]):
        warnings_list.append(f"Elevated dark/ink artefact fraction within tissue ({artefact_frac:.2f}).")

    # Calibration check strictly on the ACTUAL analysed array's (mpp_x, mpp_y)
    target_mpp = float(qc_cfg["target_mpp"])
    min_sf, max_sf = float(qc_cfg["min_scale_factor"]), float(qc_cfg["max_scale_factor"])
    if ingested.mpp_x is None or ingested.mpp_y is None:
        cal_status = "UNAVAILABLE"
        sfx = sfy = None
        reason_detail = ingested.calibration_invalid_reason or "Physical pixel spacing (um/px) is missing; uncalibrated images cannot produce physical areas."
        refusals.append(reason_detail)
    else:
        sfx = float(ingested.mpp_x) / target_mpp
        sfy = float(ingested.mpp_y) / target_mpp
        aniso = abs(float(ingested.mpp_x) - float(ingested.mpp_y)) > 1e-4
        in_range = (min_sf <= sfx <= max_sf) and (min_sf <= sfy <= max_sf)
        if not in_range:
            if ingested.is_wsi and allow_wsi_level_rescaling:
                cal_status = "ANISOTROPIC_VERIFIED" if aniso else "VERIFIED"
                warnings_list.append(
                    f"Selected WSI level {ingested.selected_level} scale factor ({sfx:.3f}x, {sfy:.3f}x) "
                    f"is outside [{min_sf}, {max_sf}]; single-pass LANCZOS rescaling to {target_mpp} um/px enabled."
                )
            else:
                cal_status = "OUT_OF_SCALE_RANGE"
                refusals.append(
                    f"Scale factor ({sfx:.3f}x, {sfy:.3f}x relative to {target_mpp} um/px) is outside [{min_sf}, {max_sf}]."
                )
        else:
            cal_status = "ANISOTROPIC_VERIFIED" if aniso else "VERIFIED"

    stain_key = normalize_stain_key(meta.stain_type)
    stain_policy = stain_cfg.get(stain_key, stain_cfg["unknown"])
    collagen_ok = bool(stain_policy.get("collagen_quantification_supported", False))
    unet_ok = bool(stain_policy.get("unet_baseline_supported", False))
    if stain_key == "unknown":
        stain_status = "UNSUPPORTED_STAIN"
        warnings_list.append("Stain is unknown/unverified; quantitative collagen measurement disabled.")
        if not allow_scratch_mode:
            refusals.append("Stain type is unknown/unverified; supply confirmed supported stain or use SCRATCH_VISUALIZATION.")
    elif not collagen_ok and not unet_ok:
        stain_status = "UNSUPPORTED_STAIN"
        refusals.append(f"Stain '{stain_policy['display_name']}' is unsupported for trichrome fibrosis or collagen quantification.")
    elif collagen_ok and not unet_ok:
        stain_status = "EXPLORATORY_STAIN"
        warnings_list.append(
            f"Stain '{stain_policy['display_name']}' supports experimental collagen quantification only; frozen trichrome U-Net is NOT compatible."
        )
    else:
        stain_status = "COMPATIBLE"

    ood_path = Path(model_cfg["ood_stats"]["path"])
    ood_z: dict[str, float] = {}
    if ood_path.is_file():
        ood_stats = json.loads(ood_path.read_text(encoding="utf-8"))
        means = np.asarray(ood_stats["mean"], dtype=np.float64)
        sds = np.asarray(ood_stats["sd"], dtype=np.float64)
        z_arr = (rgb_vals_6 - means) / sds
        ood_z = {str(k): round(float(v), 4) for k, v in zip(ood_stats["feature_names"], z_arr)}
        unusual = [k for k, v in ood_z.items() if abs(v) > float(qc_cfg["ood_abs_z_threshold"])]
        rgb_ood_status = "UNUSUAL" if unusual else "IN_RANGE"
        if unusual:
            warnings_list.append(f"RGB colour distribution differs >3 SDs from RENFAST training set on {unusual}.")
    else:
        rgb_ood_status = "UNAVAILABLE"

    score = 100.0
    if tissue_suit != "SUITABLE":
        score -= 40.0
    if lap_var < float(qc_cfg["min_laplacian_variance"]):
        score -= 20.0
    if cal_status == "UNAVAILABLE":
        score -= 20.0
    elif cal_status == "OUT_OF_SCALE_RANGE":
        score -= 15.0
    if stain_status != "COMPATIBLE":
        score -= 15.0
    if rgb_ood_status == "UNUSUAL":
        score -= 10.0
    if artefact_frac > float(qc_cfg["max_artefact_fraction"]):
        score -= 10.0
    score = max(0.0, round(score, 1))

    if refusals:
        mode = ValidationMode.SCRATCH_VISUALIZATION if (allow_scratch_mode and tissue_suit == "SUITABLE") else ValidationMode.REFUSED
    elif stain_status == "COMPATIBLE" and cal_status in ("VERIFIED", "ANISOTROPIC_VERIFIED"):
        mode = ValidationMode.EXPLORATORY if (rgb_ood_status == "UNUSUAL" or (ingested.is_wsi and allow_wsi_level_rescaling)) else ValidationMode.STRICT
    else:
        mode = ValidationMode.EXPLORATORY

    return QualityControlReport(
        image_quality_score=score,
        stain_type=stain_policy["display_name"],
        stain_compatibility_status=stain_status,
        collagen_quantification_allowed=collagen_ok and tissue_suit == "SUITABLE",
        unet_baseline_allowed=unet_ok and tissue_suit == "SUITABLE" and (mode in (ValidationMode.STRICT, ValidationMode.EXPLORATORY, ValidationMode.SCRATCH_VISUALIZATION)),
        calibration_status=cal_status,
        mpp_x=ingested.mpp_x,
        mpp_y=ingested.mpp_y,
        scale_factor_x=round(sfx, 4) if sfx is not None else None,
        scale_factor_y=round(sfy, 4) if sfy is not None else None,
        tissue_suitability=tissue_suit,
        tissue_fraction=round(tissue_fraction, 4),
        blur_laplacian_variance=round(lap_var, 2),
        mean_brightness=round(mean_bright, 2),
        contrast_std=round(contrast_std, 2),
        mean_saturation=round(mean_sat, 4),
        overexposed_fraction=round(overexp, 4),
        underexposed_fraction=round(underexp, 4),
        artefact_fraction=round(artefact_frac, 4),
        rgb_ood_status=rgb_ood_status,
        rgb_ood_z_scores=ood_z,
        artefact_warnings=tuple(warnings_list),
        processing_eligibility=mode,
        refusal_reasons=tuple(refusals),
        native_mpp_x=ingested.native_mpp_x,
        native_mpp_y=ingested.native_mpp_y,
        analysed_level=ingested.selected_level,
        level_downsample_x=ingested.level_downsample_x,
        level_downsample_y=ingested.level_downsample_y,
        mpp_scope=mpp_scope,
    )


def evaluate_quality_control(
    ingested: IngestedImage,
    metadata: SampleMetadata | None = None,
    *,
    allow_scratch_mode: bool = False,
    allow_wsi_level_rescaling: bool = False,
    qc_config_path: Path | None = None,
    stain_config_path: Path | None = None,
    model_config_path: Path | None = None,
) -> QualityControlReport:
    """Run all 15 quality, stain, calibration, and RGB screening checks on the actual array."""
    qc_cfg = _load_yaml(qc_config_path or CONFIG_DIR / "quality_control.yaml")["quality_control"]
    stain_cfg = _load_yaml(stain_config_path or CONFIG_DIR / "stain_config.yaml")["stains"]
    model_cfg = _load_yaml(model_config_path or CONFIG_DIR / "model_config.yaml")

    meta = metadata or SampleMetadata()
    if ingested.rgb_preview is None or ingested.rgb_preview.size == 0:
        raise ValueError("Cannot evaluate QC on empty preview image payload; use evaluate_tiled_quality_control for header-only WSI.")

    rgb = ingested.rgb_preview
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    tissue_mask = rgb.mean(axis=2) < float(qc_cfg["tissue_rgb_mean_threshold"])
    tissue_fraction = float(tissue_mask.mean())
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_bright = float(gray.mean())
    contrast_std = float(gray.std())
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    mean_sat = float(hsv[:, :, 1].mean() / 255.0)
    overexp = float((gray >= 250).mean())
    underexp = float((gray <= 25).mean())

    if tissue_mask.any():
        sat_norm = hsv[:, :, 1] / 255.0
        artefact_mask = tissue_mask & ((gray <= 20) | ((sat_norm > 0.85) & (hsv[:, :, 2] > 200)))
        artefact_frac = float(artefact_mask.sum() / tissue_mask.sum())
    else:
        artefact_frac = 0.0

    ch = np.moveaxis(rgb.astype(np.float64), 2, 0)
    rgb_vals = np.array([c.mean() for c in ch] + [c.std() for c in ch], dtype=np.float64)
    scope = "preview_array" if ingested.is_wsi else "native_single_level"

    return _finalize_qc_report(
        meta=meta,
        ingested=ingested,
        qc_cfg=qc_cfg,
        stain_cfg=stain_cfg,
        model_cfg=model_cfg,
        tissue_fraction=tissue_fraction,
        lap_var=lap_var,
        mean_bright=mean_bright,
        contrast_std=contrast_std,
        mean_sat=mean_sat,
        overexp=overexp,
        underexp=underexp,
        artefact_frac=artefact_frac,
        rgb_vals_6=rgb_vals,
        warnings_list=[],
        allow_scratch_mode=allow_scratch_mode,
        allow_wsi_level_rescaling=allow_wsi_level_rescaling,
        mpp_scope=scope,
    )


class TiledQcAccumulator:
    """Bounded-memory streaming QC accumulator over WSI tiles (O(1) tile RAM)."""

    def __init__(
        self,
        *,
        qc_config_path: Path | None = None,
        stain_config_path: Path | None = None,
        model_config_path: Path | None = None,
    ) -> None:
        self.qc_cfg = _load_yaml(qc_config_path or CONFIG_DIR / "quality_control.yaml")["quality_control"]
        self.stain_cfg = _load_yaml(stain_config_path or CONFIG_DIR / "stain_config.yaml")["stains"]
        self.model_cfg = _load_yaml(model_config_path or CONFIG_DIR / "model_config.yaml")
        self.thresh = float(self.qc_cfg["tissue_rgb_mean_threshold"])
        self.tile_count = 0
        self.total_px = 0
        self.tissue_px = 0
        self.artefact_px = 0
        self.overexp_px = 0
        self.underexp_px = 0
        self.sum_gray = 0.0
        self.sum_gray_sq = 0.0
        self.sum_sat = 0.0
        self.lap_var_sum = 0.0
        self.lap_var_count = 0
        self.sum_rgb = np.zeros(3, dtype=np.float64)
        self.sum_rgb_sq = np.zeros(3, dtype=np.float64)

    def update(self, tile: np.ndarray) -> None:
        """Ingest one RGB uint8 tile incrementally without retaining the pixel array."""
        self.tile_count += 1
        n = tile.shape[0] * tile.shape[1]
        self.total_px += n
        gray = cv2.cvtColor(tile, cv2.COLOR_RGB2GRAY)
        tmask = tile.mean(axis=2) < self.thresh
        t_cnt = int(tmask.sum())
        self.tissue_px += t_cnt
        hsv = cv2.cvtColor(tile, cv2.COLOR_RGB2HSV)
        if t_cnt > 0:
            sat_norm = hsv[:, :, 1] / 255.0
            amask = tmask & ((gray <= 20) | ((sat_norm > 0.85) & (hsv[:, :, 2] > 200)))
            self.artefact_px += int(amask.sum())
            self.lap_var_sum += float(cv2.Laplacian(gray, cv2.CV_64F).var())
            self.lap_var_count += 1
        self.overexp_px += int((gray >= 250).sum())
        self.underexp_px += int((gray <= 25).sum())
        g_f = gray.astype(np.float64)
        self.sum_gray += float(g_f.sum())
        self.sum_gray_sq += float((g_f * g_f).sum())
        self.sum_sat += float(hsv[:, :, 1].sum() / 255.0)
        t_f = tile.reshape(-1, 3).astype(np.float64)
        self.sum_rgb += t_f.sum(axis=0)
        self.sum_rgb_sq += (t_f * t_f).sum(axis=0)

    def finalize(
        self,
        ingested: IngestedImage,
        metadata: SampleMetadata | None = None,
        *,
        allow_scratch_mode: bool = False,
        allow_wsi_level_rescaling: bool = True,
    ) -> QualityControlReport:
        if self.tile_count == 0 or self.total_px == 0:
            raise ValueError("Cannot run tiled QC without at least one tile.")
        meta = metadata or SampleMetadata()
        denom = max(1, self.total_px)
        mean_bright = self.sum_gray / denom
        contrast_std = math.sqrt(max(0.0, (self.sum_gray_sq / denom) - (mean_bright * mean_bright)))
        rgb_means = self.sum_rgb / denom
        rgb_sds = np.sqrt(np.maximum(0.0, (self.sum_rgb_sq / denom) - (rgb_means * rgb_means)))
        rgb_vals = np.concatenate([rgb_means, rgb_sds])
        lap_var = (self.lap_var_sum / self.lap_var_count) if self.lap_var_count > 0 else 0.0

        return _finalize_qc_report(
            meta=meta,
            ingested=ingested,
            qc_cfg=self.qc_cfg,
            stain_cfg=self.stain_cfg,
            model_cfg=self.model_cfg,
            tissue_fraction=self.tissue_px / denom,
            lap_var=lap_var,
            mean_bright=mean_bright,
            contrast_std=contrast_std,
            mean_sat=self.sum_sat / denom,
            overexp=self.overexp_px / denom,
            underexp=self.underexp_px / denom,
            artefact_frac=(self.artefact_px / self.tissue_px) if self.tissue_px > 0 else 0.0,
            rgb_vals_6=rgb_vals,
            warnings_list=[],
            allow_scratch_mode=allow_scratch_mode,
            allow_wsi_level_rescaling=allow_wsi_level_rescaling,
            mpp_scope="tiled_pyramid_level",
        )


def evaluate_tiled_quality_control(
    ingested: IngestedImage,
    tile_arrays: Any,
    metadata: SampleMetadata | None = None,
    *,
    allow_scratch_mode: bool = False,
    allow_wsi_level_rescaling: bool = True,
    qc_config_path: Path | None = None,
    stain_config_path: Path | None = None,
    model_config_path: Path | None = None,
) -> QualityControlReport:
    """Aggregate exact pixel-weighted 15-check QC across a list or streaming iterator of WSI tiles."""
    acc = TiledQcAccumulator(
        qc_config_path=qc_config_path,
        stain_config_path=stain_config_path,
        model_config_path=model_config_path,
    )
    for tile in tile_arrays:
        acc.update(tile)
    return acc.finalize(
        ingested,
        metadata,
        allow_scratch_mode=allow_scratch_mode,
        allow_wsi_level_rescaling=allow_wsi_level_rescaling,
    )
