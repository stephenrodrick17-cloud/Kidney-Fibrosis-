# 07 - Export Consistency Report

## Existing exporters

The V3 exporter continues to generate:

- JSON canonical payload.
- CSV structured measurement export.
- PDF report.
- Optional summary PNG.
- SQLite V3 database record.

The legacy exporter generates JSON, CSV, PDF, optional PNG, and an optional SQLite ledger.

## Rejected-data rule

Rejected results are exported with:

- Aggregate measurements set unavailable or withheld.
- Tile eligible-tissue, fibrosis, and collagen counts withheld.
- Reliability rejection reasons retained.
- Tissue/QC diagnostics retained where appropriate.
- Molecular and provenance records retained separately.

## Consistency

The dashboard display adapter uses the same safe payload semantics as the exporters. No UI-only percentages or physical areas are calculated.
