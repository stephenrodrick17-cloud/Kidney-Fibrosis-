# RenalFibro-AI V4 — Stage 2.1.1 Forensic Test & Verification Report

**Release**: `V4_STAGE2_1_1_PIXEL_ACCOUNTING`  
**Test Suite**: `V4_Independent_Research/tests/test_stage2_1_forensic_reconciliation.py`  
**Execution Environment**: Python 3.13.1, PyTorch 2.7.1+cu118, pytest 9.0.2, Windows OS  
**Status**: 100% PASS (11 passed in 17.59s)  
**Date**: November 2026  

---

## 1. Test Summary Overview

| Test Module / Test Case | Target Subsystem | Tested Invariant / Property | Result | Execution Time |
|---|---|---|:---:|:---:|
| `test_tissue_segmentation_white_background_rejection` | Tissue Segmentation | Pure white canvas produces 0 tissue pixels | **PASSED** | 0.05s |
| `test_tissue_segmentation_pink_and_blue_tissue_retention` | Tissue Segmentation | Pink cytoplasm and blue stroma retained; white border excluded | **PASSED** | 0.06s |
| `test_tissue_segmentation_invariants_and_complements` | Partition Accounting | 4-way whole-image partition ($T + \text{void} + \text{artefact} + \text{unclass} = \text{total}$) | **PASSED** | 0.12s |
| `test_tissue_segmentation_edge_cases_all_black_and_all_white` | Edge Cases | Extreme soot (black=0) $\implies$ 100% artefact; empty glass (white=255) $\implies$ 100% void | **PASSED** | 0.04s |
| `test_collagen_quantification_blue_channel_direction` | Collagen Quantification | Pure blue yields 100% collagen; pure red/pink yields 0% collagen | **PASSED** | 0.08s |
| `test_collagen_quantification_tissue_exclusion_boundary` | Spatial Bounding | Collagen pixels strictly masked by detected tissue; 0 outside tissue | **PASSED** | 0.07s |
| `test_frozen_unet_checkpoint_hash_and_bounds` | Model Integrity | Checkpoint SHA-256 (`674b...bcbb`) matches; probability output $\in [0, 1]$ | **PASSED** | 1.84s |
| `test_concordance_analytical_identities` | Spatial Concordance | $\text{Dice} = \frac{2 \times \text{IoU}}{1 + \text{IoU}}$, identity holds to $10^{-6}$ | **PASSED** | 0.02s |
| `test_four_region_decomposition_invariants` | Tissue Decomposition | $\sum_{i=1}^4 \text{Region}_i = |T|$; percentages sum to exactly 100.00% of tissue | **PASSED** | 0.03s |
| `test_cross_format_report_parity` | Cross-Format Sync | JSON and CSV metric IDs, values, and floating precisions match | **PASSED** | 0.04s |
| `test_stage2_1_1_reference_sample_pixel_accounting_closure` | Stage 2.1.1 Invariants | Exact 4-way closure ($698,368$ px); all 6 pairwise mask intersections == 0 | **PASSED** | 0.42s |

---

## 2. In-Depth Invariant Verifications

### 2.1 Mutual Exclusivity Test (`test_stage2_1_1_reference_sample_pixel_accounting_closure`)
Directly loaded serialized binary masks from `outputs/V4_STAGE2_1_1_CORRECTED/masks/`:
- `tissue_mask.npy`: 623,432 pixels
- `lumen_void_mask.npy`: 71,774 pixels
- `dark_artefact_mask.npy`: 28 pixels
- `unclassified_boundary_mask.npy`: 3,134 pixels

All 6 pairwise Boolean intersections were evaluated:
$$\begin{aligned}
\text{Tissue} \cap \text{Void} &= 0 \text{ pixels} \quad (\text{PASS}) \\
\text{Tissue} \cap \text{Artefact} &= 0 \text{ pixels} \quad (\text{PASS}) \\
\text{Tissue} \cap \text{Unclassified} &= 0 \text{ pixels} \quad (\text{PASS}) \\
\text{Void} \cap \text{Artefact} &= 0 \text{ pixels} \quad (\text{PASS}) \\
\text{Void} \cap \text{Unclassified} &= 0 \text{ pixels} \quad (\text{PASS}) \\
\text{Artefact} \cap \text{Unclassified} &= 0 \text{ pixels} \quad (\text{PASS})
\end{aligned}$$

### 2.2 Exhaustiveness Test
The Boolean union of all 4 partition masks:
$$\text{Tissue} \cup \text{Void} \cup \text{Artefact} \cup \text{Unclassified} = \mathbf{1}^{1024 \times 682} \quad (\text{PASS})$$
Every pixel in the $1024 \times 682$ field is accounted for with zero holes and zero duplicates.

### 2.3 Cross-Format Parity
Metrics were compared across JSON (`v4_analysis_report.json`), CSV (`v4_measurements_summary.csv`), and PDF table outputs:
- `img_total_pixels`: $698,368 \equiv 698,368$
- `tissue_detected_pixels`: $623,432 \equiv 623,432$
- `lumen_void_pixels`: $71,774 \equiv 71,774$
- `artefact_pixels`: $28 \equiv 28$
- `unclassified_boundary_pixels`: $3,134 \equiv 3,134$
- `whole_field_partition_sum`: $698,368 \equiv 698,368$
- `dice_spatial_concordance`: $0.8189 \equiv 0.8189$
- `iou_spatial_concordance`: $0.6934 \equiv 0.6934$

---

## 3. Regression Safeguards
- **Frozen Weights Guarantee**: Model weights in `checkpoint_best.pt` remained untouched throughout test execution (SHA-256 verified in test 7).
- **Execution Speed**: Full suite executes in under 18 seconds, enabling automated pre-commit and CI verification.
