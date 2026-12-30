# RenalFibro-AI v2 — Phased Implementation Plan

**Project Root:** `D:\patent\RenalFibro_AI_v2\`  
**Legacy Baseline Preserved:** `D:\patent\` (untouched)  
**Date:** 2026-11-19

---

## 1. Current Project Status & Component Triage

- **Current Status:** Phase 0 audit complete; isolated `RenalFibro_AI_v2` workspace initiated.
- **Existing Successful Components (Reusable Read-Only):**
  - Frozen U-Net baseline (`checkpoint_best.pt`, `674b0045...`, RENFAST test Dice `0.9153`).
  - Strict validation gate concepts (`PROTO_VALIDATE.py`: RGB, `µm/px` bounds, 20% tissue, 6-feature RGB stats).
  - Off-scale scratch visualization safeguards (`SCRATCH_VISUALIZE.py`: RGBA handling, `ASSUMED — UNCALIBRATED`, prominent warnings).
  - OpenSlide WSI coordinate & tiled extraction patterns (`FA_RUN_IMAGES.py`, `PHASEB_select_regions.py`).
- **Failed or Inconclusive Components (Retired / Gated):**
  - Image-to-gene prediction (`Stage 1d` and `GENE2` failed) → **retired**.
  - `NRM2_KidneyFibro_AI\` (`52` empty `.py` files) → **replaced** by `RenalFibro_AI_v2\src\`.
  - Unvalidated KPMP gene-fibrosis claims (`PLAUS CONCERN`, cross-participant `p=1.0`) → **not presented as validated**.
- **Missing Data & Permission Risks:**
  - `0` verified expert interstitial fibrosis masks on KPMP; `0` confirmed Masson's Trichrome labels on KPMP; blank RENFAST licence; unverified KPMP commercial/patent reuse terms; `OpenSlide` LGPL/GPL distribution review needed.

---

## 2. Proposed Modular Architecture (`RenalFibro_AI_v2`)

Modules `A`–`I` under `src/` with strict data contracts (`dataclasses`) and explicit provenance tags (`MEASURED`, `AI_ESTIMATE`, `CLASSICAL_ESTIMATE`, `REFERENCE_ANNOTATION`, `USER_CLINICAL_REPORT`, `UNAVAILABLE`, `EXPERIMENTAL`):
- `ingestion`: PNG/JPEG/TIFF/SVS/NDPI/MRXS tiled WSI & image readers, SHA-256 input hashing, anisotropic MPP extraction.
- `quality_control` (**Module A**): readability, blur/Laplacian focus, exposure/saturation/brightness/contrast, stain compatibility policy, calibration check, tissue mask, artefact heuristic, refusal rules.
- `preprocessing`: stain-specific color deconvolution (Ruifrok–Johnston Masson's / Sirius Red matrices), optional Macenko/Vahadane-style normalization hook (off by default unless configured), `512×512` tiled inference.
- `tissue_segmentation` (**Module B**): multi-compartment architecture (`U-Net`, `UNet++`, `Attention U-Net`, `SegFormer`/MONAI interfaces) with strict `UNAVAILABLE` gate when compartment weights/annotations are absent.
- `fibrosis_segmentation` (**Module C**): frozen RENFAST U-Net baseline loader (read-only hash check) + modern comparison architectures (`UNet++`, `AttentionUNet`, `DeepLabV3+`/`SegFormer`-style encoder) + reproducible training pipeline gated by dataset eligibility/licence verification.
- `collagen_quantification` (**Module D**): stain-specific chromophore deconvolution, Lab/HSV separation, artefact exclusion, classical threshold baseline, optional ML mask comparator, spatial collagen map.
- `measurement` (**Modules E**): separate multi-denominator engine (`whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`), calibrated `µm²`/`mm²` physical area (`px * mpp_x * mpp_y`), fibrosis-vs-collagen spatial overlap (Dice/IoU/discordance).
- `uncertainty` (**Module F**): TTA disagreement, MC dropout / 3-member ensemble variance, OOD z-score screen, QC-coupled confidence tiers & automatic rejection.
- `report_extraction` (**Module G**): `.txt`, `.docx` (OOXML), `.pdf` (stream parser + optional `pypdf`/Tesseract OCR hook) parser preserving verbatim sentences & character offsets, producing side-by-side comparison without altering AI results.
- `reporting` (**Module H**): ReportLab PDF report (with embedded annotated overlays), JSON, CSV exports, and SQLite local metadata ledger.
- `molecular_integration` (**Module I**): strictly matched Visium `.h5`/CSV/bulk RNA loader computing descriptive correlations/summaries without predicting genes from images.
- `application`: 6-page Streamlit UI matching Section 19.

---

## 3. Phased Implementation Order, Deliverables, Compute & Effort

| Phase | Scope | Expected Deliverables | Compute Requirements | Estimated Effort | Gate Status |
|---|---|---|---|---|---|
| **Phase 0** | Existing project audit & plan | 6 audit markdowns + `IMPLEMENTATION_PLAN.md` | CPU only (`<1 min`) | Complete | **COMPLETED** |
| **Phase 1** | Dataset registry & eligibility guards | `data/dataset_registry/registry.json`, `dataset_registry.py`, licence/annotation/split guards | CPU only (`<1 min`) | Complete | **COMPLETED** (training blocked on unresolved datasets) |
| **Phase 2** | Ingestion, QC & Fibrosis engine (Modules A, C) | `ingestion/`, `quality_control/`, `preprocessing/`, `fibrosis_segmentation/` (`UNet`, `UNet++`, `AttentionUNet`, `DeepLabV3+`, gated trainer) | GPU/CPU (`<1 min`) | Complete | **COMPLETED & VERIFIED** |
| **Phase 3** | Compartment & Collagen engines (Modules B, D) | `tissue_segmentation/` (UNAVAILABLE gate), `collagen_quantification/` (Ruifrok OD deconvolution + Lab/Otsu + artefact filter) | CPU/GPU (`<1 min`) | Complete | **COMPLETED & VERIFIED** |
| **Phase 4** | Measurement & Uncertainty (Modules E, F) | `measurement/` (4 denominators, `mpp_x * mpp_y`, CCC/MAE), `uncertainty/` (TTA, 3-seed ensemble, OOD rejection) | CPU/GPU (`<1 min`) | Complete | **COMPLETED & VERIFIED** |
| **Phase 5** | Report parser & PDF/SQLite generator (Modules G, H) | `report_extraction/` (`.txt`, `.docx`, `.pdf`), `reporting/` (ReportLab PDF, JSON, CSV, SQLite ledger, banner overlays) | CPU (`<1 min`) | Complete | **COMPLETED & VERIFIED** |
| **Phase 6** | 6-Page Streamlit App & Module I | `application/streamlit_app.py`, `molecular_integration/` (matched data only) | CPU/GPU | Complete | **COMPLETED** |
| **Phase 7–8** | Comprehensive Tests & Validation Protocols | `tests/` (unit, integration, regression — `25 passed` + legacy `14/14` OK) + `MODEL_CARD.md`, `VALIDATION_PROTOCOL.md`, `LIMITATIONS.md` | CPU (`~25 s`) | Complete | **COMPLETED & VERIFIED** |
| **Phase 9** | Prior-Art Search & Invention Documentation | `PRIOR_ART_SEARCH.md`, `INVENTION_DISCLOSURE.md`, `TECHNICAL_DIFFERENTIATION.md`, `POTENTIAL_CLAIM_CONCEPTS.md`, `PATENTABILITY_RISK_REGISTER.md` | Web search + analysis | Complete | **COMPLETED** (counsel review required) |

**Hard Compute Guard:** Every test/smoke script runs well under 2 hours and 10 GB; no training is executed on unresolved/unlicensed datasets (`RENFAST` or unannotated `KPMP`).
