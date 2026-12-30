"""End-to-end Modules A-I Research Analysis Pipeline Orchestrator."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
import torch

from collagen_quantification.quantifier import quantify_collagen_staining
from fibrosis_segmentation.baseline_loader import (
    load_verified_baseline_unet,
    load_verified_baseline_unet_with_integrity,
    predict_probability_map,
)
from ingestion.calibration import get_software_provenance
from ingestion.loader import (
    IngestedImage,
    SampleMetadata,
    WsiTile,
    ingest_image,
    iter_wsi_tile_records,
    select_wsi_level_for_target_mpp,
)
from measurement.engine import (
    QuantitativeMeasurementReport,
    aggregate_tiled_measurements,
    compute_quantitative_measurements,
)
from molecular_integration.matcher import analyze_matched_molecular_data
from preprocessing.stain_deconv import compute_tissue_and_artefact_masks
from preprocessing.tiling import verify_no_double_rescaling
from provenance import RESEARCH_DISCLAIMER, ValidationMode, ValueProvenance
from renalguard.adapter import (
    build_measurement_evidence,
    decision_payload as renalguard_decision_payload,
    evaluate_pipeline_measurements,
    sanitize_measurement_report,
)
from renalguard.policy import MeasurementKind
from quality_control.qc_engine import (
    QualityControlReport,
    TiledQcAccumulator,
    evaluate_quality_control,
    evaluate_tiled_quality_control,
)
from report_extraction.parser import (
    extract_text_from_file,
    parse_biopsy_report_text,
    reconcile_report_with_image,
)
from reporting.safety import redact_rejected_pipeline_payload
from tissue_segmentation.compartments import segment_compartments
from uncertainty.reliability import (
    _binary_entropy,
    MeasurementDecisionStatus,
    assess_prediction_reliability,
    compute_ensemble_uncertainty,
    compute_tta_uncertainty,
)


@dataclass
class AnalysisPipelineResult:
    run_id: str
    timestamp_utc: str
    mode: ValidationMode
    payload: dict[str, Any]
    rgb_preview: np.ndarray
    eligible_tissue_mask: np.ndarray | None
    fibrosis_prob_map: np.ndarray | None
    fibrosis_mask: np.ndarray | None
    collagen_mask: np.ndarray | None
    collagen_intensity_map: np.ndarray | None
    uncertainty_heatmap: np.ndarray | None
    qc: QualityControlReport
    measurements: QuantitativeMeasurementReport | None


def _build_resolution_metadata(
    ingested: IngestedImage,
    qc: QualityControlReport,
    *,
    wsi_processing_mode: str,
    target_mpp: float = 4.1,
    tile_mpp_x: float | None = None,
    tile_mpp_y: float | None = None,
    tile_manifest: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "processing_mode": wsi_processing_mode if ingested.is_wsi else "standard_image",
        "is_wsi": ingested.is_wsi,
        "native_dimensions": [ingested.width, ingested.height],
        "preview_dimensions": [
            ingested.preview_width or ingested.width,
            ingested.preview_height or ingested.height,
        ],
        "native_mpp_x": ingested.native_mpp_x,
        "native_mpp_y": ingested.native_mpp_y,
        "selected_level": ingested.selected_level,
        "level_downsample": ingested.level_downsample,
        "level_downsample_x": ingested.level_downsample_x,
        "level_downsample_y": ingested.level_downsample_y,
        "preview_mpp_x": ingested.preview_mpp_x,
        "preview_mpp_y": ingested.preview_mpp_y,
        "tile_mpp_x": tile_mpp_x,
        "tile_mpp_y": tile_mpp_y,
        "analysed_mpp_x": qc.mpp_x,
        "analysed_mpp_y": qc.mpp_y,
        "target_mpp": target_mpp,
        "mpp_scope": qc.mpp_scope,
        "tile_manifest": tile_manifest or [],
    }


def _run_wsi_tiled_branch(
    image_source: str | Path,
    *,
    meta: SampleMetadata,
    run_id: str,
    timestamp_utc: str,
    wsi_level: int | None,
    wsi_tile_size: int | None,
    allow_scratch_mode: bool,
    allow_wsi_level_rescaling: bool,
    fibrosis_model: torch.nn.Module | None,
    biopsy_report_text: str | None,
    biopsy_report_path: str | Path | None,
    molecular_df: Any,
    molecular_sample_id: str | None,
    device: str,
    enable_renalguard: bool,
    max_canvas_pixels: int = 16_000_000,
) -> AnalysisPipelineResult:
    """Bounded-memory streaming WSI tiled pipeline (O(1) tile RAM; no full-slide tile list)."""
    software_version, git_commit = get_software_provenance()
    ingested = ingest_image(
        image_source,
        metadata=meta,
        wsi_level=wsi_level,
        load_preview=False,
    )
    if wsi_tile_size is None:
        max_arr_mpp = max(ingested.preview_mpp_x or 4.1, ingested.preview_mpp_y or 4.1)
        eff_tile_size = max(512, min(4096, int(round(512.0 * (4.1 / max(0.05, max_arr_mpp))))))
    else:
        eff_tile_size = int(wsi_tile_size)

    def _tile_stream():
        return iter_wsi_tile_records(
            image_source,
            tile_size=eff_tile_size,
            target_mpp=4.1,
            wsi_level=wsi_level,
            user_mpp_x=meta.user_mpp_x,
            user_mpp_y=meta.user_mpp_y,
            stage_micrometer=meta.stage_micrometer,
        )

    # Pass 1: Bounded-memory streaming QC across tiles (never retains tile arrays in RAM)
    qc_acc = TiledQcAccumulator()
    tile_mpp_x: float | None = None
    tile_mpp_y: float | None = None
    level_ds_x: float | None = None
    level_ds_y: float | None = None
    n_tiles_pass1 = 0
    inferred_lw = 0
    inferred_lh = 0

    for t in _tile_stream():
        if n_tiles_pass1 == 0:
            tile_mpp_x = t.tile_mpp_x
            tile_mpp_y = t.tile_mpp_y
            level_ds_x = t.level_downsample_x
            level_ds_y = t.level_downsample_y
            verify_no_double_rescaling(
                tile_mpp_x,
                tile_mpp_y,
                native_mpp_x=ingested.native_mpp_x,
                native_mpp_y=ingested.native_mpp_y,
                level_downsample_x=level_ds_x,
                level_downsample_y=level_ds_y,
            )
        if t.level_y == 0:
            inferred_lw += t.tile_w
        if t.level_x == 0:
            inferred_lh += t.tile_h
        qc_acc.update(t.rgb_tile)
        n_tiles_pass1 += 1

    if n_tiles_pass1 == 0:
        raise ValueError(f"WSI yielded zero tiles: {image_source}")

    qc = qc_acc.finalize(
        ingested,
        meta,
        allow_scratch_mode=allow_scratch_mode,
        allow_wsi_level_rescaling=allow_wsi_level_rescaling,
    )
    mode = qc.processing_eligibility

    lw = ingested.preview_width or inferred_lw
    lh = ingested.preview_height or inferred_lh
    can_build_full_canvas = (lw * lh) <= max_canvas_pixels
    if can_build_full_canvas:
        rgb_canvas = np.zeros((lh, lw, 3), dtype=np.uint8)
        eligible_canvas: np.ndarray | None = np.zeros((lh, lw), dtype=bool)
        fib_prob_canvas: np.ndarray | None = np.zeros((lh, lw), dtype=np.float32)
        fib_mask_canvas: np.ndarray | None = np.zeros((lh, lw), dtype=bool)
        col_mask_canvas: np.ndarray | None = np.zeros((lh, lw), dtype=bool)
        col_int_canvas: np.ndarray | None = np.zeros((lh, lw), dtype=np.float32)
        scale_vis = 1.0
    else:
        # Bounded low-memory visual thumbnail when pyramid level exceeds canvas pixel budget
        scale_vis = (max_canvas_pixels / float(max(1, lw * lh))) ** 0.5
        vw = max(1, int(round(lw * scale_vis)))
        vh = max(1, int(round(lh * scale_vis)))
        rgb_canvas = np.zeros((vh, vw, 3), dtype=np.uint8)
        eligible_canvas = None
        fib_prob_canvas = None
        fib_mask_canvas = None
        col_mask_canvas = None
        col_int_canvas = None

    # Evaluate model selection once
    used_model: torch.nn.Module | None = None
    used_thresh = 0.5
    used_sha = "none"
    used_ckpt = "none"
    checkpoint_integrity_verified = False
    expected_checkpoint_sha256: str | None = None
    run_unet = mode != ValidationMode.REFUSED and (
        qc.unet_baseline_allowed or (mode == ValidationMode.SCRATCH_VISUALIZATION and allow_scratch_mode)
    )
    if run_unet:
        if fibrosis_model is None:
            if enable_renalguard:
                (
                    used_model,
                    used_sha,
                    used_thresh,
                    ckpt_path,
                    expected_checkpoint_sha256,
                ) = load_verified_baseline_unet_with_integrity(device=device)
                checkpoint_integrity_verified = (
                    isinstance(expected_checkpoint_sha256, str)
                    and len(expected_checkpoint_sha256) == 64
                    and expected_checkpoint_sha256.lower() == used_sha.lower()
                    and all(character in "0123456789abcdef" for character in expected_checkpoint_sha256.lower())
                )
            else:
                used_model, used_sha, used_thresh, ckpt_path = load_verified_baseline_unet(device=device)
            used_ckpt = str(ckpt_path)
        else:
            used_model = fibrosis_model
            used_thresh = 0.5
            used_sha = "custom-model"
            used_ckpt = "in-memory"

    whole_px = 0
    eligible_tissue_px = 0
    fib_whole_px = 0
    fib_tissue_px = 0
    col_whole_px = 0
    col_tissue_px = 0
    inter_tissue_px = 0
    prob_sum = 0.0
    entropy_sum = 0.0
    col_ran_any = False
    tile_manifest: list[dict[str, Any]] = []
    n_tiles_pass2 = 0

    compartments = segment_compartments(np.zeros((16, 16, 3), dtype=np.uint8))

    # Pass 2: Bounded-memory streaming inference, collagen OD, entropy & pixel aggregation
    for t in _tile_stream():
        n_tiles_pass2 += 1
        if can_build_full_canvas:
            rgb_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = t.rgb_tile
        else:
            # Downsample current tile into bounded thumbnail canvas
            vy0 = int(round(t.level_y * scale_vis))
            vx0 = int(round(t.level_x * scale_vis))
            vy1 = min(rgb_canvas.shape[0], max(vy0 + 1, int(round((t.level_y + t.tile_h) * scale_vis))))
            vx1 = min(rgb_canvas.shape[1], max(vx0 + 1, int(round((t.level_x + t.tile_w) * scale_vis))))
            if vy1 > vy0 and vx1 > vx0:
                rgb_canvas[vy0:vy1, vx0:vx1] = cv2.resize(
                    t.rgb_tile, (vx1 - vx0, vy1 - vy0), interpolation=cv2.INTER_AREA
                )

        t_masks = compute_tissue_and_artefact_masks(t.rgb_tile)
        t_tissue = t_masks["tissue_eligible_mask"]
        tw_px = t.tile_w * t.tile_h
        whole_px += tw_px
        eligible_tissue_px += int(t_tissue.sum())
        if can_build_full_canvas and eligible_canvas is not None:
            eligible_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = t_tissue

        t_fib_mask: np.ndarray | None = None
        t_col_mask: np.ndarray | None = None

        if mode != ValidationMode.REFUSED and run_unet and used_model is not None:
            sx = t.tile_mpp_x if mode != ValidationMode.SCRATCH_VISUALIZATION else None
            sy = t.tile_mpp_y if mode != ValidationMode.SCRATCH_VISUALIZATION else None
            fib_res = predict_probability_map(
                t.rgb_tile,
                model=used_model,
                checkpoint_path=used_ckpt,
                checkpoint_sha256_override=used_sha,
                source_mpp_x=sx,
                source_mpp_y=sy,
                target_mpp=4.1,
                threshold=used_thresh,
                device=device,
            )
            t_fib_mask = fib_res.binary_mask_preview
            fib_whole_px += int(t_fib_mask.sum())
            fib_tissue_px += int(np.logical_and(t_fib_mask, t_tissue).sum())
            prob_sum += float(fib_res.probability_map_preview.sum())
            entropy_sum += float(_binary_entropy(fib_res.probability_map_preview).sum())
            if can_build_full_canvas and fib_prob_canvas is not None and fib_mask_canvas is not None:
                fib_prob_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = (
                    fib_res.probability_map_preview
                )
                fib_mask_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = t_fib_mask

        if mode != ValidationMode.REFUSED and (
            qc.collagen_quantification_allowed or (mode == ValidationMode.SCRATCH_VISUALIZATION and allow_scratch_mode)
        ):
            col_res = quantify_collagen_staining(
                t.rgb_tile,
                qc.stain_type,
                eligible_tissue_mask=t_tissue,
                allow_exploratory_proxy=(mode == ValidationMode.SCRATCH_VISUALIZATION),
            )
            if col_res.collagen_mask is not None:
                col_ran_any = True
                t_col_mask = col_res.collagen_mask
                col_whole_px += int(t_col_mask.sum())
                col_tissue_px += int(np.logical_and(t_col_mask, t_tissue).sum())
                if can_build_full_canvas and col_mask_canvas is not None and col_int_canvas is not None:
                    col_mask_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = t_col_mask
                    if col_res.collagen_intensity_map is not None:
                        col_int_canvas[t.level_y : t.level_y + t.tile_h, t.level_x : t.level_x + t.tile_w] = (
                            col_res.collagen_intensity_map
                        )

        if t_fib_mask is not None and t_col_mask is not None:
            inter_tissue_px += int(np.logical_and(t_fib_mask & t_col_mask, t_tissue).sum())

        t_entry = t.to_metadata_dict()
        t_entry["eligible_tissue_pixels"] = int(t_tissue.sum())
        t_entry["fibrosis_pixels"] = int(t_fib_mask.sum()) if t_fib_mask is not None else None
        t_entry["collagen_pixels"] = int(t_col_mask.sum()) if t_col_mask is not None else None
        tile_manifest.append(t_entry)

    # Fix BUG-02: Compute dimensionless pixel fractions in SCRATCH_VISUALIZATION too while strictly blocking mm2/um2
    measurements: QuantitativeMeasurementReport | None = None
    if mode != ValidationMode.REFUSED:
        if mode == ValidationMode.SCRATCH_VISUALIZATION:
            fib_prov = ValueProvenance.SCRATCH_UNCALIBRATED
            col_prov = ValueProvenance.SCRATCH_UNCALIBRATED if col_ran_any else ValueProvenance.UNAVAILABLE
            cal_verified = False
        else:
            fib_prov = ValueProvenance.AI_ESTIMATE
            col_prov = ValueProvenance.CLASSICAL_ESTIMATE if col_ran_any else ValueProvenance.UNAVAILABLE
            cal_verified = qc.calibration_status in {"VERIFIED", "ANISOTROPIC_VERIFIED"}

        measurements = aggregate_tiled_measurements(
            whole_pixels=whole_px,
            eligible_tissue_pixels=eligible_tissue_px,
            fibrosis_pixels_whole=fib_whole_px if run_unet else None,
            fibrosis_pixels_tissue=fib_tissue_px if run_unet else None,
            collagen_pixels_whole=col_whole_px if col_ran_any else None,
            collagen_pixels_tissue=col_tissue_px if col_ran_any else None,
            overlap_intersection_tissue_px=inter_tissue_px,
            tile_mpp_x=tile_mpp_x if cal_verified else None,
            tile_mpp_y=tile_mpp_y if cal_verified else None,
            calibration_verified=cal_verified,
            fibrosis_provenance=fib_prov,
            collagen_provenance=col_prov,
            native_mpp_x=ingested.native_mpp_x,
            native_mpp_y=ingested.native_mpp_y,
            selected_level=ingested.selected_level,
            level_downsample_x=level_ds_x,
            level_downsample_y=level_ds_y,
            calibration_source=ingested.mpp_source,
            calibration_id=ingested.calibration_id,
            calibrated_at_utc=ingested.calibrated_at_utc,
            calibration_uncertainty_rel=ingested.calibration_uncertainty_rel,
            calibration_invalid_reason=ingested.calibration_invalid_reason,
        )

    # Fix BUG-04: Supply streaming mean_entropy_override when full probability canvas is omitted
    mean_ent_stream = (entropy_sum / max(1, whole_px)) if run_unet else None
    reliability = assess_prediction_reliability(
        qc,
        probability_map=fib_prob_canvas,
        agreement=measurements.fibrosis_vs_collagen_agreement if measurements else None,
        denominator_measurement=(
            measurements.denominators.get("eligible_tissue") if measurements else None
        ),
        mean_entropy_override=mean_ent_stream,
        probability_produced=run_unet,
    )
    if reliability.decision_status == MeasurementDecisionStatus.REJECTED and not enable_renalguard:
        measurements = None
        tile_manifest = [
            {
                key: value
                for key, value in tile.items()
                if key not in {"eligible_tissue_pixels", "fibrosis_pixels", "collagen_pixels"}
            }
            for tile in tile_manifest
        ]

    fib_meta = {
        "status": (
            "NOT_RUN"
            if not run_unet
            else ("SCRATCH_UNCALIBRATED" if mode == ValidationMode.SCRATCH_VISUALIZATION else "COMPLETED")
        ),
        "provenance": (
            ValueProvenance.UNAVAILABLE.value
            if not run_unet
            else (
                ValueProvenance.SCRATCH_UNCALIBRATED.value
                if mode == ValidationMode.SCRATCH_VISUALIZATION
                else ValueProvenance.AI_ESTIMATE.value
            )
        ),
        "checkpoint": used_ckpt,
        "checkpoint_sha256": used_sha,
        "threshold": used_thresh,
        "tile_count": n_tiles_pass2,
        "mean_probability": round(prob_sum / max(1, whole_px), 6) if run_unet else None,
        "streaming_mode": True,
        "full_canvas_built": can_build_full_canvas,
        "notes": (
            f"Streaming tiled WSI inference at level {ingested.selected_level} using actual tile MPP "
            f"({tile_mpp_x}, {tile_mpp_y}) -> target 4.1 um/px (full_canvas={can_build_full_canvas})."
        ),
    }
    if enable_renalguard:
        fib_meta["integrity_verified"] = checkpoint_integrity_verified
        fib_meta["expected_checkpoint_sha256"] = expected_checkpoint_sha256

    col_summary = (
        {
            "status": "COMPLETED" if mode != ValidationMode.SCRATCH_VISUALIZATION else "EXPLORATORY_PROXY_ONLY",
            "provenance": (
                ValueProvenance.SCRATCH_UNCALIBRATED.value
                if mode == ValidationMode.SCRATCH_VISUALIZATION
                else ValueProvenance.CLASSICAL_ESTIMATE.value
            ),
            "stain_type": qc.stain_type,
            "stained_area_fraction_eligible_tissue": (
                float(col_tissue_px) / float(eligible_tissue_px) if eligible_tissue_px > 0 else None
            ),
        }
        if col_ran_any
        else {"status": "NOT_RUN_OR_REFUSED", "stain_type": qc.stain_type}
    )

    renalguard_payload = None
    decisions = ()
    if enable_renalguard:
        evidence = build_measurement_evidence(
            measurements=measurements,
            ingestion=ingested.to_metadata_dict(),
            quality_control=qc.to_dict(),
            compartments=compartments.to_summary_dict(),
            fibrosis=fib_meta,
            collagen=col_summary,
            reliability_status=reliability.decision_status,
            tissue_mask_available=mode != ValidationMode.REFUSED and n_tiles_pass2 > 0,
        )
        decisions = evaluate_pipeline_measurements(measurements, evidence)
        renalguard_payload = renalguard_decision_payload(decisions)
        measurements = sanitize_measurement_report(measurements, decisions)
        if any(
            item.measurement is MeasurementKind.FIBROSIS_TISSUE_PERCENT
            and item.status.value == "SUPPRESSED"
            for item in decisions
        ):
            fib_prob_canvas = None
            fib_mask_canvas = None
        if any(
            item.measurement is MeasurementKind.COLLAGEN_TISSUE_PERCENT
            and item.status.value == "SUPPRESSED"
            for item in decisions
        ):
            col_mask_canvas = None
            col_int_canvas = None

    report_findings_dict = None
    report_cmp_dict = None
    rep_text = biopsy_report_text
    rep_method = "inline_text"
    rep_status: str | None = None
    rep_source = "inline_text"
    if biopsy_report_path is not None:
        rep_text, rep_method, rep_status = extract_text_from_file(biopsy_report_path)
        rep_source = Path(biopsy_report_path).name
    if rep_text is not None or rep_status == "OCR_UNAVAILABLE":
        findings = parse_biopsy_report_text(
            rep_text or "",
            source_name=rep_source,
            extraction_method=rep_method,
            extraction_status=rep_status,
        )
        comparison = reconcile_report_with_image(
            findings,
            measurements,
            image_stain_type=qc.stain_type,
            compartment_status=compartments.status,
        )
        report_findings_dict = findings.to_dict()
        report_cmp_dict = comparison.to_dict()

    molecular_dict = None
    if molecular_df is not None:
        mol_res = analyze_matched_molecular_data(
            image_sample_id=meta.specimen_id or ingested.source_name,
            molecular_df=molecular_df,
            molecular_sample_id=molecular_sample_id,
        )
        molecular_dict = mol_res.to_dict()

    res_meta = _build_resolution_metadata(
        ingested,
        qc,
        wsi_processing_mode="tiled",
        tile_mpp_x=tile_mpp_x,
        tile_mpp_y=tile_mpp_y,
        tile_manifest=tile_manifest,
    )

    payload = {
        "run_id": run_id,
        "timestamp_utc": timestamp_utc,
        "software_version": software_version,
        "git_commit": git_commit,
        "preprocessing_config": {
            "wsi_processing_mode": "tiled_streaming",
            "eff_tile_size": eff_tile_size,
            "target_mpp": 4.1,
            "threshold": used_thresh,
            "allow_wsi_level_rescaling": allow_wsi_level_rescaling,
            "max_canvas_pixels": max_canvas_pixels,
        },
        "disclaimer": RESEARCH_DISCLAIMER,
        "mode": mode.value,
        "ingestion": ingested.to_metadata_dict(),
        "resolution_metadata": res_meta,
        "quality_control": qc.to_dict(),
        "compartments": compartments.to_summary_dict(),
        "fibrosis": fib_meta,
        "collagen": col_summary,
        "measurements": measurements.to_dict() if measurements else None,
        "reliability": reliability.to_summary_dict(),
        "report_findings": report_findings_dict,
        "report_comparison": report_cmp_dict,
        "molecular": molecular_dict,
    }
    if renalguard_payload is not None:
        payload["renalguard"] = renalguard_payload
    payload = redact_rejected_pipeline_payload(payload)
    return AnalysisPipelineResult(
        run_id=run_id,
        timestamp_utc=timestamp_utc,
        mode=mode,
        payload=payload,
        rgb_preview=rgb_canvas,
        eligible_tissue_mask=eligible_canvas,
        fibrosis_prob_map=fib_prob_canvas,
        fibrosis_mask=fib_mask_canvas,
        collagen_mask=col_mask_canvas,
        collagen_intensity_map=col_int_canvas,
        uncertainty_heatmap=(
            None
            if enable_renalguard
            and any(
                item.measurement is MeasurementKind.FIBROSIS_TISSUE_PERCENT
                and item.status.value == "SUPPRESSED"
                for item in decisions
            )
            else reliability.uncertainty_heatmap
        ),
        qc=qc,
        measurements=measurements,
    )


def run_analysis_pipeline(
    image_source: str | Path | bytes,
    *,
    metadata: SampleMetadata | None = None,
    source_name: str | None = None,
    allow_scratch_mode: bool = False,
    allow_wsi_level_rescaling: bool = False,
    wsi_processing_mode: str = "preview",  # "preview" or "tiled"
    wsi_level: int | None = None,
    wsi_tile_size: int | None = None,
    max_canvas_pixels: int = 16_000_000,
    run_tta: bool = False,
    run_ensemble: bool = False,
    fibrosis_model: torch.nn.Module | None = None,
    reference_compartment_mask: np.ndarray | None = None,
    reference_macro_zone_mask: np.ndarray | None = None,
    compartment_checkpoint_path: str | Path | None = None,
    expected_compartment_sha256: str | None = None,
    biopsy_report_text: str | None = None,
    biopsy_report_path: str | Path | None = None,
    molecular_df: pd.DataFrame | None = None,
    molecular_sample_id: str | None = None,
    enable_renalguard: bool = False,
    device: str = "cpu",
) -> AnalysisPipelineResult:
    """Execute ingestion, QC/stain gating, compartments, fibrosis, collagen, measurements, uncertainty & reconciliation."""
    run_id = uuid.uuid4().hex[:16]
    timestamp_utc = datetime.now(timezone.utc).isoformat()
    software_version, git_commit = get_software_provenance()
    meta = metadata or SampleMetadata()

    if wsi_processing_mode not in {"preview", "tiled"}:
        raise ValueError(f"Unsupported wsi_processing_mode '{wsi_processing_mode}'. Use 'preview' or 'tiled'.")

    # Optional dedicated streaming tiled WSI pipeline branch (no full-level preview load required)
    if wsi_processing_mode == "tiled":
        if not isinstance(image_source, (str, Path)):
            raise ValueError("Tiled WSI processing requires a filesystem path.")
        return _run_wsi_tiled_branch(
            image_source,
            meta=meta,
            run_id=run_id,
            timestamp_utc=timestamp_utc,
            wsi_level=wsi_level,
            wsi_tile_size=wsi_tile_size,
            allow_scratch_mode=allow_scratch_mode,
            allow_wsi_level_rescaling=allow_wsi_level_rescaling,
            fibrosis_model=fibrosis_model,
            biopsy_report_text=biopsy_report_text,
            biopsy_report_path=biopsy_report_path,
            molecular_df=molecular_df,
            molecular_sample_id=molecular_sample_id,
            device=device,
            enable_renalguard=enable_renalguard,
            max_canvas_pixels=max_canvas_pixels,
        )

    # Preview / standard image ingestion (ingested.mpp_x/y IS already the preview_mpp_x/y!)
    ingested = ingest_image(
        image_source,
        metadata=meta,
        source_name=source_name,
        wsi_level=wsi_level,
    )
    rgb = ingested.rgb_preview
    verify_no_double_rescaling(
        ingested.mpp_x,
        ingested.mpp_y,
        native_mpp_x=ingested.native_mpp_x,
        native_mpp_y=ingested.native_mpp_y,
        level_downsample_x=ingested.level_downsample_x,
        level_downsample_y=ingested.level_downsample_y,
    )

    # Module A: 15-check QC & Stain Compatibility Gate evaluated on ACTUAL preview array MPP
    qc = evaluate_quality_control(
        ingested,
        meta,
        allow_scratch_mode=allow_scratch_mode,
        allow_wsi_level_rescaling=allow_wsi_level_rescaling,
    )
    mode = qc.processing_eligibility

    tissue_masks = compute_tissue_and_artefact_masks(rgb)
    eligible_tissue = tissue_masks["tissue_eligible_mask"]

    # Module B: Compartment gate (returns UNAVAILABLE unless reference mask or validated checkpoint provided)
    compartments = segment_compartments(
        rgb,
        reference_compartment_mask=reference_compartment_mask,
        reference_macro_zone_mask=reference_macro_zone_mask,
        compartment_checkpoint_path=compartment_checkpoint_path,
        expected_checkpoint_sha256=expected_compartment_sha256,
        device=device,
    )

    fib_prob: np.ndarray | None = None
    fib_mask: np.ndarray | None = None
    fib_meta: dict[str, Any] = {"status": "NOT_RUN", "reason": "Blocked by QC/mode gate."}

    col_mask: np.ndarray | None = None
    col_intensity: np.ndarray | None = None
    col_summary: dict[str, Any] = {"status": "NOT_RUN", "reason": "Blocked by QC/mode gate."}

    tta_stats: dict[str, Any] | None = None
    ens_stats: dict[str, Any] | None = None
    measurements: QuantitativeMeasurementReport | None = None
    checkpoint_integrity_verified = False
    expected_checkpoint_sha256: str | None = None

    if mode != ValidationMode.REFUSED:
        # Determine whether to run U-Net
        run_unet = qc.unet_baseline_allowed or (mode == ValidationMode.SCRATCH_VISUALIZATION and allow_scratch_mode)
        if run_unet:
            if fibrosis_model is None and enable_renalguard:
                (
                    loaded_model,
                    ckpt_sha,
                    ckpt_thresh,
                    ckpt_path,
                    expected_checkpoint_sha256,
                ) = load_verified_baseline_unet_with_integrity(device=device)
                checkpoint_integrity_verified = (
                    isinstance(expected_checkpoint_sha256, str)
                    and len(expected_checkpoint_sha256) == 64
                    and expected_checkpoint_sha256.lower() == ckpt_sha.lower()
                    and all(character in "0123456789abcdef" for character in expected_checkpoint_sha256.lower())
                )
                used_model = loaded_model
                used_thresh = ckpt_thresh
                used_sha = ckpt_sha
                used_ckpt = str(ckpt_path)
            elif fibrosis_model is None:
                loaded_model, ckpt_sha, ckpt_thresh, ckpt_path = load_verified_baseline_unet(device=device)
                used_model = loaded_model
                used_thresh = ckpt_thresh
                used_sha = ckpt_sha
                used_ckpt = str(ckpt_path)
            else:
                used_model = fibrosis_model
                used_thresh = 0.5
                used_sha = "custom-model"
                used_ckpt = "in-memory"

            sx = qc.mpp_x if mode != ValidationMode.SCRATCH_VISUALIZATION else None
            sy = qc.mpp_y if mode != ValidationMode.SCRATCH_VISUALIZATION else None

            fib_res = predict_probability_map(
                rgb,
                model=used_model,
                checkpoint_path=used_ckpt,
                checkpoint_sha256_override=used_sha,
                source_mpp_x=sx,
                source_mpp_y=sy,
                target_mpp=4.1,
                threshold=used_thresh,
                device=device,
            )
            fib_prob = fib_res.probability_map_preview
            fib_mask = fib_res.binary_mask_preview
            fib_meta = {
                "status": "COMPLETED" if mode != ValidationMode.SCRATCH_VISUALIZATION else "SCRATCH_UNCALIBRATED",
                "provenance": (
                    ValueProvenance.SCRATCH_UNCALIBRATED.value
                    if mode == ValidationMode.SCRATCH_VISUALIZATION
                    else ValueProvenance.AI_ESTIMATE.value
                ),
                "checkpoint": fib_res.checkpoint_path,
                "checkpoint_sha256": fib_res.checkpoint_sha256,
                "threshold": fib_res.threshold,
                "tile_count": fib_res.tile_count,
                "mean_probability": round(fib_res.mean_probability, 6),
                "notes": fib_res.notes,
            }

            if run_tta and mode != ValidationMode.SCRATCH_VISUALIZATION:
                tta_stats = compute_tta_uncertainty(
                    rgb,
                    used_model,
                    source_mpp_x=sx,
                    source_mpp_y=sy,
                    threshold=used_thresh,
                    device=device,
                )
            if run_ensemble and mode != ValidationMode.SCRATCH_VISUALIZATION and fibrosis_model is None:
                ens_stats = compute_ensemble_uncertainty(
                    rgb,
                    source_mpp_x=sx,
                    source_mpp_y=sy,
                    threshold=used_thresh,
                    device=device,
                )

        # Module D: Stain-specific collagen quantification
        if qc.collagen_quantification_allowed or (mode == ValidationMode.SCRATCH_VISUALIZATION and allow_scratch_mode):
            col_res = quantify_collagen_staining(
                rgb,
                qc.stain_type,
                eligible_tissue_mask=eligible_tissue,
                allow_exploratory_proxy=(mode == ValidationMode.SCRATCH_VISUALIZATION),
            )
            col_mask = col_res.collagen_mask
            col_intensity = col_res.collagen_intensity_map
            col_summary = col_res.to_summary_dict()
        else:
            col_summary = {
                "status": "REFUSED_UNSUPPORTED_STAIN",
                "stain_type": qc.stain_type,
                "reason": "Collagen quantification blocked for unsupported/unconfirmed stain.",
            }

        # Module E: Quantitative measurements across available denominators.
        # When in SCRATCH_VISUALIZATION or when physical MPP is missing:
        # Physical area in mm² is strictly suppressed (None / UNAVAILABLE),
        # but dimensionless pixel fractions are computed with explicit SCRATCH_UNCALIBRATED provenance.
        if mode != ValidationMode.REFUSED:
            if mode == ValidationMode.SCRATCH_VISUALIZATION:
                fib_prov = ValueProvenance.SCRATCH_UNCALIBRATED
                col_prov = (
                    ValueProvenance.SCRATCH_UNCALIBRATED
                    if col_summary.get("status") in {"COMPLETED", "EXPLORATORY_PROXY_ONLY"}
                    else ValueProvenance.UNAVAILABLE
                )
                cal_verified = False
            else:
                fib_prov = ValueProvenance.AI_ESTIMATE
                col_prov = (
                    ValueProvenance.CLASSICAL_ESTIMATE
                    if col_summary.get("status") == "COMPLETED"
                    else ValueProvenance.UNAVAILABLE
                )
                cal_verified = qc.calibration_status in {"VERIFIED", "ANISOTROPIC_VERIFIED"}

            measurements = compute_quantitative_measurements(
                rgb.shape[:2],
                eligible_tissue_mask=eligible_tissue,
                compartments=compartments,
                fibrosis_mask=fib_mask,
                collagen_mask=col_mask,
                mpp_x=qc.mpp_x if cal_verified else None,
                mpp_y=qc.mpp_y if cal_verified else None,
                calibration_verified=cal_verified,
                fibrosis_provenance=fib_prov,
                collagen_provenance=col_prov,
                native_mpp_x=qc.native_mpp_x,
                native_mpp_y=qc.native_mpp_y,
                selected_level=qc.analysed_level,
                level_downsample_x=qc.level_downsample_x,
                level_downsample_y=qc.level_downsample_y,
                mpp_scope=qc.mpp_scope,
                calibration_source=ingested.mpp_source,
                calibration_id=ingested.calibration_id,
                calibrated_at_utc=ingested.calibrated_at_utc,
                calibration_uncertainty_rel=ingested.calibration_uncertainty_rel,
                calibration_invalid_reason=ingested.calibration_invalid_reason,
            )

    # Module F: Reliability & Rejection Engine
    reliability = assess_prediction_reliability(
        qc,
        probability_map=fib_prob,
        agreement=measurements.fibrosis_vs_collagen_agreement if measurements else None,
        denominator_measurement=(
            measurements.denominators.get("eligible_tissue") if measurements else None
        ),
        tta_stats=tta_stats,
        ensemble_stats=ens_stats,
    )
    if reliability.decision_status == MeasurementDecisionStatus.REJECTED and not enable_renalguard:
        measurements = None

    decisions = ()
    if enable_renalguard:
        fib_meta["integrity_verified"] = checkpoint_integrity_verified
        fib_meta["expected_checkpoint_sha256"] = expected_checkpoint_sha256
        evidence = build_measurement_evidence(
            measurements=measurements,
            ingestion=ingested.to_metadata_dict(),
            quality_control=qc.to_dict(),
            compartments=compartments.to_summary_dict(),
            fibrosis=fib_meta,
            collagen=col_summary,
            reliability_status=reliability.decision_status,
            tissue_mask_available=mode != ValidationMode.REFUSED and eligible_tissue is not None,
        )
        decisions = evaluate_pipeline_measurements(measurements, evidence)
        renalguard_payload = renalguard_decision_payload(decisions)
        measurements = sanitize_measurement_report(measurements, decisions)
        if any(
            item.measurement is MeasurementKind.FIBROSIS_TISSUE_PERCENT
            and item.status.value == "SUPPRESSED"
            for item in decisions
        ):
            fib_prob = None
            fib_mask = None
            reliability_heatmap = None
        else:
            reliability_heatmap = reliability.uncertainty_heatmap
        if any(
            item.measurement is MeasurementKind.COLLAGEN_TISSUE_PERCENT
            and item.status.value == "SUPPRESSED"
            for item in decisions
        ):
            col_mask = None
            col_intensity = None
    else:
        renalguard_payload = None
        reliability_heatmap = reliability.uncertainty_heatmap

    # Module G: Optional Biopsy Report Extraction & Reconciliation
    report_findings_dict: dict[str, Any] | None = None
    report_cmp_dict: dict[str, Any] | None = None
    rep_text = biopsy_report_text
    rep_method = "inline_text"
    rep_status: str | None = None
    rep_source = "inline_text"
    if biopsy_report_path is not None:
        rep_text, rep_method, rep_status = extract_text_from_file(biopsy_report_path)
        rep_source = Path(biopsy_report_path).name

    if rep_text is not None or rep_status == "OCR_UNAVAILABLE":
        findings = parse_biopsy_report_text(
            rep_text or "",
            source_name=rep_source,
            extraction_method=rep_method,
            extraction_status=rep_status,
        )
        comparison = reconcile_report_with_image(
            findings,
            measurements,
            image_stain_type=qc.stain_type,
            compartment_status=compartments.status,
        )
        report_findings_dict = findings.to_dict()
        report_cmp_dict = comparison.to_dict()

    # Module I: Strictly Isolated Matched Molecular Integration
    molecular_dict: dict[str, Any] | None = None
    if molecular_df is not None:
        mol_res = analyze_matched_molecular_data(
            image_sample_id=meta.specimen_id or ingested.source_name,
            molecular_df=molecular_df,
            molecular_sample_id=molecular_sample_id,
        )
        molecular_dict = mol_res.to_dict()

    res_meta = _build_resolution_metadata(
        ingested,
        qc,
        wsi_processing_mode="preview",
    )

    payload = {
        "run_id": run_id,
        "timestamp_utc": timestamp_utc,
        "software_version": software_version,
        "git_commit": git_commit,
        "preprocessing_config": {
            "wsi_processing_mode": "preview" if ingested.is_wsi else "standard_image",
            "target_mpp": 4.1,
            "threshold": fib_meta.get("threshold", 0.5),
            "allow_wsi_level_rescaling": allow_wsi_level_rescaling,
            "run_tta": run_tta,
            "run_ensemble": run_ensemble,
        },
        "disclaimer": RESEARCH_DISCLAIMER,
        "mode": mode.value,
        "ingestion": ingested.to_metadata_dict(),
        "resolution_metadata": res_meta,
        "quality_control": qc.to_dict(),
        "compartments": compartments.to_summary_dict(),
        "fibrosis": fib_meta,
        "collagen": col_summary,
        "measurements": measurements.to_dict() if measurements else None,
        "reliability": reliability.to_summary_dict(),
        "report_findings": report_findings_dict,
        "report_comparison": report_cmp_dict,
        "molecular": molecular_dict,
    }
    if renalguard_payload is not None:
        payload["renalguard"] = renalguard_payload

    payload = redact_rejected_pipeline_payload(payload)
    return AnalysisPipelineResult(
        run_id=run_id,
        timestamp_utc=timestamp_utc,
        mode=mode,
        payload=payload,
        rgb_preview=rgb,
        eligible_tissue_mask=eligible_tissue,
        fibrosis_prob_map=fib_prob,
        fibrosis_mask=fib_mask,
        collagen_mask=col_mask,
        collagen_intensity_map=col_intensity,
        uncertainty_heatmap=reliability_heatmap,
        qc=qc,
        measurements=measurements,
    )
