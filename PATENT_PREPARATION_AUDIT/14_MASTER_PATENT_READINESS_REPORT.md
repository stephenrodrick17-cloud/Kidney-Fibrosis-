# 14 — Master Patent Readiness Report

**Report purpose:** Evidence-based account of what RenalFibro-AI currently implements for subsequent discussion with an Indian registered patent agent.  
**Recommendation:** **CONDITIONAL GO for a narrowly scoped technical invention disclosure and prior-art search; NO-GO for broad performance, clinical or novelty assertions on current evidence.** This is a technical readiness opinion only, not legal advice or a patentability conclusion.

## Executive answers

### 1. What exactly is RenalFibro-AI?

RenalFibro-AI is a local research workbench for renal histopathology image analysis, with a separate measured molecular-data workflow. Its active V3 Streamlit UI delegates image processing to a V2 pipeline. It ingests images/WSIs, evaluates stain/quality/scale indicators, runs a frozen RENFAST U-Net when allowed, estimates collagen-associated stain area through a separate classical colour pipeline, computes available denominator-specific pixel fractions/physical areas and exports a research report. It is explicitly not a clinical diagnostic system (`streamlit_app.py:72`; `v3_orchestrator.py:159`; `pipeline.py:528`).

### 2. How does it work from input to output?

User image and optional metadata -> RGB/WSI ingestion and content hash -> MPP/pyramid handling -> deterministic tissue/stain/quality/scale/RGB screening -> frozen U-Net and/or separate stain estimator -> whole-image/eligible-tissue counts and optional physical conversion -> reliability decision -> JSON/CSV/PDF/PNG and optional SQLite. The workflow is documented in [03](03_COMPLETE_WORKING_AND_EXECUTION_FLOW.md).

### 3. What are its main computational components?

The main components are OpenSlide/Pillow/TIFF ingestion, physical calibration logic, heuristic QC/OOD, threshold-defined tissue masks, frozen 7,760,097-parameter four-level U-Net, optical-density/Lab/Otsu stain estimator, denominator/area engine, selective reliability gate, V3 molecular ingestion/association and report/database pipeline.

### 4. What is the strongest potential inventive feature?

The strongest system-level candidate to investigate is **selective reliability-controlled quantitative fibrosis measurement**: scale/stain/quality and denominator checks combined with segmentation outputs/optional disagreement indicators to qualify or reject quantitative results and preserve reason-coded provenance. It is a candidate only. Many ingredients are known; no prior-art comparison or demonstrated measurement-error reduction is available. The WSI streaming/scale-aware aggregation path is a second concrete engineering candidate.

### 5. Which parts are genuinely implemented?

* Frozen-checkpoint loading with SHA-256 verification; current baseline hash matches configuration.
* Image formats and WSI pyramid/tiled paths in code.
* User-selected stain gate, heuristic quality/OOD checks and physical MPP resolver.
* U-Net fibrosis prediction and mask reconstruction.
* Separate classical collagen-associated stain-area estimator for Masson's trichrome/Sirius Red.
* Whole-image and eligible-tissue denominators, MPP-dependent area conversion.
* `REJECTED` / `QUALIFIED` handling and aggregate measurement suppression on rejection.
* V3 measured RNA/Visium ingestion, normalization, QC, optional differential expression, spatial mapping and explicitly paired associations.
* JSON/CSV/PDF/PNG-panel output, local SQLite and a local execution hash chain.

Implementation does not imply scientific validation. Cortex/interstitium results are not available in the ordinary run, and image-to-gene prediction is disabled.

### 6. Which parts are not scientifically validated?

The U-Net lacks patient-independent evaluation and independently verified expert reference masks. Its training MPP is unknown. Reliability indicators are uncalibrated; no error/coverage benefit is shown. OOD thresholds, stain generalization, anatomical compartments, collagen-staining accuracy, clinical decision performance, and real multi-scanner WSI behavior are unvalidated. No clinical/diagnostic or Banff/IFTA validation exists.

### 7. What is the most important technical contribution worth investigating?

Investigate the exact conditional workflow that determines whether a physically quantified, denominator-defined fibrosis result should be emitted, while retaining diagnostic information and provenance when rejected. Compare it with selective-prediction, image-QC, metrology and digital pathology prior art. Test whether the workflow reduces measurement error at a defined coverage. Do not claim novelty simply because it integrates known modules.

### 8. What evidence is still needed before filing?

At minimum: resolve the conflicting RENFAST licensing/owner-permission record and rights for all model/data assets; original training image/MPP/preprocessing provenance; annotation identity/protocol/quality; verified patient/slide identifiers; independent expert labels; patient-disjoint evaluation; calibrated selective-measurement study; real WSI resource/accuracy study; complete output-withholding consistency; and an attorney-led prior-art search. Stage 3B's broader review found 0/15 examined dataset groups both rights-cleared and scientifically eligible for commercial/patent-supported clinical validation. Current 4.1 um/px inference config is not training MPP evidence.

