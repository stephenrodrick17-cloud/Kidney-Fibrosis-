"""RenalFibro-AI — Collagen-measurement validation study (Masson's trichrome).

Determines whether the system produces a reliable COLLAGEN-ASSOCIATED measurement
(stain-derived area / optical density) rather than merely a fibrosis segmentation mask,
keeping the two estimation pathways strictly separate:

  P1  AI fibrosis-region estimation          -> frozen U-Net binary mask + fibrosis area %
  P2  Classical collagen-associated estimate -> Ruifrok-Johnston OD + Lab-blueness + masked Otsu

NO model is trained or modified: the frozen baseline is loaded read-only under SHA-256
verification.  No biochemical collagen is ever inferred from a histochemical stain.

Outputs (machine-readable CSV + JSON) are written next to this script.

Usage:
    C:\\Users\\asus\\python.exe run_collagen_validation.py --out . --seed 20261230
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

# --------------------------------------------------------------------------- #
# Paths / import of the shipped application (read-only)
# --------------------------------------------------------------------------- #
V2 = Path(r"D:\patent\RenalFibro_AI_v2")
SRC = V2 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

DATA = Path(r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST")
IMAGES = DATA / "IMAGES"
MASKS = DATA / "MANUAL_FIBROSIS"

from ingestion.loader import SampleMetadata, ingest_image  # noqa: E402
from quality_control.qc_engine import evaluate_quality_control  # noqa: E402
from fibrosis_segmentation.baseline_loader import (  # noqa: E402
    load_verified_baseline_unet,
    predict_probability_map,
)
from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics  # noqa: E402
from collagen_quantification.quantifier import quantify_collagen_staining  # noqa: E402
from preprocessing.stain_deconv import (  # noqa: E402
    compute_tissue_and_artefact_masks,
    deconvolve_stain_od,
    normalize_reinhard,
)
from measurement.engine import compute_mask_spatial_agreement  # noqa: E402

TARGET_MPP = 4.1
THRESHOLD = 0.5
TILE = 512
NOMINAL_MPP = 4.1  # ANALYSIS-ASSUMPTION-1; used ONLY for flagged nominal absolute area
ERROR_THRESHOLD_PP = 5.0  # operating point for the (cross-quantity) reliability label
DISAGREEMENT_PP_THRESHOLD = 15.0

# --------------------------------------------------------------------------- #
# Perturbations (stain-variation + image-quality families)
# --------------------------------------------------------------------------- #
VARIANT_ORDER = [
    "clean",
    "blue08", "blue12", "hue20",          # stain variation
    "blur2", "blur4",                      # image quality / focus
    "noise15", "noise25",                  # image quality / sensor noise
    "jpeg30", "jpeg10",                    # image quality / compression
    "bright_m40", "bright_p40",            # illumination
    "gamma06", "gamma16",                  # contrast / tone
    "downup05",                            # resampling
]
PERTURBATION_FAMILY = {
    "clean": "baseline",
    "blue08": "stain_variation", "blue12": "stain_variation", "hue20": "stain_variation",
    "blur2": "blur", "blur4": "blur",
    "noise15": "noise", "noise25": "noise",
    "jpeg30": "compression", "jpeg10": "compression",
    "bright_m40": "illumination", "bright_p40": "illumination",
    "gamma06": "contrast", "gamma16": "contrast",
    "downup05": "resampling",
}
QUALITY_FAMILIES = {"blur", "noise", "compression", "illumination", "contrast", "resampling"}
STAIN_FAMILIES = {"stain_variation"}

COLLAGEN_ABLATIONS = ["no_od", "no_lab", "no_otsu", "wrong_matrix", "whole_image", "reinhard"]


def _apply_variant(rgb: np.ndarray, name: str, rng: np.random.Generator) -> np.ndarray:
    """Return a photometric perturbation of an RGB uint8 array (geometry preserved)."""
    x = rgb.astype(np.float32)
    if name == "clean":
        return rgb.copy()
    if name == "blur2":
        return cv2.GaussianBlur(rgb, (0, 0), 2.0)
    if name == "blur4":
        return cv2.GaussianBlur(rgb, (0, 0), 4.0)
    if name in ("noise15", "noise25"):
        sigma = 15.0 if name == "noise15" else 25.0
        return np.clip(x + rng.normal(0.0, sigma, x.shape), 0, 255).astype(np.uint8)
    if name == "bright_m40":
        return np.clip(x - 40.0, 0, 255).astype(np.uint8)
    if name == "bright_p40":
        return np.clip(x + 40.0, 0, 255).astype(np.uint8)
    if name in ("gamma06", "gamma16"):
        g = 0.6 if name == "gamma06" else 1.6
        return np.clip(255.0 * ((x / 255.0) ** g), 0, 255).astype(np.uint8)
    if name in ("jpeg30", "jpeg10"):
        q = 30 if name == "jpeg30" else 10
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [int(cv2.IMWRITE_JPEG_QUALITY), q])
        return cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    if name in ("blue08", "blue12"):
        f = 0.8 if name == "blue08" else 1.2
        y = x.copy()
        y[:, :, 2] = np.clip(y[:, :, 2] * f, 0, 255)  # trichrome collagen chromophore = blue (RGB idx 2)
        return y.astype(np.uint8)
    if name == "hue20":
        y = np.clip(x, 0, 255).astype(np.uint8)
        hsv = cv2.cvtColor(y, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[:, :, 0] = np.mod(hsv[:, :, 0] + (20.0 / 360.0) * 180.0, 180.0)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    if name == "downup05":
        h, w = rgb.shape[:2]
        small = cv2.resize(rgb, (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    raise ValueError(f"unknown variant {name}")


def _png_bytes(rgb: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    if not ok:
        raise RuntimeError("PNG encode failed")
    return buf.tobytes()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --------------------------------------------------------------------------- #
# Classical collagen pathway — shipped full method + component ablations
# --------------------------------------------------------------------------- #
def _otsu_on_masked_values(values: np.ndarray, mask: np.ndarray, *, min_thresh: float) -> float:
    """Replica of the shipped masked-Otsu threshold selector (collagen_quantification.quantifier)."""
    masked = values[mask]
    if masked.size < 16:
        return min_thresh
    lo = float(masked.min())
    hi = float(masked.max())
    if hi - lo < 1e-6:
        return min_thresh
    scaled = np.clip(((masked - lo) / (hi - lo)) * 255.0, 0, 255).astype(np.uint8)
    otsu_byte, _ = cv2.threshold(scaled.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thresh = lo + (float(otsu_byte) / 255.0) * (hi - lo)
    return max(min_thresh, thresh)


def _collagen_confusion(score_terms, tissue_mask, *, use_od=True, use_lab=True, use_otsu=True,
                        matrix="massons_trichrome"):
    """Build a trichrome collagen mask with individual components toggled (ablation core)."""
    rgb = score_terms["rgb"]
    lab = score_terms["lab"]
    rgb_i = score_terms["rgb_i"]
    if use_od:
        deconv = deconvolve_stain_od(rgb, matrix)
        od_map = deconv.collagen_od_map
        od_term = np.clip(od_map / 1.0, 0.0, 1.0)
    else:
        od_map = np.clip((rgb_i[:, :, 2] - rgb_i[:, :, 0]) / 80.0, 0.0, 1.0).astype(np.float32)
        od_term = od_map
    blueness = np.clip((128.0 - lab[:, :, 2]) / 45.0, 0.0, 1.0)
    score = np.clip(0.65 * od_term + (0.35 * blueness if use_lab else 0.0), 0.0, 1.0)
    blue_dom = (rgb_i[:, :, 2] - rgb_i[:, :, 0] >= 2) & (rgb_i[:, :, 2] >= rgb_i[:, :, 1] - 12)
    if use_otsu:
        thresh = _otsu_on_masked_values(score, tissue_mask & blue_dom, min_thresh=0.14)
    else:
        thresh = 0.14
    mask = tissue_mask & blue_dom & (score >= thresh)
    return mask, score.astype(np.float32), od_map.astype(np.float32), float(thresh)


def collagen_ablation_masks(rgb: np.ndarray, eligible: np.ndarray) -> dict[str, dict]:
    """Return {ablation_name: {mask, frac, od_mean_positive, od_p90_tissue}} for one image.

    'full' is the shipped shipped quantifier output (reference for component attribution).
    """
    full = quantify_collagen_staining(rgb, "massons_trichrome", eligible_tissue_mask=eligible)
    tissue_px = max(1, int(eligible.sum()))
    out: dict[str, dict] = {
        "full": {
            "mask": full.collagen_mask if full.collagen_mask is not None else np.zeros_like(eligible),
            "frac": float(full.stained_area_fraction_eligible_tissue or 0.0),
            "od_mean_positive": float(full.mean_collagen_od_in_positive or 0.0),
            "od_p90_tissue": float(full.p90_collagen_od_in_tissue or 0.0),
        }
    }
    terms = {
        "rgb": rgb,
        "rgb_i": rgb.astype(np.int32),
        "lab": cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32),
    }

    def _pack(mask, score, od_map):
        pos = mask.any()
        od_in_tissue = od_map[eligible]
        return {
            "mask": mask,
            "frac": float(mask.sum()) / float(tissue_px),
            "od_mean_positive": float(od_map[mask].mean()) if pos else 0.0,
            "od_p90_tissue": float(np.percentile(od_in_tissue, 90)) if od_in_tissue.size else 0.0,
        }

    m, s, o, _ = _collagen_confusion(terms, eligible, use_od=False)
    out["no_od"] = _pack(m, s, o)
    m, s, o, _ = _collagen_confusion(terms, eligible, use_lab=False)
    out["no_lab"] = _pack(m, s, o)
    m, s, o, _ = _collagen_confusion(terms, eligible, use_otsu=False)
    out["no_otsu"] = _pack(m, s, o)
    # negative control: apply the WRONG (Sirius Red) deconvolution matrix, keep trichrome logic
    m, s, o, _ = _collagen_confusion(terms, eligible, matrix="sirius_red")
    out["wrong_matrix"] = _pack(m, s, o)

    # whole-image denominator (no eligible-tissue restriction)
    whole = np.ones_like(eligible, dtype=bool)
    full_whole = quantify_collagen_staining(rgb, "massons_trichrome", eligible_tissue_mask=whole)
    out["whole_image"] = {
        "mask": full_whole.collagen_mask if full_whole.collagen_mask is not None else np.zeros_like(eligible),
        "frac": float(full_whole.stained_area_fraction_eligible_tissue or 0.0),
        "od_mean_positive": float(full_whole.mean_collagen_od_in_positive or 0.0),
        "od_p90_tissue": float(full_whole.p90_collagen_od_in_tissue or 0.0),
    }
    # Reinhard Lab normalisation then the shipped full method
    rgb_norm = normalize_reinhard(rgb)
    full_norm = quantify_collagen_staining(rgb_norm, "massons_trichrome", eligible_tissue_mask=eligible)
    out["reinhard"] = {
        "mask": full_norm.collagen_mask if full_norm.collagen_mask is not None else np.zeros_like(eligible),
        "frac": float(full_norm.stained_area_fraction_eligible_tissue or 0.0),
        "od_mean_positive": float(full_norm.mean_collagen_od_in_positive or 0.0),
        "od_p90_tissue": float(full_norm.p90_collagen_od_in_tissue or 0.0),
    }
    return out


# --------------------------------------------------------------------------- #
# Reference annotation
# --------------------------------------------------------------------------- #
def load_gt(stem: str, shape: tuple[int, int]) -> np.ndarray:
    gt = cv2.imread(str(MASKS / f"{stem}.tif"), cv2.IMREAD_UNCHANGED)
    if gt is None:
        raise FileNotFoundError(f"GT fibrosis mask missing for {stem}")
    if gt.ndim == 3:
        gt = gt[:, :, 0]
    g = gt > 0
    if g.shape != shape:
        g = cv2.resize(g.astype(np.uint8), (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    return g


# --------------------------------------------------------------------------- #
# Core per-image measurement
# --------------------------------------------------------------------------- #
def measure(
    rgb: np.ndarray,
    *,
    stain: str,
    nominal_mpp: float | None,
    source,
    source_name: str,
    model,
    ckpt_sha: str,
) -> dict:
    """Run P1 (U-Net fibrosis) + P2 (classical collagen) on one RGB array; keep them separate."""
    meta = SampleMetadata(specimen_id=source_name, stain_type=stain, user_mpp_x=nominal_mpp, user_mpp_y=nominal_mpp)
    ing = ingest_image(source, meta, source_name=source_name)
    qc = evaluate_quality_control(ing, meta)

    tg = compute_tissue_and_artefact_masks(rgb)
    eligible = tg["tissue_eligible_mask"]
    eligible_px = max(1, int(eligible.sum()))

    # P1 — AI fibrosis
    inf = predict_probability_map(
        rgb, model=model, source_mpp_x=ing.mpp_x, source_mpp_y=ing.mpp_y,
        target_mpp=TARGET_MPP, threshold=THRESHOLD, tile_size=TILE, device="cpu",
        checkpoint_sha256_override=ckpt_sha,
    )
    fib_mask = inf.binary_mask_preview
    ai_frac = 100.0 * int(np.logical_and(fib_mask, eligible).sum()) / eligible_px

    # P2 — classical collagen-associated (declared stain controls refusal / proxy status)
    col = quantify_collagen_staining(rgb, stain, eligible_tissue_mask=eligible,
                                     allow_exploratory_proxy=True)
    col_mask = col.collagen_mask if col.collagen_mask is not None else np.zeros_like(eligible)
    col_mask = np.logical_and(col_mask, eligible)
    col_frac = 100.0 * int(col_mask.sum()) / eligible_px

    # spatial overlap between the two DIFFERENT quantities
    agree = compute_mask_spatial_agreement(fib_mask, col_mask, eligible,
                                           disagreement_pp_threshold=DISAGREEMENT_PP_THRESHOLD)

    # OD saturation is only meaningful when the calibrated OD pathway actually ran
    od_sat_frac = 0.0
    if col.status == "COMPLETED":
        od_tissue = deconvolve_stain_od(rgb, "massons_trichrome").collagen_od_map[eligible]
        if od_tissue.size:
            od_sat_frac = float(np.mean(od_tissue >= 3.999))

    return dict(
        ing=ing, qc=qc, eligible=eligible, eligible_px=eligible_px,
        ai_frac=ai_frac, col_frac=col_frac, col_mask=col_mask, fib_mask=fib_mask,
        col=col, agree=agree,
        col_status=col.status,
        od_mean_positive=float(col.mean_collagen_od_in_positive or 0.0),
        od_p90_tissue=float(col.p90_collagen_od_in_tissue or 0.0),
        od_max_tissue=float(col.max_collagen_od_in_tissue or 0.0),
        od_sat_frac=od_sat_frac,
    )


def _risk_signals(b: dict) -> dict[str, float]:
    qc = b["qc"]
    zmax = max([abs(v) for v in qc.rgb_ood_z_scores.values()], default=0.0)
    return {
        "disagreement_pp": float(b["agree"].disagreement_pp) if b["agree"].available else 0.0,
        "inv_quality": -float(qc.image_quality_score),
        "inv_blur": -float(qc.blur_laplacian_variance),
        "ood_z_max": zmax,
        "od_saturation": float(b["od_sat_frac"]),
        "inv_tissue_frac": -float(qc.tissue_fraction),
    }


# --------------------------------------------------------------------------- #
# Study driver
# --------------------------------------------------------------------------- #
def build_records(args) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    rng = np.random.default_rng(args.seed)
    model, ckpt_sha, thr, ckpt_path = load_verified_baseline_unet(device="cpu")
    print(f"[frozen] {ckpt_path.name} sha={ckpt_sha[:12]} threshold={thr} "
          f"params={sum(p.numel() for p in model.parameters())}")

    names = sorted(p.name for p in IMAGES.glob("*.png"))
    if args.limit:
        names = names[: args.limit]
    variants = args.variants.split(",") if args.variants else VARIANT_ORDER

    records: list[dict] = []
    abl_rows: list[dict] = []
    rep_rows: list[dict] = []
    region_rows: list[dict] = []
    t0 = time.time()

    for idx, nm in enumerate(names):
        stem = Path(nm).stem
        family = stem.split("_")[0]
        rgb0 = cv2.cvtColor(cv2.imread(str(IMAGES / nm), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        gt = load_gt(stem, rgb0.shape[:2])
        base_meas = None

        for v in variants:
            rgb = _apply_variant(rgb0, v, rng)
            source = (IMAGES / nm) if v == "clean" else _png_bytes(rgb)
            b = measure(rgb, stain="massons_trichrome", nominal_mpp=NOMINAL_MPP, source=source,
                        source_name=f"{stem}|{v}", model=model, ckpt_sha=ckpt_sha)
            if v == "clean":
                base_meas = b
            records.append(_record(dict(image=nm, stem=stem, family=family, variant=v,
                                        perturbation_family=PERTURBATION_FAMILY.get(v, "other"),
                                        manipulation="photometric"), gt, b))

        # All "unavailable / adversarial" metadata cases on the clean image
        for manip, stain, mpp in (("mislabel_stain_he", "he", NOMINAL_MPP),
                                  ("no_calibration", "massons_trichrome", None)):
            b = measure(rgb0, stain=stain, nominal_mpp=mpp, source=(IMAGES / nm),
                        source_name=f"{stem}|{manip}", model=model, ckpt_sha=ckpt_sha)
            records.append(_record(dict(image=nm, stem=stem, family=family, variant="clean",
                                        perturbation_family="baseline", stain_declared=stain,
                                        calibration=("none" if mpp is None else "nominal"),
                                        manipulation=manip), gt, b))

        # ---- Collagen-pathway ablations (clean image) ----
        if base_meas is not None:
            full_mask = base_meas["col_mask"].astype(bool)
            abl = collagen_ablation_masks(rgb0, base_meas["eligible"])
            reimpl = _collagen_confusion(
                {"rgb": rgb0, "rgb_i": rgb0.astype(np.int32),
                 "lab": cv2.cvtColor(rgb0, cv2.COLOR_RGB2LAB).astype(np.float32)},
                base_meas["eligible"])[0]
            reimpl_dice = compute_binary_segmentation_metrics(reimpl, full_mask).dice
            for name, pack in abl.items():
                mm = pack["mask"].astype(bool)
                d_full = compute_binary_segmentation_metrics(mm, full_mask).dice
                seg_gt = compute_binary_segmentation_metrics(mm, gt)
                abl_rows.append({
                    "image": nm, "stem": stem, "family": family, "ablation": name,
                    "col_frac_pct": round(100.0 * pack["frac"], 6),
                    "delta_col_frac_pp": round(100.0 * (pack["frac"] - abl["full"]["frac"]), 6),
                    "dice_vs_full": round(float(d_full), 6),
                    "od_mean_positive": round(pack["od_mean_positive"], 6),
                    "od_p90_tissue": round(pack["od_p90_tissue"], 6),
                    "agreement_dice_vs_fibrosis_ref": round(float(seg_gt.dice), 6),
                    "reimpl_dice_vs_full": round(float(reimpl_dice), 6),
                })

            # ---- Test-retest repeatability (content-preserving) ----
            rep_inputs = {
                "resample": _apply_variant(rgb0, "downup05", rng),
                "shift_m3": np.roll(np.roll(rgb0, -3, axis=0), -3, axis=1),
                "png_roundtrip": cv2.cvtColor(
                    cv2.imdecode(cv2.imencode(".png", cv2.cvtColor(rgb0, cv2.COLOR_RGB2BGR))[1],
                                 cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB),
            }
            fr = [base_meas["col_frac"]]
            for rname, rimg in rep_inputs.items():
                rb = _measure_collagen_only(rimg)
                fr.append(rb["col_frac"])
            fr = np.asarray(fr, dtype=np.float64)
            rep_rows.append({
                "image": nm, "stem": stem, "family": family,
                "col_frac_clean": round(float(fr[0]), 6),
                "col_frac_mean": round(float(fr.mean()), 6),
                "col_frac_sd": round(float(fr.std(ddof=1)), 6),
                "col_frac_cv_pct": round(float(100.0 * fr.std(ddof=1) / fr.mean()), 6) if fr.mean() > 0 else "",
                "coefficient_of_repeatability_pp": round(float(1.96 * fr.std(ddof=1)), 6),
                "n_repeats": int(fr.size),
            })

            # ---- Within-image region (quadrant) consistency ----
            h, w = rgb0.shape[:2]
            quads = {
                "tl": (slice(0, h // 2), slice(0, w // 2)),
                "tr": (slice(0, h // 2), slice(w // 2, w)),
                "bl": (slice(h // 2, h), slice(0, w // 2)),
                "br": (slice(h // 2, h), slice(w // 2, w)),
            }
            qfrac = []
            for qn, (sy, sx) in quads.items():
                qrgb = np.ascontiguousarray(rgb0[sy, sx])
                qb = _measure_collagen_only(qrgb)
                qfrac.append(qb["col_frac"])
                region_rows.append({"image": nm, "stem": stem, "family": family, "region": qn,
                                    "col_frac_pct": round(qb["col_frac"], 6),
                                    "eligible_tissue_fraction": round(qb["tissue_frac"], 6)})
            qfrac = np.asarray(qfrac, dtype=np.float64)
            region_rows.append({"image": nm, "stem": stem, "family": family, "region": "WITHIN_IMAGE",
                                "col_frac_pct": round(float(qfrac.mean()), 6),
                                "eligible_tissue_fraction": "",
                                "quadrant_cv_pct": round(float(100.0 * qfrac.std(ddof=1) / qfrac.mean()), 6)
                                if qfrac.mean() > 0 else ""})

        if (idx + 1) % 5 == 0 or idx == 0:
            print(f"  [{idx+1}/{len(names)}] {nm}  elapsed={time.time()-t0:.0f}s  records={len(records)}")

    print(f"[done] {len(records)} records in {time.time()-t0:.0f}s")
    return records, abl_rows, rep_rows, region_rows


def _measure_collagen_only(rgb: np.ndarray) -> dict:
    """Classical collagen pathway only (no U-Net) on a raw RGB array — used for repeatability/regions."""
    tg = compute_tissue_and_artefact_masks(rgb)
    eligible = tg["tissue_eligible_mask"]
    eligible_px = max(1, int(eligible.sum()))
    col = quantify_collagen_staining(rgb, "massons_trichrome", eligible_tissue_mask=eligible,
                                     allow_exploratory_proxy=True)
    cm = col.collagen_mask if col.collagen_mask is not None else np.zeros_like(eligible)
    return {
        "col_frac": 100.0 * int(np.logical_and(cm, eligible).sum()) / eligible_px,
        "tissue_frac": float(eligible.mean()),
        "od_mean_positive": float(col.mean_collagen_od_in_positive or 0.0),
        "status": col.status,
    }


def _record(meta: dict, gt: np.ndarray, b: dict) -> dict:
    eligible = b["eligible"]
    el_px = max(1, int(eligible.sum()))
    gt_px = int(np.logical_and(gt, eligible).sum())
    gt_frac = 100.0 * gt_px / el_px

    ai_frac = b["ai_frac"]
    col_frac = b["col_frac"]
    agree = b["agree"]

    col_err = abs(col_frac - gt_frac)
    ai_err = abs(ai_frac - gt_frac)
    rel_col = (col_err / gt_frac * 100.0) if gt_frac > 0 else float("nan")

    return {
        **meta,
        "input_sha256": b["ing"].input_sha256,
        # pathway outputs (two DISTINCT quantities)
        "ai_fibrosis_pct_tissue": round(ai_frac, 6),
        "col_collagen_pct_tissue": round(col_frac, 6),
        "gt_fibrosis_pct_tissue": round(gt_frac, 6),
        # errors vs the fibrosis reference
        "ai_abs_err_vs_fibrosis_ref_pp": round(ai_err, 6),
        "col_abs_err_vs_fibrosis_ref_pp": round(col_err, 6),   # CROSS-QUANTITY, labelled
        "col_rel_err_vs_fibrosis_ref_pct": numeric(round(rel_col, 6)) if gt_frac > 0 else "",
        # P1 segmentation quality
        "ai_dice_vs_fibrosis_ref": round(float(compute_binary_segmentation_metrics(b["fib_mask"], gt).dice), 6),
        # inter-pathway spatial overlap (two different quantities)
        "agreement_dice": round(float(agree.dice), 6) if agree.available else "",
        "agreement_iou": round(float(agree.iou), 6) if agree.available else "",
        "disagreement_pp": round(float(agree.disagreement_pp), 6) if agree.available else "",
        "fibrosis_only_frac_tissue": round(float(agree.fibrosis_only_fraction_of_tissue), 6) if agree.available else "",
        "collagen_only_frac_tissue": round(float(agree.collagen_only_fraction_of_tissue), 6) if agree.available else "",
        "disagreement_flagged": int(agree.disagreement_flagged),
        # collagen OD intensity (stain-derived, NOT biochemical)
        "col_status": b["col_status"],
        "col_od_mean_positive": round(b["od_mean_positive"], 6),
        "col_od_p90_tissue": round(b["od_p90_tissue"], 6),
        "col_od_max_tissue": round(b["od_max_tissue"], 6),
        "col_od_saturation_frac": round(b["od_sat_frac"], 6),
        # denominators / QC
        "eligible_tissue_px": el_px,
        "tissue_fraction": round(float(b["qc"].tissue_fraction), 6),
        "qc_score": b["qc"].image_quality_score,
        "qc_stain_status": b["qc"].stain_compatibility_status,
        "qc_ood_status": b["qc"].rgb_ood_status,
        "qc_blur_laplacian": b["qc"].blur_laplacian_variance,
        # physical area is NOT reported: image carries no verifiable MPP (fraction only)
        "col_area_mm2": "UNAVAILABLE",
        # risk signals
        **{f"risk_{k}": round(v, 8) for k, v in _risk_signals(b).items()},
        # labels
        "label_col_deviation_gt5pp": int(col_err > ERROR_THRESHOLD_PP),  # cross-quantity proxy label
    }


def numeric(x):
    if x is None:
        return ""
    if isinstance(x, bool):
        return int(x)
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return ""
    return x


# --------------------------------------------------------------------------- #
# Aggregation & statistics
# --------------------------------------------------------------------------- #
def bootstrap_ci(values, families, *, n_boot=10000, seed=20261230, stat=np.mean):
    vals = np.asarray(values, dtype=np.float64)
    fams = np.asarray(families)
    uniq = np.unique(fams)
    if uniq.size < 2 or vals.size < 2:
        return (float(stat(vals)) if vals.size else float("nan"), float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx_by_fam = {f: np.where(fams == f)[0] for f in uniq}
    ests = np.empty(n_boot)
    for i in range(n_boot):
        pick = rng.choice(uniq, size=uniq.size, replace=True)
        sel = np.concatenate([idx_by_fam[f] for f in pick])
        ests[i] = stat(vals[sel])
    return float(stat(vals)), float(np.percentile(ests, 2.5)), float(np.percentile(ests, 97.5))


def _f(v):
    try:
        if v == "" or v is None:
            return float("nan")
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _mean(vals, families=None, ci=True):
    a = np.asarray([x for x in vals if x == x], dtype=np.float64)
    if a.size == 0:
        return ("", "", "")
    m = float(a.mean())
    if ci and families is not None:
        fams = np.asarray(families)[[x == x for x in vals]]
        _, lo, hi = bootstrap_ci(a, fams)
        return (round(m, 6), round(lo, 6), round(hi, 6))
    return (round(m, 6), "", "")


def _spearman(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if x.size < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return float("nan")
    rx = _rankdata(x)
    ry = _rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def _rankdata(x):
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(x.size, dtype=np.float64)
    sx = x[order]
    i = 0
    while i < x.size:
        j = i
        while j + 1 < x.size and sx[j + 1] == sx[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def _auc(scores, labels):
    """Rank-AUC of `scores` as a discriminator of `labels` (1 = positive)."""
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=bool)
    if y.sum() == 0 or (~y).sum() == 0:
        return float("nan")
    r = _rankdata(s)
    n1 = int(y.sum())
    n0 = int((~y).sum())
    return float((r[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def permutation_p_ranked(records, signal_key, coverage, *, n_perm=10000, seed=20261230):
    """One-sided: is the low-<signal>-rank released subset mean error below random? (higher signal=riskier)"""
    err = np.asarray([_f(r["col_abs_err_vs_fibrosis_ref_pp"]) for r in records], dtype=np.float64)
    n = err.size
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    k = max(1, min(n, int(round(coverage * n))))
    risk = np.nan_to_num(np.asarray([_f(r[signal_key]) for r in records]), nan=0.0)
    order = np.argsort(risk, kind="mergesort")  # lowest risk first
    obs = float(err[order[:k]].mean())
    rng = np.random.default_rng(seed)
    draws = np.empty(n_perm)
    for i in range(n_perm):
        draws[i] = err[rng.permutation(n)[:k]].mean()
    p = (1.0 + float(np.sum(draws <= obs))) / (n_perm + 1.0)
    return (obs, float(draws.mean()), float(p))


def load_records_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows, fieldnames=None):
    if not rows:
        Path(path).write_text("", encoding="utf-8")
        return
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
        for r in rows:
            for k in r:
                if k not in fieldnames:
                    fieldnames.append(k)
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--variants", default="")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    records, abl_rows, rep_rows, region_rows = build_records(args)
    fieldnames = list(records[0].keys())
    for r in records:
        for k in r:
            if k not in fieldnames:
                fieldnames.append(k)
    records = [{k: numeric(r.get(k, "")) for k in fieldnames} for r in records]
    write_csv(out / "per_sample.csv", records, fieldnames)
    print(f"[csv] per_sample.csv ({len(records)} rows)")

    photo = [r for r in records if r["manipulation"] == "photometric"]
    clean = [r for r in photo if r["variant"] == "clean"]
    mislabel = [r for r in records if r["manipulation"] == "mislabel_stain_he"]
    noc = [r for r in records if r["manipulation"] == "no_calibration"]

    # ---------------- pathway_comparison.csv ----------------
    pc_rows = []
    for label, rs, note in (
        ("CLEAN_all_50", clean, "Classical collagen vs U-Net fibrosis, clean cohort."),
        ("ALL_PHOTOMETRIC", photo, "Across every photometric perturbation."),
        ("STAIN_VARIATION", [r for r in photo if r["perturbation_family"] == "stain_variation"], "Stain variation only."),
        ("IMAGE_QUALITY", [r for r in photo if r["perturbation_family"] in QUALITY_FAMILIES], "Image-quality perturbations only."),
        ("MISLABEL_STAIN_HE", mislabel, "Stain mislabelled as H&E (should refuse)."),
        ("NO_CALIBRATION", noc, "Calibration absent (areas still valid; absolute scale unavailable)."),
        ("ALL_RECORDS", records, "Every record."),
    ):
        if not rs:
            continue
        fams = [r["family"] for r in rs]
        ai = [_f(r["ai_fibrosis_pct_tissue"]) for r in rs]
        co = [_f(r["col_collagen_pct_tissue"]) for r in rs]
        gt = [_f(r["gt_fibrosis_pct_tissue"]) for r in rs]
        dis = [_f(r["disagreement_pp"]) for r in rs]
        colerr = [_f(r["col_abs_err_vs_fibrosis_ref_pp"]) for r in rs]
        pc_rows.append({
            "cohort": label, "notes": note, "n": len(rs), "n_families": len(set(fams)),
            "ai_fibrosis_pct_mean": _mean(ai, fams)[0], "ai_pct_ci_lo": _mean(ai, fams)[1], "ai_pct_ci_hi": _mean(ai, fams)[2],
            "col_collagen_pct_mean": _mean(co, fams)[0], "col_pct_ci_lo": _mean(co, fams)[1], "col_pct_ci_hi": _mean(co, fams)[2],
            "gt_fibrosis_pct_mean": _mean(gt, fams)[0],
            "ai_dice_vs_fibrosis_ref_mean": _mean([_f(r["ai_dice_vs_fibrosis_ref"]) for r in rs], fams)[0],
            "agreement_dice_mean": _mean([_f(r["agreement_dice"]) for r in rs], fams)[0],
            "agreement_iou_mean": _mean([_f(r["agreement_iou"]) for r in rs], fams, False)[0],
            "disagreement_pp_mean": _mean(dis, fams)[0],
            "fibrosis_only_frac_mean": _mean([_f(r["fibrosis_only_frac_tissue"]) for r in rs], fams, False)[0],
            "collagen_only_frac_mean": _mean([_f(r["collagen_only_frac_tissue"]) for r in rs], fams, False)[0],
            "col_od_mean_positive_mean": _mean([_f(r["col_od_mean_positive"]) for r in rs], fams, False)[0],
            "col_od_p90_tissue_mean": _mean([_f(r["col_od_p90_tissue"]) for r in rs], fams, False)[0],
            "col_od_saturation_frac_mean": _mean([_f(r["col_od_saturation_frac"]) for r in rs], fams, False)[0],
            # collagen accuracy: UNAVAILABLE — only cross-quantity deviation is reported
            "col_acc_vs_collagen_reference": "UNAVAILABLE",
            "col_deviation_vs_fibrosis_ref_pp": _mean(colerr, fams)[0],
            "col_deviation_pp_ci_lo": _mean(colerr, fams)[1], "col_deviation_pp_ci_hi": _mean(colerr, fams)[2],
        })
    write_csv(out / "pathway_comparison.csv", pc_rows)
    print("[csv] pathway_comparison.csv")

    # ---------------- agreement_vs_reference.csv ----------------
    ar_rows = []
    for label, rs in (("clean", clean), ("all_photometric", photo), ("all_records", records)):
        fams = [r["family"] for r in rs]
        col = np.asarray([_f(r["col_collagen_pct_tissue"]) for r in rs])
        gt = np.asarray([_f(r["gt_fibrosis_pct_tissue"]) for r in rs])
        ai = np.asarray([_f(r["ai_fibrosis_pct_tissue"]) for r in rs])
        ar_rows.append({
            "cohort": label, "n": len(rs), "n_families": len(set(fams)),
            "quantity_pair": "collagen_classical_vs_fibrosis_reference",
            "note": "CROSS-QUANTITY: collagen-associated stain area vs fibrosis reference. NOT collagen accuracy.",
            "pearson_r": round(float(np.corrcoef(col, gt)[0, 1]), 6) if np.std(col) > 1e-9 and np.std(gt) > 1e-9 else "",
            "spearman_rho": round(_spearman(col, gt), 6) if _spearman(col, gt) == _spearman(col, gt) else "",
            "mean_bias_pp": round(float(np.mean(col - gt)), 6),
            "mae_pp": round(float(np.mean(np.abs(col - gt))), 6),
            "loa_lo_pp": round(float(np.mean(col - gt) - 1.96 * np.std(col - gt, ddof=1)), 6) if len(rs) > 1 else "",
            "loa_hi_pp": round(float(np.mean(col - gt) + 1.96 * np.std(col - gt, ddof=1)), 6) if len(rs) > 1 else "",
            "ai_vs_gt_dice_mean": round(float(np.mean([_f(r["ai_dice_vs_fibrosis_ref"]) for r in rs])), 6),
        })
    write_csv(out / "agreement_vs_reference.csv", ar_rows)
    print("[csv] agreement_vs_reference.csv")

    # ---------------- error_analysis.csv ----------------
    err_rows = []
    for label, rs in (("clean", clean), ("stain_variation", [r for r in photo if r["perturbation_family"] == "stain_variation"]),
                      ("image_quality", [r for r in photo if r["perturbation_family"] in QUALITY_FAMILIES]),
                      ("all_photometric", photo), ("all_records", records)):
        if not rs:
            continue
        fams = [r["family"] for r in rs]
        e = np.asarray([_f(r["col_abs_err_vs_fibrosis_ref_pp"]) for r in rs])
        err_rows.append({
            "cohort": label, "n": len(rs), "n_families": len(set(fams)),
            "col_deviation_mae_pp": round(float(np.nanmean(e)), 6),
            "mae_ci_lo": _mean(list(e), fams)[1], "mae_ci_hi": _mean(list(e), fams)[2],
            "col_deviation_rmse_pp": round(float(np.sqrt(np.nanmean(e ** 2))), 6),
            "col_deviation_p90_pp": round(float(np.nanpercentile(e, 90)), 6),
            "col_deviation_max_pp": round(float(np.nanmax(e)), 6),
            "frac_deviation_gt5pp": round(100.0 * float(np.nanmean(e > ERROR_THRESHOLD_PP)), 6),
            "frac_deviation_gt10pp": round(100.0 * float(np.nanmean(e > 10.0)), 6),
            "ai_deviation_mae_pp": round(float(np.nanmean([_f(r["ai_abs_err_vs_fibrosis_ref_pp"]) for r in rs])), 6),
        })
    write_csv(out / "error_analysis.csv", err_rows)
    print("[csv] error_analysis.csv")

    # ---------------- robustness.csv (E6/E7) ----------------
    rob_rows = []
    clean_by_stem = {r["stem"]: r for r in clean}
    for v in VARIANT_ORDER:
        rs = [r for r in photo if r["variant"] == v]
        if not rs:
            continue
        fams = [r["family"] for r in rs]
        col = np.asarray([_f(r["col_collagen_pct_tissue"]) for r in rs])
        base = np.asarray([_f(clean_by_stem[r["stem"]]["col_collagen_pct_tissue"]) for r in rs])
        d = col - base
        rob_rows.append({
            "variant": v, "perturbation_family": PERTURBATION_FAMILY[v], "n": len(rs), "n_families": len(set(fams)),
            "col_pct_mean": round(float(np.mean(col)), 6),
            "delta_col_pct_mean_pp": round(float(np.mean(d)), 6),
            "delta_col_pct_sd_pp": round(float(np.std(d, ddof=1)), 6) if d.size > 1 else "",
            "abs_delta_col_pct_mean_pp": round(float(np.mean(np.abs(d))), 6),
            "delta_col_ci_lo_pp": _mean(list(d), fams)[1], "delta_col_ci_hi_pp": _mean(list(d), fams)[2],
            "od_mean_positive_mean": round(float(np.mean([_f(r["col_od_mean_positive"]) for r in rs])), 6),
            "agreement_dice_mean": round(float(np.mean([_f(r["agreement_dice"]) for r in rs])), 6),
            "disagreement_pp_mean": round(float(np.mean([_f(r["disagreement_pp"]) for r in rs])), 6),
        })
    write_csv(out / "robustness.csv", rob_rows)
    print("[csv] robustness.csv")

    # ---------------- repeatability.csv ----------------
    fams = [r["family"] for r in rep_rows]
    rep_summary = [{
        "group": "ALL_IMAGES", "n": len(rep_rows), "n_families": len(set(fams)),
        "col_frac_mean_pct": round(float(np.mean([_f(r["col_frac_mean"]) for r in rep_rows])), 6),
        "within_image_sd_mean_pp": round(float(np.mean([_f(r["col_frac_sd"]) for r in rep_rows])), 6),
        "within_image_cv_mean_pct": round(float(np.mean([_f(r["col_frac_cv_pct"]) for r in rep_rows])), 6),
        "coefficient_of_repeatability_mean_pp": round(float(np.mean([_f(r["coefficient_of_repeatability_pp"]) for r in rep_rows])), 6),
    }]
    write_csv(out / "repeatability.csv", [*rep_rows, *rep_summary])
    print("[csv] repeatability.csv")

    # ---------------- region_repeatability.csv (within-image quadrant consistency) ----------------
    write_csv(out / "region_repeatability.csv", region_rows)
    print(f"[csv] region_repeatability.csv ({len(region_rows)} rows)")

    # ---------------- disagreement_analysis.csv ----------------
    da_rows = []
    # (1) reference-independent: does disagreement predict within-image instability?
    stem_cv = {r["stem"]: _f(r.get("quadrant_cv_pct", "")) for r in region_rows if r["region"] == "WITHIN_IMAGE"}
    stem_sd = {r["stem"]: _f(r["col_frac_sd"]) for r in rep_rows}
    for label, rs in (("clean", clean), ("all_photometric", photo)):
        dis = [_f(r["disagreement_pp"]) for r in rs]
        hicv = [1 if (stem_cv.get(r["stem"], float("nan")) or 0) > 10.0 else 0 for r in rs]
        hisd = [1 if (stem_sd.get(r["stem"], float("nan")) or 0) > 2.0 else 0 for r in rs]
        dev = [int(r["label_col_deviation_gt5pp"]) for r in rs]
        da_rows.append({
            "cohort": label, "n": len(rs),
            "spearman_disagreement_vs_quadrant_cv": round(_spearman(dis, [stem_cv.get(r["stem"], float("nan")) for r in rs]), 6),
            "spearman_disagreement_vs_retest_sd": round(_spearman(dis, [stem_sd.get(r["stem"], float("nan")) for r in rs]), 6),
            "spearman_disagreement_vs_deviation": round(_spearman(dis, [_f(r["col_abs_err_vs_fibrosis_ref_pp"]) for r in rs]), 6),
            "auc_disagreement_predicts_high_quadrant_cv": round(_auc(dis, hicv), 6),
            "auc_disagreement_predicts_high_retest_sd": round(_auc(dis, hisd), 6),
            "auc_disagreement_predicts_deviation_gt5pp": round(_auc(dis, dev), 6),
            "note": "AUC on quadrant-CV/retest-SD is reference-independent; AUC on deviation is CROSS-QUANTITY (labelled).",
        })
    # (2) error-vs-coverage for the disagreement gate vs random
    for cov in (0.25, 0.50, 0.75):
        obs, rnd, p = permutation_p_ranked(photo, "risk_disagreement_pp", cov, n_perm=10000, seed=args.seed)
        da_rows.append({
            "cohort": f"error_vs_coverage@cov{int(cov*100)}", "n": len(photo),
            "signal": "disagreement_pp", "released_mae_pp": (round(obs, 6) if obs == obs else ""),
            "random_mae_pp": (round(rnd, 6) if rnd == rnd else ""),
            "delta_vs_random_pp": (round(rnd - obs, 6) if obs == obs else ""),
            "permutation_p": (round(p, 6) if p == p else ""),
            "note": "Released MAE here is collagen-vs-fibrosis deviation (cross-quantity), not collagen accuracy.",
        })
    write_csv(out / "disagreement_analysis.csv", da_rows)
    print("[csv] disagreement_analysis.csv")

    # ---------------- collagen_ablation.csv ----------------
    write_csv(out / "collagen_ablation.csv", abl_rows)
    print(f"[csv] collagen_ablation.csv ({len(abl_rows)} rows)")

    # ---------------- collagen_ablation_statistics.csv (Holm-Bonferroni) ----------------
    fams_all = np.asarray([r["family"] for r in abl_rows])
    full_dice = float(np.mean([_f(r["reimpl_dice_vs_full"]) for r in abl_rows]))
    ab_stats = []
    for name in COLLAGEN_ABLATIONS:
        sub = [r for r in abl_rows if r["ablation"] == name]
        d = np.asarray([_f(r["delta_col_frac_pp"]) for r in sub])
        f = np.asarray([r["family"] for r in sub])
        _, lo, hi = bootstrap_ci(d, f, seed=args.seed)
        # paired cluster sign-flip test against zero
        uniq = np.unique(f)
        fam_sum = np.array([d[f == fam].sum() for fam in uniq])
        obs = abs(float(fam_sum.sum() / d.size)) if d.size else float("nan")
        if d.size < 2 or uniq.size < 2 or obs == 0.0:
            p_raw = 1.0 if obs == 0.0 else float("nan")
        else:
            rngp = np.random.default_rng(args.seed)
            ge = 0
            for _ in range(10000):
                signs = rngp.integers(0, 2, size=uniq.size) * 2 - 1
                if abs(float((fam_sum * signs).sum() / d.size)) >= obs:
                    ge += 1
            p_raw = (1.0 + ge) / 10001.0
        ab_stats.append({
            "ablation": name, "n": len(sub), "n_families": len(set(f)),
            "delta_col_frac_mean_pp": round(float(np.mean(d)), 6),
            "d_col_ci_lo_pp": round(lo, 6), "d_col_ci_hi_pp": round(hi, 6),
            "abs_delta_mean_pp": round(float(np.mean(np.abs(d))), 6),
            "dice_vs_full_mean": round(float(np.mean([_f(r["dice_vs_full"]) for r in sub])), 6),
            "p_raw": round(p_raw, 6),
        })
    finite = [i for i in range(len(ab_stats)) if ab_stats[i]["p_raw"] == ab_stats[i]["p_raw"]]
    order = sorted(finite, key=lambda i: ab_stats[i]["p_raw"])
    m = len(ab_stats)
    prev = 0.0
    for rank, i in enumerate(order):
        adj = min(1.0, max(prev, (m - rank) * ab_stats[i]["p_raw"]))
        ab_stats[i]["p_holm"] = round(adj, 6)
        prev = adj
    for i in range(len(ab_stats)):
        ab_stats[i].setdefault("p_holm", "")
    write_csv(out / "collagen_ablation_statistics.csv", ab_stats)
    print("[csv] collagen_ablation_statistics.csv")

    # ---------------- summary_stats.csv ----------------
    summ = []
    for label, rs in (("CLEAN", clean), ("STAIN_VARIATION", [r for r in photo if r["perturbation_family"] == "stain_variation"]),
                      ("IMAGE_QUALITY", [r for r in photo if r["perturbation_family"] in QUALITY_FAMILIES]),
                      ("ALL_PHOTOMETRIC", photo), ("MISLABEL_STAIN_HE", mislabel), ("ALL_RECORDS", records)):
        if not rs:
            continue
        fams = [r["family"] for r in rs]
        col = [_f(r["col_collagen_pct_tissue"]) for r in rs]
        gt = [_f(r["gt_fibrosis_pct_tissue"]) for r in rs]
        summ.append({
            "cohort": label, "n": len(rs), "n_families": len(set(fams)),
            "ai_fibrosis_pct_mean": _mean([_f(r["ai_fibrosis_pct_tissue"]) for r in rs], fams)[0],
            "col_collagen_pct_mean": _mean(col, fams)[0],
            "col_pct_ci_lo": _mean(col, fams)[1], "col_pct_ci_hi": _mean(col, fams)[2],
            "disagreement_pp_mean": _mean([_f(r["disagreement_pp"]) for r in rs], fams)[0],
            "col_deviation_vs_fibrosis_ref_mae_pp": _mean([_f(r["col_abs_err_vs_fibrosis_ref_pp"]) for r in rs], fams)[0],
            "ai_dice_vs_fibrosis_ref_mean": _mean([_f(r["ai_dice_vs_fibrosis_ref"]) for r in rs], fams)[0],
            "col_od_mean_positive_mean": _mean([_f(r["col_od_mean_positive"]) for r in rs], fams, False)[0],
            "col_status_completed_frac": round(100.0 * float(np.mean([r["col_status"] == "COMPLETED" for r in rs])), 6),
            "collagen_accuracy_vs_collagen_reference": "UNAVAILABLE",
        })
    write_csv(out / "summary_stats.csv", summ)
    print("[csv] summary_stats.csv")

    with (out / "_run_manifest.json").open("w", encoding="utf-8") as f:
        json.dump({
            "seed": args.seed, "variants": args.variants or VARIANT_ORDER,
            "n_records": len(records), "n_ablation_rows": len(abl_rows),
            "n_repeat_rows": len(rep_rows), "n_region_rows": len(region_rows),
            "error_threshold_pp": ERROR_THRESHOLD_PP, "nominal_mpp": NOMINAL_MPP,
            "disagreement_pp_threshold": DISAGREEMENT_PP_THRESHOLD,
            "reference_available": "manual_fibrosis_mask_only",
            "collagen_reference": "UNAVAILABLE",
            "fieldnames": fieldnames,
        }, f, indent=2)
    print("[csv] _run_manifest.json")


if __name__ == "__main__":
    main()
