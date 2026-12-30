# 05 — Feature B Readiness Audit: Renal Cortex, Interstitium & Multi-Class Segmentation

**Feature Scope:** Accurate automated segmentation of renal cortex, medulla, interstitium, glomeruli, tubules, blood vessels, fibrosis-positive regions, and excluded/artefactual regions so that true cortical interstitial fibrosis percentage (`IF% of cortex` / `IF% of interstitium`) can be calculated.  
**Overall Readiness:** **SCAFFOLD ONLY (~25% annotation/validation infrastructure; 0% trained anatomical model weights).**

---

## 1. Inventory of Existing Anatomical & Annotation Capabilities

| Capability | Current Implementation | Exact Source Files | Status | Critical Gaps |
| :--- | :--- | :--- | :---: | :--- |
| **Cortex / Medulla / Glomeruli / Tubules / Vessels / Interstitium Segmentation** | `CompartmentUNet` (7-class BatchNorm U-Net, `7,763,239` params) + `segment_compartments()` gate returning `UNAVAILABLE` unless reference mask or checkpoint passed | `src/tissue_segmentation/compartments.py` | **Untrained Scaffold** | **0 trained weights**; single-shot inference (no tiling); `pipeline.py` does not accept `compartment_checkpoint_path`; flat 7-class taxonomy conflates cortical vs. medullary tubules/vessels (`np.isin(class_map, [1,3,4,5])`). |
| **Fibrosis-Positive Segmentation** | Frozen RENFAST binary U-Net (`checkpoint_best.pt`, `7,760,097` params) | `src/fibrosis_segmentation/baseline_loader.py` | **Internal Baseline Only** | Binary foreground vs. background only; cannot distinguish interstitial fibrosis from Bowman's capsule, perivascular adventitia, or medullary stroma. |
| **Tissue Exclusion / Artefacts** | Deterministic RGB threshold (`mean >= 245` background, `mean < 38` dark smudge, green ink rule) | `src/preprocessing/stain_deconv.py:33–65` | Implemented (Heuristic) | Heuristic only; does not reliably segment tissue folds, air bubbles, renal capsule, or fat/perirenal soft tissue. |
| **Multi-Class Label Schemas** | Two **mismatched** enums: `COMPARTMENT_CLASSES` (7 classes) vs. `AnnotationClass` (9 classes) | `compartments.py:27–35`, `annotation/models.py:16–26` | **Inconsistent** | `AnnotationClass` **lacks `medulla`** and `capsule`; `COMPARTMENT_CLASSES` lacks `interstitium` (implicitly equates class `1="cortex"` to interstitium) and `fibrosis_positive`/`collagen_positive`. |
| **Polygon & MultiPolygon Annotation I/O** | GeoJSON (`io.py`) & `WSI_CARTESIAN_IMAGE_V1` (`wsi_format.py`) + Shapely validation (`coordinates.py`) | `src/annotation/*.py` | Implemented *(with 3 bugs)* | `wsi_format.py:128` crashes on 4D `MULTIPOLYGON`; `io.py:250` ignores `coordinate_space` during rasterization; `coordinates.py` missing `Optional` import. |
| **Raster Mask Generation** | Binary single-class `rasterize_annotations_to_mask()` (supports polygon holes) | `src/annotation/io.py:205–280` | Partial | Binary single-class only; **no multi-class integer or hierarchical multi-channel mask generator** for training. |
| **Multi-Rater Blinding, Adjudication & Consensus** | `CaseAnnotationSession`, `BlindingMode`, `WorkflowState`, `AdjudicationRecord`, PII-hardened `PilotCohortManifest` | `src/annotation/workflow.py`, `manifest.py` | Implemented *(standalone)* | In-memory only (no DB persistence); `get_package_for_user(role="adjudicator")` returns only `rater_1_package`; no automated pixel-level consensus generator (e.g., STAPLE / intersection / adjudication overlay). |
| **Inter-Rater Agreement & AI-vs-Expert Validation** | `compare_inter_rater_annotations`, `summarize_cohort_inter_rater_agreement`, `compare_expert_vs_ai`, `align_and_compare_expert_vs_ai` | `src/validation/inter_rater.py`, `comparison.py` | Implemented *(standalone)* | Binary class-by-class only (no multi-class confusion matrix / Fleiss' kappa); tie-unaware Spearman; disconnected from `pipeline.py` and UI. |

---

## 2. Critical Semantic Design Flaw in Current `CompartmentUNet` Taxonomy

In `src/tissue_segmentation/compartments.py:27–35, 128–129`:
- `COMPARTMENT_CLASSES = {0: background, 1: cortex, 2: medulla, 3: glomeruli, 4: tubules, 5: blood_vessels, 6: capsule_or_artefact}`
- `eligible_cortex = np.isin(class_map, [1, 3, 4, 5])`
- `eligible_interstitium = class_map == 1`

**Why this breaks on real kidney biopsies:** Real renal biopsies frequently contain **both cortex and medulla** (corticomedullary junction). Medulla contains abundant medullary tubules (loops of Henle, collecting ducts) and vasa recta blood vessels. Under a flat mutually-exclusive 7-class argmax map, any pixel labeled `4 (tubules)` or `5 (blood_vessels)` inside the medulla would be erroneously absorbed into `eligible_cortex`!

**Required v3 Schema Fix:** Separate anatomical labeling into **two explicit orthogonal layers** (or explicit macro-zone + micro-structure channels):
1. **Macro-Zone Head / Mask (mutually exclusive):** `background`, `cortex`, `medulla`, `capsule_or_perirenal`, `excluded_artefact`.
2. **Micro-Structure Head / Mask (within tissue):** `interstitium_stroma`, `glomeruli` (optionally non-sclerotic vs. globally sclerotic), `tubules` (optionally normal vs. atrophic), `blood_vessels`.
Then exact denominators become unambiguous:
- `eligible_cortex = (macro == cortex) & ~excluded_artefact`
- `eligible_interstitium = eligible_cortex & (micro == interstitium_stroma)` (or `eligible_cortex & ~(glomeruli | tubules | vessels)`).

---

## 3. Can the Frozen Binary RENFAST U-Net Be Reused for Feature B?

- **As Anatomical Compartment Segmentation:** **NO — strictly prohibited.** Its 1-channel binary sigmoid output was trained solely on RENFAST binary fibrosis masks and cannot identify cortex, medulla, glomeruli, tubules, or vessels.
- **As a Feature Extractor / Transfer Encoder / Teacher Model:**
  - *Technical feasibility:* Its encoder (`encoder1..encoder4 + bottleneck`) lacks BatchNorm/GroupNorm and was trained on only `105` RENFAST tiles (`6` filename families) at an assumed `4.1 µm/px` — making it a weak, narrow-domain feature extractor compared to ImageNet/histopathology pretrained encoders.
  - *Legal blocker:* **It inherits the unresolved RENFAST licence.** Any downstream model initialized from `checkpoint_best.pt` weights or distilled from its outputs would remain legally tainted for commercial/patent use until RENFAST permissions are resolved.
  - *Verdict:* Keep `checkpoint_best.pt` strictly isolated as a frozen baseline comparator; train v3 compartment models from cleanly licensed weights (scratch or BSD-3-Clause Torchvision encoders).

---

## 4. Architecture Selection for Local Compute Environment (`RTX 3050 4.0 GB VRAM`)

Hardware verified in Part 8: **NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM)**, `15.82 GB` system RAM, PyTorch `2.7.1+cu118`, `torchvision 0.22.1+cu118`, `monai 1.5.2` installed (`timm` and `segmentation_models_pytorch` NOT installed).

