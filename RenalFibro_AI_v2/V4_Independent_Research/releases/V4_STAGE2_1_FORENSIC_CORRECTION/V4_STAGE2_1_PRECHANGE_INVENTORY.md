# RenalFibro-AI V4 — Stage 2.1 Pre-Change Forensic Inventory
**Execution Timestamp**: 2026-11-21T09:42:00+05:30  
**Audit Scope**: Pre-change snapshot of codebase, frozen model checkpoints, evaluation artifacts, and test sample state.  
**Release Directory**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\releases\V4_STAGE2_1_FORENSIC_CORRECTION\`

---

## 1. Source Revision & Git State

- **Repository Root**: `D:\patent\RenalFibro_AI_v2\`
- **V4 Subdirectory**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\`
- **Git Commit (HEAD)**: `d8300e92511fcc1f627d82bc0795e543b3b66eab`
- **Working Tree State**: Clean relative to frozen assets; uncommitted files in V4 development space preserved.

---

## 2. Target Sample Identification

- **Sample File**: `media_1795233174672_824b6430.jpg`
- **Source Path**: `C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795233174672_824b6430.jpg`
- **File Size**: 301,480 bytes
- **SHA-256**: `3f2ce0452a51ae3ce010be32264fdc4cd4145f6b72c79fddc34213a93dc52530`
- **Dimensions**: $1024 \times 682 \times 3$ RGB ($698,368$ total pixels)
- **Stain Stated**: Synthetic Masson's Trichrome style renal cortical biopsy field.
- **Original Run Folder**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\outputs\v4_test_sample_824b6430\`
- **Original Evaluation Script**: `D:\patent\RenalFibro_AI_v2\V4_Independent_Research\scripts\run_v4_evaluation.py`

---

## 3. Pre-Change Artifacts Inventory

| Asset Type | Location | Storage Mode | Description / Content |
|---|---|---|---|
| **Input Image** | `.../.user_uploaded/media_...824b6430.jpg` | Persisted Disk | Raw input JPEG |
| **Analysis JSON** | `outputs/v4_test_sample_824b6430/v4_analysis_report.json` | Persisted Disk | Original run numerical report |
| **Measurements CSV** | `outputs/v4_test_sample_824b6430/v4_measurements_summary.csv`| Persisted Disk | Flat tabular summary of metrics |
| **Visual Dashboard Panel** | `outputs/v4_test_sample_824b6430/v4_summary_panel.png` | Persisted Disk | 8-panel diagnostic dashboard |
| **Tissue Mask** | In-memory during script execution | Re-evaluated | Evaluated via `TissueSegmentationModule` |
| **Collagen Mask** | In-memory during script execution | Re-evaluated | Evaluated via `quantify_collagen_staining` |
| **AI Prob & Mask** | In-memory during script execution | Re-evaluated | Evaluated via `predict_probability_map` |
| **Concordance Mask** | In-memory during script execution | Re-evaluated | Evaluated via script boolean logic |
| **Decomposition Masks**| In-memory during script execution | Re-evaluated | Evaluated via script boolean logic |

*Note: Raw binary masks in the initial run were evaluated on demand and visualised in the 8-panel dashboard. Stage 2.1 will explicitly persist each individual mask as a verifiable numerical `.npy` and image artifact.*

---

## 4. Frozen Asset Integrity Snapshot

All frozen checkpoints and configuration files match authoritative baselines bit-for-bit:

1. **Frozen Baseline Checkpoint**: `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`  
   - SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` (Verified Match)
2. **Frozen Ensemble Seed 20261122**: `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt`  
   - SHA-256: `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` (Verified Match)
3. **Frozen Ensemble Seed 20261123**: `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt`  
   - SHA-256: `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` (Verified Match)
4. **Frozen OOD Feature Stats**: `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json`  
   - SHA-256: `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` (Verified Match)

---

## 5. Snapshot Preservation

A complete verbatim copy of the pre-change source code and outputs has been deposited in:  
`D:\patent\RenalFibro_AI_v2\V4_Independent_Research\releases\V4_STAGE2_1_FORENSIC_CORRECTION\prechange_snapshot\`
