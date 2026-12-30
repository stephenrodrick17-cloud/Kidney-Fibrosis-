# RenalFibro-AI v3 — Master Architecture & Staged Implementation Plan

**Project:** RenalFibro-AI v3 (evolved directly from `D:\patent\RenalFibro_AI_v2\` post-Stage-5A baseline)  
**Preflight Timestamp (UTC):** `2026-11-19T09:55:53Z`  
**Git Baseline:** Branch `main`, commit `d8300e92511fcc1f627d82bc0795e543b3b66eab`  
**Pre-V3 Timestamped Backup:** `RenalFibro_AI_v2_pre_v3_backup_20261119_095553Z.zip` (`102` files, `266,865` bytes, SHA-256 `113b9d6e91888fb586c4adce29f1eb47a8bf28868a1df45d929d5ada45941cea`)  
**Verified Development Hardware:** Windows 11, Python `3.13.1`, 16 CPU threads, `15.82 GB` RAM, NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM, CUDA `11.8`, Compute Capability `8.6`)

---

## 1. End-to-End Modular Pipeline Architecture

```
                         ┌───────────────────────────┐
                         │      PSEUDONYMOUS CASE     │
                         │  (case_id / sample_id)     │
                         └─────────────┬─────────────┘
                 ┌─────────────────────┴─────────────────────┐
                 ▼                                           ▼
     [HISTOLOGY PIPELINE — Independent]          [MOLECULAR PIPELINE — Independent]
     1. Image / WSI Ingestion (OpenSlide/TIFF)   1. Bulk RNA-seq / Visium (.h5/.mtx/.h5ad/CSV/TSV)
     2. Physical Calibration (OME-XML/TIFF/SM)   2. Gene ID Validation & Ensembl→HGNC Mapping
     3. Quality Control (15 checks / Streaming)  3. Duplicate Handling, Scale Guard & Library QC
     4. Stain Deconvolution / Opt. Reinhard      4. Scale-Appropriate Normalization (CPM/log2TPM)
     5. Bounded-Memory WSI Tiling (O(1) tile)    5. Batch Diagnostics & DE (Mann-Whitney / Welch + BH-FDR)
     6. Renal Compartment Seg (Gated; UNAVAIL)   6. Configurable 8-Gene Candidate Fibrosis Panel
     7. Frozen RENFAST Fibrosis U-Net            7. Spatial Coordinate & Regional Expression Mapping
     8. Classical Collagen OD Quantification
     9. Physical Area Engine (px, um², mm², ±u)
                 └─────────────────────┬─────────────────────┘
                                       ▼
                [EXPLICIT PROVENANCE-VERIFIED PAIRING GATE]
                (Never matches on filename similarity alone)
                                       │
                                       ▼
               [HISTOLOGY–MOLECULAR ASSOCIATION ENGINE]
               • Patient-level aggregation (no tile-as-patient inflation)
               • Pearson r / Spearman rho + p-values + BH-FDR q-values
               • Bootstrap / spatial-block bootstrap CIs + spatial shuffle controls
               • Image-to-gene prediction QUARANTINED & DISABLED (Stage V3-G)
                                       │
                                       ▼
          [UNIFIED 15-TABLE SQLITE DATA MODEL + RELIABILITY & PROVENANCE]
                                       │
                                       ▼
          [8-SECTION INTEGRATED RESEARCH REPORT (PDF / JSON / CSV / SQLite)]
          [10-PAGE STREAMLIT RESEARCH WORKBENCH WITH 4-STATE AVAILABILITY BADGES]
```

### Independent Execution Modes (Missing Modalities Never Crash)
1. **`HISTOLOGY_ONLY`:** Runs full calibrated/streaming histology analysis without molecular files; Section 5–6 explicitly marked `UNAVAILABLE`.
2. **`MOLECULAR_ONLY`:** Runs bulk RNA-seq or spatial transcriptomics QC, normalization, DE, and candidate panel profiling without a biopsy image; Sections 1–4 explicitly marked `UNAVAILABLE`.
3. **`HISTOLOGY_AND_MOLECULAR_UNPAIRED`:** Runs both pipelines independently when sample pairing provenance is absent; refuses association calculation (`UNPAIRED_SAMPLE`).
4. **`FULL_INTEGRATED`:** Runs both pipelines plus statistical histology–molecular association when explicit verified `case_id`/`sample_id` linkage is documented.

---

## 2. Module Reuse, Modification & Creation Plan

| Action | Module / File | Role in RenalFibro-AI v3 |
| :--- | :--- | :--- |
| **Reuse As-Is** | `src/ingestion/calibration.py`, `src/ingestion/loader.py`, `src/preprocessing/tiling.py`, `src/preprocessing/stain_deconv.py`, `src/fibrosis_segmentation/baseline_loader.py`, `src/collagen_quantification/quantifier.py`, `src/quality_control/qc_engine.py`, `src/uncertainty/reliability.py`, `src/report_extraction/parser.py`, `src/dataset_registry.py`, `src/validation/execution_record.py` | Core Stage 5A physical calibration, streaming WSI, frozen baseline loader, classical OD, QC, uncertainty, report parser, dataset eligibility & hash-chained ledger. |
| **Modify (Backward-Compatible)** | `src/provenance.py` | Add `STATISTICALLY_ASSOCIATED` and `AI_PREDICTED_MOLECULAR_EXPERIMENTAL` provenance tags + 4-state `FeatureReadinessState` enum (`IMPLEMENTED_AND_TESTED`, `IMPLEMENTED_NOT_BIOLOGICALLY_VALIDATED`, `UNAVAILABLE`, `BLOCKED`). |
| **Modify (Backward-Compatible)** | `src/measurement/engine.py` | Extend multi-denominator engine to support `eligible_medulla` and structural area summaries (`glomeruli`, `tubules`, `blood_vessels`) alongside existing 4 denominators while strictly returning `UNAVAILABLE` when masks are absent. |
| **Modify (Backward-Compatible)** | `src/annotation/models.py`, `src/annotation/io.py`, `src/annotation/workflow.py` | Complete 10-class hierarchical taxonomy (`MEDULLA`, `CAPSULE_PERIRENAL`, `OTHER_RENAL_STRUCTURE`), add non-destructive hierarchical multi-layer rasterizer (`rasterize_hierarchical_masks`), add adjudicator dual-package retrieval + JSON session persistence. |
| **Modify (Backward-Compatible)** | `src/tissue_segmentation/compartments.py`, `src/application/pipeline.py` | Expose `eligible_medulla_mask` + structural masks on `CompartmentSegmentationResult`, add `segment_compartments_tiled()` for bounded-memory WSI compartment inference, wire optional `compartment_checkpoint_path` & `reference_macro_zone_mask` cleanly into preview & tiled pipelines. |
| **Modify (Backward-Compatible)** | `src/molecular_integration/matcher.py` | Add `TIMP1` to default 8-gene candidate fibrosis panel (`COL1A1`, `COL1A2`, `COL3A1`, `ACTA2`, `TGFB1`, `FN1`, `POSTN`, `TIMP1`) while keeping legacy API 100% compatible. |
| **Modify (Upgrade)** | `src/application/streamlit_app.py` | Upgrade 6-page v2 workbench into the 10-page RenalFibro-AI v3 workbench supporting independent modalities and explicit 4-state availability badges. |
| **Create New (Stage V3-A)** | `src/data_model/schema.py`, `src/data_model/database.py`, `src/data_model/__init__.py` | Unified 15-entity pseudonymous relational SQLite database with strict PII guard and explicit histology–molecular sample pairing table. |
| **Create New (Stage V3-B)** | `src/tissue_segmentation/trainer.py` | 4 GB VRAM-safe, permission-gated, patient-split-enforced multi-class/hierarchical compartment training framework (`unet`, `attention_unet`, `unet_plus_plus`, `deeplabv3`, `monai_unet`, FP16 AMP, gradient accumulation, per-class Dice/IoU/confusion matrix/patient-macro metrics). |
| **Create New (Stage V3-C)** | `config/molecular_panel.yaml`, `src/molecular_integration/ingestion.py`, `src/molecular_integration/preprocessing.py`, `src/molecular_integration/spatial.py`, `src/molecular_integration/association.py`, `src/molecular_integration/multimodal_disabled.py` | Full bioinformatics pipeline: bulk RNA-seq & Visium `.h5`/`.mtx`/`.h5ad`/CSV/TSV ingestion, Ensembl→HGNC mapping, scale-aware normalization, batch diagnostics, Mann-Whitney/Welch DE + BH-FDR, spatial regional mapping, patient-level & spatial-block bootstrap association + shuffle controls, quarantined disabled image-to-gene stub. |
| **Create New (Stage V3-D)** | `src/application/v3_orchestrator.py`, `src/reporting/v3_integrated_report.py` | Modality-independent v3 orchestrator + 8-section integrated PDF/JSON/CSV/SQLite research report generator. |

---

## 3. Dependencies, Database, Model, Dataset & Validation Summary

- **Dependencies (Zero Installs Needed):** All required packages are verified locally installed (`torch 2.7.1+cu118`, `monai 1.5.2`, `scanpy 1.12.4`, `anndata 0.13.4`, `h5py 3.16.0`, `scipy 1.18.1`, `statsmodels 0.14.6`, `Bio 1.86`, `openslide 1.4.7`, `tifffile 2025.10.16`, `reportlab 4.4.4`, `streamlit 1.50.0`, `plotly 5.24.1`, `shapely 2.1.2`).
- **Database Changes:** Existing `outputs/renal_fibro_ledger.db` (`ProvenanceLedger`) remains untouched for v2 backward compatibility; new unified v3 relational store (`outputs/renalfibro_v3.db` via `RenalFibroV3Database`) implements all 15 normalized pseudonymous tables.
- **Frozen Model Protection:** RENFAST `checkpoint_best.pt`, Phase C seeds, `frozen_model_state.pt`, ResNet-50 cache, OOD JSON, and legacy prototype scripts remain completely untouched and SHA-256 verified before and after development.
- **Hardware-Constrained Architecture Choice (4 GB VRAM):** Prefer `AttentionUNet` (`base_channels=32`, ~7.9M params) or `MONAI UNet` / `UNet++` with `512×512` tiles, `batch_size=2`, gradient accumulation (`4` steps → effective batch `8`), and `torch.amp` FP16 autocast rather than memory-heavy 3D/ViT backbones.
- **Dataset & Validation Gate (Stage V3-E):** No new external datasets are downloaded and no biological model training is performed during V3-A–V3-E. Execution stops cleanly at **Stage V3-E** with full dataset/annotation acquisition specifications awaiting user approval.

---

## 4. Key Risks & Unresolved Questions

1. **Multi-Scanner Metrology Risk:** Commercial `.ndpi`, `.mrxs`, `.scn`, `.bif`, and real `.svs` slides are unavailable locally; OpenSlide header handling is unverified on real scanner hardware.
2. **Compartment Ground-Truth Gap:** Zero pathologist-annotated Masson's Trichrome renal compartment datasets with cleared licenses exist locally; automated cortical/interstitial fibrosis remains `UNAVAILABLE` until Stage V3-F.
3. **Molecular Cohort Pairing & Confounding:** `ACTA2` (vascular smooth muscle) confounds interstitial fibrosis if vascular compartments are not separated; spot-level Visium measurements represent multi-cellular mixtures and require spatial-block inference rather than naive i.i.d. spot p-values.
4. **External Audit Anchoring:** Local SQLite and JSONL hash chains provide local tamper detection only and require external WORM/cryptographic signing for regulatory immutability.
