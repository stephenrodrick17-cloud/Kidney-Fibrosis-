# 09 - Final Dashboard User Guide

## Launch

From `D:\patent\RenalFibro_AI_v2`, run:

```powershell
python -m streamlit run src/application/streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501`.

## Upload

1. Open **New Sample Analysis**.
2. Upload a supported PNG, JPG/JPEG, TIFF, SVS, NDPI, MRXS, SCN, or BIF file.
3. Enter a pseudonymous case identifier and optional slide identifier.
4. Choose the stain and processing mode.
5. Optionally enter MPP X/Y or stage-micrometer calibration.
6. Review the summary and run analysis.

Do not enter patient names, medical record numbers, dates of birth, or other direct identifiers.

## Interpreting results

- `QUALIFIED`: quantitative output is presented as a research estimate; it remains clinically unvalidated.
- `REJECTED`: aggregate fibrosis/collagen measurements and corresponding tile counts are suppressed.
- Missing MPP: no physical-area conversion is shown.
- Molecular and histology workflows remain separate.

## Screenshots

Browser screenshots are stored in `DASHBOARD_UPGRADE_REPORT/screenshots/`.

## Stop the server

Use the Stop button in the running terminal session or stop the PowerShell shell session that started Streamlit.
