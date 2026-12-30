"""Stage V3-D — Modality-Independent RenalFibro-AI v3 Integrated Orchestrator.

Supports four independent execution modes without crashing when modalities are absent:
1. HISTOLOGY_ONLY
2. MOLECULAR_ONLY
3. HISTOLOGY_AND_MOLECULAR_UNPAIRED
4. FULL_INTEGRATED (requires verified explicit sample pairing provenance)
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
import torch

from application.pipeline import AnalysisPipelineResult, run_analysis_pipeline
from data_model.database import RenalFibroV3Database
from data_model.schema import (
    CalibrationRecordDB,
    CaseRecord,
    ImageRecord,
    MolecularSampleRecord,
    SlideRecord,
    TissueSampleRecord,
    assert_no_direct_pii,
    verify_explicit_sample_pairing,
)
from ingestion.calibration import get_software_provenance
from ingestion.loader import SampleMetadata
from molecular_integration.association import compute_histology_molecular_associations
from molecular_integration.ingestion import MolecularDataset
from molecular_integration.multimodal_disabled import get_multimodal_prediction_status
from molecular_integration.preprocessing import (
    extract_candidate_panel_profile,
    load_candidate_gene_panel,
    map_gene_identifiers,
    normalize_expression,
    run_batch_diagnostics,
    run_differential_expression,
    run_molecular_qc,
)
from molecular_integration.spatial import (
    SPATIAL_MULTICELLULAR_DISCLAIMER,
    map_spots_to_anatomical_regions,
    summarize_regional_expression,
)
from provenance import RESEARCH_DISCLAIMER, FeatureReadinessState, ValueProvenance


class V3ExecutionMode(str, Enum):
    HISTOLOGY_ONLY = "HISTOLOGY_ONLY"
    MOLECULAR_ONLY = "MOLECULAR_ONLY"
    HISTOLOGY_AND_MOLECULAR_UNPAIRED = "HISTOLOGY_AND_MOLECULAR_UNPAIRED"
    FULL_INTEGRATED = "FULL_INTEGRATED"


@dataclass
class V3IntegratedResult:
    report_id: str
    case_id: str
    execution_mode: V3ExecutionMode
    timestamp_utc: str
    payload: dict[str, Any]
    histology_result: AnalysisPipelineResult | None = None
    molecular_dataset: MolecularDataset | None = None
    de_results: pd.DataFrame | None = None
    annotated_spots: pd.DataFrame | None = None


def _provenance_legend() -> dict[str, str]:
    return {
        ValueProvenance.MEASURED.value: "Directly measured physical or molecular assay value (e.g., RNA-seq/Visium counts or verified calibration).",
        ValueProvenance.AI_ESTIMATE.value: "Estimated by a deep-learning model (e.g., frozen RENFAST fibrosis U-Net); NOT a pathologist diagnosis.",
        ValueProvenance.CLASSICAL_ESTIMATE.value: "Estimated by classical stain colour deconvolution / optical density thresholding (not total collagen mass).",
        ValueProvenance.REFERENCE_ANNOTATION.value: "Derived from caller-supplied expert reference mask or annotation package.",
        ValueProvenance.STATISTICALLY_ASSOCIATED.value: "Statistical co-variation between measured molecular expression and image features; non-causal.",
        ValueProvenance.AI_PREDICTED_MOLECULAR_EXPERIMENTAL.value: "DISABLED in v3 (Stage V3-G blocked); never inferred from routine histology.",
        ValueProvenance.SCRATCH_UNCALIBRATED.value: "Uncalibrated exploratory pixel fraction only; physical mm²/µm² blocked.",
        ValueProvenance.UNAVAILABLE.value: "Required calibration, compartment weights, annotations, or molecular assays do not exist.",
    }


def _build_capability_matrix(
    *,
    hist_res: AnalysisPipelineResult | None,
    mol_ds: MolecularDataset | None,
    assoc_block: dict[str, Any],
) -> list[dict[str, str]]:
    cal_ok = bool(hist_res and hist_res.measurements and hist_res.measurements.calibration_verified)
    comp_status = hist_res.payload["compartments"]["status"] if hist_res else "UNAVAILABLE"
    return [
        {
            "capability": "Physical Fibrosis Area (px, um2, mm2)",
            "state": (
                FeatureReadinessState.IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED.value
                if cal_ok
                else FeatureReadinessState.UNAVAILABLE.value
            ),
            "notes": (
                "Calibrated physical geometry verified on synthetic slides; biological/multi-scanner validation pending."
                if cal_ok
                else "Requires verified physical MPP calibration (OME-XML, OpenSlide/TIFF, stage micrometer, or explicit MPP)."
            ),
        },
        {
            "capability": "Renal Compartment Segmentation (Cortex / Medulla / Interstitium / Glom / Tubule / Vessel)",
            "state": (
                FeatureReadinessState.IMPLEMENTED_AND_TESTED.value
                if comp_status == "REFERENCE_ANNOTATION_ONLY"
                else FeatureReadinessState.UNAVAILABLE.value
            ),
            "notes": (
                "Derived from caller-supplied reference compartment mask."
                if comp_status == "REFERENCE_ANNOTATION_ONLY"
                else "No trained/validated renal compartment weights exist (Stage V3-F blocked awaiting pathologist annotations)."
            ),
        },
        {
            "capability": "Measured Molecular Profiling (Bulk RNA-seq / Spatial Visium)",
            "state": (
                FeatureReadinessState.IMPLEMENTED_AND_TESTED.value
                if mol_ds is not None
                else FeatureReadinessState.UNAVAILABLE.value
            ),
            "notes": (
                f"Measured {mol_ds.assay_type} ({mol_ds.scale.value}, norm={mol_ds.normalization_method})."
                if mol_ds is not None
                else "No measured molecular dataset provided for this run."
            ),
        },
        {
            "capability": "Histology–Molecular Statistical Association",
            "state": (
                FeatureReadinessState.IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED.value
                if assoc_block.get("available")
                else FeatureReadinessState.UNAVAILABLE.value
            ),
            "notes": (
                f"Patient/spatial-block statistical association ({assoc_block.get('aggregation_level')}); non-causal."
                if assoc_block.get("available")
                else str(assoc_block.get("limitations", "Requires explicitly paired histology & molecular samples."))
            ),
        },
        {
            "capability": "Image-to-Gene Multimodal Prediction (Stage V3-G)",
            "state": FeatureReadinessState.BLOCKED.value,
            "notes": get_multimodal_prediction_status()["reason"],
        },
    ]


def run_v3_integrated_analysis(
    *,
    case_id: str,
    study_id: str = "RENALFIBRO_V3_RESEARCH",
    # Optional histology inputs
    image_source: str | Path | bytes | None = None,
    sample_metadata: SampleMetadata | None = None,
    source_name: str | None = None,
    slide_id: str | None = None,
    histology_sample_id: str | None = None,
    allow_scratch_mode: bool = False,
    allow_wsi_level_rescaling: bool = False,
    wsi_processing_mode: str = "preview",
    wsi_level: int | None = None,
    wsi_tile_size: int | None = None,
    max_canvas_pixels: int = 16_000_000,
    fibrosis_model: torch.nn.Module | None = None,
    enable_renalguard: bool = False,
    reference_compartment_mask: np.ndarray | None = None,
    reference_macro_zone_mask: np.ndarray | None = None,
    compartment_checkpoint_path: str | Path | None = None,
    expected_compartment_sha256: str | None = None,
    biopsy_report_text: str | None = None,
    biopsy_report_path: str | Path | None = None,
    # Optional molecular inputs
    molecular_dataset: MolecularDataset | None = None,
    molecular_case_id: str | None = None,
    molecular_sample_id: str | None = None,
    pairing_provenance: str | None = None,
    ensembl_to_hgnc_map: dict[str, str] | None = None,
    de_group_labels: Sequence[str] | None = None,
    de_case_group: str | None = None,
    de_control_group: str | None = None,
    de_method: str = "mannwhitneyu",
    batch_labels: Sequence[str] | None = None,
    paired_cohort_df: pd.DataFrame | None = None,
    histology_metrics: Sequence[str] = ("fibrosis_pct",),
    spatial_coords_cols: tuple[str, str] | None = None,
    # Optional persistence & revision metadata
    db_path: str | Path | None = None,
    extra_case_metadata: dict[str, Any] | None = None,
    revision_of: str | None = None,
    report_version: str = "3.0.1-v3f0",
    device: str = "cpu",
) -> V3IntegratedResult:
    """Execute RenalFibro-AI v3 across any subset of histology and/or molecular modalities."""
    if image_source is None and molecular_dataset is None and paired_cohort_df is None:
        raise ValueError("Provide at least one modality: histology `image_source`, `molecular_dataset`, or `paired_cohort_df`.")

    assert_no_direct_pii(extra_case_metadata, context="v3_case_metadata")
    report_id = f"v3rep_{uuid.uuid4().hex[:14]}"
    timestamp_utc = datetime.now(timezone.utc).isoformat()
    _, git_commit = get_software_provenance()
    software_version = "3.0.1-v3f0"

    # 1. Optional Histology Pipeline
    hist_res: AnalysisPipelineResult | None = None
    if image_source is not None:
        meta = sample_metadata or SampleMetadata(specimen_id=histology_sample_id or case_id)
        hist_res = run_analysis_pipeline(
            image_source,
            metadata=meta,
            source_name=source_name,
            allow_scratch_mode=allow_scratch_mode,
            allow_wsi_level_rescaling=allow_wsi_level_rescaling,
            wsi_processing_mode=wsi_processing_mode,
            wsi_level=wsi_level,
            wsi_tile_size=wsi_tile_size,
            max_canvas_pixels=max_canvas_pixels,
            fibrosis_model=fibrosis_model,
            enable_renalguard=enable_renalguard,
            reference_compartment_mask=reference_compartment_mask,
            reference_macro_zone_mask=reference_macro_zone_mask,
            compartment_checkpoint_path=compartment_checkpoint_path,
            expected_compartment_sha256=expected_compartment_sha256,
            biopsy_report_text=biopsy_report_text,
            biopsy_report_path=biopsy_report_path,
            device=device,
        )

    # 2. Optional Molecular Pipeline
    norm_mol_ds: MolecularDataset | None = None
    gene_map_report: dict[str, Any] | None = None
    mol_qc_dict: dict[str, Any] | None = None
    batch_diag_dict: dict[str, Any] | None = None
    de_df: pd.DataFrame | None = None
    panel_profile: list[dict[str, Any]] = []
    annotated_spots: pd.DataFrame | None = None
    spatial_summary: dict[str, Any] = {
        "available": False,
        "provenance": ValueProvenance.UNAVAILABLE.value,
        "disclaimer": SPATIAL_MULTICELLULAR_DISCLAIMER,
        "regions": {},
        "notes": "No spatial transcriptomics coordinates provided.",
    }
    panel_cfg = load_candidate_gene_panel()

    if molecular_dataset is not None:
        mapped_ds, gene_map_report = map_gene_identifiers(molecular_dataset, ensembl_to_hgnc_map=ensembl_to_hgnc_map)
        mol_qc = run_molecular_qc(mapped_ds)
        mol_qc_dict = mol_qc.to_dict()
        norm_mol_ds = normalize_expression(mapped_ds)

        if batch_labels is not None:
            batch_diag_dict = run_batch_diagnostics(norm_mol_ds.expression_df, batch_labels)

        if de_group_labels is not None and de_case_group is not None and de_control_group is not None:
            de_df = run_differential_expression(
                norm_mol_ds,
                de_group_labels,
                case_group=de_case_group,
                control_group=de_control_group,
                method=de_method,
            )

        panel_profile = extract_candidate_panel_profile(
            norm_mol_ds,
            de_results=de_df,
            panel_config=panel_cfg,
            qc_report=mol_qc,
        )

        if norm_mol_ds.spatial_coords is not None and not norm_mol_ds.spatial_coords.empty:
            comp_map = reference_compartment_mask
            annotated_spots = map_spots_to_anatomical_regions(norm_mol_ds, compartment_class_map=comp_map)
            spatial_summary = summarize_regional_expression(
                norm_mol_ds,
                annotated_spots=annotated_spots,
                candidate_genes=[g["symbol"] for g in panel_cfg.get("genes", [])],
            )

    # 3. Determine Execution Mode & Explicit Pairing Gate
    has_hist = hist_res is not None
    has_mol = (norm_mol_ds is not None) or (paired_cohort_df is not None)
    eff_mol_case_id = molecular_case_id or (case_id if (not has_hist and has_mol) else None)
    pairing_ok = False
    pairing_reason = "Single-modality run; cross-modal pairing not applicable."

    if has_hist and has_mol:
        pairing_ok, pairing_reason = verify_explicit_sample_pairing(
            histology_case_id=case_id,
            histology_sample_id=histology_sample_id or (sample_metadata.specimen_id if sample_metadata else None),
            molecular_case_id=eff_mol_case_id,
            molecular_sample_id=molecular_sample_id,
            pairing_provenance=pairing_provenance,
        )
        exec_mode = V3ExecutionMode.FULL_INTEGRATED if pairing_ok else V3ExecutionMode.HISTOLOGY_AND_MOLECULAR_UNPAIRED
    elif has_hist:
        exec_mode = V3ExecutionMode.HISTOLOGY_ONLY
    else:
        exec_mode = V3ExecutionMode.MOLECULAR_ONLY

    # 4. Optional Histology-Molecular Association (only when explicitly paired or paired_cohort_df supplied in molecular/integrated mode)
    assoc_block: dict[str, Any] = {
        "available": False,
        "provenance": ValueProvenance.UNAVAILABLE.value,
        "rows": [],
        "pairing_verified": pairing_ok,
        "pairing_notes": pairing_reason,
        "limitations": pairing_reason,
    }
    if paired_cohort_df is not None and not paired_cohort_df.empty:
        if has_hist and not pairing_ok:
            assoc_block["limitations"] = f"Refused association due to unverified sample pairing: {pairing_reason}"
        else:
            assoc_block = compute_histology_molecular_associations(
                paired_cohort_df,
                histology_metrics=histology_metrics,
                candidate_genes=[g["symbol"] for g in panel_cfg.get("genes", [])],
                spatial_coords_cols=spatial_coords_cols,
            )
            assoc_block["pairing_verified"] = pairing_ok if has_hist else True
            assoc_block["pairing_notes"] = pairing_reason

    # 5. Assemble Canonical 8-Section Integrated Research Report Payload
    eff_slide_id = slide_id or (hist_res.payload["ingestion"]["source_name"] if hist_res else None)
    if hist_res is not None:
        ing = hist_res.payload["ingestion"]
        qc = hist_res.payload["quality_control"]
        meas = hist_res.payload.get("measurements")
        fib = hist_res.payload.get("fibrosis") or {}
        col = hist_res.payload.get("collagen") or {}
        comp = hist_res.payload.get("compartments") or {}
        rel = hist_res.payload.get("reliability") or {}
        rel_tier = rel.get("tier", "UNAVAILABLE")
        measurement_decision = rel.get("decision_status", "UNAVAILABLE")
        rej_rec = bool(rel.get("rejection_recommended", False))
        rej_reasons = list(rel.get("reasons") or [])

        et_d = (meas["denominators"]["eligible_tissue"] if meas else None)
        wh_d = (meas["denominators"]["whole_image"] if meas else None)
        whole_px_n = int(wh_d["denominator_pixels"]) if (wh_d and wh_d.get("denominator_pixels") is not None) else None
        elig_px_n = int(et_d["denominator_pixels"]) if (et_d and et_d.get("denominator_pixels") is not None) else None
        if (
            hist_res.rgb_preview is not None
            and hist_res.eligible_tissue_mask is not None
            and hist_res.rgb_preview.shape[:2] == hist_res.eligible_tissue_mask.shape
        ):
            whole_px_n = int(hist_res.rgb_preview.shape[0] * hist_res.rgb_preview.shape[1])
            elig_px_n = int(hist_res.eligible_tissue_mask.sum())
        elig_frac_exact = (
            round(float(elig_px_n) / float(whole_px_n), 6)
            if (whole_px_n and whole_px_n > 0 and elig_px_n is not None)
            else None
        )
        fg_frac_qc = float(qc.get("tissue_fraction")) if qc.get("tissue_fraction") is not None else None
        fg_px_exact: int | None = None
        art_px_exact: int | None = None
        if (
            hist_res.rgb_preview is not None
            and whole_px_n is not None
            and hist_res.rgb_preview.shape[0] * hist_res.rgb_preview.shape[1] == whole_px_n
        ):
            fg_px_exact = int((hist_res.rgb_preview.astype(np.float32).mean(axis=2) < 245.0).sum())
            fg_frac_exact = round(float(fg_px_exact) / float(whole_px_n), 6)
            art_px_exact = max(0, fg_px_exact - elig_px_n) if elig_px_n is not None else None
            art_excl_frac = (
                round(float(art_px_exact) / float(whole_px_n), 6)
                if art_px_exact is not None
                else None
            )
        else:
            fg_frac_exact = fg_frac_qc
            art_excl_frac = (
                round(max(0.0, fg_frac_exact - elig_frac_exact), 6)
                if (fg_frac_exact is not None and elig_frac_exact is not None)
                else None
            )

        # Explicit separation of calculation completion vs measurement validation/reliability
        if rej_rec:
            meas_val_status = "UNVALIDATED_REJECTED"
            meas_rel_status = f"REJECTED_{rel_tier}"
        elif hist_res.mode.value == "SCRATCH_VISUALIZATION":
            meas_val_status = "UNVALIDATED_SCRATCH"
            meas_rel_status = str(rel_tier)
        else:
            meas_val_status = "UNVALIDATED_EXPERIMENTAL"
            meas_rel_status = str(rel_tier)

        sec1 = {
            "available": True,
            "case_id": case_id,
            "study_id": study_id,
            "slide_id": eff_slide_id,
            "image_format": ing.get("image_format"),
            "scanner": ing.get("scanner_detected") or (sample_metadata.scanner if sample_metadata else ""),
            "stain": qc.get("stain_type"),
            "stain_compatibility": qc.get("stain_compatibility_status"),
            "native_dimensions_px": [ing.get("width"), ing.get("height")],
            "whole_image_pixels": whole_px_n,
            "foreground_tissue_pixels": fg_px_exact,
            "artefact_excluded_pixels": art_px_exact,
            "eligible_tissue_pixels": elig_px_n,
            "mpp_x": qc.get("mpp_x"),
            "mpp_y": qc.get("mpp_y"),
            "calibration_source": ing.get("mpp_source"),
            "calibration_status": qc.get("calibration_status"),
            "calibration_uncertainty_rel": ing.get("calibration_uncertainty_rel"),
            "qc_score": qc.get("image_quality_score"),
            "tissue_fraction": fg_frac_qc,
            "foreground_tissue_fraction": fg_frac_exact,
            "artefact_excluded_fraction": art_excl_frac,
            "eligible_tissue_fraction": elig_frac_exact,
            "tissue_fraction_definition": (
                "foreground_tissue_fraction = non-background pixels (mean RGB < 245) / whole_image_pixels; "
                "eligible_tissue_fraction = (foreground minus dark/ink artefacts) / whole_image_pixels."
            ),
            "rgb_ood_status": qc.get("rgb_ood_status"),
            "input_sha256": ing.get("input_sha256"),
        }

        agree = (
            (meas.get("fibrosis_vs_collagen_agreement") if meas else None)
            or ((rel.get("components") or {}).get("cross_method_agreement") or {}).get("value")
            or {}
        )
        ai_outside_elig = (
            int(wh_d["fibrosis_positive_pixels"]) - int(et_d["fibrosis_positive_pixels"])
            if (
                wh_d and et_d
                and wh_d.get("fibrosis_positive_pixels") is not None
                and et_d.get("fibrosis_positive_pixels") is not None
            )
            else None
        )
        col_outside_elig = (
            int(wh_d["collagen_positive_pixels"]) - int(et_d["collagen_positive_pixels"])
            if (
                wh_d and et_d
                and wh_d.get("collagen_positive_pixels") is not None
                and et_d.get("collagen_positive_pixels") is not None
            )
            else None
        )
        disagreement_explanation = (
            "AI fibrosis segmentation (frozen RENFAST U-Net; inference is configured for a 4.1 um/px target, "
            "but the training physical MPP is not established by the available training artifacts) and classical "
            "Ruifrok-Johnston collagen OD+Lab Otsu staining are independent estimators preserved without "
            "reconciliation forcing. Disagreement occurs when Otsu thresholding isolates only intensely "
            "blue-stained chromophore pixels while the U-Net responds to broader moderate-blue matrix or "
            "out-of-distribution magnification/glomerular structures (no compartment exclusion mask is available)."
        )
        disagreement_block = {
            "available": bool(agree.get("available")),
            "dice": agree.get("dice"),
            "iou": agree.get("iou"),
            "disagreement_pp": agree.get("disagreement_pp"),
            "fibrosis_only_fraction_of_tissue": agree.get("fibrosis_only_fraction_of_tissue"),
            "collagen_only_fraction_of_tissue": agree.get("collagen_only_fraction_of_tissue"),
            "ai_outside_eligible_pixels": ai_outside_elig,
            "collagen_outside_eligible_pixels": col_outside_elig,
            "disagreement_flagged": bool(agree.get("disagreement_flagged", False)),
            "summary": agree.get("notes", ""),
            "explanation": disagreement_explanation,
        }

        fibrosis_calculation_completed = fib.get("status") in {"COMPLETED", "SCRATCH_UNCALIBRATED"}
        denominator_report = meas["denominators"] if meas else {
            "whole_image": {
                "available": False,
                "denominator_pixels": whole_px_n,
                "denominator_area_mm2": None,
                "fibrosis_area_mm2": None,
                "collagen_area_mm2": None,
                "fibrosis_area_percent": {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
                "collagen_area_percent": {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            },
            "eligible_tissue": {
                "available": False,
                "denominator_pixels": elig_px_n,
                "denominator_area_mm2": None,
                "fibrosis_area_mm2": None,
                "collagen_area_mm2": None,
                "fibrosis_area_percent": {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
                "collagen_area_percent": {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            },
        }
        sec2 = {
            "available": meas is not None,
            "validation_mode": hist_res.mode.value,
            "calculation_status": "COMPLETED" if fibrosis_calculation_completed else "NOT_RUN",
            "validation_status": meas_val_status if fibrosis_calculation_completed else "UNAVAILABLE",
            "reliability_status": meas_rel_status if fibrosis_calculation_completed else "UNAVAILABLE",
            "fibrosis_positive_pixels_eligible_tissue": et_d["fibrosis_positive_pixels"] if et_d else None,
            "whole_image_fibrosis_pct": wh_d["fibrosis_area_percent"] if wh_d else {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            "eligible_tissue_fibrosis_pct": et_d["fibrosis_area_percent"] if et_d else {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            "fibrosis_area_um2": et_d.get("fibrosis_area_um2") if et_d else None,
            "fibrosis_area_mm2": et_d.get("fibrosis_area_mm2") if et_d else None,
            "fibrosis_area_uncertainty_mm2": et_d.get("fibrosis_area_uncertainty_mm2") if et_d else None,
            "denominators": denominator_report,
            "ai_vs_collagen_disagreement": disagreement_block,
            "model_checkpoint": fib.get("checkpoint"),
            "model_checkpoint_sha256": fib.get("checkpoint_sha256"),
            "threshold": fib.get("threshold"),
            "streaming_mode": fib.get("streaming_mode", False),
        }
        col_calc_done = bool(col.get("status") in {"COMPLETED", "EXPLORATORY_PROXY_ONLY"})
        sec3 = {
            "available": col_calc_done,
            "stain_method": qc.get("stain_type"),
            "quantification_method": "Ruifrok-Johnston optical density colour deconvolution",
            "collagen_area_um2": et_d.get("collagen_area_um2") if et_d else None,
            "collagen_area_mm2": et_d.get("collagen_area_mm2") if et_d else None,
            "collagen_pct_whole_image": wh_d["collagen_area_percent"] if wh_d else {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            "collagen_pct_eligible_tissue": et_d["collagen_area_percent"] if et_d else {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value},
            "calculation_status": str(col.get("status", "UNAVAILABLE")),
            "validation_status": meas_val_status if col_calc_done else "UNAVAILABLE",
            "reliability_status": meas_rel_status if col_calc_done else "UNAVAILABLE",
            "ai_vs_collagen_disagreement": disagreement_block,
            "disclaimer": "Collagen-associated staining area is NOT a direct measurement of absolute collagen mass or concentration.",
        }
        sec4 = {
            "status": comp.get("status", "UNAVAILABLE"),
            "provenance": comp.get("provenance", ValueProvenance.UNAVAILABLE.value),
            "reason": comp.get("reason", ""),
            "compartments": {
                "cortex": meas["denominators"]["eligible_cortex"] if meas else {"available": False, "provenance": ValueProvenance.UNAVAILABLE.value},
                "interstitium": meas["denominators"]["eligible_interstitium"] if meas else {"available": False, "provenance": ValueProvenance.UNAVAILABLE.value},
                "medulla": (meas.get("additional_compartments") or {}).get("eligible_medulla", {"available": False}) if meas else {"available": False},
                "glomeruli": (meas.get("structural_measurements") or {}).get("glomeruli", {"available": False}) if meas else {"available": False},
                "tubules": (meas.get("structural_measurements") or {}).get("tubules", {"available": False}) if meas else {"available": False},
                "vessels": (meas.get("structural_measurements") or {}).get("blood_vessels", {"available": False}) if meas else {"available": False},
            },
        }
    else:
        sec1 = {
            "available": False,
            "case_id": case_id,
            "study_id": study_id,
            "slide_id": None,
            "provenance": ValueProvenance.UNAVAILABLE.value,
            "notes": "No histology image supplied (MOLECULAR_ONLY execution).",
        }
        sec2 = {"available": False, "provenance": ValueProvenance.UNAVAILABLE.value, "notes": "Histology modality not provided."}
        sec3 = {"available": False, "provenance": ValueProvenance.UNAVAILABLE.value, "notes": "Histology modality not provided."}
        sec4 = {"status": "UNAVAILABLE", "provenance": ValueProvenance.UNAVAILABLE.value, "reason": "Histology modality not provided.", "compartments": {}}
        rel_tier = "MOLECULAR_ONLY_QC_" + (mol_qc_dict["qc_status"] if mol_qc_dict else "UNASSESSED")
        measurement_decision = "UNAVAILABLE"
        rej_rec = bool(mol_qc_dict and mol_qc_dict["qc_status"] == "FAIL")
        rej_reasons = list(mol_qc_dict["warnings"]) if (mol_qc_dict and mol_qc_dict["qc_status"] == "FAIL") else []

    sec5 = {
        "available": norm_mol_ds is not None,
        "provenance": ValueProvenance.MEASURED.value if norm_mol_ds is not None else ValueProvenance.UNAVAILABLE.value,
        "dataset_summary": norm_mol_ds.to_summary_dict() if norm_mol_ds is not None else None,
        "gene_mapping": gene_map_report,
        "molecular_qc": mol_qc_dict,
        "batch_diagnostics": batch_diag_dict,
        "candidate_panel_name": panel_cfg.get("panel_name"),
        "candidate_panel_disclaimer": panel_cfg.get("disclaimer"),
        "candidate_gene_profile": panel_profile,
        "differential_expression_summary": (
            {
                "available": True,
                "n_genes_tested": int(len(de_df)),
                "n_fdr_significant": int((de_df["fdr_q_value"] < 0.05).sum()),
                "top_genes": de_df.head(20).to_dict(orient="records"),
            }
            if de_df is not None and not de_df.empty
            else {"available": False, "notes": "No group comparison requested for differential expression."}
        ),
        "spatial_transcriptomics": spatial_summary,
        "multimodal_image_to_gene_prediction": get_multimodal_prediction_status(),
    }

    sec6 = assoc_block

    sec7 = {
        "software_version": software_version,
        "git_commit": git_commit,
        "report_id": report_id,
        "timestamp_utc": timestamp_utc,
        "execution_mode": exec_mode.value,
        "model_name": (hist_res.payload["fibrosis"].get("checkpoint") if hist_res else "NONE"),
        "model_checkpoint_sha256": (hist_res.payload["fibrosis"].get("checkpoint_sha256") if hist_res else "NONE"),
        "calibration_source": (hist_res.payload["ingestion"].get("mpp_source") if hist_res else "UNAVAILABLE"),
        "histology_data_source": (hist_res.payload["ingestion"].get("source_name") if hist_res else "UNAVAILABLE"),
        "molecular_data_source": (norm_mol_ds.source_name if norm_mol_ds is not None else "UNAVAILABLE"),
        "annotation_source": (
            hist_res.payload["compartments"].get("status")
            if hist_res is not None
            else ValueProvenance.UNAVAILABLE.value
        ),
        "reliability_tier": rel_tier,
        "measurement_decision": measurement_decision,
        "reliability_components": rel.get("components", {}) if hist_res else {},
        "rejection_recommended": rej_rec,
        "rejection_reasons": rej_reasons,
    }
    if hist_res is not None and hist_res.payload.get("renalguard", {}).get("enabled") is True:
        sec7["renalguard"] = hist_res.payload["renalguard"]

    sec8 = {
        "disclaimer": RESEARCH_DISCLAIMER,
        "provenance_legend": _provenance_legend(),
        "capability_readiness": _build_capability_matrix(hist_res=hist_res, mol_ds=norm_mol_ds, assoc_block=assoc_block),
        "explicit_non_claims": [
            "Not a medical device and not clinically validated for Banff or IFTA grading.",
            "AI fibrosis masks are experimental estimates, not pathologist-confirmed ground truth.",
            "Collagen staining area is NOT total collagen mass or concentration.",
            "Gene expression is NEVER predicted from routine histology images (Stage V3-G disabled).",
            "Local SQLite hash chains provide local tamper evidence only, not external cryptographic immutability.",
        ],
    }

    payload = {
        "report_version": report_version,
        "revision_of": revision_of,
        "report_id": report_id,
        "case_id": case_id,
        "study_id": study_id,
        "execution_mode": exec_mode.value,
        "timestamp_utc": timestamp_utc,
        "section_1_case_and_image_metadata": sec1,
        "section_2_fibrosis_quantification": sec2,
        "section_3_collagen_staining": sec3,
        "section_4_renal_compartment_analysis": sec4,
        "section_5_molecular_profile": sec5,
        "section_6_histology_molecular_associations": sec6,
        "section_7_reliability_and_provenance": sec7,
        "section_8_scientific_limitations": sec8,
    }
    if "renalguard" in sec7:
        payload["renalguard"] = sec7["renalguard"]

    # 6. Optional Unified 15-Table Relational Database Persistence
    if db_path is not None:
        db = RenalFibroV3Database(db_path)
        db.upsert_case(CaseRecord(case_id=case_id, study_id=study_id), extra_metadata=extra_case_metadata)
        inf_id: str | None = None
        mol_id_db: str | None = None

        if hist_res is not None:
            hs_id = histology_sample_id or f"{case_id}_hist"
            db.upsert_tissue_sample(
                TissueSampleRecord(
                    sample_id=hs_id,
                    case_id=case_id,
                    modality_scope="paired_same_biopsy" if pairing_ok else "histology_only",
                    pairing_provenance=pairing_reason if pairing_ok else "",
                    linked_sample_id=molecular_sample_id if pairing_ok else None,
                )
            )
            sid = eff_slide_id or f"{hs_id}_slide"
            ing = hist_res.payload["ingestion"]
            qc = hist_res.payload["quality_control"]
            db.upsert_slide(
                SlideRecord(
                    slide_id=sid,
                    sample_id=hs_id,
                    case_id=case_id,
                    stain=str(qc.get("stain_type", "unknown")),
                    scanner=str(ing.get("scanner_detected", "")),
                    magnification=str(ing.get("magnification_detected", "")),
                )
            )
            img_id = f"img_{hist_res.run_id}"
            db.upsert_image(
                ImageRecord(
                    image_id=img_id,
                    slide_id=sid,
                    source_name=str(ing.get("source_name", "")),
                    input_sha256=str(ing.get("input_sha256", "")),
                    image_format=str(ing.get("image_format", "")),
                    width_px=int(ing.get("width", 0)),
                    height_px=int(ing.get("height", 0)),
                    is_wsi=bool(ing.get("is_wsi", False)),
                    pyramid_levels=int(ing.get("level_count", 1) or 1),
                )
            )
            tile_manifest = (hist_res.payload.get("resolution_metadata") or {}).get("tile_manifest") or []
            if tile_manifest:
                renalguard_decisions = None
                renalguard_payload = hist_res.payload.get("renalguard")
                if isinstance(renalguard_payload, dict) and renalguard_payload.get("enabled") is True:
                    renalguard_decisions = {
                        item["measurement_id"]: item["status"]
                        for item in renalguard_payload["decisions"]
                    }
                db.record_wsi_tiles(
                    img_id,
                    tile_manifest,
                    measurement_decision=(hist_res.payload.get("reliability") or {}).get("decision_status"),
                    renalguard_decisions=renalguard_decisions,
                )
            db.upsert_calibration(
                CalibrationRecordDB(
                    calibration_id=str(ing.get("calibration_id") or f"cal_{hist_res.run_id}"),
                    image_id=img_id,
                    mpp_x=qc.get("mpp_x"),
                    mpp_y=qc.get("mpp_y"),
                    native_mpp_x=qc.get("native_mpp_x"),
                    native_mpp_y=qc.get("native_mpp_y"),
                    calibration_source=str(ing.get("mpp_source", "UNAVAILABLE")),
                    verified=bool(hist_res.measurements and hist_res.measurements.calibration_verified),
                    relative_uncertainty=ing.get("calibration_uncertainty_rel"),
                    invalid_reason=ing.get("calibration_invalid_reason"),
                )
            )
            inf_id = f"inf_{hist_res.run_id}"
            db.record_inference_and_measurements(inference_id=inf_id, image_id=img_id, payload=hist_res.payload)

        if norm_mol_ds is not None:
            ms_sample_id = molecular_sample_id or f"{case_id}_mol"
            db.upsert_tissue_sample(
                TissueSampleRecord(
                    sample_id=ms_sample_id,
                    case_id=case_id,
                    modality_scope="paired_same_biopsy" if pairing_ok else "molecular_only",
                    pairing_provenance=pairing_reason if pairing_ok else "",
                    linked_sample_id=histology_sample_id if pairing_ok else None,
                )
            )
            mol_id_db = f"mol_{report_id}"
            db.upsert_molecular_sample(
                MolecularSampleRecord(
                    mol_sample_id=mol_id_db,
                    sample_id=ms_sample_id,
                    case_id=case_id,
                    assay_type=norm_mol_ds.assay_type,
                    expression_scale=norm_mol_ds.scale.value,
                    normalization_method=norm_mol_ds.normalization_method,
                    n_genes=norm_mol_ds.n_genes,
                    n_observations=norm_mol_ds.n_observations,
                    qc_status=mol_qc_dict["qc_status"] if mol_qc_dict else "UNASSESSED",
                    input_sha256=norm_mol_ds.input_sha256,
                    source_name=norm_mol_ds.source_name,
                )
            )
            db.record_gene_expressions(
                mol_id_db,
                [
                    {
                        "gene_id": g["gene_id"],
                        "gene_symbol": g["gene_symbol"],
                        "expression_value": g["mean_expression"],
                        "expression_scale": g["expression_scale"],
                        "normalization_method": g["normalization_method"],
                        "is_candidate_panel": True,
                        "log2_fold_change": g["log2_fold_change"],
                        "p_value": g["p_value"],
                        "fdr_q_value": g["fdr_q_value"],
                        "direction": g["direction"],
                        "qc_status": g["qc_status"],
                        "provenance": g["provenance"],
                    }
                    for g in panel_profile
                ],
            )
            if annotated_spots is not None and not annotated_spots.empty:
                db.record_spatial_spots(mol_id_db, annotated_spots.to_dict(orient="records"))
            if assoc_block.get("available"):
                db.record_associations(
                    case_id=case_id,
                    inference_id=inf_id,
                    mol_sample_id=mol_id_db,
                    rows=assoc_block["rows"],
                )

        modalities_list = ([m for m, flag in (("histology", has_hist), ("molecular", has_mol)) if flag])
        db.record_integrated_report(
            report_id=report_id,
            case_id=case_id,
            inference_id=inf_id,
            mol_sample_id=mol_id_db,
            execution_mode=exec_mode.value,
            modalities_present=modalities_list,
        )
        chain_info = db.append_execution_provenance(
            case_id=case_id,
            software_version=software_version,
            git_commit=git_commit,
            checkpoint_sha256=sec7.get("model_checkpoint_sha256"),
            config={"execution_mode": exec_mode.value, "wsi_processing_mode": wsi_processing_mode},
        )
        payload["section_7_reliability_and_provenance"]["provenance_chain"] = chain_info

    return V3IntegratedResult(
        report_id=report_id,
        case_id=case_id,
        execution_mode=exec_mode,
        timestamp_utc=timestamp_utc,
        payload=payload,
        histology_result=hist_res,
        molecular_dataset=norm_mol_ds,
        de_results=de_df,
        annotated_spots=annotated_spots,
    )
