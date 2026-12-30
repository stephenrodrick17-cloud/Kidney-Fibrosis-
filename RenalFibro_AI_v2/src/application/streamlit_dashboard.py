"""Professional Streamlit presentation layer for the existing RenalFibro-AI V3 backend."""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import logging
import re
import sys
import tempfile
import traceback
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import torch
import yaml

SRC_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_ROOT.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from application.dashboard_presentation import (  # noqa: E402
    is_rejected,
    measurement_display_rows,
    safe_report_payload,
    tile_display_rows,
)
from application.v3_orchestrator import V3IntegratedResult, run_v3_integrated_analysis  # noqa: E402
from data_model.database import RenalFibroV3Database  # noqa: E402
from dataset_registry import DatasetRegistry  # noqa: E402
from fibrosis_segmentation.architectures import UNetBaseline  # noqa: E402
from ingestion.calibration import StageMicrometerCalibration, is_valid_mpp  # noqa: E402
from ingestion.loader import SUPPORTED_EXTS, SampleMetadata, WSI_EXTS  # noqa: E402
from molecular_integration.ingestion import (  # noqa: E402
    ExpressionScale,
    MolecularDataset,
    load_anndata_h5ad,
    load_bulk_expression_table,
    load_visium_h5,
)
from molecular_integration.multimodal_disabled import get_multimodal_prediction_status  # noqa: E402
from molecular_integration.spatial import SPATIAL_MULTICELLULAR_DISCLAIMER  # noqa: E402
from provenance import RESEARCH_DISCLAIMER  # noqa: E402
from reporting.pilot_dashboard import build_pilot_dashboard  # noqa: E402
from reporting.v3_integrated_report import export_v3_integrated_report  # noqa: E402
from reporting.visuals import render_mask_overlay, render_uncertainty_overlay  # noqa: E402

logger = logging.getLogger(__name__)
OUTPUT_BASE = PROJECT_ROOT / "outputs"
V3_DB_PATH = OUTPUT_BASE / "renalfibro_v3.db"

PAGES = (
    "Overview",
    "New Sample Analysis",
    "Image Visualization",
    "Fibrosis Quantification",
    "Collagen Analysis",
    "Quality and Reliability",
    "Whole-Slide Analysis",
    "Molecular Analysis",
    "Reports and Exports",
    "System Information",
)
STAIN_OPTIONS = (
    "unknown",
    "massons_trichrome",
    "sirius_red",
    "pas",
    "he",
    "toluidine_blue",
    "if_fluorescence",
)
SUPPORTED_UPLOAD_TYPES = sorted(ext.lstrip(".") for ext in SUPPORTED_EXTS)


