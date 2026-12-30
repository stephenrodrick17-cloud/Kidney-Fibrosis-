"""RenalFibro-AI — Technical-benefit study of the reliability-controlled measurement
acceptance mechanism.

Configurations A-E + per-QC-component ablations, evaluated on the frozen RENFAST
fibrosis test split.  NO model is trained or modified; the frozen baseline is loaded
read-only under SHA-256 verification.

Outputs (machine-readable CSV) are written next to this script.

Usage:
    C:\\Users\\asus\\python.exe run_technical_benefit_study.py --out . --seed 20261230
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import replace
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
    load_ensemble_unets,
    predict_probability_map,
)
from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics  # noqa: E402
from collagen_quantification.quantifier import quantify_collagen_staining  # noqa: E402
from preprocessing.stain_deconv import compute_tissue_and_artefact_masks  # noqa: E402
from tissue_segmentation.compartments import segment_compartments  # noqa: E402
from measurement.engine import (  # noqa: E402
    compute_quantitative_measurements,
    compute_quantification_agreement,
)
from uncertainty.reliability import (  # noqa: E402
    assess_prediction_reliability,
    compute_tta_uncertainty,
)
from renalguard.policy import (  # noqa: E402
    CheckpointIntegrityEvidence,
    DecisionStatus,
    MeasurementKind,
    MeasurementEvidence,
    ReliabilityStatus,
    decide_measurement,
)
from renalguard.adapter import build_measurement_evidence, evaluate_pipeline_measurements  # noqa: E402
from provenance import ValidationMode  # noqa: E402

TARGET_MPP = 4.1
THRESHOLD = 0.5
TILE = 512
NOMINAL_MPP = 4.1  # ANALYSIS-ASSUMPTION-1 (documented in PROTOCOL.md)
CAL_OK_STATES = {"VERIFIED", "ANISOTROPIC_VERIFIED"}
ERROR_THRESHOLD_PP = 5.0  # a-priori operating point for the reliability label
AGREEMENT_PP_THRESHOLD = 15.0

# --------------------------------------------------------------------------- #
# Perturbations
# --------------------------------------------------------------------------- #
VARIANT_ORDER = [
    "clean",
    "blur2",
    "blur4",
    "noise15",
    "noise25",
    "bright_m40",
    "bright_p40",
    "gamma06",
    "gamma16",
    "jpeg30",
    "jpeg10",
    "blue08",
    "blue12",
    "downup05",
]
PERTURBATION_FAMILY = {
    "clean": "baseline",
    "blur2": "blur",
    "blur4": "blur",
    "noise15": "noise",
    "noise25": "noise",
    "bright_m40": "illumination",
    "bright_p40": "illumination",
    "gamma06": "contrast",
    "gamma16": "contrast",
    "jpeg30": "compression",
    "jpeg10": "compression",
    "blue08": "stain_variation",
    "blue12": "stain_variation",
    "downup05": "resampling",
}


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
        n = rng.normal(0.0, sigma, x.shape)
        return np.clip(x + n, 0, 255).astype(np.uint8)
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
        y[:, :, 2] = np.clip(y[:, :, 2] * f, 0, 255)   # trichrome collagen channel = blue (RGB index 2)
        return y.astype(np.uint8)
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


# --------------------------------------------------------------------------- #
# Reliability signal extraction (for error-vs-coverage ranking)
# --------------------------------------------------------------------------- #
def _risk_signals(qc, inf, meas, rel, tta_stats, ens_stats) -> dict[str, float]:
    prob = inf.probability_map_preview.astype(np.float64)
    margin = float(np.mean(np.abs(prob - 0.5)))          # high = more confident
    agree = meas.fibrosis_vs_collagen_agreement
    zmax = max([abs(v) for v in qc.rgb_ood_z_scores.values()], default=0.0)
    return {
        "quality_score": -float(qc.image_quality_score),                 # low score = risk
        "mean_entropy": float(rel.mean_predictive_entropy),
        "tta_std": float(rel.mean_tta_std) if rel.mean_tta_std is not None else 0.0,
        "tta_iou_stability": -(float(rel.tta_mask_iou_stability) if rel.tta_mask_iou_stability is not None else 1.0),
        "ensemble_std": float(ens_stats["mean_std"]) if ens_stats else 0.0,
        "ood_z_max": zmax,
        "cross_method_disagreement_pp": float(agree.disagreement_pp) if (agree.available and agree.disagreement_pp is not None) else 0.0,
        "prob_margin": -margin,
        "noise_heuristic": -float(qc.blur_laplacian_variance),
    }


SIGNAL_NAMES = [
    "random",
    "quality_score",
    "mean_entropy",
    "tta_std",
    "tta_iou_stability",
    "ensemble_std",
    "ood_z_max",
    "cross_method_disagreement_pp",
    "prob_margin",
    "noise_heuristic",
]


# --------------------------------------------------------------------------- #
# Core pipeline
# --------------------------------------------------------------------------- #
def run_pipeline(
    *,
    source,
    source_name: str,
    stain: str,
    nominal_mpp: float | None,
    model,
    ckpt_sha: str,
    expected_sha: str | None,
    tta_mode: str,
    ens_models: list | None,
    rng: np.random.Generator,
) -> dict:
    """Run ingestion -> QC -> U-Net -> collagen -> measurement -> reliability -> RenalGuard."""
    meta = SampleMetadata(specimen_id=source_name, stain_type=stain, user_mpp_x=nominal_mpp, user_mpp_y=nominal_mpp)
    ing = ingest_image(source, meta, source_name=source_name)
    rgb = ing.rgb_preview
    qc = evaluate_quality_control(ing, meta)

    tg = compute_tissue_and_artefact_masks(rgb)
    eligible = tg["tissue_eligible_mask"]
    eligible_px = int(eligible.sum())

    inf = predict_probability_map(
        rgb,
        model=model,
        source_mpp_x=ing.mpp_x,
        source_mpp_y=ing.mpp_y,
        target_mpp=TARGET_MPP,
        threshold=THRESHOLD,
        tile_size=TILE,
        device="cpu",
        checkpoint_sha256_override=ckpt_sha,
    )
    fib_mask = inf.binary_mask_preview

    col = quantify_collagen_staining(
        rgb, "massons_trichrome", eligible_tissue_mask=eligible, allow_exploratory_proxy=True
    )
    col_mask = col.collagen_mask

    comps = segment_compartments(rgb)
    cal_verified = bool(ing.mpp_x is not None and ing.mpp_y is not None and qc.calibration_status in CAL_OK_STATES)
    meas = compute_quantitative_measurements(
        rgb.shape[:2],
        eligible_tissue_mask=eligible,
        compartments=comps,
        fibrosis_mask=fib_mask,
        collagen_mask=col_mask,
        mpp_x=ing.mpp_x,
        mpp_y=ing.mpp_y,
        calibration_verified=cal_verified,
        disagreement_pp_threshold=AGREEMENT_PP_THRESHOLD,
        mpp_scope="native_single_level",
        calibration_source=(ing.mpp_source or "UNAVAILABLE"),
        calibration_invalid_reason=ing.calibration_invalid_reason,
    )

    # Uncertainty signals
    tta_stats = None
    if tta_mode == "all" or (tta_mode == "clean" and source_name.endswith("|clean")):
        tta_stats = compute_tta_uncertainty(
            rgb, model, source_mpp_x=ing.mpp_x, source_mpp_y=ing.mpp_y,
            target_mpp=TARGET_MPP, threshold=THRESHOLD, device="cpu",
        )
    ens_stats = None
    if ens_models:
        maps = []
        for m in ens_models:
            r = predict_probability_map(
                rgb, model=m, source_mpp_x=ing.mpp_x, source_mpp_y=ing.mpp_y,
                target_mpp=TARGET_MPP, threshold=THRESHOLD, tile_size=TILE, device="cpu",
                checkpoint_sha256_override="ensemble",
            )
            maps.append(r.probability_map_preview)
        ens_stats = {"mean_std": float(np.stack(maps, axis=0).std(axis=0).mean())}

    rel = assess_prediction_reliability(
        qc,
        probability_map=inf.probability_map_preview,
        agreement=meas.fibrosis_vs_collagen_agreement,
        denominator_measurement=meas.denominators.get("eligible_tissue"),
        tta_stats=tta_stats,
        ensemble_stats=ens_stats,
    )

    ev = build_measurement_evidence(
        measurements=meas,
        ingestion={"input_sha256": ing.input_sha256},
        quality_control=qc.to_dict(),
        compartments=comps.to_summary_dict(),
        fibrosis={
            "status": "COMPLETED",
            "checkpoint_sha256": ckpt_sha,
            "integrity_verified": True,
            "expected_checkpoint_sha256": expected_sha,
        },
        collagen={"status": col.status},
        reliability_status=rel.decision_status,
        tissue_mask_available=bool(eligible_px > 0),
    )
    decisions_full = evaluate_pipeline_measurements(meas, ev)

    return dict(
        ing=ing, rgb=rgb, qc=qc, eligible=eligible, eligible_px=eligible_px,
        inf=inf, fib_mask=fib_mask, col=col, col_mask=col_mask, comps=comps,
        cal_verified=cal_verified, meas=meas, tta_stats=tta_stats, ens_stats=ens_stats,
        rel=rel, ev=ev, decisions_full=decisions_full,
        risk=_risk_signals(qc, inf, meas, rel, tta_stats, ens_stats),
    )


# --------------------------------------------------------------------------- #
# Ablations: re-evaluate reliability + decisions with one gate neutralised
# --------------------------------------------------------------------------- #
def _neutralise(qc, ev, name):
    """Return (qc2, ev2, reliability_kwargs2) with the named gate forced to PASS."""
    kw = {}
    if name == "calibration":
        qc2 = replace(qc, calibration_status="VERIFIED", refusal_reasons=(),
                      processing_eligibility=ValidationMode.STRICT)
        ev2 = replace(ev, calibration_verified=True, mpp_x=NOMINAL_MPP, mpp_y=NOMINAL_MPP,
                      calibration_source="nominal_assumption", calibration_scope="nominal_single_level")
    elif name == "stain":
        qc2 = replace(qc, stain_compatibility_status="COMPATIBLE", refusal_reasons=(),
                      processing_eligibility=ValidationMode.STRICT)
        ev2 = replace(ev, fibrosis_stain_compatible=True, collagen_stain_compatible=True,
                      collagen_method_available=True)
    elif name == "ood":
        qc2 = replace(qc, rgb_ood_status="IN_RANGE", rgb_ood_z_scores={})
        ev2 = ev
    elif name == "quality":
        qc2 = replace(qc, image_quality_score=95.0, tissue_suitability="SUITABLE", artefact_warnings=())
        ev2 = ev
    elif name == "uncertainty":
        qc2 = qc
        ev2 = ev
        kw = {"uncertain_std_threshold": 1.01, "uncertain_entropy_threshold": 1.01}
    elif name == "agreement":
        qc2 = qc
        ev2 = ev
        kw = {"_drop_agreement": True}
    else:
        raise ValueError(name)
    return qc2, ev2, kw


def decisions_with_ablation(base: dict, name: str) -> tuple:
    qc2, ev2, kw = _neutralise(base["qc"], base["ev"], name)
    drop_agreement = kw.pop("_drop_agreement", False)
    rel2 = assess_prediction_reliability(
        qc2,
        probability_map=base["inf"].probability_map_preview,
        agreement=None if drop_agreement else base["meas"].fibrosis_vs_collagen_agreement,
        denominator_measurement=base["meas"].denominators.get("eligible_tissue"),
        tta_stats=None if name == "uncertainty" else base["tta_stats"],
        ensemble_stats=None if name == "uncertainty" else base["ens_stats"],
        **kw,
    )
    ev3 = replace(ev2, fibrosis_reliability=ReliabilityStatus(rel2.decision_status.value))
    return rel2, evaluate_pipeline_measurements(base["meas"], ev3)


ABLATION_NAMES = ["calibration", "stain", "ood", "quality", "uncertainty", "agreement"]


def decision_status(decisions, kind: MeasurementKind) -> str:
    for d in decisions:
        if d.measurement == kind:
            return d.status.value
    return "MISSING"


def fib_tissue_pct_decision(decisions):
    for d in decisions:
        if d.measurement == MeasurementKind.FIBROSIS_TISSUE_PERCENT:
            return d
    return None


# --------------------------------------------------------------------------- #
# Reference annotations
# --------------------------------------------------------------------------- #
def load_gt(stem: str, shape: tuple[int, int]) -> np.ndarray:
    gt = cv2.imread(str(MASKS / f"{stem}.tif"), cv2.IMREAD_UNCHANGED)
    if gt is None:
        raise FileNotFoundError(f"GT mask missing for {stem}")
    if gt.ndim == 3:
        gt = gt[:, :, 0]
    g = gt > 0
    if g.shape != shape:
        g = cv2.resize(g.astype(np.uint8), (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    return g


# --------------------------------------------------------------------------- #
# Study driver
# --------------------------------------------------------------------------- #
def numeric(x):
    if x is None:
        return ""
    if isinstance(x, (bool,)):
        return int(x)
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return ""
    return x


def build_records(args) -> list[dict]:
    rng = np.random.default_rng(args.seed)
    model, ckpt_sha, thr, ckpt_path = load_verified_baseline_unet(device="cpu")
    import yaml
    cfg = yaml.safe_load((V2 / "config" / "model_config.yaml").read_text(encoding="utf-8"))
    expected_sha = cfg["baseline_checkpoint"].get("expected_sha256")
    print(f"[frozen] {ckpt_path.name} sha={ckpt_sha[:12]} threshold={thr} "
          f"params={sum(p.numel() for p in model.parameters())}")

    ens_models = None
    if args.ensemble == "clean":
        ens = load_ensemble_unets(device="cpu")
        ens_models = [m for m, _, _ in ens]
        print(f"[ensemble] loaded {len(ens_models)} models")

    names = sorted(p.name for p in IMAGES.glob("*.png"))
    if args.limit:
        names = names[: args.limit]
    variants = args.variants.split(",") if args.variants else VARIANT_ORDER
    records: list[dict] = []
    t0 = time.time()

    for idx, nm in enumerate(names):
        stem = Path(nm).stem
        family = stem.split("_")[0]
        rgb0 = cv2.cvtColor(cv2.imread(str(IMAGES / nm), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        gt = load_gt(stem, rgb0.shape[:2])

        for v in variants:
            rgb = _apply_variant(rgb0, v, rng)
            source = (IMAGES / nm) if v == "clean" else _png_bytes(rgb)
            tag = f"{stem}|{v}"
            base = run_pipeline(
                source=source, source_name=tag, stain="massons_trichrome",
                nominal_mpp=NOMINAL_MPP, model=model, ckpt_sha=ckpt_sha, expected_sha=expected_sha,
                tta_mode=args.tta, ens_models=(ens_models if (args.ensemble == "clean" and v == "clean") else None),
                rng=rng,
            )
            rec = _record(dict(image=nm, stem=stem, family=family, variant=v,
                               perturbation_family=PERTURBATION_FAMILY.get(v, "other"),
                               stain_declared="massons_trichrome", calibration="nominal",
                               manipulation="photometric"), gt, base)
            records.append(rec)

        # Metadata-adversarial manipulations on the clean image only
        for manip, stain, mpp in (
            ("mislabel_stain_he", "he", NOMINAL_MPP),
            ("no_calibration", "massons_trichrome", None),
        ):
            base = run_pipeline(
                source=(IMAGES / nm), source_name=f"{stem}|{manip}", stain=stain,
                nominal_mpp=mpp, model=model, ckpt_sha=ckpt_sha, expected_sha=expected_sha,
                tta_mode="none", ens_models=None, rng=rng,
            )
            rec = _record(dict(image=nm, stem=stem, family=family, variant="clean",
                               perturbation_family="baseline", stain_declared=stain,
                               calibration=("none" if mpp is None else "nominal"),
                               manipulation=manip), gt, base)
            records.append(rec)

        if (idx + 1) % 5 == 0 or idx == 0:
            print(f"  [{idx+1}/{len(names)}] {nm}  elapsed={time.time()-t0:.0f}s  records={len(records)}")

    print(f"[done] {len(records)} records in {time.time()-t0:.0f}s")
    return records


def _record(meta: dict, gt: np.ndarray, b: dict) -> dict:
    rgb = b["rgb"]
    eligible = b["eligible"]
    el_px = max(1, int(eligible.sum()))
    fib = b["fib_mask"].astype(bool)
    col = b["col_mask"].astype(bool) if b["col_mask"] is not None else np.zeros_like(fib)

    gt_px = int(np.logical_and(gt, eligible).sum())
    gt_pct = 100.0 * gt_px / el_px
    ai_px = int(np.logical_and(fib, eligible).sum())
    ai_pct = 100.0 * ai_px / el_px
    col_px = int(np.logical_and(col, eligible).sum())
    col_pct = 100.0 * col_px / el_px

    seg = compute_binary_segmentation_metrics(fib, gt)
    seg_col = compute_binary_segmentation_metrics(col, gt)

    fd = fib_tissue_pct_decision(b["decisions_full"])
    cd = None
    for d in b["decisions_full"]:
        if d.measurement == MeasurementKind.COLLAGEN_TISSUE_PERCENT:
            cd = d

    abs_err = abs(ai_pct - gt_pct)
    rel_err = (abs_err / gt_pct * 100.0) if gt_pct > 0 else float("nan")
    col_abs_err = abs(col_pct - gt_pct)

    rec = {
        **meta,
        "input_sha256": b["ing"].input_sha256,
        "release_fib_tissue_pct": fd.status.value if fd else "MISSING",
        "release_collagen_tissue_pct": cd.status.value if cd else "MISSING",
        # segmentation
        "dice": seg.dice, "iou": seg.iou, "precision": seg.precision,
        "recall": seg.recall_sensitivity, "specificity": seg.specificity,
        "vol_diff_pp": seg.volume_difference_pp, "boundary_f1_2px": seg.boundary_f1_2px,
        "hd95_px": seg.hausdorff_95_px,
        "col_dice_vs_gt": seg_col.dice, "col_iou_vs_gt": seg_col.iou,
        "col_precision": seg_col.precision, "col_recall": seg_col.recall_sensitivity,
        "col_specificity": seg_col.specificity, "col_boundary_f1_2px": seg_col.boundary_f1_2px,
        "col_hd95_px": seg_col.hausdorff_95_px,
        # measurement
        "gt_fibrosis_pct_tissue": round(gt_pct, 6),
        "ai_fibrosis_pct_tissue": round(ai_pct, 6),
        "collagen_pct_tissue": round(col_pct, 6),
        "fib_abs_err_pp": round(abs_err, 6),
        "fib_signed_err_pp": round(ai_pct - gt_pct, 6),
        "fib_rel_err_pct": numeric(round(rel_err, 6)) if gt_pct > 0 else "",
        "collagen_abs_err_vs_fibrosisGT_pp": round(col_abs_err, 6),
        "eligible_tissue_px": el_px,
        "tissue_fraction": b["qc"].tissue_fraction,
        # disagreement
        "agreement_dice": b["meas"].fibrosis_vs_collagen_agreement.dice if b["meas"].fibrosis_vs_collagen_agreement.available else "",
        "agreement_iou": b["meas"].fibrosis_vs_collagen_agreement.iou if b["meas"].fibrosis_vs_collagen_agreement.available else "",
        "disagreement_pp": b["meas"].fibrosis_vs_collagen_agreement.disagreement_pp if b["meas"].fibrosis_vs_collagen_agreement.available else "",
        "disagreement_flagged": int(b["meas"].fibrosis_vs_collagen_agreement.disagreement_flagged),
        # QC / reliability
        "qc_score": b["qc"].image_quality_score,
        "qc_stain_status": b["qc"].stain_compatibility_status,
        "qc_calibration_status": b["qc"].calibration_status,
        "qc_tissue_suitability": b["qc"].tissue_suitability,
        "qc_ood_status": b["qc"].rgb_ood_status,
        "qc_processing_eligibility": b["qc"].processing_eligibility.value,
        "qc_n_refusals": len(b["qc"].refusal_reasons),
        "qc_n_warnings": len(b["qc"].artefact_warnings),
        "rel_tier": b["rel"].tier.value,
        "rel_decision_status": b["rel"].decision_status.value,
        "rel_rejection_recommended": int(b["rel"].rejection_recommended),
        "rel_mean_entropy": b["rel"].mean_predictive_entropy,
        "rel_mean_tta_std": numeric(b["rel"].mean_tta_std),
        "rel_tta_iou_stability": numeric(b["rel"].tta_mask_iou_stability),
        "rel_ensemble_std": numeric(b["rel"].ensemble_std_mean),
        "rel_n_reasons": len(b["rel"].reasons),
        # risk signals
        **{f"risk_{k}": round(v, 8) for k, v in b["risk"].items()},
        # derived labels
        "label_unreliable": int(abs_err > ERROR_THRESHOLD_PP),
    }
    # ablation decision statuses
    for name in ABLATION_NAMES:
        _, dec = decisions_with_ablation(b, name)
        rec[f"abl_{name}_fib_tissue_pct"] = decision_status(dec, MeasurementKind.FIBROSIS_TISSUE_PERCENT)
        rec[f"abl_{name}_released_fib"] = int(decision_status(dec, MeasurementKind.FIBROSIS_TISSUE_PERCENT) != "SUPPRESSED")
    # adversarial decision-logic probes (gate fires when evidence is absent)
    rec["probe_integrity_bad_suppressed"] = int(
        decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, ai_pct,
                           replace(b["ev"], checkpoint=CheckpointIntegrityEvidence(
                               expected_sha256="0" * 64, observed_sha256="1" * 64, verified_by_loader=True))
                           ).status == DecisionStatus.SUPPRESSED)
    rec["probe_no_tissue_suppressed"] = int(
        decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, ai_pct,
                           replace(b["ev"], tissue_mask_available=False)).status == DecisionStatus.SUPPRESSED)
    rec["probe_no_denominator_suppressed"] = int(
        decide_measurement(MeasurementKind.FIBROSIS_TISSUE_PERCENT, ai_pct,
                           replace(b["ev"], eligible_tissue_pixels=0)).status == DecisionStatus.SUPPRESSED)
    rec["released_fib"] = int(rec["release_fib_tissue_pct"] != "SUPPRESSED")
    return rec


# --------------------------------------------------------------------------- #
# Aggregation & statistics
# --------------------------------------------------------------------------- #
def bootstrap_ci(values: np.ndarray, families: np.ndarray, *, n_boot=10000, seed=20261230, stat=np.mean):
    """Family-clustered bootstrap 95% CI."""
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


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None):
    import csv
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
        for r in rows:
            for k in r:
                if k not in fieldnames:
                    fieldnames.append(k)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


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


def _rate(mask_released, mask_pool, families=None):
    num = int(np.sum(mask_released & mask_pool))
    den = int(np.sum(mask_pool))
    if den == 0:
        return ("", "", "", 0)
    val = 100.0 * num / den
    if families is not None:
        fams = np.asarray(families)[mask_pool]
        flags = mask_released[mask_pool].astype(np.float64)
        _, lo, hi = bootstrap_ci(flags * 100.0, fams)
        return (round(val, 4), round(lo, 4), round(hi, 4), den)
    return (round(val, 4), "", "", den)


def aggregate_block(rows: list[dict], *, ci=True) -> dict:
    """Compute the standard metric block for a group of records."""
    if not rows:
        return {}
    fams = [r["family"] for r in rows]
    gt = np.asarray([_f(r["gt_fibrosis_pct_tissue"]) for r in rows])
    ai = np.asarray([_f(r["ai_fibrosis_pct_tissue"]) for r in rows])
    err = np.asarray([_f(r["fib_abs_err_pp"]) for r in rows])
    signed = np.asarray([_f(r["fib_signed_err_pp"]) for r in rows])
    rel = np.asarray([_f(r["fib_rel_err_pct"]) for r in rows])
    colerr = np.asarray([_f(r["collagen_abs_err_vs_fibrosisGT_pp"]) for r in rows])
    released = np.asarray([int(r["released_fib"]) for r in rows], dtype=bool)
    unreliable = np.asarray([int(r["label_unreliable"]) for r in rows], dtype=bool)

    blk: dict = {"n": len(rows), "n_families": len(set(fams))}

    blk["dice_mean"], blk["dice_ci_lo"], blk["dice_ci_hi"] = _mean([_f(r["dice"]) for r in rows], fams, ci)
    blk["iou_mean"], _, _ = _mean([_f(r["iou"]) for r in rows], None, False)
    blk["precision_mean"], _, _ = _mean([_f(r["precision"]) for r in rows], None, False)
    blk["recall_mean"], _, _ = _mean([_f(r["recall"]) for r in rows], None, False)
    blk["boundary_f1_mean"], _, _ = _mean([_f(r["boundary_f1_2px"]) for r in rows], None, False)
    blk["hd95_median"], _, _ = _mean([_f(r["hd95_px"]) for r in rows], None, False)

    blk["fib_pct_mae_pp"], blk["fib_pct_mae_ci_lo"], blk["fib_pct_mae_ci_hi"] = _mean(err, fams, ci)
    blk["fib_pct_rmse_pp"] = round(float(np.sqrt(np.nanmean(err ** 2))), 6)
    blk["fib_pct_bias_pp"] = round(float(np.nanmean(signed)), 6)
    blk["fib_pct_rel_err_median"] = round(float(np.nanmedian(rel)), 4)
    blk["fib_pct_rel_err_mean"] = round(float(np.nanmean(rel)), 4)

    blk["collagen_mask_dice_vs_fibGT_mean"], _, _ = _mean([_f(r["col_dice_vs_gt"]) for r in rows], None, False)
    blk["collagen_pct_abs_err_vs_fibGT_pp"], _, _ = _mean(colerr, None, False)

    blk["disagreement_pp_mean"], _, _ = _mean([_f(r["disagreement_pp"]) for r in rows], None, False)
    blk["disagreement_flagged_pct"] = round(100.0 * float(np.mean([int(r["disagreement_flagged"]) for r in rows])), 4)
    blk["agreement_dice_mean"], _, _ = _mean([_f(r["agreement_dice"]) for r in rows], None, False)

    blk["coverage_pct"], blk["coverage_ci_lo"], blk["coverage_ci_hi"], _ = _rate(released, np.ones(len(rows), bool), fams)
    far, far_lo, far_hi, far_n = _rate(released, unreliable, fams)
    blk["far_pct"], blk["far_ci_lo"], blk["far_ci_hi"], blk["far_den"] = far, far_lo, far_hi, far_n
    frr, frr_lo, frr_hi, frr_n = _rate(~released, ~unreliable, fams)
    blk["frr_pct"], blk["frr_ci_lo"], blk["frr_ci_hi"], blk["frr_den"] = frr, frr_lo, frr_hi, frr_n
    blk["released_mae_pp"] = round(float(np.nanmean(err[released])), 6) if released.any() else ""
    blk["suppressed_mae_pp"] = round(float(np.nanmean(err[~released])), 6) if (~released).any() else ""

    blk["qc_score_mean"], _, _ = _mean([_f(r["qc_score"]) for r in rows], None, False)
    blk["entropy_mean"], _, _ = _mean([_f(r["rel_mean_entropy"]) for r in rows], None, False)
    blk["n_suppressed"] = int(np.sum(~released))
    blk["n_unreliable"] = int(np.sum(unreliable))
    return blk


def add_quantification_agreement(blk: dict, rows: list[dict], key: str):
    ai = np.asarray([_f(r["ai_fibrosis_pct_tissue"]) for r in rows])
    gt = np.asarray([_f(r["gt_fibrosis_pct_tissue"]) for r in rows])
    try:
        st = compute_quantification_agreement(ai, gt)
        blk[f"{key}_pearson_r"] = round(st.pearson_r, 6) if st.pearson_r is not None else ""
        blk[f"{key}_spearman_rho"] = round(st.spearman_rho, 6) if st.spearman_rho is not None else ""
        blk[f"{key}_lins_ccc"] = round(st.lins_ccc, 6) if st.lins_ccc is not None else ""
        blk[f"{key}_bland_altman_lo_pp"] = round(st.bland_altman_loa_low_pp, 6)
        blk[f"{key}_bland_altman_hi_pp"] = round(st.bland_altman_loa_high_pp, 6)
    except ValueError:
        pass


def error_vs_coverage(rows: list[dict], *, n_points=20, n_perm=2000, seed=20261230) -> list[dict]:
    """Released-subset MAE as a function of coverage for each reliability signal."""
    err = np.asarray([_f(r["fib_abs_err_pp"]) for r in rows], dtype=np.float64)
    n = err.size
    if n == 0:
        return []
    out = []
    grids = np.unique(np.clip(np.round(np.linspace(1, n, n_points)).astype(int), 1, n))
    # random baseline band
    rng = np.random.default_rng(seed)
    for k in grids:
        perms = np.empty(n_perm)
        for i in range(n_perm):
            sel = rng.permutation(n)[:k]
            perms[i] = err[sel].mean()
        out.append({"signal": "random", "coverage": k / n, "released_n": int(k),
                    "released_mae_pp": round(float(perms.mean()), 6),
                    "band_lo_pp": round(float(np.percentile(perms, 2.5)), 6),
                    "band_hi_pp": round(float(np.percentile(perms, 97.5)), 6)})
    for sig in SIGNAL_NAMES:
        if sig == "random":
            continue
        risk = np.asarray([_f(r[f"risk_{sig}"]) for r in rows], dtype=np.float64)
        risk = np.nan_to_num(risk, nan=0.0)
        order = np.argsort(risk, kind="mergesort")  # lowest risk first
        for k in grids:
            sel = order[:k]
            out.append({"signal": sig, "coverage": k / n, "released_n": int(k),
                        "released_mae_pp": round(float(err[sel].mean()), 6),
                        "band_lo_pp": "", "band_hi_pp": ""})
    return out


def permutation_p(rows: list[dict], signal: str, coverage: float, *, n_perm=10000, seed=20261230):
    """One-sided permutation test: is the risk-ranked released-subset MAE lower than a
    random release of the same size?  Returns (observed, random_mean, p_value)."""
    err = np.asarray([_f(r["fib_abs_err_pp"]) for r in rows], dtype=np.float64)
    n = err.size
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    k = max(1, min(n, int(round(coverage * n))))
    risk = np.nan_to_num(np.asarray([_f(r[f"risk_{signal}"]) for r in rows]), nan=0.0)
    order = np.argsort(risk, kind="mergesort")   # lowest risk first
    obs = float(err[order[:k]].mean())
    rng = np.random.default_rng(seed)
    draws = np.empty(n_perm)
    for i in range(n_perm):
        draws[i] = err[rng.permutation(n)[:k]].mean()
    p = (1.0 + float(np.sum(draws <= obs))) / (n_perm + 1.0)
    return (obs, float(draws.mean()), float(p))


def paired_cluster_perm_p(deltas, families, *, n_perm=10000, seed=20261230) -> float:
    """Cluster-robust paired permutation test on per-record differences.

    Signs are flipped at the *family* (cluster) level, so within-family correlation is
    respected.  Returns a two-sided p-value; 1.0 when the observed difference is exactly 0.
    """
    d = np.asarray(deltas, dtype=np.float64)
    fams = np.asarray(families)
    uniq = np.unique(fams)
    if uniq.size < 2 or d.size < 2:
        return float("nan")
    fam_sum = np.array([d[fams == f].sum() for f in uniq])
    n = float(d.size)
    obs = abs(float(fam_sum.sum() / n))
    if obs == 0.0:
        return 1.0
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(n_perm):
        signs = rng.integers(0, 2, size=uniq.size) * 2 - 1
        if abs(float((fam_sum * signs).sum() / n)) >= obs:
            ge += 1
    return (1.0 + ge) / (n_perm + 1.0)


def load_records_csv(path) -> list[dict]:
    """Re-read a previously written per_sample.csv (values stay as strings; downstream
    helpers accept strings).  Enables fast, model-free regeneration of the aggregate
    artefacts without re-running inference."""
    import csv
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--variants", default="")
    ap.add_argument("--tta", choices=["none", "clean", "all"], default="clean")
    ap.add_argument("--ensemble", choices=["none", "clean"], default="clean")
    ap.add_argument("--reuse", default="", help="reuse an existing per_sample.csv instead of running the model")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.reuse:
        records = load_records_csv(args.reuse)
        print(f"[reuse] {len(records)} records from {args.reuse}")
    else:
        records = build_records(args)
    fieldnames = list(records[0].keys())
    for r in records:
        for k in r:
            if k not in fieldnames:
                fieldnames.append(k)
    records = [{k: numeric(r.get(k, "")) for k in fieldnames} for r in records]
    write_csv(out / "per_sample.csv", records, fieldnames)
    print(f"[csv] per_sample.csv  ({len(records)} rows)")

    photo = [r for r in records if r["manipulation"] == "photometric"]
    clean = [r for r in photo if r["variant"] == "clean"]
    mislabel = [r for r in records if r["manipulation"] == "mislabel_stain_he"]
    noc = [r for r in records if r["manipulation"] == "no_calibration"]

    # ---------------- config_comparison.csv ----------------
    cfg_rows = []
    for label, rs, notes in (
        ("A_frozen_unet__clean", clean, "Frozen U-Net binary mask vs manual fibrosis masks (clean cohort)."),
        ("A_frozen_unet__all_photometric", photo, "Frozen U-Net vs manual fibrosis masks across all photometric variants."),
        ("B_classical_collagen__clean", clean, "Classical trichrome OD+Lab-blueness collagen mask. Headline Dice/IoU/error describe the COLLAGEN mask vs the fibrosis reference: a CROSS-METHOD proxy, NOT collagen accuracy."),
        ("B_classical_collagen__all_photometric", photo, "Classical collagen across all photometric variants (cross-method proxy only)."),
        ("C_ungated__clean", clean, "U-Net + classical collagen, no reliability gating, no RenalGuard."),
        ("C_ungated__all_photometric", photo, "Ungated measurement across all photometric variants."),
        ("D_full__clean", clean, "Full RenalFibro-AI (reliability + RenalGuard)."),
        ("D_full__all_photometric", photo, "Full system across all photometric variants."),
        ("D_full__all_records", records, "Full system across every record incl. metadata-adversarial manipulations."),
    ):
        blk = aggregate_block(rs)
        add_quantification_agreement(blk, rs, "fib")
        # Config B has no U-Net: its primary segmentation is the classical collagen mask, so
        # headline Dice/IoU/error must describe the COLLAGEN output vs the fibrosis reference
        # (a cross-method proxy, not collagen accuracy).
        if label.startswith("B_"):
            fams = [r["family"] for r in rs]
            blk["dice_mean"], blk["dice_ci_lo"], blk["dice_ci_hi"] = _mean([_f(r["col_dice_vs_gt"]) for r in rs], fams)
            blk["iou_mean"], _, _ = _mean([_f(r["col_iou_vs_gt"]) for r in rs], None, False)
            blk["precision_mean"], _, _ = _mean([_f(r.get("col_precision", "")) for r in rs], None, False)
            blk["recall_mean"], _, _ = _mean([_f(r.get("col_recall", "")) for r in rs], None, False)
            blk["boundary_f1_mean"], _, _ = _mean([_f(r.get("col_boundary_f1_2px", "")) for r in rs], None, False)
            blk["hd95_median"], _, _ = _mean([_f(r.get("col_hd95_px", "")) for r in rs], None, False)
            cerr = np.asarray([_f(r["collagen_abs_err_vs_fibrosisGT_pp"]) for r in rs])
            blk["fib_pct_mae_pp"], blk["fib_pct_mae_ci_lo"], blk["fib_pct_mae_ci_hi"] = _mean(cerr, fams)
            blk["fib_pct_rmse_pp"] = round(float(np.sqrt(np.nanmean(cerr ** 2))), 6)
            blk["fib_pct_bias_pp"] = round(float(np.nanmean(np.asarray(
                [_f(r["collagen_pct_tissue"]) - _f(r["gt_fibrosis_pct_tissue"]) for r in rs]))), 6)
        # Configs A/B/C apply no acceptance gating: every measurement is reported, so the
        # acceptance endpoints are their ungated values (coverage/FAR = 100%, FRR = 0) rather
        # than inheriting config D's gated decisions.
        if label[0] in ("A", "B", "C"):
            blk["coverage_pct"], blk["coverage_ci_lo"], blk["coverage_ci_hi"] = 100.0, 100.0, 100.0
            blk["far_pct"], blk["far_ci_lo"], blk["far_ci_hi"] = 100.0, 100.0, 100.0
            blk["frr_pct"], blk["frr_ci_lo"], blk["frr_ci_hi"] = 0.0, 0.0, 0.0
            blk["released_mae_pp"] = blk.get("fib_pct_mae_pp", "")
            blk["suppressed_mae_pp"] = ""
            blk["n_suppressed"] = 0
        cfg_rows.append({"config": label, "notes": notes, **blk})
    write_csv(out / "config_comparison.csv", cfg_rows)
    print("[csv] config_comparison.csv")

    # ---------------- ablation_study.csv ----------------
    abl_rows = []
    base = aggregate_block(photos_only := photo)
    for name in ABLATION_NAMES:
        rel_key = f"abl_{name}_released_fib"
        for cohort_label, rs in (("photometric", photo), ("all_records", records)):
            released = np.asarray([int(r[rel_key]) for r in rs], dtype=bool)
            err = np.asarray([_f(r["fib_abs_err_pp"]) for r in rs])
            unreliable = np.asarray([int(r["label_unreliable"]) for r in rs], dtype=bool)
            fams = [r["family"] for r in rs]
            cov, cov_lo, cov_hi, _ = _rate(released, np.ones(len(rs), bool), fams)
            far, far_lo, far_hi, far_n = _rate(released, unreliable, fams)
            frr, frr_lo, frr_hi, frr_n = _rate(~released, ~unreliable, fams)
            abl_rows.append({
                "ablation": name, "cohort": cohort_label, "n": len(rs),
                "coverage_pct": cov, "coverage_ci_lo": cov_lo, "coverage_ci_hi": cov_hi,
                "far_pct": far, "far_ci_lo": far_lo, "far_ci_hi": far_hi, "far_den": far_n,
                "frr_pct": frr, "frr_ci_lo": frr_lo, "frr_ci_hi": frr_hi, "frr_den": frr_n,
                "released_mae_pp": round(float(np.nanmean(err[released])), 6) if released.any() else "",
            })
    # full-gating reference rows
    for cohort_label, rs in (("photometric", photo), ("all_records", records)):
        released = np.asarray([int(r["released_fib"]) for r in rs], dtype=bool)
        err = np.asarray([_f(r["fib_abs_err_pp"]) for r in rs])
        unreliable = np.asarray([int(r["label_unreliable"]) for r in rs], dtype=bool)
        fams = [r["family"] for r in rs]
        cov, cov_lo, cov_hi, _ = _rate(released, np.ones(len(rs), bool), fams)
        far, far_lo, far_hi, far_n = _rate(released, unreliable, fams)
        frr, frr_lo, frr_hi, frr_n = _rate(~released, ~unreliable, fams)
        abl_rows.append({
            "ablation": "FULL_GATING_reference", "cohort": cohort_label, "n": len(rs),
            "coverage_pct": cov, "coverage_ci_lo": cov_lo, "coverage_ci_hi": cov_hi,
            "far_pct": far, "far_ci_lo": far_lo, "far_ci_hi": far_hi, "far_den": far_n,
            "frr_pct": frr, "frr_ci_lo": frr_lo, "frr_ci_hi": frr_hi, "frr_den": frr_n,
            "released_mae_pp": round(float(np.nanmean(err[released])), 6) if released.any() else "",
        })
    write_csv(out / "ablation_study.csv", abl_rows)
    print("[csv] ablation_study.csv")

    # ---------------- reliability_acceptance.csv ----------------
    acc_rows = []
    def confusion(rs, key):
        rel = np.asarray([int(r[key]) for r in rs], dtype=bool)
        unl = np.asarray([int(r["label_unreliable"]) for r in rs], dtype=bool)
        return dict(tp_release=float(np.sum(rel & ~unl)), fp_release=float(np.sum(rel & unl)),
                    tn_suppress=float(np.sum(~rel & unl)), fn_suppress=float(np.sum(~rel & ~unl)),
                    n=len(rs), coverage=float(np.mean(rel)) if rs else float("nan"))
    for lab, rs in (("D_full__all_records", records), ("D_full__photometric", photo),
                    ("D_full__mislabel_stain_he", mislabel), ("D_full__no_calibration", noc)):
        c = confusion(rs, "released_fib")
        acc_rows.append({"group": lab, "decision_key": "released_fib", **c})
    for name in ABLATION_NAMES:
        c = confusion(records, f"abl_{name}_released_fib")
        acc_rows.append({"group": f"E_ablate_{name}__all_records", "decision_key": f"abl_{name}_released_fib", **c})
    for thr in (3.0, 5.0, 10.0):
        for lab, rs in (("D_full__all_records", records),):
            rel = np.asarray([int(r["released_fib"]) for r in rs], dtype=bool)
            unl = np.asarray([_f(r["fib_abs_err_pp"]) > thr for r in rs], dtype=bool)
            acc_rows.append({"group": f"{lab}__thr{thr:g}pp", "decision_key": "released_fib",
                             "tp_release": float(np.sum(rel & ~unl)), "fp_release": float(np.sum(rel & unl)),
                             "tn_suppress": float(np.sum(~rel & unl)), "fn_suppress": float(np.sum(~rel & ~unl)),
                             "n": len(rs), "coverage": float(np.mean(rel))})
    write_csv(out / "reliability_acceptance.csv", acc_rows)
    print("[csv] reliability_acceptance.csv")

    # ---------------- error_vs_coverage.csv ----------------
    evc = error_vs_coverage(photo)
    write_csv(out / "error_vs_coverage.csv", evc)
    print(f"[csv] error_vs_coverage.csv ({len(evc)} rows)")

    # ---------------- per_perturbation.csv ----------------
    perp_rows = []
    for pf in sorted(set(r["perturbation_family"] for r in photo)):
        rs = [r for r in photo if r["perturbation_family"] == pf]
        blk = aggregate_block(rs, ci=False)
        perp_rows.append({"perturbation_family": pf, **blk})
    write_csv(out / "per_perturbation.csv", perp_rows)
    print("[csv] per_perturbation.csv")

    # ---------------- statistics_ci.csv ----------------
    stat_rows = []
    ci_map = {
        "dice_mean": ("dice_ci_lo", "dice_ci_hi"),
        "fib_pct_mae_pp": ("fib_pct_mae_ci_lo", "fib_pct_mae_ci_hi"),
        "coverage_pct": ("coverage_ci_lo", "coverage_ci_hi"),
        "far_pct": ("far_ci_lo", "far_ci_hi"),
        "frr_pct": ("frr_ci_lo", "frr_ci_hi"),
    }
    for lab, rs in (("A_frozen_unet__clean", clean), ("C_ungated__clean", clean),
                    ("C_ungated__all_photometric", photo), ("D_full__clean", clean),
                    ("D_full__all_photometric", photo), ("D_full__all_records", records)):
        blk = aggregate_block(rs)
        for k, (clo, chi) in ci_map.items():
            stat_rows.append({"group": lab, "metric": k, "value": blk.get(k, ""),
                              "ci_lo": blk.get(clo, ""), "ci_hi": blk.get(chi, ""),
                              "n": blk["n"], "n_families": blk["n_families"]})

    from scipy import stats as sstats
    allerr = np.asarray([_f(r["fib_abs_err_pp"]) for r in records])
    relmask = np.asarray([int(r["released_fib"]) for r in records], dtype=bool)
    # (1) Are released measurements LESS accurate than suppressed ones?  (Mann-Whitney U,
    #     one-sided "greater") -> documents the null/negative result of the shipped policy.
    try:
        u = sstats.mannwhitneyu(allerr[relmask], allerr[~relmask], alternative="greater")
        stat_rows.append({"group": "D_full__all_records",
                          "metric": "mannwhitney_released>suppressed_error",
                          "value": f"U={u.statistic:.1f};p={u.pvalue:.6g}",
                          "ci_lo": "", "ci_hi": "", "n": len(records), "n_families": 10})
    except ValueError:
        pass
    # (2) Permutation test: does risk-ranked release beat random release at matched coverage?
    for sig in ("mean_entropy", "quality_score", "cross_method_disagreement_pp"):
        for cov in (0.25, 0.50):
            obs, rnd, p = permutation_p(photo, sig, cov, n_perm=10000, seed=args.seed)
            stat_rows.append({"group": f"D_full__photometric__cov{int(cov*100)}",
                              "metric": f"permutation[{sig}]_released_vs_random_mae",
                              "value": (f"obs={obs:.4f};random={rnd:.4f};delta_pp={rnd-obs:.4f};p={p:.6g}"
                                        if obs == obs else ""),
                              "ci_lo": "", "ci_hi": "", "n": len(photo), "n_families": 10})
    write_csv(out / "statistics_ci.csv", stat_rows)
    print("[csv] statistics_ci.csv")

    # ---------------- ablation_statistics.csv (Holm-Bonferroni) ----------------
    r_full = np.asarray([int(r["released_fib"]) for r in records], dtype=bool)
    unl = np.asarray([int(r["label_unreliable"]) for r in records], dtype=bool)
    fams_all = np.asarray([r["family"] for r in records])
    ui = np.where(unl)[0]
    abl_stats = []
    for name in ABLATION_NAMES:
        r_abl = np.asarray([int(r[f"abl_{name}_released_fib"]) for r in records], dtype=bool)
        d_cov = r_abl.astype(float) - r_full.astype(float)
        _, clo, chi = bootstrap_ci(d_cov, fams_all, seed=args.seed)
        d_far = r_abl[ui].astype(float) - r_full[ui].astype(float)
        _, flo, fhi = bootstrap_ci(d_far, fams_all[ui], seed=args.seed) if d_far.size else (0.0, 0.0, 0.0)
        abl_stats.append({
            "ablation": name,
            "d_coverage_pct": round(100.0 * float(d_cov.mean()), 4),
            "d_cov_ci_lo_pct": round(100.0 * clo, 4), "d_cov_ci_hi_pct": round(100.0 * chi, 4),
            "d_far_pct": round(100.0 * float(d_far.mean()), 4) if d_far.size else "",
            "d_far_ci_lo_pct": round(100.0 * flo, 4) if d_far.size else "",
            "d_far_ci_hi_pct": round(100.0 * fhi, 4) if d_far.size else "",
            "p_raw": paired_cluster_perm_p(d_cov, fams_all, seed=args.seed),
            "n": len(records), "n_families": len(set(fams_all)),
        })
    order = sorted(range(len(abl_stats)), key=lambda i: abl_stats[i]["p_raw"])
    m = len(abl_stats)
    prev = 0.0
    for rank, i in enumerate(order):
        adj = min(1.0, max(prev, (m - rank) * abl_stats[i]["p_raw"]))
        abl_stats[i]["p_holm"] = round(adj, 6)
        prev = adj
    for a in abl_stats:
        a["p_raw"] = round(a["p_raw"], 6)
    write_csv(out / "ablation_statistics.csv", abl_stats)
    print("[csv] ablation_statistics.csv")

    # ---------------- summary_metrics.csv ----------------
    summ = [{"cohort": lab, **aggregate_block(rs)}
            for lab, rs in (("photometric", photo), ("clean", clean),
                            ("mislabel_stain_he", mislabel), ("no_calibration", noc), ("all_records", records))]
    write_csv(out / "summary_metrics.csv", summ)
    print("[csv] summary_metrics.csv")

    with (out / "_run_manifest.json").open("w", encoding="utf-8") as f:
        json.dump({"seed": args.seed, "variants": args.variants or VARIANT_ORDER,
                   "tta": args.tta, "ensemble": args.ensemble,
                   "n_records": len(records), "error_threshold_pp": ERROR_THRESHOLD_PP,
                   "nominal_mpp": NOMINAL_MPP, "fieldnames": fieldnames}, f, indent=2)


if __name__ == "__main__":
    main()

