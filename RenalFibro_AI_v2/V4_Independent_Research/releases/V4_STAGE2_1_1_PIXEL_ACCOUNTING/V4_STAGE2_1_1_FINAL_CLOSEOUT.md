# RenalFibro-AI V4 — Stage 2.1.1 Forensic Close-Out & Release Freeze

**Release Name**: `V4_STAGE2_1_1_PIXEL_ACCOUNTING`  
**Date**: November 2026  
**Auditor**: Senior Biomedical Computer-Vision & Computational Pathology Forensic Engineering Team  
**Workspace**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`  
**Release Directory**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\releases\V4_STAGE2_1_1_PIXEL_ACCOUNTING\`  
**Outputs Directory**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\outputs\V4_STAGE2_1_1_CORRECTED\`  

---

## 1. Formal Close-Out Statement

Stage 2.1.1 has resolved the whole-field pixel accounting discrepancy identified in the Stage 2.1 forensic review.

The 3,134 pixel difference ($698,368 - 695,234$) was forensically traced to morphological boundary pruning (`MORPH_OPEN`) at the tissue–lumen margin. A 4-way mutually exclusive and exhaustive partition has been implemented in the core engine (`TissueSegmentationModule` and `reconcile_biopsy_measurements`), verified via 11 automated unit tests, and sealed with zero-pixel discrepancy across all visual, tabular, numerical, and document formats.

---

## 2. Invariant Verification Checklist

| Invariant / Requirement | Verified Value / Property | Status |
|---|---|:---:|
| **Whole Field Pixel Exhaustiveness** | $\text{Tissue } (623,432) + \text{Void } (71,774) + \text{Artefact } (28) + \text{Unclassified } (3,134) = 698,368$ | **VERIFIED (0 px error)** |
| **Category Mutual Exclusivity** | All 6 pairwise intersections between partition masks evaluate to strictly 0 pixels | **VERIFIED (0 px overlap)** |
| **Tissue Decomposition Exhaustiveness** | $\text{Consensus } (119,379) + \text{AI-Only } (35,487) + \text{Collagen-Only } (17,308) + \text{Neither } (451,258) = 623,432$ | **VERIFIED (100.00% of } T)$ |
| **Spatial Concordance Identity** | $\text{Dice} = 0.8189$, $\text{IoU} = 0.6934$, satisfying $\text{Dice} \equiv \frac{2 \times \text{IoU}}{1 + \text{IoU}}$ | **VERIFIED** |
| **Model Weight Immutability** | Baseline checkpoint SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | **FROZEN & UNCHANGED** |
| **Cross-Format Report Parity** | JSON (`v4_analysis_report.json`), CSV (`v4_measurements_summary.csv`), and PDF table match exactly | **VERIFIED** |
| **No Hallucinated Compartments** | Glomerular, tubular, and vascular masks remain strictly marked as `UNAVAILABLE` | **VERIFIED** |
| **Physical Area Non-Invention** | Metric area ($\text{mm}^2$) remains marked as `UNAVAILABLE` due to absent spatial calibration | **VERIFIED** |
| **Automated Test Suite** | 11 unit & regression tests executed via pytest: 11 passed, 0 failed in 17.59s | **100% PASS** |

---

## 3. Authoritative Partition & Mask Inventory

| Mask Name | Pixel Count | Fraction of Field | NPY SHA-256 Hash | PNG SHA-256 Hash |
|---|---:|---:|---|---|
| `tissue_mask` | 623,432 | 89.2698% | `044b1ef8530c383f9e015cd17bb553cafb673090e0c7ba9a72dcecefa2023be4` | `70c802297f640e75a8e09f0b5f05564739bf91809afa74d48df1c8a2233b6a82` |
| `lumen_void_mask` | 71,774 | 10.2774% | `4887393309bc3e5d9c99066779909bb851dceed171704b6ccac16b8a17137feb` | `2de149d8eb0489f9b24bdb626f5a627e80d5a93abbc74e6c65a64d4ee6b6ee61` |
| `dark_artefact_mask` | 28 | 0.0040% | `ecf0f135b1a7f6e2e56f45f7fde831f9ab6f9e801e01731e201dc52f0aa99867` | `4b1e0cddca0ee15cdd09fe9ff1c15bace336901c157ec458b3c50a5cefedadbf` |
| `unclassified_boundary_mask` | 3,134 | 0.4488% | `7fb1666866dffa32095eea609a7cbd310ed87d4ad6446efb36a4e9756b1e3959` | `3ec9be905f3785383373c7543f2f5119ad08c67241bafacd99308ef9d4f40765` |
| `ai_in_tissue_mask` | 154,866 | 22.1754% | `64918b94a83e57c7f7f025b0dbbc81c5b164be804e711ec9ae10a0b2557f62dc` | `2aa50297011abe68558ba7cccdce153f5a880260bce3443b5927a9a6a3fc9424` |
| `collagen_in_tissue_mask` | 136,687 | 19.5723% | `70984e12f3be33d8399625286e4e967ed5edb9082231eeb1edd987d3db3e9db7` | `5c0b0146739040f62cc6b6496bd61d8c404894b6690f9784416f3328460098c1` |
| `consensus_fibrosis_mask` | 119,379 | 17.0940% | `2853eb58a243dd7e48fbba58eb50dd410ff1c2bc0f553067741defcb3c443768` | `b2986abad0e2892b8db25d0513a22c67747620ba1da714d2f52a4e8f19c49d0b` |
| `ai_only_mask` | 35,487 | 5.0814% | `92792dc21770a78b0de4aead6796499a31f8e94b5d65bdc7a32295f85767c54f` | `dd880693734a54429adb67df0c1ce2fe80296422ba0ee86aa4db5571df6ab033` |
| `collagen_only_mask` | 17,308 | 2.4783% | `c59a654a760f78165e3fba5e3638e27c6cb8fc3f2d431f079602f2ca522a416f` | `942e47680c17e6d58ae012e03237a34669a29b186c9998ebe47a2b5b1400d02b` |
| `neither_detected_mask` | 451,258 | 64.6161% | `afb0094c2e7cb78db0c77461887d0cee8e167b31c2c2e6115d2b44f29334336d` | `5d0e24b1f4eaea5eae7d68371ab1380ef2a24da9931413c3b0c7dacb0e0dac73` |

---

## 4. Release Directory Structure

```
V4_Independent_Research/
├── releases/
│   └── V4_STAGE2_1_1_PIXEL_ACCOUNTING/
│       ├── V4_STAGE2_1_1_ACCOUNTING_ROOT_CAUSE.md
│       ├── V4_STAGE2_1_1_PIXEL_PARTITION.csv
│       ├── V4_STAGE2_1_1_MASK_HASHES.csv
│       ├── V4_STAGE2_1_1_TEST_REPORT.md
│       └── V4_STAGE2_1_1_FINAL_CLOSEOUT.md
└── outputs/
    └── V4_STAGE2_1_1_CORRECTED/
        ├── v4_summary_panel.png
        ├── v4_evaluation_report.pdf
        ├── v4_analysis_report.json
        ├── v4_measurements_summary.csv
        └── masks/
            ├── tissue_mask.npy / .png
            ├── lumen_void_mask.npy / .png
            ├── dark_artefact_mask.npy / .png
            ├── unclassified_boundary_mask.npy / .png
            ├── ai_in_tissue_mask.npy / .png
            ├── collagen_in_tissue_mask.npy / .png
            ├── consensus_fibrosis_mask.npy / .png
            ├── ai_only_mask.npy / .png
            ├── collagen_only_mask.npy / .png
            ├── neither_detected_mask.npy / .png
            ├── ai_fibrosis_prob.npy / _16bit.png
            └── tissue_overlay.png
```

---

## 5. Regulatory Non-Claims & Scientific Governance

1. **Research Use Only**: This software is strictly for investigative, non-clinical research. Not for patient diagnosis, staging, or treatment selection.
2. **No Pathologist Reference**: Algorithmic metrics represent computational optical density and neural network pattern matching. They do NOT represent ground-truth histopathology.
3. **No Retraining**: All models and checkpoints remain completely frozen.