def _install_styles() -> None:
    st.markdown(
        """
        <style>
        :root { --rf-navy: #18324b; --rf-blue: #2b5d7d; --rf-border: #d7dfe6; }
        html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"] {
            background: #ffffff !important;
            color: #172533 !important;
        }
        [data-testid="stHeader"] { background: rgba(255,255,255,0.98) !important; }
        [data-testid="stSidebar"] {
            background: #f3f6f8 !important;
            border-right: 1px solid var(--rf-border);
            color: #172533 !important;
        }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2 { color: var(--rf-navy); }
        h1, h2, h3, h4, h5, h6,
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stCaptionContainer"],
        label, .stTextInput label, .stTextArea label,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] span {
            color: #172533 !important;
        }
        h1, h2, h3 { color: var(--rf-navy) !important; letter-spacing: -0.02em; }
        [data-testid="stMetric"] {
            background: #ffffff; border: 1px solid var(--rf-border);
            border-radius: 8px; padding: 14px 16px;
        }
        [data-testid="stMetricLabel"] { color: #405668; }
        [data-testid="stMetricValue"] { color: #18324b !important; }
        div[data-testid="stVerticalBlockBorderWrapper"] { border-color: var(--rf-border); }
        .rf-brand { color: var(--rf-navy) !important; font-size: 1.05rem; font-weight: 700; }
        .rf-subtitle { color: #405668 !important; font-size: 0.94rem; margin-top: -0.5rem; }
        .rf-notice { border-left: 4px solid #b54708; background: #fff8ed; padding: 0.7rem 0.9rem; }
        [data-testid="stSidebar"] [role="radiogroup"] label,
        [data-testid="stSidebar"] [role="radiogroup"] label p,
        [data-testid="stSidebar"] [role="radiogroup"] label span,
        [data-testid="stSidebar"] [role="radio"] + div,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] [aria-checked="true"] + div,
        [data-testid="stSidebar"] [aria-checked="true"] + div p {
            color: #18324b !important;
            font-weight: 700;
        }
        input, textarea,
        [data-baseweb="input"] input,
        [data-baseweb="textarea"] textarea,
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [role="combobox"],
        [role="textbox"] {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
            background-color: #ffffff !important;
            opacity: 1 !important;
        }
        [data-baseweb="input"] > div,
        [data-baseweb="textarea"] > div,
        [data-baseweb="select"] > div,
        [data-testid="stTextInput"] > div,
        [data-testid="stTextArea"] > div {
            background-color: #ffffff !important;
            border-color: #aebcc7 !important;
        }
        [data-testid="stFileUploader"] section,
        [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stFileUploaderDropzone"] {
            background-color: #ffffff !important;
            color: #172533 !important;
        }
        [data-testid="stDataFrame"] {
            color: #172533 !important;
        }
        [data-testid="stDataFrame"] * {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
        }
        button[kind], .stButton button, [data-testid="stDownloadButton"] button {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
        }
        button[kind="primary"], .stButton button[kind="primary"] {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }
        [role="tab"], [role="tab"] p {
            color: #405668 !important;
            -webkit-text-fill-color: #405668 !important;
        }
        [role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] p {
            color: #18324b !important;
            -webkit-text-fill-color: #18324b !important;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stTextArea"] [data-baseweb="textarea"],
        [data-testid="stSelectbox"] [data-baseweb="select"],
        [data-testid="stSelectbox"] [role="combobox"],
        [data-testid="stSelectbox"] [role="combobox"] > div,
        [data-testid="stSelectbox"] [data-baseweb="baseweb"] {
            background: #ffffff !important;
            background-color: #ffffff !important;
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
        }
        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stTextArea"] textarea::placeholder {
            color: #6b7785 !important;
            -webkit-text-fill-color: #6b7785 !important;
            opacity: 1 !important;
        }
        [data-testid="stCheckbox"] label,
        [data-testid="stCheckbox"] label p,
        [data-testid="stCheckbox"] span,
        [data-testid="stRadio"] label,
        [data-testid="stRadio"] label p,
        [data-testid="stRadio"] span {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
            opacity: 1 !important;
        }
        [data-testid="stAlert"],
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span,
        [data-testid="stNotification"],
        [data-testid="stNotification"] p {
            color: #172533 !important;
            -webkit-text-fill-color: #172533 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _safe_error(exc: Exception, *, action: str) -> str:
    """Log exception type and source frames without logging filenames, input names, or values."""
    reference = uuid.uuid4().hex[:10]
    frames = traceback.extract_tb(exc.__traceback__)
    frame_text = ";".join(
        f"{Path(frame.filename).name}:{frame.lineno}:{frame.name}" for frame in frames[-8:]
    )
    logger.error(
        "%s failed (reference=%s, exception=%s, frames=%s)",
        action,
        reference,
        type(exc).__name__,
        frame_text,
    )
    return reference


def _format_value(value: Any, suffix: str = "", decimals: int = 2) -> str:
    if value is None:
        return "Unavailable"
    if isinstance(value, (int, float, np.integer, np.floating)):
        return f"{float(value):,.{decimals}f}{suffix}"
    return f"{value}{suffix}"


def _result_decision(result: V3IntegratedResult | None) -> str:
    if result is None:
        return "NO ANALYSIS"
    section7 = safe_report_payload(result).get("section_7_reliability_and_provenance") or {}
    decision = str(section7.get("measurement_decision") or "UNAVAILABLE")
    if decision not in {"QUALIFIED", "REJECTED"}:
        return "UNAVAILABLE"
    return decision


def _analysis_status(result: V3IntegratedResult | None) -> tuple[str, str]:
    if result is None:
        return "No analysis yet", "Run a sample analysis to populate this session."
    if result.histology_result is None:
        return "Molecular-only analysis", "No histology measurements were produced."
    decision = _result_decision(result)
    if decision == "REJECTED":
        return "Analysis rejected", "Rejected aggregate measurements are withheld."
    if decision == "QUALIFIED":
        return "Analysis completed", "Research estimates are available subject to the reported limitations."
    return "Measurement unavailable", "The backend did not issue a QUALIFIED measurement decision."


def _safe_display_payload(result: V3IntegratedResult | None) -> dict[str, Any]:
    return safe_report_payload(result) if result is not None else {}


def _session_history() -> list[dict[str, Any]]:
    history = st.session_state.get("v3_analysis_history")
    return history if isinstance(history, list) else []


def _record_history(result: V3IntegratedResult) -> None:
    history = _session_history()
    history.append(
        {
            "report_id": result.report_id,
            "timestamp_utc": result.timestamp_utc,
            "decision": _result_decision(result),
            "execution_mode": result.execution_mode.value,
        }
    )
    st.session_state["v3_analysis_history"] = history[-50:]


def _render_header() -> None:
    st.markdown('<div class="rf-brand">RENALFIBRO-AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="rf-subtitle">AI-Assisted Quantitative Renal Histopathology Research Workbench</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="rf-notice"><b>For research use only.</b> {RESEARCH_DISCLAIMER} '
        "This software is not a clinically validated diagnostic system.</div>",
        unsafe_allow_html=True,
    )


def _sidebar(result: V3IntegratedResult | None) -> str:
    with st.sidebar:
        st.markdown("## RENALFIBRO-AI")
        st.caption("Research workbench")
        page = st.radio("Navigation", PAGES, key="rf_navigation")
        st.divider()
        if result is None:
            st.caption("No active analysis in this session.")
        else:
            st.markdown(f"**Status:** {_result_decision(result)}")
            st.caption(f"Report ID: {result.report_id}")
            st.caption(f"Mode: {result.execution_mode.value}")
        st.caption("Research use only · not clinically validated")
    return page


def _histology_result(result: V3IntegratedResult | None) -> Any | None:
    return result.histology_result if result is not None else None


def _render_overview(result: V3IntegratedResult | None) -> None:
    st.title("Overview")
    status, summary = _analysis_status(result)
    history = _session_history()
    if result is None:
        st.info("No sample has been analyzed in this session. Begin with **New Sample Analysis**.")
        st.metric("Analyses in this session", len(history))
        st.subheader("Available capabilities")
        st.write(
            "Image ingestion, QC, calibrated measurement, classical collagen-associated staining, "
            "WSI processing, molecular data ingestion, and synchronized reporting are available "
            "only when supported by the active configuration."
        )
        return

    payload = _safe_display_payload(result)
    section1 = payload.get("section_1_case_and_image_metadata") or {}
    section3 = payload.get("section_3_collagen_staining") or {}
    rows = measurement_display_rows(result)
    eligible = next((row for row in rows if row.denominator == "eligible_tissue"), None)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Analysis status", status)
    c2.metric(
        "Eligible-tissue fibrosis",
        _format_value(eligible.fibrosis_percent, "%", 3)
        if eligible and eligible.fibrosis_percent is not None
        else ("WITHHELD" if is_rejected(result) else "Unavailable"),
    )
    c3.metric(
        "Collagen-associated estimate",
        _format_value(
            (section3.get("collagen_pct_eligible_tissue") or {}).get("value"), "%", 3
        )
        if not is_rejected(result)
        else "WITHHELD",
    )
    c4.metric("Analyses in this session", len(history))
    st.caption(summary)

    histology = _histology_result(result)
    qc = histology.qc.to_dict() if histology is not None else {}
    calibration = section1.get("calibration_status", "Unavailable")
    quality = qc.get("image_quality_score")
    decision = _result_decision(result)
    st.subheader("Latest sample")
    st.write(
        {
            "Pseudonymous case": result.case_id,
            "Report ID": result.report_id,
            "Execution mode": result.execution_mode.value,
            "Measurement decision": decision,
            "Calibration status": calibration,
            "Image quality status": qc.get("tissue_suitability", "Unavailable"),
            "Image quality score (heuristic)": quality,
        }
    )
    capability = payload.get("section_8_scientific_limitations", {}).get("capability_readiness")
    if capability:
        st.subheader("Configured capabilities")
        st.dataframe(pd.DataFrame(capability), use_container_width=True, hide_index=True)
    else:
        st.info("Capability readiness was not included in this result.")


def _parse_optional_float(text: str, label: str) -> float | None:
    if not text.strip():
        return None
    try:
        value = float(text.strip())
    except ValueError as exc:
        raise ValueError(f"{label} must be a number.") from exc
    if not np.isfinite(value):
        raise ValueError(f"{label} must be finite.")
    return value


def _parse_float_list(text: str, label: str) -> tuple[float, ...] | None:
    if not text.strip():
        return None
    try:
        values = tuple(float(part.strip()) for part in text.split(",") if part.strip())
    except ValueError as exc:
        raise ValueError(f"{label} must be a comma-separated list of numbers.") from exc
    if not values:
        raise ValueError(f"{label} must contain at least one measurement.")
    if not all(np.isfinite(value) and value > 0 for value in values):
        raise ValueError(f"Every {label} value must be finite and greater than zero.")
    return values


def _safe_upload_name(upload_name: str, default_suffix: str) -> str:
    suffix = Path(upload_name.replace("\\", "/")).suffix.lower()
    if not suffix or not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
        suffix = default_suffix
    return f"uploaded_input{suffix}"


def _analysis_fingerprint(image_bytes: bytes, settings: dict[str, Any]) -> str:
    digest = hashlib.sha256()
    digest.update(image_bytes)
    digest.update(json.dumps(settings, sort_keys=True, default=str).encode("utf-8"))
    return digest.hexdigest()


def _render_new_sample_analysis() -> None:
    st.title("New Sample Analysis")
    st.caption("Use pseudonymous identifiers only. Do not enter patient names, dates of birth, or medical record numbers.")
    uploaded = st.file_uploader(
        "Histopathology image or whole-slide image",
        type=SUPPORTED_UPLOAD_TYPES,
        help="Supported formats are selected from the existing image-ingestion backend.",
        key="rf_histology_upload",
    )
    case_id = st.text_input("Pseudonymous case identifier", key="rf_case_id")
    study_id = st.text_input("Study identifier", value="RENALFIBRO_V3_RESEARCH", key="rf_study_id")
    c1, c2, c3 = st.columns(3)
    slide_id = c1.text_input("Slide identifier (optional)", key="rf_slide_id")
    stain = c2.selectbox("Stain", STAIN_OPTIONS, format_func=lambda value: value.replace("_", " ").title())
    processing_mode = c3.selectbox("WSI processing mode", ["preview", "tiled"])
    description = st.text_area(
        "Optional research description",
        help="Avoid identifying information; this text may be included in sample provenance.",
    )
    c4, c5 = st.columns(2)
    mpp_x_text = c4.text_input("Optional MPP X (µm/px)", key="rf_mpp_x")
    mpp_y_text = c5.text_input("Optional MPP Y (µm/px)", key="rf_mpp_y")
    c6, c7, c8 = st.columns(3)
    tile_choice = c6.selectbox("Tiled WSI tile size", ["Automatic", "512", "1024", "2048", "4096"])
    allow_rescale = c7.checkbox("Allow configured single-pass WSI rescaling", value=False)
    allow_scratch = c8.checkbox("Permit SCRATCH_VISUALIZATION", value=False)

    with st.expander("Optional stage-micrometer calibration"):
        sm_id = st.text_input("Calibration ID", key="rf_sm_id")
        sm_distance_x = st.text_input("Known distance X (µm)", key="rf_sm_distance_x")
        sm_pixels_x = st.text_input("Measured pixel spans X (comma-separated)", key="rf_sm_pixels_x")
        sm_distance_y = st.text_input("Known distance Y (µm; optional)", key="rf_sm_distance_y")
        sm_pixels_y = st.text_input("Measured pixel spans Y (comma-separated; optional)", key="rf_sm_pixels_y")
        sm_instrument = st.text_input("Instrument or objective label (optional)", key="rf_sm_instrument")

    molecular_data: MolecularDataset | None = st.session_state.get("v3_mol_dataset")
    attach_molecular = False
    pairing_note = ""
    if molecular_data is not None:
        attach_molecular = st.checkbox(
            "Attach separately supplied molecular data to this case",
            value=False,
        )
        if attach_molecular:
            pairing_note = st.text_input(
                "Explicit sample-pairing provenance (required)",
                help="Explain how histology and molecular data were confirmed to represent the same sample.",
            )

    if uploaded is not None:
        image_bytes_preview = uploaded.getvalue()
        ext = Path(uploaded.name.replace("\\", "/")).suffix.lower()
        image_kind = (
            "Whole-slide-capable format"
            if ext in WSI_EXTS or ext in {".tif", ".tiff"}
            else "Standard image"
        )
        st.info(
            f"Input: {image_kind} · {len(image_bytes_preview):,} bytes · "
            f"SHA-256 {hashlib.sha256(image_bytes_preview).hexdigest()[:16]}…"
        )

    force_rerun = st.checkbox(
        "Force a new run for an identical input and configuration",
        value=False,
        help="By default, an exact repeat reuses the result already held in this session.",
    )
    submitted = st.button("Run analysis", type="primary", disabled=uploaded is None)
    if not submitted:
        return

    if uploaded is None:
        st.warning("Choose a supported image before running analysis.")
        return
    if not case_id.strip():
        st.warning("A pseudonymous case identifier is required.")
        return
    extension = Path(uploaded.name.replace("\\", "/")).suffix.lower()
    if extension not in SUPPORTED_EXTS:
        st.error("This file extension is not supported by the current image-ingestion backend.")
        return
    if processing_mode == "tiled" and extension not in (WSI_EXTS | {".tif", ".tiff"}):
        st.error("Tiled processing requires a WSI or pyramidal TIFF input.")
        return

    try:
        mpp_x = _parse_optional_float(mpp_x_text, "MPP X")
        mpp_y = _parse_optional_float(mpp_y_text, "MPP Y")
        if (mpp_x is None) != (mpp_y is None):
            raise ValueError("Provide both MPP X and MPP Y, or leave both blank.")
        if mpp_x is not None and (not is_valid_mpp(mpp_x) or not is_valid_mpp(mpp_y)):
            raise ValueError("MPP values must be positive, finite, and physically plausible.")
        known_x = _parse_optional_float(sm_distance_x, "Known distance X")
        pixels_x = _parse_float_list(sm_pixels_x, "Measured pixel spans X")
        known_y = _parse_optional_float(sm_distance_y, "Known distance Y")
        pixels_y = _parse_float_list(sm_pixels_y, "Measured pixel spans Y")
        stage_values_present = any((sm_id.strip(), sm_distance_x.strip(), sm_pixels_x.strip(), sm_distance_y.strip(), sm_pixels_y.strip()))
        if stage_values_present and not (sm_id.strip() and known_x is not None and pixels_x is not None):
            raise ValueError("Stage calibration requires an ID, known X distance, and measured X pixel spans.")
        if (known_y is None) != (pixels_y is None):
            raise ValueError("For Y calibration, provide both the known distance and measured pixel spans.")
        if known_y is not None and known_y <= 0:
            raise ValueError("Known distance Y must be positive.")
        stage_calibration = None
        if stage_values_present:
            if known_x is None or pixels_x is None:
                raise ValueError("Stage calibration requires an ID, known X distance, and measured X pixel spans.")
            stage_calibration = StageMicrometerCalibration(
                calibration_id=sm_id.strip(),
                known_distance_x_um=known_x,
                measured_pixels_x=pixels_x,
                known_distance_y_um=known_y,
                measured_pixels_y=pixels_y,
                instrument_id=sm_instrument.strip(),
            )
        if attach_molecular and not pairing_note.strip():
            raise ValueError("Explicit pairing provenance is required when attaching molecular data.")
    except ValueError as exc:
        st.error(str(exc))
        return

    image_bytes = uploaded.getvalue()
    sample_identifier = slide_id.strip() or case_id.strip()
    metadata = SampleMetadata(
        specimen_id=sample_identifier,
        stain_type=stain,
        user_mpp_x=mpp_x,
        user_mpp_y=mpp_y,
        section_info="",
        acquisition_notes=description.strip(),
        stage_micrometer=stage_calibration,
    )
    settings = {
        "case_id": case_id.strip(),
        "study_id": study_id.strip(),
        "slide_id": slide_id.strip(),
        "stain": stain,
        "metadata": asdict(metadata),
        "processing_mode": processing_mode,
        "tile_size": None if tile_choice == "Automatic" else int(tile_choice),
        "allow_rescale": allow_rescale,
        "allow_scratch": allow_scratch,
        "attach_molecular": attach_molecular,
        "pairing_provenance": pairing_note.strip(),
    }
    fingerprint = _analysis_fingerprint(image_bytes, settings)
    previous_fingerprint = st.session_state.get("v3_last_hist_fingerprint")
    previous_result = st.session_state.get("v3_last_hist_result")
    if not force_rerun and fingerprint == previous_fingerprint and previous_result is not None:
        st.session_state["v3_result"] = previous_result
        st.info(f"Reused the identical session result `{previous_result.report_id}`; no second analysis was run.")
        return

    suffix = Path(uploaded.name.replace("\\", "/")).suffix.lower()
    safe_name = _safe_upload_name(uploaded.name, ".png")
    try:
        with tempfile.TemporaryDirectory(prefix="renalfibro-") as temp_dir:
            input_path = Path(temp_dir) / safe_name
            input_path.write_bytes(image_bytes)
            with st.spinner("Analysis is running. The backend does not expose stage-level progress."):
                result = run_v3_integrated_analysis(
                    case_id=case_id.strip(),
                    study_id=study_id.strip() or "RENALFIBRO_V3_RESEARCH",
                    image_source=input_path,
                    sample_metadata=metadata,
                    source_name=f"uploaded_image{suffix}",
                    slide_id=slide_id.strip() or None,
                    allow_scratch_mode=allow_scratch,
                    allow_wsi_level_rescaling=allow_rescale,
                    wsi_processing_mode=processing_mode,
                    wsi_tile_size=None if tile_choice == "Automatic" else int(tile_choice),
                    molecular_dataset=molecular_data if attach_molecular else None,
                    molecular_case_id=case_id.strip() if attach_molecular else None,
                    pairing_provenance=pairing_note.strip() or None,
                    paired_cohort_df=None,
                    device="cpu",
                    db_path=V3_DB_PATH,
                )
        st.session_state["v3_result"] = result
        st.session_state["v3_last_hist_result"] = result
        st.session_state["v3_last_hist_fingerprint"] = fingerprint
        _record_history(result)
        status, message = _analysis_status(result)
        if _result_decision(result) == "REJECTED":
            st.error(f"{status}: {message}")
        elif _result_decision(result) == "QUALIFIED":
            st.success(f"{status}: {message}")
        else:
            st.warning(f"{status}: {message}")
    except Exception as exc:
        reference = _safe_error(exc, action="Histology analysis")
        st.error(
            f"Analysis failed. No result was stored for this request. "
            f"Reference ID: {reference} (error type: {type(exc).__name__})."
        )


def _render_image_visualization(result: V3IntegratedResult | None) -> None:
    st.title("Image Visualization")
    histology = _histology_result(result)
    if histology is None:
        st.info("No histology analysis is available. Upload a supported image first.")
        return
    if is_rejected(result):
        st.warning("This run was REJECTED. Masks and uncertainty images are diagnostic views only; aggregate values are withheld.")
    payload = histology.payload
    ingestion = payload.get("ingestion") or {}
    qc = payload.get("quality_control") or {}
    st.caption(
        f"{ingestion.get('preview_width', ingestion.get('width'))} × "
        f"{ingestion.get('preview_height', ingestion.get('height'))} px preview · "
        f"{ingestion.get('image_format', 'format unavailable')} · "
        f"stain {qc.get('stain_type', 'unavailable')} · "
        f"MPP ({_format_value(qc.get('mpp_x'), ' µm/px', 4)}, "
        f"{_format_value(qc.get('mpp_y'), ' µm/px', 4)}) · "
        f"pyramid level {ingestion.get('selected_level', 'not recorded')}"
    )
    tabs = st.tabs(["Original", "AI Fibrosis Segmentation", "Collagen-Associated Staining", "Uncertainty and Tissue"])
    with tabs[0]:
        st.image(histology.rgb_preview, caption="Original analyzed preview", use_container_width=True)
    with tabs[1]:
        if histology.fibrosis_prob_map is not None:
            st.image(
                (np.clip(histology.fibrosis_prob_map, 0.0, 1.0) * 255).astype(np.uint8),
                caption="AI Fibrosis Probability Map (model output, not a probability of error)",
                use_container_width=True,
            )
        if histology.fibrosis_mask is not None:
            st.image(
                histology.fibrosis_mask.astype(np.uint8) * 255,
                caption="AI Fibrosis Segmentation (binary mask)",
                use_container_width=True,
            )
            st.image(
                render_mask_overlay(
                    histology.rgb_preview,
                    histology.fibrosis_mask,
                    color=(210, 55, 55),
                    mode=histology.mode,
                    title="AI Fibrosis Segmentation overlay",
                ),
                caption="AI Fibrosis Segmentation overlay",
                use_container_width=True,
            )
        else:
            st.info("AI fibrosis mask is not available for this run.")
    with tabs[2]:
        if histology.collagen_mask is not None:
            st.image(
                histology.collagen_mask.astype(np.uint8) * 255,
                caption="Classical Collagen-Associated Staining Estimate",
                use_container_width=True,
            )
            st.image(
                render_mask_overlay(
                    histology.rgb_preview,
                    histology.collagen_mask,
                    color=(35, 115, 190),
                    mode=histology.mode,
                    title="Classical Collagen-Associated Staining Estimate",
                ),
                caption="Classical Collagen-Associated Staining overlay",
                use_container_width=True,
            )
        else:
            st.info("Classical collagen-associated staining mask is not available for this run.")
        st.caption("This is a colour-based histological staining estimate, not absolute collagen mass.")
    with tabs[3]:
        if histology.uncertainty_heatmap is not None:
            st.image(
                render_uncertainty_overlay(
                    histology.rgb_preview,
                    histology.uncertainty_heatmap,
                    mode=histology.mode,
                ),
                caption="Segmentation uncertainty visualization",
                use_container_width=True,
            )
        else:
            st.info("No uncertainty heatmap was produced.")
        if histology.eligible_tissue_mask is not None:
            st.image(
                histology.eligible_tissue_mask.astype(np.uint8) * 255,
                caption="Eligible tissue denominator mask",
                use_container_width=True,
            )
        else:
            st.info("Eligible tissue mask is not available.")
        st.info("QC artefact visualization is not emitted by this backend configuration.")


def _render_fibrosis_quantification(result: V3IntegratedResult | None) -> None:
    st.title("Fibrosis Quantification")
    histology = _histology_result(result)
    if histology is None:
        st.info("No histology measurements are available.")
        return
    if is_rejected(result):
        st.error("Measurement decision: REJECTED. Rejected aggregate fibrosis and collagen measurements are suppressed.")
    elif _result_decision(result) != "QUALIFIED":
        st.warning("A QUALIFIED decision is required before displaying quantitative values.")
        return
    section1 = _safe_display_payload(result).get("section_1_case_and_image_metadata") or {}
    st.caption(
        f"Pixel spacing: {_format_value(section1.get('mpp_x'), ' µm/px', 4)} × "
        f"{_format_value(section1.get('mpp_y'), ' µm/px', 4)} · "
        f"calibration: {section1.get('calibration_status', 'unavailable')}"
    )
    if section1.get("mpp_x") is None or section1.get("mpp_y") is None:
        st.warning("Physical area is unavailable without valid calibration. No pixel-to-area conversion is performed in the UI.")
    st.markdown(
        "**Backend calculation:** Fibrosis percentage = (fibrosis-positive pixels / selected denominator pixels) × 100. "
        "The dashboard displays backend values and does not recalculate them."
    )
    rows = measurement_display_rows(result)
    if not rows:
        st.info("No denominator measurements were returned by the backend.")
        return
    frame = pd.DataFrame(
        [
            {
                "Denominator": row.denominator,
                "Available": row.available,
                "Denominator pixels": row.denominator_pixels,
                "Fibrosis-positive pixels": row.fibrosis_positive_pixels,
                "Fibrosis (%)": row.fibrosis_percent,
                "Fibrosis area (µm²)": row.fibrosis_area_um2,
                "Fibrosis area (mm²)": row.fibrosis_area_mm2,
                "Provenance": row.fibrosis_provenance,
            }
            for row in rows
        ]
    )
    st.dataframe(frame, use_container_width=True, hide_index=True)
    available_rows = [row for row in rows if row.available and row.fibrosis_percent is not None]
    if available_rows:
        chart = pd.DataFrame(
            {"Denominator": [row.denominator for row in available_rows],
             "Fibrosis (%)": [row.fibrosis_percent for row in available_rows]}
        )
        st.plotly_chart(
            px.bar(chart, x="Denominator", y="Fibrosis (%)", title="Backend fibrosis estimates by denominator"),
            use_container_width=True,
        )
    elif is_rejected(result):
        st.info("No aggregate chart is shown because this run was rejected.")
    else:
        st.info("No eligible fibrosis percentage is available for charting.")


def _render_collagen_analysis(result: V3IntegratedResult | None) -> None:
    st.title("Collagen Analysis")
    histology = _histology_result(result)
    if histology is None:
        st.info("No histology analysis is available.")
        return
    if is_rejected(result):
        st.error("Measurement decision: REJECTED. Collagen-associated aggregate measurements are withheld.")
    collagen = histology.payload.get("collagen") or {}
    st.write(
        {
            "Status": collagen.get("status", "Unavailable"),
            "Method": collagen.get("method", "Not recorded"),
            "Stain": collagen.get("stain_type", histology.qc.stain_type),
            "Provenance": collagen.get("provenance", "Unavailable"),
        }
    )
    st.info("The collagen-associated result is a colour-based histological staining estimate. It does not represent absolute collagen mass.")
    if is_rejected(result):
        st.info("The backend may retain diagnostic masks, but no rejected aggregate percentage or area is displayed.")
        return
    values = safe_report_payload(result).get("section_3_collagen_staining") or {}
    c1, c2, c3 = st.columns(3)
    c1.metric("Whole-image stained area", _format_value((values.get("collagen_pct_whole_image") or {}).get("value"), "%", 3))
    c2.metric("Eligible-tissue stained area", _format_value((values.get("collagen_pct_eligible_tissue") or {}).get("value"), "%", 3))
    c3.metric("Physical stained area", _format_value(values.get("collagen_area_mm2"), " mm²", 5))
    if values.get("calculation_status"):
        st.caption(f"Calculation status: {values['calculation_status']} · Validation status: {values.get('validation_status', 'Unavailable')}")
    warning_list = histology.payload.get("quality_control", {}).get("warnings") or []
    if warning_list:
        st.subheader("Processing warnings")
        for warning in warning_list:
            st.warning(str(warning))
    rows = measurement_display_rows(result)
    comparable = [
        row for row in rows
        if row.available and row.fibrosis_percent is not None and row.collagen_percent is not None
    ]
    if comparable:
        chart = pd.DataFrame(
            [
                {"Denominator": row.denominator, "Estimate": "AI fibrosis", "Percent": row.fibrosis_percent}
                for row in comparable
            ]
            + [
                {"Denominator": row.denominator, "Estimate": "Classical stained area", "Percent": row.collagen_percent}
                for row in comparable
            ]
        )
        st.plotly_chart(
            px.bar(chart, x="Denominator", y="Percent", color="Estimate", barmode="group",
                   title="Distinct fibrosis and collagen-associated estimates"),
            use_container_width=True,
        )
    else:
        st.info("A comparison chart is unavailable unless both backend measurements exist for a denominator.")


def _render_quality_reliability(result: V3IntegratedResult | None) -> None:
    st.title("Quality and Reliability")
    histology = _histology_result(result)
    if histology is None:
        st.info("No histology QC or reliability result is available.")
        return
    payload = safe_report_payload(result)
    section1 = payload.get("section_1_case_and_image_metadata") or {}
    section7 = payload.get("section_7_reliability_and_provenance") or {}
    decision = _result_decision(result)
    if decision == "REJECTED":
        st.error("REJECTED — aggregate fibrosis and collagen measurements are withheld.")
    elif decision == "QUALIFIED":
        st.success("QUALIFIED — research estimate only; not clinically validated or independently verified.")
    else:
        st.warning("Measurement decision is unavailable. No quantitative result is treated as accepted.")
    st.caption("QUALIFIED does not mean clinically validated or independently verified.")
    if section7.get("rejection_reasons"):
        st.subheader("Decision reasons")
        for reason in section7["rejection_reasons"]:
            st.warning(str(reason))
    qc = histology.qc.to_dict()
    metrics = st.columns(4)
    metrics[0].metric("QC score (heuristic)", _format_value(qc.get("image_quality_score"), "/100", 1))
    metrics[1].metric("Tissue suitability", str(qc.get("tissue_suitability", "Unavailable")))
    metrics[2].metric("Stain compatibility", str(qc.get("stain_compatibility_status", "Unavailable")))
    metrics[3].metric("MPP calibration", str(qc.get("calibration_status", "Unavailable")))
    st.subheader("Reliability indicators")
    components = section7.get("reliability_components") or {}
    if not components:
        st.info("No component-level reliability details were returned.")
    for name, component in components.items():
        if not isinstance(component, dict):
            continue
        with st.expander(str(name).replace("_", " ").title(), expanded=False):
            st.write(f"Status: **{component.get('status', 'UNAVAILABLE')}**")
            st.json(component.get("value"))
            threshold = None
            value = component.get("value")
            if isinstance(value, dict):
                threshold = value.get("threshold", value.get("reference"))
            st.write(f"Threshold/reference: {threshold if threshold is not None else 'Not emitted by backend'}")
            st.caption(component.get("reason") or "No explanation returned.")
    st.info(
        "RGB/OOD, focus, stain, and image-quality indicators are screening heuristics unless explicitly "
        "identified otherwise. Entropy is not a probability of error; no composite confidence score is created."
    )
    st.subheader("Calibration and stain provenance")
    st.write(
        {
            "Stain compatibility": section1.get("stain_compatibility"),
            "RGB OOD status": section1.get("rgb_ood_status"),
            "Calibration status": section1.get("calibration_status"),
            "Calibration source": section1.get("calibration_source"),
            "MPP X": section1.get("mpp_x"),
            "MPP Y": section1.get("mpp_y"),
        }
    )


def _render_wsi_analysis(result: V3IntegratedResult | None) -> None:
    st.title("Whole-Slide Analysis")
    histology = _histology_result(result)
    if histology is None or not histology.payload.get("ingestion", {}).get("is_wsi"):
        st.info("The active result is not a whole-slide image. WSI controls appear after WSI analysis.")
        return
    payload = histology.payload
    ingestion = payload.get("ingestion") or {}
    resolution = payload.get("resolution_metadata") or {}
    tiles = tile_display_rows(result)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Slide dimensions", f"{ingestion.get('width', '—')} × {ingestion.get('height', '—')} px")
    c2.metric("Pyramid levels", ingestion.get("level_count", "Unavailable"))
    c3.metric("Selected level", ingestion.get("selected_level", "Unavailable"))
    c4.metric("Tiles in manifest", len(tiles))
    st.write(
        {
            "MPP X": ingestion.get("mpp_x"),
            "MPP Y": ingestion.get("mpp_y"),
            "Processing mode": resolution.get("wsi_processing_mode", payload.get("fibrosis", {}).get("streaming_mode")),
            "Tile size": resolution.get("tile_size"),
            "Pyramid-level downsample": ingestion.get("level_downsample"),
            "Warnings": ingestion.get("notes", []),
        }
    )
    st.image(histology.rgb_preview, caption="Backend WSI preview; the full-resolution slide is not loaded for dashboard rendering.", use_container_width=True)
    if tiles:
        frame = pd.DataFrame([asdict(tile) for tile in tiles])
        st.subheader("Tile coordinates and available diagnostics")
        st.dataframe(frame, use_container_width=True, hide_index=True)
        if frame["x"].notna().any() and frame["y"].notna().any():
            fig = px.scatter(
                frame,
                x="x",
                y="y",
                hover_data=["tile_index", "selected_level", "width", "height"],
                title="Recorded WSI tile coordinates (geometry only)",
            )
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No tile manifest was emitted for this processing mode.")
    st.caption("Per-tile completion state is not recorded by the current manifest.")
    st.warning(
        "Tiles are processed through the existing pipeline, but the per-tile manifest and other metadata "
        "can still consume memory proportional to tile count. Not all WSI memory usage is bounded."
    )
    if is_rejected(result):
        st.error("Rejected tile-level fibrosis, collagen, and eligible-tissue pixel counts are withheld.")


def _load_molecular_input(
    molecular_path: Path,
    *,
    scale: str,
    orientation: str,
    positions_path: Path | None,
) -> MolecularDataset:
    extension = molecular_path.suffix.lower()
    if extension == ".h5ad":
        return load_anndata_h5ad(molecular_path, scale=scale)
    if extension == ".h5":
        return load_visium_h5(molecular_path, spatial_positions_path=positions_path)
    return load_bulk_expression_table(molecular_path, scale=scale, orientation=orientation)


def _render_molecular_analysis(result: V3IntegratedResult | None) -> None:
    st.title("Molecular Analysis")
    st.warning("Molecular data are supplied and processed separately. Gene expression is not inferred from histopathology images.")
    st.warning(SPATIAL_MULTICELLULAR_DISCLAIMER)
    with st.expander("Ingest measured molecular data", expanded=st.session_state.get("v3_mol_dataset") is None):
        molecular_file = st.file_uploader(
            "Molecular dataset (.csv, .tsv, .txt, .h5ad, .h5)",
            type=["csv", "tsv", "txt", "h5ad", "h5"],
            key="rf_molecular_upload",
        )
        positions_file = st.file_uploader(
            "Optional spatial positions CSV",
            type=["csv"],
            key="rf_spatial_positions",
        )
        c1, c2, c3 = st.columns(3)
        mol_case = c1.text_input("Pseudonymous molecular case ID", key="rf_molecular_case")
        scale = c2.selectbox("Expression scale", [item.value for item in ExpressionScale])
        orientation = c3.selectbox("Table orientation", ["genes_as_rows", "samples_as_rows"])
        if st.button("Ingest and analyze molecular data", disabled=molecular_file is None):
            if molecular_file is None:
                st.warning("Select a molecular dataset first.")
            elif not mol_case.strip():
                st.warning("A pseudonymous molecular case identifier is required.")
            else:
                reference = uuid.uuid4().hex[:10]
                try:
                    with tempfile.TemporaryDirectory(prefix="renalfibro-molecular-") as temp_dir:
                        molecular_path = Path(temp_dir) / _safe_upload_name(molecular_file.name, ".csv")
                        molecular_path.write_bytes(molecular_file.getvalue())
                        positions_path = None
                        if positions_file is not None:
                            positions_path = Path(temp_dir) / "spatial_positions.csv"
                            positions_path.write_bytes(positions_file.getvalue())
                        dataset = _load_molecular_input(
                            molecular_path,
                            scale=scale,
                            orientation=orientation,
                            positions_path=positions_path,
                        )
                        result_mol = run_v3_integrated_analysis(
                            case_id=mol_case.strip(),
                            molecular_dataset=dataset,
                            molecular_case_id=mol_case.strip(),
                            db_path=V3_DB_PATH,
                        )
                    st.session_state["v3_mol_dataset"] = dataset
                    st.session_state["v3_result"] = result_mol
                    _record_history(result_mol)
                    st.success(f"Molecular workflow completed. Report ID: {result_mol.report_id}")
                except Exception as exc:
                    reference = _safe_error(exc, action="Molecular ingestion")
                    st.error(
                        f"Molecular data could not be processed. Reference ID: {reference} "
                        f"(error type: {type(exc).__name__})."
                    )

    with st.expander("Histology–molecular cohort association", expanded=False):
        cohort_file = st.file_uploader(
            "Paired cohort CSV (explicitly paired measured data)",
            type=["csv"],
            key="rf_paired_cohort",
        )
        if st.button("Run paired cohort association", disabled=cohort_file is None):
            if cohort_file is None:
                st.warning("Upload a paired cohort CSV first.")
            else:
                reference = uuid.uuid4().hex[:10]
                try:
                    cohort = pd.read_csv(cohort_file)
                    cohort_result = run_v3_integrated_analysis(
                        case_id="COHORT_PAIRED",
                        paired_cohort_df=cohort,
                        db_path=V3_DB_PATH,
                    )
                    st.session_state["v3_paired_df"] = cohort
                    st.session_state["v3_result"] = cohort_result
                    _record_history(cohort_result)
                    st.success(f"Association workflow completed. Report ID: {cohort_result.report_id}")
                except Exception as exc:
                    reference = _safe_error(exc, action="Paired cohort analysis")
                    st.error(
                        f"Paired cohort analysis failed. Reference ID: {reference} "
                        f"(error type: {type(exc).__name__})."
                    )

    dataset: MolecularDataset | None = st.session_state.get("v3_mol_dataset")
    if dataset is None:
        st.info("No molecular dataset has been supplied in this session.")
        return
    st.subheader("Supplied dataset")
    st.write(dataset.to_summary_dict())
    if result is None:
        return
    safe_payload = _safe_display_payload(result)
    molecular = safe_payload.get("section_5_molecular_profile") or {}
    if molecular.get("available"):
        st.subheader("Molecular quality control and gene mapping")
        st.json({"molecular_qc": molecular.get("molecular_qc"), "gene_mapping": molecular.get("gene_mapping")})
        candidate_profile = molecular.get("candidate_gene_profile") or []
        if candidate_profile:
            st.subheader("Candidate gene profile (measured data only)")
            st.dataframe(pd.DataFrame(candidate_profile), use_container_width=True, hide_index=True)
        if result.de_results is not None and not result.de_results.empty:
            st.subheader("Differential expression")
            st.dataframe(result.de_results, use_container_width=True, hide_index=True)
        if result.annotated_spots is not None and not result.annotated_spots.empty:
            st.subheader("Spatial transcriptomics")
            st.plotly_chart(
                px.scatter(
                    result.annotated_spots,
                    x="x_coord",
                    y="y_coord",
                    color="anatomical_region",
                    hover_data=["barcode", "in_tissue"],
                    title="Measured Visium spots (multi-cellular capture regions)",
                ).update_yaxes(autorange="reversed"),
                use_container_width=True,
            )
            st.json(molecular.get("spatial_transcriptomics"))
    associations = safe_payload.get("section_6_histology_molecular_associations") or {}
    if associations.get("available"):
        st.subheader("Histology–molecular association results")
        st.dataframe(pd.DataFrame(associations.get("rows") or []), use_container_width=True, hide_index=True)
        st.caption(associations.get("limitations", ""))
    multimodal = get_multimodal_prediction_status()
    st.info(f"Image-to-gene prediction: not available. {multimodal.get('reason', '')}")


def _render_reports(result: V3IntegratedResult | None) -> None:
    st.title("Reports and Exports")
    if result is None:
        st.info("Run an analysis to create a report bundle.")
        return
    payload = safe_report_payload(result)
    s7 = payload.get("section_7_reliability_and_provenance") or {}
    if s7.get("measurement_decision") == "REJECTED":
        st.warning("Rejected aggregate histology measurements are redacted from report exports.")
    st.dataframe(
        pd.DataFrame(payload.get("section_8_scientific_limitations", {}).get("capability_readiness") or []),
        use_container_width=True,
        hide_index=True,
    )
    with st.expander("Inspect synchronized canonical report payload"):
        st.json(payload)

    export_key = f"v3_export_paths_{result.report_id}"
    if st.button("Generate synchronized PDF, JSON, CSV, PNG, and SQLite record", type="primary"):
        reference = uuid.uuid4().hex[:10]
        try:
            output_dir = OUTPUT_BASE / f"v3_{result.report_id}"
            paths = export_v3_integrated_report(result, output_dir=output_dir, db_path=V3_DB_PATH)
            st.session_state[export_key] = paths
            st.success("Report exports were generated from the existing backend report functions.")
        except Exception as exc:
            reference = _safe_error(exc, action="Report export")
            st.error(
                f"Report export failed. Reference ID: {reference} "
                f"(error type: {type(exc).__name__})."
            )
    paths = st.session_state.get(export_key)
    if not isinstance(paths, dict):
        return
    download_columns = st.columns(4)
    for column, key, label, extension, mime in (
        (download_columns[0], "pdf", "Download PDF", "pdf", "application/pdf"),
        (download_columns[1], "json", "Download JSON", "json", "application/json"),
        (download_columns[2], "csv", "Download CSV", "csv", "text/csv"),
        (download_columns[3], "panel_png", "Download summary PNG", "png", "image/png"),
    ):
        path = paths.get(key)
        if path and Path(path).is_file():
            column.download_button(
                label,
                data=Path(path).read_bytes(),
                file_name=f"RenalFibro_{result.report_id}.{extension}",
                mime=mime,
                key=f"download_{key}_{result.report_id}",
            )
        elif key == "panel_png":
            column.info("No panel image was generated for this result.")
    if paths.get("sqlite_v3"):
        st.caption("The V3 report record was also persisted through the configured local SQLite workflow.")


def _read_model_integrity() -> dict[str, Any]:
    config_path = PROJECT_ROOT / "config" / "model_config.yaml"
    if not config_path.is_file():
        return {"configuration": "Missing", "checkpoint": "Unavailable"}
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    checkpoint_config = config["baseline_checkpoint"]
    checkpoint_path = Path(checkpoint_config["path"])
    expected_hash = str(checkpoint_config.get("expected_sha256") or "")
    if not checkpoint_path.is_file():
        return {
            "configuration": "Loaded",
            "checkpoint": "Not found",
            "checkpoint_identifier": checkpoint_path.name,
            "expected_sha256": expected_hash,
            "actual_sha256": None,
            "integrity": "UNAVAILABLE",
        }
    digest = hashlib.sha256()
    with checkpoint_path.open("rb") as checkpoint:
        for block in iter(lambda: checkpoint.read(1024 * 1024), b""):
            digest.update(block)
    actual_hash = digest.hexdigest()
    return {
        "configuration": "Loaded",
        "checkpoint": "Found",
        "checkpoint_identifier": checkpoint_path.name,
        "expected_sha256": expected_hash,
        "actual_sha256": actual_hash,
        "integrity": "MATCH" if actual_hash.lower() == expected_hash.lower() else "MISMATCH",
    }


def _package_version(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return "Not installed as a package"


def _render_system_information(result: V3IntegratedResult | None) -> None:
    st.title("System Information")
    tabs = st.tabs(["Installation and model", "Database and governance", "Annotation readiness"])
    with tabs[0]:
        try:
            integrity = _read_model_integrity()
        except (OSError, KeyError, TypeError, yaml.YAMLError) as exc:
            reference = _safe_error(exc, action="Model configuration inspection")
            integrity = {"configuration": "Error", "integrity": f"Unavailable (reference {reference})"}
        parameters = sum(parameter.numel() for parameter in UNetBaseline().parameters())
        device_info = (
            "CPU (dashboard histology requests explicitly select CPU)"
            if result is None or result.histology_result is not None
            else "Not applicable to molecular-only result"
        )
        try:
            openslide_available = importlib.util.find_spec("openslide") is not None
        except (ImportError, ValueError):
            openslide_available = False
        info = {
            "RenalFibro-AI package version": _package_version("renalfibro-ai"),
            "Python": sys.version.split()[0],
            "Streamlit": st.__version__,
            "PyTorch": torch.__version__,
            "Model architecture": UNetBaseline.__name__,
            "Parameter count": parameters,
            "Checkpoint": integrity.get("checkpoint_identifier", "Unavailable"),
            "Checkpoint SHA-256": integrity.get("actual_sha256"),
            "Checkpoint integrity": integrity.get("integrity", "Unavailable"),
            "Configured expected SHA-256": integrity.get("expected_sha256"),
            "Inference device": device_info,
            "OpenSlide available": openslide_available,
            "TIFF support": importlib.util.find_spec("tifffile") is not None,
            "Image I/O support": importlib.util.find_spec("PIL") is not None,
            "WSI processing code": "Available; operational status depends on OpenSlide runtime support",
            "Configuration status": integrity.get("configuration", "Unavailable"),
        }
        st.json(info)
        st.caption("The checkpoint check reads bytes and compares SHA-256. It does not load or modify model weights.")
        if integrity.get("integrity") == "MISMATCH":
            st.error("Checkpoint integrity mismatch. Do not use this installation for analysis.")
        elif integrity.get("integrity") == "MATCH":
            st.success("Checkpoint matches the configured SHA-256.")
        st.info("No credentials, secrets, environment variables, or local absolute paths are displayed.")
    with tabs[1]:
        st.subheader("Dataset registry")
        registry = DatasetRegistry()
        records = registry.list_all()
        st.dataframe(
            pd.DataFrame([vars(record) for record in records]),
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Local SQLite provenance")
        if not V3_DB_PATH.exists():
            st.info("The V3 SQLite database has not yet been created in this workspace.")
        else:
            try:
                database = RenalFibroV3Database(V3_DB_PATH)
                chain_valid, execution_count = database.verify_provenance_chain()
                c1, c2, c3 = st.columns(3)
                c1.metric("Initialized tables", len(database.list_tables()))
                c2.metric("Execution records", execution_count)
                c3.metric("Local hash-chain integrity", "VALID" if chain_valid else "BROKEN")
            except (OSError, RuntimeError) as exc:
                reference = _safe_error(exc, action="SQLite inspection")
                st.error(f"SQLite inspection failed. Reference ID: {reference}.")
            st.caption("Local hash chains provide local tamper evidence only, not external cryptographic immutability.")
    with tabs[2]:
        st.subheader("Annotation and validation readiness")
        dashboard = build_pilot_dashboard([], study_id="RENALFIBRO_V3_PILOT")
        st.markdown(dashboard.render_markdown())
        st.info("No pilot records were provided to this dashboard; no validation performance is displayed.")


def main() -> None:
    st.set_page_config(
        page_title="RENALFIBRO-AI Research Workbench",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _install_styles()
    _render_header()
    result: V3IntegratedResult | None = st.session_state.get("v3_result")
    page = _sidebar(result)

    if page == "Overview":
        _render_overview(result)
    elif page == "New Sample Analysis":
        _render_new_sample_analysis()
    elif page == "Image Visualization":
        _render_image_visualization(result)
    elif page == "Fibrosis Quantification":
        _render_fibrosis_quantification(result)
    elif page == "Collagen Analysis":
        _render_collagen_analysis(result)
    elif page == "Quality and Reliability":
        _render_quality_reliability(result)
    elif page == "Whole-Slide Analysis":
        _render_wsi_analysis(result)
    elif page == "Molecular Analysis":
        _render_molecular_analysis(result)
    elif page == "Reports and Exports":
        _render_reports(result)
    elif page == "System Information":
        _render_system_information(result)


if __name__ == "__main__":
    main()
