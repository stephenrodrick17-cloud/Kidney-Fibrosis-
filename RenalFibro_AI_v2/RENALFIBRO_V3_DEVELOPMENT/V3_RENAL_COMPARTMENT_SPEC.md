# RenalFibro-AI v3 — Renal Compartment Segmentation Specification (Feature B)

**Core Modules:** [`src/annotation/models.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/models.py), [`src/annotation/io.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/io.py), [`src/annotation/workflow.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/workflow.py), [`src/tissue_segmentation/compartments.py`](file:///D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/compartments.py), [`src/tissue_segmentation/trainer.py`](file:///D:/patent/RenalFibro_AI_v2/src/tissue_segmentation/trainer.py)

---

## 1. Hierarchical Biological Taxonomy (`HIERARCHICAL_TAXONOMY`)

Overlapping biological structures are represented in three non-destructive layers rather than forced into an invalid flat mutually-exclusive mask:

| Layer | Classes (`AnnotationClass`) | Overlap Rule |
| :--- | :--- | :--- |
| **Macro-Anatomical** | `cortex`, `medulla`, `capsule_perirenal`, `excluded_or_artefactual` | Mutually exclusive macro zones (`excluded` & `capsule` override cortex/medulla) |
| **Micro-Anatomical** | `interstitium`, `glomeruli`, `tubules`, `vessels`, `other_renal_structure` | Independent binary masks (reside inside macro zones; medullary tubules/vessels never conflated into `eligible_cortex`) |
| **Pathological / Tissue** | `fibrosis_positive`, `collagen_positive`, `renal_tissue` | Freely overlaps macro and micro layers (e.g., interstitial fibrosis simultaneously positive in `cortex`, `interstitium`, and `fibrosis_positive`) |

## 2. Eligibility Rules

- `eligible_cortex = cortex & ~(excluded | capsule)`
- `eligible_medulla = medulla & ~(excluded | capsule) & ~eligible_cortex`
- `eligible_interstitium = explicit_interstitium_mask` (if annotated) else `eligible_cortex & ~(glomeruli | tubules | vessels)`
- `Interstitial fibrosis (%) = (fibrosis_positive ∩ eligible_interstitium) / eligible_interstitium × 100`
- Whenever no verified reference mask or SHA-256-verified validated compartment checkpoint exists, `segment_compartments()` and `segment_compartments_tiled()` return `CompartmentAvailabilityStatus.UNAVAILABLE` and `None` masks. The frozen binary RENFAST model is **never** used as a compartment model.

## 3. Candidate Architecture Evaluation (Hardware-Matched for RTX 3050 4 GB VRAM)

| Architecture (`build_compartment_model`) | 4 GB VRAM Suitability (`512×512`, FP16 AMP, `bs=2`) | Recommendation |
| :--- | :---: | :--- |
| `attention_unet` (`base_channels=32`) | **High** (~7.9M params) | **Primary recommended candidate** for fine cortical interstitium & tubular boundaries |
| `monai_unet` (`monai 1.5.2`, residual blocks) | **High** (~4.8M params) | **Strong secondary comparator** (native MONAI ecosystem compatibility) |
| `compartment_unet` (`base_channels=32`) | **High** (~7.7M params) | Fast reproducible baseline matching RENFAST topology |
| `unet_plus_plus` (`base_channels=32`) | **Medium-High** (higher skip-activation RAM) | Recommended comparator with `grad_accum_steps=4` |
| `deeplabv3` (ResNet-50) | **Medium** (heavier backbone; requires `bs >= 2` for ASPP BN) | Optional comparator only if VRAM budget permits |

## 4. Current Biological Availability

- **Infrastructure & Training Code:** `IMPLEMENTED AND TESTED` (synthetic smoke test verified only).
- **Trained Compartment Model Weights:** `UNAVAILABLE` / `BLOCKED` pending Stage V3-E cleared multi-pathologist dataset acquisition.
