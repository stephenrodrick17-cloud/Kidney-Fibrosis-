# RenalFibro-AI V4 — Anatomical Model Architecture Blueprint

**Document Version**: 4.0.0-DRAFT  
**Status**: APPROVED DESIGN BLUEPRINT  
**Release**: `V4_STAGE2_2A_DATA_READINESS`  
**Date**: November 2026  
**Scope**: Model Architecture, Training Schemes, Loss Functions & Failure Modes for Renal Compartments  

---

## 1. Executive Summary & Design Constraints

This blueprint establishes the deep-learning and computer-vision architecture specifications for segmenting the three primary renal anatomical compartments:
1. **Glomerular Compartment** ($\mathcal{C}_1$)
2. **Tubular Structures & Lumina** ($\mathcal{C}_2, \mathcal{C}_3$)
3. **Blood Vessels & Arterioles** ($\mathcal{C}_4$)

### Core Architectural Principle
**Task-Appropriate Inductive Bias**: Rather than forcing a single monolithic network to simultaneously resolve large, discrete ellipsoids (glomeruli: $150\text{--}300\,\mu\text{m}$ diameter) and dense, contiguous, narrow tubular boundaries ($1\text{--}3\,\mu\text{m}$ basement membranes), the system utilizes a **modular multi-engine architecture** with specialized inductive biases.

---

## 2. Compartment-Specific Model Architectures

### 2.1 Glomerular Segmentation Engine
- **Recommended Architecture**: **Mask R-CNN with ResNet-50-FPN Backbone** or **Attention U-Net** (Dual Evaluation).
  - *Primary Recommendation*: Instance Segmentation (Mask R-CNN / YOLOv8-seg).
  - *Rationale*: Glomeruli are discrete, non-contiguous objects with low spatial frequency (typically 5 to 30 glomeruli per biopsy core). Instance segmentation natively provides:
    1. Individual object bounding boxes, counts, and per-glomerulus tuft areas.
    2. Separation of physically adjacent or touching glomeruli without morphological erosion hacks.
    3. Direct extraction of global descriptors (glomerulosclerosis index, tuft-to-capsule distance).
- **Input Resolution**: $1024 \times 1024$ pixels at $20\times$ optical equivalent ($0.50\,\mu\text{m/px}$) or $512 \times 512$ at $10\times$ ($1.0\,\mu\text{m/px}$). Glomeruli do not require $40\times$ sub-micron resolution for whole-tuft detection.
- **Loss Function**: Multi-task loss:
  $$\mathcal{L}_{\text{glom}} = \mathcal{L}_{\text{rpn\_cls}} + \mathcal{L}_{\text{rpn\_box}} + \mathcal{L}_{\text{roi\_cls}} + \mathcal{L}_{\text{roi\_box}} + \mathcal{L}_{\text{mask\_dice}}$$
- **Target Performance**: Object-level F1 $\ge 0.95$; Pixel-level Dice $\ge 0.92$.
- **Known Failure Modes**:
  - Global glomerulosclerosis (obsoletin tufts) blending into surrounding collagenous stroma.
  - Tangential capsular cuts appearing as small tubular rings.

---

### 2.2 Tubular Structure Segmentation Engine
- **Recommended Architecture**: **SegFormer-B2** or **Multi-Class U-Net++ with Deep Supervision**.
  - *Primary Recommendation*: Multi-Class U-Net++ with EfficientNet-B3 encoder.
  - *Rationale*: Tubules form a continuous, packed parenchymal syncytium covering $60\text{--}80\%$ of renal cortex. U-Net++ nested skip pathways capture multi-scale feature hierarchies necessary to preserve thin basolateral boundaries while correctly filling cytoplasmic volume.
- **Input Resolution**: $512 \times 512$ pixels at native $40\times$ resolution ($0.25\,\mu\text{m/px}$). Sub-micron resolution is mandatory to resolve $1\text{--}2\,\mu\text{m}$ tubular basement membranes.
- **Target Classes**: 3 classes: Background/Stroma (0), Tubular Epithelium (1), Tubular Lumen (2).
- **Loss Function**: Compound Focal + Dice Loss with Boundary Penalty:
  $$\mathcal{L}_{\text{tubule}} = 0.5 \mathcal{L}_{\text{Focal}}(\gamma=2.0) + 0.5 \mathcal{L}_{\text{Dice}} + 0.1 \mathcal{L}_{\text{Boundary}}$$
  where $\mathcal{L}_{\text{Boundary}}$ penalizes Hausdorff distance between predicted and ground-truth epithelial edges.
