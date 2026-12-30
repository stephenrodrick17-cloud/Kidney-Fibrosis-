# 02 — System Architecture

## Architecture summary

The current workbench is a local Streamlit interface around a V3 research orchestrator. V3 provides modality selection, report assembly, optional local SQLite persistence and measured-molecular-data handling. For histology, V3 delegates to the V2 pipeline, which orders ingestion/calibration, heuristic quality-control gating, segmentation, classical collagen-stain estimation, denominator measurements, reliability decision and report payload generation.

```mermaid
flowchart TD
    U[Streamlit V3 workbench] --> O[V3 orchestrator]
    O -->|histology| P[V2 analysis pipeline]
    O -->|measured RNA or Visium| M[Molecular ingestion and QC]
    O -->|explicit pair evidence| A[Histology-molecular association]
    P --> I[Image / WSI ingestion and SHA-256]
    I --> C[MPP and pyramid-level metadata]
    I --> Q[Stain, tissue, quality, scale and RGB screening]
    Q -->|refused| R[REJECTED; no measurement object]
    Q -->|eligible| T[Tissue / artefact masks]
    Q -->|Masson's trichrome| F[Frozen RENFAST U-Net]
    Q -->|Masson's or Sirius Red| K[OD + colour + Otsu collagen-area estimate]
    T --> D[Whole-image and eligible-tissue denominators]
    F --> D
    K --> D
    D --> L[Entropy and optional TTA / ensemble indicators]
    L --> G[QUALIFIED or REJECTED decision]
    G --> X[Diagnostic overlay, QC, reasons and provenance]
    G -->|not rejected| N[Dimensionless and/or calibrated area estimates]
    N --> J[V3 report payload]
    X --> J
    M --> J
    A --> J
    J --> E[JSON, CSV, PDF, PNG panel]
    J --> DB[Optional local SQLite records and execution hash chain]
```

## Component map

| Component | Input -> output | Current connection | Evidence boundary |
|---|---|---|---|
| UI (`application/streamlit_app.py:72`) | User-provided image, metadata or molecular file -> run/report | Active | Local workbench; not a deployed service/API. |
| Orchestrator (`application/v3_orchestrator.py:159`) | Optional histology + optional measured molecular data -> canonical 8-section report | Active | Pairing requires explicit identifiers/provenance; does not establish biological validity. |
| Ingestion (`ingestion/loader.py:197`) | Standard image or path-based WSI -> RGB preview/tile metadata, source hash, MPP provenance | Active | OpenSlide and TIFF branches exist; real vendor-wide behavior not demonstrated. |
| QC (`quality_control/qc_engine.py:262`) | Image-level features, stain selected by user, MPP and saved RGB reference stats -> flags/mode | Active | Hand-coded thresholds and simple z-scores; not a learned quality model or calibrated risk estimate. |
| U-Net (`fibrosis_segmentation/baseline_loader.py:46`) | RGB tile -> probability map -> thresholded binary mask | Active | Frozen checkpoint; training physical scale unknown. |
| Collagen estimator (`collagen_quantification/quantifier.py:77`) | RGB plus declared stain -> stain-associated positive-pixel mask/intensity | Active for supported stains | Separate from U-Net; not biochemical collagen quantitation. |
| Measurement (`measurement/engine.py:336`, `:553`) | Masks, eligible tissue, labels, MPP -> pixel fractions and optional physical area | Active | Cortex/interstitium unavailable without reference labels or a verified checkpoint. |
| Reliability (`uncertainty/reliability.py:196`) | QC, prediction, optional uncertainty maps, denominator and disagreement -> tier/decision/reasons | Active | ACCEPTED is not emitted; no calibrated uncertainty/error model. |
| Molecular pipeline (`molecular_integration/ingestion.py`, `preprocessing.py`) | Measured matrices -> mapped/normalized/QC data, optional DE and spatial summaries | Active when uploaded | Not prediction from image pixels. |
| Persistence/report (`data_model/database.py`, `reporting/v3_integrated_report.py`) | Report payload -> local relational records and synchronized exports | Active on export/persistence path | Local hash chain is not signed or externally immutable. |

## Current, optional and disconnected behavior

* The active UI runs `run_v3_integrated_analysis` (`streamlit_app.py:149`), which calls the histology pipeline. The UI does not expose `run_tta` or `run_ensemble`; the pipeline defaults both to `False` (`pipeline.py:539-540`) and the orchestrator does not pass them.
* The current UI does not train models. The dataset registry and `FibrosisTrainer` are separate functions; the V3 UI's model page lists registry/database status.
* Anatomical annotation, rasterization and validation modules exist, but the normal analysis path does not create pathology labels. No trained validated compartment checkpoint is present in the current model-file inventory.
* `normalize_reinhard` is implemented but not applied in baseline inference.
* Image-to-gene prediction has an explicit blocked stub (`molecular_integration/multimodal_disabled.py:44`).
* `build_pilot_dashboard([])` is called with an empty list in the UI annotation page; it should not be described as a completed pathologist adjudication workflow.

## Architectural conclusion

The implemented system is a layered research measurement application surrounding a conventional frozen U-Net, not a novel U-Net architecture. The potentially distinctive system-level sequence to examine against prior art is the coupling of eligibility and scale checks, denominator-specific measurement, uncertainty/consistency indicators, decision-based quantitative withholding, and traceable reporting. The repository does not establish that this combination is novel or that it reduces measurement error.

