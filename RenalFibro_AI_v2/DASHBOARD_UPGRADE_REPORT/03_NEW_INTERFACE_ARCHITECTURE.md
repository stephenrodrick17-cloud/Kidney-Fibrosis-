# 03 - New Interface Architecture

## Files

- `src/application/streamlit_app.py`: Streamlit entrypoint.
- `src/application/streamlit_dashboard.py`: professional navigation and page rendering.
- `src/application/dashboard_presentation.py`: typed presentation adapter.
- `src/reporting/safety.py`: rejected/non-qualified payload redaction.

## Navigation

1. Overview
2. New Sample Analysis
3. Image Visualization
4. Fibrosis Quantification
5. Collagen Analysis
6. Quality and Reliability
7. Whole-Slide Analysis
8. Molecular Analysis
9. Reports and Exports
10. System Information

## Session behavior

- Analysis result: `st.session_state["v3_result"]`
- Molecular dataset: `st.session_state["v3_mol_dataset"]`
- Paired cohort: `st.session_state["v3_paired_df"]`
- Session history: `st.session_state["v3_analysis_history"]`
- Duplicate protection: identical histology input/settings are fingerprinted and reuse the current in-session result unless force-rerun is selected.

## Safety boundaries

The dashboard never creates an ACCEPTED state. Only backend `QUALIFIED` data is presented as releasable. Rejected and unavailable decisions suppress aggregate and tile measurements.
