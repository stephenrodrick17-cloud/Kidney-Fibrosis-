# RenalFibro-AI v2

> **Disclaimer:** Research-use software. Image-derived measurements are experimental unless validated for the specified tissue, stain, acquisition conditions and reference standard. This system does not replace a qualified renal pathologist or provide an independent clinical diagnosis.

**Patent Status:** NOT FILED — Internal confidential research prototype. Do not publish or redistribute.

## Overview

`RenalFibro_AI_v2` is an isolated, modular kidney biopsy image-analysis platform developed in `D:\patent\RenalFibro_AI_v2\` without modifying or overwriting the frozen baseline in `D:\patent\`.

### Architecture (Modules A–I)
- **Module A (`ingestion`, `quality_control`)**: Format/WSI tiled reader, physical pixel-spacing verification (`mpp_x`, `mpp_y`), stain compatibility policy, blur/focus, brightness/saturation/contrast, and 6-feature RGB screening.
- **Module B (`tissue_segmentation`)**: Renal tissue compartment segmentation interfaces (`cortex`, `medulla`, `interstitium`, `glomeruli`, `tubules`, `vessels`), strictly gated to `UNAVAILABLE` unless verified weights/annotations exist.
- **Module C (`fibrosis_segmentation`)**: Frozen RENFAST U-Net baseline (`checkpoint_best.pt`, read-only SHA-256 verified) plus modern comparison architectures (`UNet++`, `AttentionUNet`, `DeepLabV3+`), gated reproducible trainer, and tile-based WSI inference.
- **Module D (`collagen_quantification`)**: Stain-specific chromophore deconvolution (Masson's Trichrome, Sirius Red), Lab/HSV colour separation, artefact exclusion, and classical baseline vs. learned comparator.
- **Module E (`measurement`)**: Multi-denominator quantification (`whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`), calibrated physical area (`µm²` / `mm²`), and fibrosis-vs-collagen spatial overlap.
- **Module F (`uncertainty`)**: TTA disagreement, MC dropout / 3-member ensemble variance, OOD z-score distance, quality-coupled reliability tiers, and automatic rejection.
- **Module G (`report_extraction`)**: `.txt`, `.docx`, and `.pdf` biopsy report parser preserving verbatim clinical text and source locations alongside AI results.
- **Module H (`reporting`)**: Traceable ReportLab PDF, JSON, CSV exports, and local SQLite ledger.
- **Module I (`molecular_integration`)**: Experimental module for genuine matched RNA / spatial transcriptomics only (never predicts genes from histology).

## Installation & Quick Start

```bash
cd D:\patent\RenalFibro_AI_v2
C:\Users\asus\python.exe -m pytest tests -c pyproject.toml -v
C:\Users\asus\python.exe scripts\run_smoke_demo.py
C:\Users\asus\python.exe -m streamlit run src/application/streamlit_app.py
```