| Candidate Architecture | Params (7-cls) | FP32 Weights | Fits 4 GB VRAM @ `512×512` (AMP + bs=2–4)? | Existing Project Compatibility | Multi-Scale Renal Context | Recommendation |
| :--- | ---: | ---: | :---: | :---: | :---: | :--- |
| **`UNetPlusPlus` (base=32)** *(4-stage upgrade recommended)* | `2.23M` (3-stage) / `~9M` (4-stage) | `8.5 MB` | **Yes (Excellent)** | Already in `architectures.py` | Good for fine tubular/interstitial boundaries; 3-stage lacks wide glomerular receptive field unless expanded to 4 stages | **Strong Lightweight Candidate** |
| **`AttentionUNet` (base=32)** | `7.85M` | `30.0 MB` | **Yes (Comfortable with AMP)** | Already in `architectures.py` | Strong 4-stage receptive field + attention gates for sparse septa & glomerular borders | **Primary Recommended Baseline** |
| **U-Net / `CompartmentUNet` (base=32 + ResNet-34 / EfficientNet-B0 encoder via `torchvision`)** | `~15–24M` | `60–95 MB` | **Yes (with AMP + grad checkpointing / bs=2)** | `torchvision` installed (BSD-3-Clause); cached `resnet50` already local (`resnet34`/`efficientnet_b0` would require approved download later) | High semantic discrimination (cortex vs medulla vs glomeruli) via pretrained multiscale features | **Primary Recommended v3 Production Model (Two-Resolution / Hierarchical)** |
| **`DeepLabV3Wrapper` (ResNet-50)** | `39.64M` | `151.2 MB` | **Tight / Slow** (aborted `>7200s` in Phase C; fails `bs=1`) | Already in `architectures.py` (note: NOT true DeepLabV3+) | Coarse 8×/16× output stride blurs thin tubular basement membranes & interstitial septa | **Not Recommended** on 4 GB VRAM without true V3+ skip decoder |
| **MONAI `UNet` / `SegResNet`** | Configurable (`2–15M`) | `8–60 MB` | **Yes** | `monai 1.5.2` already installed (Apache-2.0) | Proven medical-imaging 2D multi-class losses (`DiceCELoss`, `FocalLoss`) & sliding-window inference (`SlidingWindowInferer`) | **Highly Compatible Toolkit** for training & tiled inference |

