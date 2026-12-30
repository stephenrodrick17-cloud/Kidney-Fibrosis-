# 05 - Test Results

## Focused regression suite

The following suite passed:

- Dashboard presentation/redaction tests.
- Rejected pipeline export test.
- V3 rejected-run provenance semantics.
- V3 JSON/CSV/PDF parity tests.
- Output consistency and MPP tests.

Result: **19 tests passed**.

## Streamlit startup

- Streamlit served successfully at `http://127.0.0.1:8501`.
- HTTP response: `200 OK`.
- App starts successfully and exposes all ten navigation sections.
- Pylance file syntax diagnostics: no syntax errors in the dashboard.
- Pylance diagnostics found no source errors in the presentation or redaction modules.
- Pylance type compatibility verified the changed `record_wsi_tiles` call signature.

## Synthetic browser run

A synthetic 256 × 256 PNG was uploaded through an automated browser session. The app remained responsive and produced a screenshot of the prepared result state. This synthetic run was used only for interface verification.