- **Target Performance**: Epithelial Dice $\ge 0.88$; Lumen Dice $\ge 0.85$.
- **Known Failure Modes**:
  - Severe acute tubular injury (ATI) with denuded epithelium and dilated lumens.
  - Chronic tubular atrophy with thick, wrinkled basement membranes.

---

### 2.3 Blood Vessel & Arteriole Segmentation Engine
- **Recommended Architecture**: **High-Resolution Network (HRNet-W32)** or **Feature Pyramid Attention U-Net**.
  - *Rationale*: Renal vascular beds exhibit extreme size disparity, ranging from large arcuate arteries ($200\text{--}500\,\mu\text{m}$) down to pre-glomerular afferent arterioles ($15\text{--}30\,\mu\text{m}$). HRNet maintains high-resolution representations throughout the network, preventing tiny arteriolar branches from being blurred out in deep pooling layers.
- **Input Resolution**: Multi-scale input: $512 \times 512$ at $40\times$ ($0.25\,\mu\text{m/px}$) paired with $2\times$ downsampled context tile.
- **Loss Function**: Class-balanced Focal Tversky Loss:
  $$\mathcal{L}_{\text{vessel}} = 1 - \frac{\text{TP} + \epsilon}{\text{TP} + \alpha \text{FP} + \beta \text{FN} + \epsilon} \quad (\alpha=0.3, \beta=0.7)$$
  Higher penalty on false negatives ($\beta=0.7$) to avoid missing small fibrotic arterioles.
- **Target Performance**: Vascular Wall Dice $\ge 0.82$.
- **Known Failure Modes**:
  - Obliquely sectioned vessels mistaken for atrophic tubules.
  - Collapsed peritubular capillaries below optical detection threshold.

---

## 3. Data Augmentation & Regularization Protocol

To ensure robust generalization across stain intensities and scanner profiles:
1. **Geometric Augmentations**:
   - Random $90^\circ$, $180^\circ$, $270^\circ$ rotations, horizontal & vertical flips.
   - Elastic deformation ($\alpha \in [10, 30]$, $\sigma = 4.0$).
2. **Color & Stain Augmentations**:
   - Random perturbation in optical density space (varying dye concentration vectors by $\pm 10\%$).
   - HSV hue shift ($\pm 12$), saturation scaling ($\pm 15\%$), brightness shift ($\pm 15\%$).
   - Stain deconvolution jitter (simulating slight histology bath pH shifts).
3. **Occlusion & Artefact Simulation**:
   - Random erasing / CutOut ($16 \times 16$ to $64 \times 64$ patches) simulating dirt/soot specs.

---

## 4. Hardware & Resource Requirements

| Engine | Parameter Count | VRAM (Training) | VRAM (Inference Batch=1) | Throughput (40x WSI, 100k x 50k px) |
|---|---:|---:|---:|---:|
| **Glomerulus (Mask R-CNN)** | ~44M | 8 GB (Batch=4) | ~1.5 GB | ~45 seconds (processed at 10x/20x) |
| **Tubules (U-Net++ B3)** | ~28M | 11 GB (Batch=8) | ~1.8 GB | ~3.5 minutes (tiled at 40x) |
| **Vessels (HRNet-W32)** | ~29M | 10 GB (Batch=8) | ~1.6 GB | ~3.0 minutes (tiled at 40x) |
| **Combined Multi-Engine Pipeline** | ~101M | Sequential | ~3.5 GB (Max peak) | **~7 minutes per whole biopsy core** |

---

## 5. Implementation Roadmap Gate
**No model training or fine-tuning will occur in Stage 2.2A.**  
All model training remains blocked pending acquisition of verified ground-truth annotations and resolution of dataset licenses.
