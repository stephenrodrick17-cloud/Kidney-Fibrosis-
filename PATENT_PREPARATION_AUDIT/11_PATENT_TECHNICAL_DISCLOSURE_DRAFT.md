# 11 — Patent-Oriented Technical Disclosure Draft

**Purpose:** Technical disclosure scaffold for review by an Indian registered patent agent. This is not a patent application, claim set, legal opinion, or novelty determination.

## A. Technically accurate title options

1. **Selective Reliability-Controlled Quantification of Fibrosis in Renal Histopathology Images**
2. **Scale-Aware Processing and Measurement Gating for Renal Biopsy Images**
3. **A Computer-Implemented Method for Reliability-Qualified Fibrosis Area Estimation**
4. **Streaming Whole-Slide Image Analysis with Denominator-Integrity Controls**
5. **Provenance-Aware Quantitative Analysis of Stain-Defined Renal Tissue Regions**

Option 1 is the closest description of the current most relevant system workflow, but it does not assert novelty.

## B. Technical field

Computer-implemented digital pathology and quantitative image analysis, including renal biopsy image/whole-slide ingestion, scale-aware image processing, segmentation-derived area measurement, quality/eligibility control and provenance-aware research reporting.

## C. Background and technical problem

Renal biopsy fibrosis assessment may involve visual pathology review and/or image-derived area estimates. In a digital workflow, masks and percentages can depend on stain, tissue/background separation, image quality, physical pixel spacing, pyramid level, denominator construction and the segmentation output. If those conditions are omitted or conflated, a numeric image-derived percentage or area may be presented without communicating the limitation or measurement basis.

The technical problem the implemented system addresses is narrower: how to organize an image-processing pipeline so that a research fibrosis estimate is coupled to image/stain/scale checks, denominator-specific pixel accounting, optional prediction-stability information and a decision that can withhold aggregate quantitative values while retaining diagnostic reasons and provenance.

This is not a statement that all existing systems lack these controls. A patent agent should define the relevant prior-art problem from verified searches.

## D. Implemented system summary

The current system accepts an RGB image or path-based WSI, records input metadata/hash and attempts to resolve X/Y physical spacing from file headers or explicit calibration. It applies deterministic image/stain/scale checks; generates a binary fibrosis mask with a frozen RENFAST U-Net when eligible; can independently estimate collagen-associated stain area for Masson's trichrome or Sirius Red; counts positives against whole-image and threshold-defined eligible-tissue denominators; converts pixels to physical area when the analyzed array's MPP is available; evaluates additional heuristic reliability indicators; and emits a research report with status, limitations and provenance.

The existing code supports QUALIFIED and REJECTED measurement decisions. ACCEPTED is not emitted. Cortex/interstitium results remain unavailable without supplied labels or a verified model. Molecular data are separately measured and analyzed; image-to-gene prediction is disabled.

## E. Sequential embodiment supported by code

1. Receive an image or WSI file and optional pseudonymous sample/stain/calibration metadata.
2. Decode standard image data to RGB or use a WSI reader to identify pyramid dimensions and level metadata.
3. Compute a content hash and record source dimensions, image format and metadata.
4. Resolve physical spacing from embedded metadata, a stage-micrometer record or explicit user input; otherwise mark calibration unavailable.
5. Select a WSI pyramid level and calculate the actual analyzed array's X/Y spacing using level dimensions/downsample.
6. Apply configured stain compatibility and image/tissue/quality/scale checks.
7. Construct deterministic foreground/artefact masks.
8. For Masson's trichrome, feed RGB tiles (normalized by 255) to a frozen U-Net; apply sigmoid and binary threshold. Optionally apply TTA or ensemble when explicitly requested.
9. For a supported stain, independently calculate an OD/colour-threshold collagen-associated mask.
10. Count fibrosis and stain-positive pixels within each available denominator.
11. Convert each count to um2/mm2 only when calibration is available and accepted by the QC gate.
12. Check prediction availability, quality/OOD/scale status, denominator integrity and available indicators. Return REJECTED or QUALIFIED; there is no ACCEPTED outcome.
13. Suppress aggregate quantitative measurement fields on rejection; preserve reasons and selected diagnostic outputs. (Per-tile collagen counts may remain in the tiled WSI manifest/database and must be fixed or excluded from any broader suppression description.)
14. Assemble report fields and optionally persist the run locally.

## F. Mathematical formulation

For analyzed image pixels `i` and denominator mask `D_j`:

```text
N_j = sum_i D_j(i)
F_j = sum_i D_j(i) * 1[p_i >= tau]
FibrosisPct_j = 100 * F_j / N_j, for N_j > 0
PhysicalArea_um2_j = F_j * MPPx * MPPy
PhysicalArea_mm2_j = PhysicalArea_um2_j / 1e6
```

`tau` defaults to 0.5. `p_i` is a sigmoid probability from the frozen baseline. Entropy is binary Shannon entropy. TTA/ensemble maps provide descriptive standard deviation and mask stability. Classical stain measurement uses `OD = -log10(RGB/255)`, stain-matrix deconvolution, a stain-specific colour score, masked Otsu thresholding and a positive-pixel count. The implementation and denominator caveats are documented in `05_FIBROSIS_AND_COLLAGEN_QUANTIFICATION.md`.

## G. Candidate system/method/medium embodiments for attorney review

* **System:** one or more processors and memory storing instructions to ingest a biopsy image, resolve physical scale, construct denominators, run segmentation, evaluate eligibility and output a status-controlled measurement/report.
* **Method:** the ordered workflow above, particularly the relationship between scale/denominator validity and selective suppression of quantitative output.
* **Computer-readable medium:** instructions implementing the system/method.
* **WSI embodiment:** selected-level/tile processing with per-tile MPP, count aggregation and bounded image-buffer handling.
* **Estimator-comparison embodiment:** independent AI fibrosis and stain-associated masks with a disagreement indicator affecting measurement qualification.

These are invention-disclosure categories only. No claims are drafted here.

## H. Demonstrated versus hypothetical effects

**Demonstrated in the available record:** software tests for synthetic input/QC/measurement/report contracts; exact arithmetic under supplied MPP fixtures; a synthetic WSI streaming memory benchmark; historical U-Net agreement with RENFAST dataset reference masks; SHA-256 identity of the baseline checkpoint.

**Not demonstrated:** clinically meaningful accuracy; patient-independent generalization; reduction in measurement error due to rejection; calibrated confidence; accepted-measurement coverage/error; clinical utility; physical MPP correctness of the training data; real-scanner WSI performance; tissue-compartment accuracy; or biochemical collagen measurement.

## I. Required implementation disclosures before drafting

Supply the patent agent with the exact source version and run environment, current source code, actual decision logic/thresholds, known WSI rejected-output exception, checkpoint identity, training protocol and missing MPP declaration, data permissions, mask provenance, diagrams, intended use and all prior disclosures. State the active limits plainly. Do not describe the U-Net architecture or known image operations as the invention unless a specific technical distinction is supported.

