# 04 - Implementation Changelog

## Added

- Professional light research-workbench styling.
- Persistent sidebar with ten named sections.
- Typed backend-to-presentation adapter.
- Rejected/non-qualified export and display redaction.
- Defensive tile and SQLite redaction.
- Download buttons for JSON, CSV, PDF, and summary PNG.
- Checkpoint integrity display and local SQLite verification.
- Synthetic dashboard screenshot capture workflow.
- Focused presentation/redaction tests.

## Modified

- `src/application/streamlit_app.py` became a thin entrypoint.
- `src/application/pipeline.py` redacts rejected outputs and tile counts.
- `src/reporting/exporter.py` applies v2 payload redaction before JSON/CSV/PDF/SQLite export.
- `src/reporting/v3_integrated_report.py` applies V3 redaction before JSON/CSV/PDF/SQLite export.
- `src/data_model/database.py` accepts a measurement decision when recording WSI tiles and suppresses rejected counts.
- `src/application/v3_orchestrator.py` passes measurement decision into WSI database persistence.
- Existing test suites received additional rejection assertions.

## Preserved

- U-Net architecture and checkpoint.
- `run_v3_integrated_analysis` and `run_analysis_pipeline`.
- Existing scientific calculations and thresholds.
- Molecular workflow, compartment workflow, SQLite, JSON, CSV, PDF, and PNG infrastructure.
- QUALIFIED and REJECTED semantics.
