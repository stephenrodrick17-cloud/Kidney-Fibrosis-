# 01 - Existing UI Audit

## Existing UI

Before the upgrade, `src/application/streamlit_app.py` implemented a single 10-page Streamlit workbench. The pages covered case ingestion, QC/calibration, fibrosis/collagen, compartments, molecular upload, spatial transcriptomics, associations, reporting, annotations, and provenance.

## Existing orchestration

- Histology execution used `run_v3_integrated_analysis(...)`.
- The V3 orchestrator invoked `run_analysis_pipeline(...)` for histology.
- The UI stored `v3_result`, `v3_mol_dataset`, and `v3_paired_df` in Streamlit session state.
- `V3IntegratedResult` was the returned typed result and contained the canonical V3 payload plus optional histology, molecular, differential-expression, and spatial objects.
- `AnalysisPipelineResult` contained RGB previews, masks, probability/uncertainty maps, QC, measurements, and the canonical pipeline payload.

## Existing concerns

- The UI was functional but not organized as the requested professional ten-section research dashboard.
- It exposed only a PDF download from the reports page even though the backend supported JSON, CSV, PDF, PNG, and SQLite exports.
- Rejected WSI tile data could include fibrosis, eligible-tissue, and collagen counts in manifests and downstream storage.
- Component-level reliability values were sometimes included in PDF/CSV/JSON surfaces.
- Session and rerun behavior required stronger protection against duplicate runs and stale results.

## Upgrade decision

The existing application was retained as an entrypoint. The presentation implementation was moved to `src/application/streamlit_dashboard.py`, with `streamlit_app.py` kept as the launch wrapper.
