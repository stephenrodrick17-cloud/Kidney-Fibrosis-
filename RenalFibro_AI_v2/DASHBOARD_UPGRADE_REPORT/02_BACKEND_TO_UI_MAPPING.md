# 02 - Backend-to-UI Mapping

| UI area | Existing backend object or function | Display behavior |
|---|---|---|
| Overview | `V3IntegratedResult`, `section_7_reliability_and_provenance`, `section_1_case_and_image_metadata` | Session-only status and latest actual backend values |
| New Sample Analysis | `SampleMetadata`, `run_v3_integrated_analysis`, `run_analysis_pipeline` | Creates existing metadata and invokes the existing orchestrator |
| Image Visualization | `AnalysisPipelineResult.rgb_preview`, masks, probability map, uncertainty heatmap | Renders existing arrays only |
| Fibrosis Quantification | `section_2_fibrosis_quantification.denominators` and typed presentation adapter | Displays backend pixel counts and percentages; does not recalculate |
| Collagen Analysis | `section_3_collagen_staining`, `histology_result.collagen_mask` | Separately labels classical staining estimate |
| Quality and Reliability | `QualityControlReport` and reliability `components` | Displays backend QC and component values |
| WSI | `resolution_metadata.tile_manifest`, `ingestion` | Displays recorded tiles and geometry |
| Molecular | `MolecularDataset`, V3 molecular sections | Existing molecular ingestion and analysis outputs |
| Reports | `export_v3_integrated_report` | Downloads existing JSON, CSV, PDF, PNG and SQLite outputs |
| System Information | model config, checkpoint loader, package versions, `RenalFibroV3Database` | Reads installation/configuration and verifies checkpoint |

## Presentation adapter

`src/application/dashboard_presentation.py` converts `V3IntegratedResult` and denominator/tile dictionaries into presentation dataclasses. It does not calculate scientific measurements.
