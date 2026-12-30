# 10 — Potential Inventive Features for Prior-Art Investigation

**No legal novelty or inventive-step conclusion is made in this report.** These are implementation-supported candidate subjects for a patent agent's prior-art and claim-scope analysis, not conclusions that any feature is new or patentable.

## Candidate 1 — Selective reliability-controlled quantitative measurement

**Current sequence:** user-selected stain and image eligibility -> scale/QC/OOD checks -> frozen segmentation and optional classical stain mask -> denominator integrity and disagreement/uncertainty indicators -> QUALIFIED or REJECTED decision -> withhold aggregate measurements when rejected -> retain reason-coded diagnostics/provenance in a report.

**Code evidence:** `quality_control/qc_engine.py:84-262`; `pipeline.py:528-800`; `uncertainty/reliability.py:196-430`; V2/V3 report exports.

**Potential claim unit:** A computer-implemented method/system that uses explicit image/scale eligibility and denominator-validity checks to control whether a quantitative image-derived fibrosis result is emitted, while preserving a reason-coded diagnostic record. This needs a precise, disclosed decision rule and comparison against prior art.

**Limits:** Most underlying components (QC, OOD, segmentation uncertainty, denominator checks, selective prediction, output suppression) are known technical categories. No evidence shows that this particular combination reduces measurement error, improves a technical resource outcome, or outperforms alternatives. The WSI tile-manifest retention gap also means complete suppression of all rejected quantitative values is not yet true.

## Candidate 2 — Scale-aware WSI processing with streaming denominator aggregation

**Current sequence:** select pyramid level using MPP/downsample; carry anisotropic tile MPP and coordinates; stream QC then tile inference; count positive/eligible pixels; convert totals using the selected level's physical pixel area; omit full-resolution canvases above a pixel budget.

**Code evidence:** `ingestion/loader.py:413-550`; `preprocessing/tiling.py:28-176`; `pipeline.py:113-519`; `measurement/engine.py:553-685`.

**Potential claim unit:** A method/data-flow preserving exact physical scale and denominator counts across a streaming tiled WSI while bounding tile image memory. Consider separating this from generic WSI tiling/pyramid calibration prior art.

**Limits:** The core techniques are conventional categories and require specific novelty comparison. The memory evidence is synthetic; manifest memory grows with tile count; large real WSI performance and boundary accuracy are not demonstrated.

## Candidate 3 — Independent AI and chromophore estimators with disagreement-triggered review

The U-Net and optical-density/Lab/Otsu pipelines produce independent masks; overlap and percentage-point disagreement are carried as a warning/reliability input (`measurement/engine.py:282-334`). This may be a system embodiment if an exact technical interaction and useful effect is demonstrated.

**Limits:** Two estimators and disagreement metrics are not inherently novel. The classical estimator is not a reference standard; no evidence validates the 15 pp threshold as an error discriminator.

## Candidate 4 — Provenance-rich, status-separated reports

Payloads preserve calculation/validation/reliability statuses, input and model hashes, MPP provenance and reasons. V3 has a local SHA-256 execution chain (`database.py:720-766`).

**Limits:** Reports, local ledgers, file hashes and hash chains are commonly used engineering practices. The chain is not externally signed/immutable; only a limited config subset is included; OOD-statistics expected hash is not enforced by QC.

## Features not identified as standalone inventive contribution

* Four-level U-Net, convolution/skip-connection architecture, sigmoid/threshold segmentation.
* TTA flips/rotation, ensemble standard deviation, entropy formula.
* Otsu thresholding, Lab conversion, Ruifrok-Johnston OD transform, RGB tissue thresholding.
* MPP header extraction or pixel-to-area conversion by itself.
* Generic JSON/CSV/PDF export or SQLite persistence.
* Generic gene-expression correlation, RNA normalization or differential-expression procedures.

These may be disclosed as embodiments or components, but need precise prior-art differentiation and may not support broad claims by themselves.

## Technical effects that would need experiments

1. Lower absolute fibrosis-percentage error at matched measurement coverage after selective rejection.
2. Better calibration or error discrimination from individual reliability indicators than from QC alone.
3. Correct scale invariance across anisotropic pyramid levels and resizing, measured against physical standards.
4. Bounded memory and acceptable speed on representative real WSIs, including tile-boundary behavior.
5. Reduced false fibrosis contribution after validated anatomical denominator masking.
6. Reproducible, auditably withheld values across JSON/CSV/PDF/database and every tile-level output.

None of these effects is established clinically; some have only synthetic arithmetic or software-path evidence.