### 9. What should be the next development step?

Follow the sequence in the prior Stage 5C reports: resolve rights and source provenance first, then obtain patient/slide/MPP/annotation records, then freeze a patient-disjoint evaluation protocol and sealed test. Benchmark the frozen baseline before model changes. Separately reproduce the current reliability gate with an error-versus-coverage design and fix the per-tile rejected-collagen-count gap. Do not train or claim improved accuracy until these gates clear.

### 10. What exact information should be provided to a patent agent?

Provide the 14-document set in this directory; current source revision and diagrams; exact step order/data structures and thresholds; checkpoint hash and training protocol with unknowns expressly marked; source and dataset licence documents; annotation and evaluation provenance; all public disclosures/filings/dates; inventor contribution history; intended technical effect and supporting controlled experiments; and the prior-art search categories in [12](12_PRIOR_ART_DIFFERENTIATION_FRAMEWORK.md). Ask the agent to assess jurisdiction-specific novelty, inventive step, sufficiency/enablement, claim scope, inventorship, ownership and data/model rights.

## Overall readiness matrix

| Dimension | Finding |
|---|---|
| Code-level implementation description | Sufficient for a narrow technical disclosure, with the limitations in this audit. |
| Model training reproducibility | Partial; weights/run settings exist, but MPP/source-slide/annotation provenance is missing. |
| Dataset and derivative rights | Unresolved blocker. |
| Patient-independent scientific evidence | Not available for RENFAST. |
| Reliability technical effect | Not demonstrated; ACCEPTED disabled. |
| WSI engineering | Streaming implementation and synthetic benchmark exist; real WSI evidence absent. |
| Clinical validation | None; do not make clinical claims. |
| Patent novelty/inventive step | Not determined; requires prior-art search and patent-agent assessment. |

## Final recommendation

**Conditional Go** to prepare a careful invention disclosure describing the implemented conditional measurement/reporting workflow, the frozen state of the model, and the known limitations, while a patent agent assesses prior art and rights. **No-Go** to claim a novel U-Net, validated clinical accuracy, calibrated reliability, error reduction, trained physical scale, absolute collagen mass, patient-independent generalization or image-to-gene prediction. The claims most worth investigating are a narrowly specified measurement-gating/withholding method and a scale-aware streaming WSI aggregation embodiment, contingent on improved technical evidence and prior-art differentiation.

## Source and evidence index

* Active execution: `RenalFibro_AI_v2/src/application/streamlit_app.py:72-159`; `v3_orchestrator.py:159-230`; `pipeline.py:113-519`, `:528-800`.
* Model: `fibrosis_segmentation/architectures.py:11-63`; `baseline_loader.py:46-200`; `config/model_config.yaml`.
* QC and calibration: `quality_control/qc_engine.py:84-262`; `ingestion/calibration.py:129-409`; `preprocessing/tiling.py:28-176`.
* Measures and collagen: `measurement/engine.py:143-685`; `preprocessing/stain_deconv.py:33-130`; `collagen_quantification/quantifier.py:77-221`.
* Reliability: `uncertainty/reliability.py:103-430`.
* Molecular and persistence: `molecular_integration/ingestion.py`; `preprocessing.py`; `association.py:126`; `data_model/database.py:54-300`, `:720-766`.
* Historical model/WSI evidence: `stage2A_audit/RENFAST_VALIDATION_REPORT.md`; `stage2A_audit/PHASEC_REPORT.md`; `RenalFibro_AI_v2/STAGE3B_DATA_PERMISSION_AUDIT.md`; `RenalFibro_AI_v2/STAGE3B_DATA_SCIENTIFIC_ELIGIBILITY.md`; `RenalFibro_AI_v2/STAGE3B_RENFAST_COUNT_RECONCILIATION.csv`; `RenalFibro_AI_v2/STAGE4A_FINAL_VERIFICATION.md`; `RenalFibro_AI_v2/STAGE5A_IMPLEMENTATION/STAGE5A_MEMORY_BENCHMARK.md`; `RenalFibro_AI_v2/STAGE5C_*`; `RenalFibro_AI_v2/V3F1_1_FINAL_SCIENTIFIC_ASSESSMENT.md`; `RenalFibro_AI_v2/V3F1_2_FINAL_CLOSEOUT.md`; `RenalFibro_AI_v2/V3F1_3_RELEASE_FREEZE_REPORT.md`.
* Repository limitations and 14 detailed reports are in this audit directory.

**Audit changes:** Created only the 14 requested Markdown files under `PATENT_PREPARATION_AUDIT/`. No existing patent document, project source, dataset, model, configuration, or test file was modified. No experiment or test run was performed for this documentation-only audit.