**Multi-Resolution Consideration (Computational Pathology):** Segmenting **macro-zones** (`cortex` vs `medulla` vs `capsule`) requires wide tissue context (`~4–8 µm/px`, e.g., `2.5×–5×`), whereas delineating **micro-structures** (`glomeruli`, `tubules`, `vessels`, `interstitium`) requires sharper cellular morphology (`~0.5–1.0 µm/px`, e.g., `10×–20×`). A **dual-resolution cascade** (low-magnification macro-zone `AttentionUNet`/`UNetPlusPlus` + higher-magnification micro-structure `AttentionUNet` or `ResNet`-encoder U-Net) is far better suited to both renal biology and a `4.0 GB` VRAM GPU than forcing one monolithic high-res network to see the entire biopsy core at once.

---

## 5. Exact Annotation & Training Data Requirements for Feature B

1. **Stain & Scanner Coverage:** Confirmed **Masson's Trichrome** (and optionally Picrosirius Red as a separate stain track) calibrated WSIs (`µm/px` verified from scanner headers) across **$\ge 2$ scanners / staining labs** to avoid single-site overfitting.
2. **Minimum Cohort Size (Patient-Separated):**
   - **Pilot Feasibility:** `20–30` independent patients (`1–2` biopsy slides/patient; stratified across normal/minimal `<10%`, mild `10–25%`, moderate `26–50%`, severe `>50%` IFTA).
   - **Development & Locked External Validation:** `80–150+` independent patients across $\ge 2$ institutions/scanners, split strictly by `patient_id` (`70%` train / `15%` val / `15%` locked internal test + independent external center test set).
3. **Required Annotation Classes (Consensus of $\ge 2$ Blinded Renal Pathologists + Adjudicator):**
   - Macro-zones: `cortex`, `medulla`, `capsule_or_perirenal`, `excluded_artefact`.
   - Micro-structures (within annotated cortical ROIs / tiles): `glomeruli` (non-sclerotic & globally sclerotic), `tubules`, `vessels`, `interstitium` (derived or explicitly traced), and `fibrosis_positive`.
4. **Governance Prerequisites:** Approved IRB/ethics protocol, written commercial/patent-cleared DUA, de-identified manifests passing `src/annotation/manifest.py`, and zero reliance on unlicensed RENFAST or unverified KPMP PAS pseudo-labels.
