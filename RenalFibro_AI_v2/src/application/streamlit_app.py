"""10-Page Local Streamlit Workbench for RenalFibro-AI v3 (Research-Use Only).

Upgrades the v2 6-page workbench while preserving full modality independence:
- Histology-only runs do not require RNA-seq.
- Molecular-only runs do not require a biopsy image.
- Missing compartment models never block physical fibrosis measurements.
- Missing physical calibration never fabricates mm² values.
- Explicit four-state capability badges are shown throughout.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

SRC_ROOT = Path(__file__).resolve().parents[1]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from application.v3_orchestrator import V3IntegratedResult, run_v3_integrated_analysis  # noqa: E402
from data_model.database import RenalFibroV3Database  # noqa: E402
from dataset_registry import DatasetRegistry  # noqa: E402
from ingestion.calibration import StageMicrometerCalibration  # noqa: E402
from ingestion.loader import SampleMetadata  # noqa: E402
from molecular_integration.ingestion import (  # noqa: E402
    ExpressionScale,
    MolecularDataset,
    load_anndata_h5ad,
    load_bulk_expression_table,
    load_visium_h5,
)
from molecular_integration.multimodal_disabled import get_multimodal_prediction_status  # noqa: E402
from molecular_integration.spatial import SPATIAL_MULTICELLULAR_DISCLAIMER  # noqa: E402
from provenance import RESEARCH_DISCLAIMER, FeatureReadinessState, ValidationMode  # noqa: E402
from reporting.pilot_dashboard import build_pilot_dashboard  # noqa: E402
from reporting.v3_integrated_report import export_v3_integrated_report  # noqa: E402
from reporting.visuals import render_mask_overlay, render_uncertainty_overlay  # noqa: E402

OUTPUT_BASE = Path(__file__).resolve().parents[2] / "outputs"
V3_DB_PATH = OUTPUT_BASE / "renalfibro_v3.db"

PAGES = [
    "1. Case & Image Ingestion",
    "2. Image Quality & Calibration",
    "3. Fibrosis & Collagen Quantification",
    "4. Renal Compartment Analysis",
    "5. Molecular Data Upload & QC",
    "6. Spatial Transcriptomics Viewer",
    "7. Histology–Molecular Association",
    "8. Integrated Report",
    "9. Annotation & Validation Dashboard",
    "10. Model & Provenance Management",
]


def _render_readiness_badge(label: str, state: FeatureReadinessState) -> None:
    if state == FeatureReadinessState.IMPLEMENTED_AND_TESTED:
        st.success(f"**{label}** — `{state.value}`")
    elif state == FeatureReadinessState.IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED:
        st.warning(f"**{label}** — `{state.value}`")
    elif state == FeatureReadinessState.UNAVAILABLE:
        st.info(f"**{label}** — `{state.value}`")
    else:
        st.error(f"**{label}** — `{state.value}`")


def main() -> None:
    st.set_page_config(page_title="RenalFibro-AI v3 (Research Workbench)", layout="wide")
    st.error(f"RESEARCH USE ONLY — {RESEARCH_DISCLAIMER}")
    st.title("RenalFibro-AI v3 — Integrated Renal Fibrosis, Compartment & Molecular Research Platform")

    page = st.sidebar.radio("Navigation (10 Pages)", PAGES)
    v3_res: V3IntegratedResult | None = st.session_state.get("v3_result")
    mol_ds: MolecularDataset | None = st.session_state.get("v3_mol_dataset")
    paired_df: pd.DataFrame | None = st.session_state.get("v3_paired_df")

    if v3_res is not None:
        st.sidebar.markdown(f"**Active Case:** `{v3_res.case_id}`")
        st.sidebar.markdown(f"**Mode:** `{v3_res.execution_mode.value}`")
        st.sidebar.markdown(f"**Report ID:** `{v3_res.report_id}`")

    # -------------------------------------------------------------------------
    # PAGE 1 — CASE & IMAGE INGESTION
    # -------------------------------------------------------------------------
    if page == PAGES[0]:
        st.header("1. Case & Histopathology Image Ingestion (Modality-Independent)")
        st.caption("Use pseudonymous Case/Slide IDs only (never enter patient names, MRNs, or DOBs).")
        with st.form("v3_hist_form"):
            c1, c2, c3 = st.columns(3)
            case_id = c1.text_input("Pseudonymous Case ID", value="CASE_001")
            study_id = c2.text_input("Study ID", value="RENALFIBRO_V3_RESEARCH")
            slide_id = c3.text_input("Slide ID (optional)", value="")

            img_file = st.file_uploader(
                "Histopathology Image / WSI (.png, .jpg, .tif, .tiff, .svs, .ndpi, .mrxs, .scn, .bif)",
                type=["png", "jpg", "jpeg", "tif", "tiff", "svs", "ndpi", "mrxs", "scn", "bif"],
            )
            c4, c5, c6 = st.columns(3)
            stain_type = c4.selectbox(
                "Stain Type (explicitly selected; never guessed silently)",
                ["unknown", "massons_trichrome", "sirius_red", "pas", "he", "toluidine_blue", "if_fluorescence"],
            )
            wsi_mode = c5.selectbox("WSI Processing Mode", ["preview", "tiled"])
            allow_scratch = c6.checkbox("Permit SCRATCH_VISUALIZATION (uncalibrated pixel fractions only)", value=False)

            c7, c8, c9 = st.columns(3)
            mpp_x_str = c7.text_input("Explicit User MPP X (um/px, optional)", value="")
            mpp_y_str = c8.text_input("Explicit User MPP Y (um/px, optional)", value="")
            allow_rescale = c9.checkbox("Allow Single-Pass WSI Level Rescaling (to 4.1 um/px)", value=False)

            with st.expander("Optional Stage-Micrometer External Calibration"):
                sm_col1, sm_col2, sm_col3 = st.columns(3)
                sm_id = sm_col1.text_input("Calibration ID", value="")
                sm_dist = sm_col2.text_input("Known Micrometer Distance X (um)", value="")
                sm_px = sm_col3.text_input("Measured Pixels X (comma-separated)", value="")

            pairing_note = st.text_input("Explicit Histology–Molecular Pairing Provenance (if pairing with uploaded molecular data)", value="")
            submitted = st.form_submit_button("Run RenalFibro-AI v3 Analysis")

        if submitted:
            if img_file is None and mol_ds is None:
                st.warning("Upload a histopathology image here OR upload a molecular dataset on Page 5 first.")
            else:
                sm_obj = None
                if sm_id.strip() and sm_dist.strip() and sm_px.strip():
                    px_vals = tuple(float(v.strip()) for v in sm_px.split(",") if v.strip())
                    sm_obj = StageMicrometerCalibration(
                        calibration_id=sm_id.strip(),
                        known_distance_x_um=float(sm_dist),
                        measured_pixels_x=px_vals,
                    )
                meta = SampleMetadata(
                    specimen_id=slide_id.strip() or case_id.strip(),
                    stain_type=stain_type,
                    user_mpp_x=float(mpp_x_str) if mpp_x_str.strip() else None,
                    user_mpp_y=float(mpp_y_str) if mpp_y_str.strip() else None,
                    stage_micrometer=sm_obj,
                )
                with tempfile.TemporaryDirectory() as tmpdir:
                    img_path = None
                    if img_file is not None:
                        img_path = Path(tmpdir) / img_file.name
                        img_path.write_bytes(img_file.read())
                    res = run_v3_integrated_analysis(
                        case_id=case_id.strip() or "CASE_UNSPECIFIED",
                        study_id=study_id.strip() or "RENALFIBRO_V3_RESEARCH",
                        image_source=img_path,
                        sample_metadata=meta,
                        source_name=img_file.name if img_file is not None else None,
                        slide_id=slide_id.strip() or None,
                        allow_scratch_mode=allow_scratch,
                        allow_wsi_level_rescaling=allow_rescale,
                        wsi_processing_mode=wsi_mode,
                        molecular_dataset=mol_ds,
                        molecular_case_id=case_id.strip() if pairing_note.strip() else None,
                        pairing_provenance=pairing_note.strip() or None,
                        paired_cohort_df=paired_df,
                        db_path=V3_DB_PATH,
                    )
                st.session_state["v3_result"] = res
                st.success(f"Completed v3 run `{res.report_id}` in mode `{res.execution_mode.value}`.")

    # -------------------------------------------------------------------------
    # PAGE 2 — IMAGE QUALITY & CALIBRATION
    # -------------------------------------------------------------------------
    elif page == PAGES[1]:
        st.header("2. Image Quality Control & Physical Optical Calibration")
        _render_readiness_badge("Physical Calibration Engine (OME-XML / TIFF / Stage Micrometer)", FeatureReadinessState.IMPLEMENTED_AND_TESTED)
        _render_readiness_badge("Multi-Scanner Commercial Slide Metrology (NDPI/MRXS/SCN/BIF)", FeatureReadinessState.BLOCKED)
        if v3_res is None or v3_res.histology_result is None:
            st.info("No histology image analyzed yet (Histology modality UNAVAILABLE).")
        else:
            hr = v3_res.histology_result
            qc = hr.qc
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("QC Score", f"{qc.image_quality_score:.1f} / 100")
            m2.metric("Validation Mode", qc.processing_eligibility.value)
            m3.metric("Calibration Status", qc.calibration_status)
            m4.metric("RGB OOD Status", qc.rgb_ood_status)
            st.subheader("Calibration & Resolution Provenance")
            st.json(v3_res.payload["section_1_case_and_image_metadata"])
            st.subheader("Full 15-Check QC Report")
            st.json(qc.to_dict())

    # -------------------------------------------------------------------------
    # PAGE 3 — FIBROSIS & COLLAGEN QUANTIFICATION
    # -------------------------------------------------------------------------
    elif page == PAGES[2]:
        st.header("3. Physical Fibrosis & Collagen-Associated Staining Quantification")
        _render_readiness_badge("Physical Area Calculation (px -> um² -> mm²)", FeatureReadinessState.IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED)
        if v3_res is None or v3_res.histology_result is None:
            st.info("Histology modality is UNAVAILABLE for the active session.")
        else:
            hr = v3_res.histology_result
            if hr.mode == ValidationMode.SCRATCH_VISUALIZATION:
                st.warning("SCRATCH_VISUALIZATION: Uncalibrated pixel fractions only; physical mm²/µm² are strictly UNAVAILABLE.")
            c1, c2 = st.columns(2)
            with c1:
                st.image(
                    render_mask_overlay(hr.rgb_preview, hr.fibrosis_mask, color=(220, 40, 40), mode=hr.mode, title="AI Fibrosis U-Net (Estimate)"),
                    use_container_width=True,
                )
            with c2:
                st.image(
                    render_mask_overlay(hr.rgb_preview, hr.collagen_mask, color=(20, 120, 230), mode=hr.mode, title="Collagen Staining (Classical OD)"),
                    use_container_width=True,
                )
            st.image(render_uncertainty_overlay(hr.rgb_preview, hr.uncertainty_heatmap, mode=hr.mode), width=620)
            st.subheader("Multi-Denominator Measurement Table (Strict Separation)")
            s2 = v3_res.payload["section_2_fibrosis_quantification"]
            if s2.get("available") and s2.get("denominators"):
                rows = []
                for dname, d in s2["denominators"].items():
                    rows.append(
                        {
                            "Denominator": dname,
                            "Available": d["available"],
                            "Denom Area (mm²)": d.get("denominator_area_mm2"),
                            "Fibrosis Area (µm²)": d.get("fibrosis_area_um2"),
                            "Fibrosis Area (mm²)": d.get("fibrosis_area_mm2"),
                            "Fibrosis %": d["fibrosis_area_percent"]["value"],
                            "Fibrosis Provenance": d["fibrosis_area_percent"]["provenance"],
                            "Collagen Stain %": d["collagen_area_percent"]["value"],
                            "Collagen Provenance": d["collagen_area_percent"]["provenance"],
                        }
                    )
                st.dataframe(pd.DataFrame(rows), use_container_width=True)
            else:
                st.warning("Quantitative measurements unavailable or refused for this image.")

    # -------------------------------------------------------------------------
    # PAGE 4 — RENAL COMPARTMENT ANALYSIS
    # -------------------------------------------------------------------------
    elif page == PAGES[3]:
        st.header("4. Renal Anatomical Compartment Analysis")
        _render_readiness_badge("Hierarchical Annotation Schema & Multi-Class Trainer", FeatureReadinessState.IMPLEMENTED_AND_TESTED)
        _render_readiness_badge("Trained Multi-Class Renal Compartment Model (Stage V3-F)", FeatureReadinessState.UNAVAILABLE)
        if v3_res is None:
            st.info("No active run. Compartment segmentation remains UNAVAILABLE without reference annotations or validated Stage V3-F weights.")
        else:
            s4 = v3_res.payload["section_4_renal_compartment_analysis"]
            st.info(f"Compartment Status: `{s4.get('status')}` — {s4.get('reason')}")
            st.json(s4)

    # -------------------------------------------------------------------------
    # PAGE 5 — MOLECULAR DATA UPLOAD & QC
    # -------------------------------------------------------------------------
    elif page == PAGES[4]:
        st.header("5. Measured Molecular Data Upload, Mapping, Normalization & QC")
        _render_readiness_badge("Bulk RNA-seq & Spatial Visium Bioinformatics Pipeline", FeatureReadinessState.IMPLEMENTED_AND_TESTED)
        with st.form("v3_mol_form"):
            mol_file = st.file_uploader("Measured Molecular File (.csv, .tsv, .h5ad, .h5)", type=["csv", "tsv", "txt", "h5ad", "h5"])
            pos_file = st.file_uploader("Optional Visium Spatial Positions CSV (tissue_positions.csv)", type=["csv"])
            c1, c2, c3 = st.columns(3)
            mol_case_id = c1.text_input("Molecular Case ID (pseudonymous)", value="CASE_001")
            scale_str = c2.selectbox("Expression Scale (strictly preserved)", [e.value for e in ExpressionScale])
            orientation = c3.selectbox("CSV/TSV Orientation", ["genes_as_rows", "samples_as_rows"])
            run_mol_only = st.form_submit_button("Ingest & Run Molecular Profiling")

        if run_mol_only and mol_file is not None:
            with tempfile.TemporaryDirectory() as tmpdir:
                mp = Path(tmpdir) / mol_file.name
                mp.write_bytes(mol_file.read())
                pp = None
                if pos_file is not None:
                    pp = Path(tmpdir) / pos_file.name
                    pp.write_bytes(pos_file.read())
                ext = mp.suffix.lower()
                if ext == ".h5ad":
                    ds = load_anndata_h5ad(mp, scale=scale_str)
                elif ext == ".h5":
                    ds = load_visium_h5(mp, spatial_positions_path=pp)
                else:
                    ds = load_bulk_expression_table(mp, scale=scale_str, orientation=orientation)
                st.session_state["v3_mol_dataset"] = ds
                res = run_v3_integrated_analysis(
                    case_id=mol_case_id.strip() or "CASE_MOL_ONLY",
                    molecular_dataset=ds,
                    molecular_case_id=mol_case_id.strip() or "CASE_MOL_ONLY",
                    db_path=V3_DB_PATH,
                )
                st.session_state["v3_result"] = res
                st.success(f"Molecular profiling completed (`{res.report_id}`, `{ds.n_observations}` obs × `{ds.n_genes}` genes).")

        if v3_res is not None and v3_res.payload["section_5_molecular_profile"].get("available"):
            s5 = v3_res.payload["section_5_molecular_profile"]
            st.subheader("Molecular QC & Gene Mapping Summary")
            st.json({"qc": s5["molecular_qc"], "gene_mapping": s5["gene_mapping"]})
            st.subheader("Configurable 8-Gene Candidate Fibrosis Panel (Measured Data Only)")
            st.caption(s5.get("candidate_panel_disclaimer", ""))
            st.dataframe(pd.DataFrame(s5["candidate_gene_profile"]), use_container_width=True)

    # -------------------------------------------------------------------------
    # PAGE 6 — SPATIAL TRANSCRIPTOMICS VIEWER
    # -------------------------------------------------------------------------
    elif page == PAGES[5]:
        st.header("6. Spatial Transcriptomics Viewer")
        st.warning(SPATIAL_MULTICELLULAR_DISCLAIMER)
        if v3_res is None or v3_res.annotated_spots is None or v3_res.annotated_spots.empty:
            st.info("No spatial transcriptomics coordinates loaded. Upload a Visium `.h5` + `tissue_positions.csv` or spatial `.h5ad` on Page 5.")
        else:
            spots = v3_res.annotated_spots
            fig = px.scatter(
                spots,
                x="x_coord",
                y="y_coord",
                color="anatomical_region",
                hover_data=["barcode", "in_tissue"],
                title="Spatial Transcriptomics Spots (Multi-Cellular Capture Regions)",
            )
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(fig, use_container_width=True)
            st.json(v3_res.payload["section_5_molecular_profile"]["spatial_transcriptomics"])

    # -------------------------------------------------------------------------
    # PAGE 7 — HISTOLOGY–MOLECULAR ASSOCIATION
    # -------------------------------------------------------------------------
    elif page == PAGES[6]:
        st.header("7. Histology–Molecular Statistical Association")
        _render_readiness_badge("Patient-Level & Spatial-Block Association Engine", FeatureReadinessState.IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED)
        mm_status = get_multimodal_prediction_status()
        _render_readiness_badge("Image-to-Gene Prediction (Stage V3-G)", FeatureReadinessState.BLOCKED)
        st.caption(mm_status["reason"])

        pair_csv = st.file_uploader("Upload Paired Cohort CSV (requires explicit `patient_id`, histology metric & measured genes)", type=["csv"])
        if pair_csv is not None:
            pdf_in = pd.read_csv(pair_csv)
            st.session_state["v3_paired_df"] = pdf_in
            res = run_v3_integrated_analysis(
                case_id="COHORT_PAIRED",
                paired_cohort_df=pdf_in,
                db_path=V3_DB_PATH,
            )
            st.session_state["v3_result"] = res

        if v3_res is not None and v3_res.payload["section_6_histology_molecular_associations"].get("available"):
            s6 = v3_res.payload["section_6_histology_molecular_associations"]
            st.dataframe(pd.DataFrame(s6["rows"]), use_container_width=True)
            st.caption(s6.get("limitations", ""))
        else:
            st.info("No verified paired histology–molecular association results available.")

    # -------------------------------------------------------------------------
    # PAGE 8 — INTEGRATED 8-SECTION REPORT
    # -------------------------------------------------------------------------
    elif page == PAGES[7]:
        st.header("8. Integrated 8-Section Research Report & Synchronized Exports")
        if v3_res is None:
            st.info("Run an analysis on Page 1, 5, or 7 to generate an integrated report.")
        else:
            st.dataframe(pd.DataFrame(v3_res.payload["section_8_scientific_limitations"]["capability_readiness"]), use_container_width=True)
            if st.button("Export Synchronized PDF, JSON, CSV & SQLite Record"):
                out_dir = OUTPUT_BASE / f"v3_{v3_res.report_id}"
                paths = export_v3_integrated_report(v3_res, output_dir=out_dir, db_path=V3_DB_PATH)
                st.success(f"Exported synchronized v3 report bundle to `{out_dir}`")
                st.json(paths)
                st.download_button(
                    "Download Integrated PDF Report",
                    data=Path(paths["pdf"]).read_bytes(),
                    file_name=f"RenalFibro_v3_{v3_res.report_id}.pdf",
                )
            with st.expander("Inspect Canonical 8-Section JSON Payload"):
                st.json(v3_res.payload)

    # -------------------------------------------------------------------------
    # PAGE 9 — ANNOTATION & VALIDATION DASHBOARD
    # -------------------------------------------------------------------------
    elif page == PAGES[8]:
        st.header("9. Blinded Multi-Pathologist Annotation & Validation Dashboard")
        _render_readiness_badge("Blinded Double-Annotation & Adjudication Infrastructure", FeatureReadinessState.IMPLEMENTED_AND_TESTED)
        _render_readiness_badge("Real Multi-Pathologist Consensus Cohort (Stage V3-E Gate)", FeatureReadinessState.BLOCKED)
        dash = build_pilot_dashboard([], study_id="RENALFIBRO_V3_PILOT")
        st.markdown(dash.render_markdown())

    # -------------------------------------------------------------------------
    # PAGE 10 — MODEL & PROVENANCE MANAGEMENT
    # -------------------------------------------------------------------------
    elif page == PAGES[9]:
        st.header("10. Model Registry, Dataset Governance & Unified V3 SQLite Provenance")
        reg = DatasetRegistry()
        st.subheader("Dataset Registry & Training Eligibility Gates")
        st.dataframe(pd.DataFrame([vars(r) for r in reg.list_all()]), use_container_width=True)

        st.subheader("Unified V3 Relational SQLite Database (15 Tables)")
        db = RenalFibroV3Database(V3_DB_PATH)
        ok_chain, n_exec = db.verify_provenance_chain()
        c1, c2, c3 = st.columns(3)
        c1.metric("SQLite Tables Initialized", len(db.list_tables()))
        c2.metric("Execution Provenance Rows", n_exec)
        c3.metric("Local Hash Chain Integrity", "VALID" if ok_chain else "BROKEN")
        st.caption("Local SQLite hash chains provide local tamper evidence only, not external cryptographic immutability.")


if __name__ == "__main__":
    main()
