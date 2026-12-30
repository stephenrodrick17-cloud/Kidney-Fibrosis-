# RENALFIBRO-AI V3-F1.2 — CHECKPOINT & FROZEN ASSET CRYPTOGRAPHIC INTEGRITY AUDIT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_2_CHECKPOINT_INTEGRITY.md`  
**Audit Date (UTC):** `2026-11-20T05:42:00Z`  
**Audit Mode:** Strictly Read-Only (Zero Checkpoints, Scripts, or Historical Reports Modified)  
**Machine-Readable Companion:** [`V3F1_2_ASSET_HASH_MANIFEST.csv`](file:///D:/patent/RenalFibro_AI_v2/V3F1_2_ASSET_HASH_MANIFEST.csv)

---

## 1. OBJECTIVE & SCOPE

This audit resolves all questions regarding the SHA-256 cryptographic integrity of the frozen model checkpoints (specifically Phase C U-Net seed `20261122` and its companion files) by locating the authoritative original Phase A and Phase C records, comparing them against the V3-F1 and V3-F1.1 hash manifests, and recalculating SHA-256 digests directly from the raw files on disk.

---

## 2. DIRECT SHA-256 VERIFICATION TABLE (ALL FROZEN ASSETS & PHASE C RECORDS)

All SHA-256 hashes below were computed directly from the byte streams on disk via `hashlib.sha256` on `2026-11-20T05:39:00Z`.

| Asset | Authoritative Historical Hash | Current File Hash | Match | File Path |
| :--- | :--- | :--- | :---: | :--- |
| **`checkpoint_best.pt`** (Phase A Frozen U-Net, seed `20261116`) | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` *(from `renfast_baseline_run/run_metadata.json:5`, `PHASEC_VERIFICATION.json:5`, `PHASEC_REPORT.md:86`)* | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` |
| **`PHASEC_UNET_seed_20261122_checkpoint.pt`** (Phase C U-Net Member 2, seed `20261122`) | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` *(from `PHASEC_UNET_seed_20261122_metadata.json:14`, `PHASEC_VERIFICATION.json:7`, `PHASEC_REPORT.md:84`, `PHASEC_README.md:41`)* | `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt` |
| **`PHASEC_UNET_seed_20261123_checkpoint.pt`** (Phase C U-Net Member 3, seed `20261123`) | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` *(from `PHASEC_UNET_seed_20261123_metadata.json:14`, `PHASEC_VERIFICATION.json:8`, `PHASEC_REPORT.md:85`, `PHASEC_README.md:42`)* | `0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt` |
| **`frozen_model_state.pt`** (Stage 1d Legacy Visium MLP Probe) | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` *(from `STAGE3B_DATA_PERMISSION_AUDIT.md:191`, `STAGE4A_CHECKPOINT_HASH_VERIFICATION.txt:25`)* | `c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53` | **MATCH** (`VERIFIED`) | `D:\patent\stage1d_freeze\frozen_model_state.pt` |
| **`resnet50-11ad3fa6.pth`** (Cached Torchvision ImageNet-1K V2 Backbone) | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` *(official Torchvision filename prefix `11ad3fa6` & `03_EXISTING_MODEL_CHECKPOINT_AUDIT.md:46`)* | `11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca` | **MATCH** (`VERIFIED`) | `D:\patent\stage1_expression\model_cache\checkpoints\resnet50-11ad3fa6.pth` |
| **`PHASEC_ood_feature_stats.json`** (Phase C RGB OOD Reference Stats) | `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` *(from `STAGE2_SCIENTIFIC_READINESS_AUDIT.md:90`, `STAGE5A_CHECKPOINT_HASH_VERIFICATION.txt:40`)* | `b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json` |
| **`PROTO_VALIDATE.py`** (Frozen Prototype Validation Script) | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` *(from `STAGE3C_TEST_RESULTS.md:66`, `STAGE4A_TEST_RESULTS.md:71`)* | `0690093a6ba110b828f8cbe32c1ab4e92859e52e3dda92bcf876ca9815b95b73` | **MATCH** (`VERIFIED`) | `D:\patent\prototype\PROTO_VALIDATE.py` |
| **`PROTO_TESTS.py`** (Frozen Prototype Regression Test Script) | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` *(from `STAGE3C_TEST_RESULTS.md:67`, `STAGE4A_TEST_RESULTS.md:72`)* | `4114a889395674b23dea258f32d05ae0ae234896355e7a334f59973025170d07` | **MATCH** (`VERIFIED`) | `D:\patent\prototype\PROTO_TESTS.py` |
| **`PHASEC_UNET_seed_20261122_metadata.json`** *(Phase C JSON sidecar for seed 20261122)* | `b72daa0173d18e9e1b4cff11f3a3a6b301e572af25a115759e5c6ff6b9689677` *(from `patent_prep/PATENT_VERIFICATION.md:75`)* | `b72daa0173d18e9e1b4cff11f3a3a6b301e572af25a115759e5c6ff6b9689677` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_metadata.json` |
| **`PHASEC_UNET_seed_20261123_metadata.json`** *(Phase C JSON sidecar for seed 20261123)* | `b44884d42159416bf1573038414daeac97a9cf35fba5cd76ed9ce90c994186cb` *(from `patent_prep/PATENT_VERIFICATION.md:76`)* | `b44884d42159416bf1573038414daeac97a9cf35fba5cd76ed9ce90c994186cb` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_metadata.json` |
| **`PHASEC_VERIFICATION.json`** *(Phase C Independent Recomputation Record)* | `397dd5e42442965aaea189a3657e4a9c9346c49e3dc3eb922c1a92596209c8dc` *(from `patent_prep/PATENT_VERIFICATION.md:72`)* | `397dd5e42442965aaea189a3657e4a9c9346c49e3dc3eb922c1a92596209c8dc` | **MATCH** (`VERIFIED`) | `D:\patent\stage2A_audit\PHASEC_VERIFICATION.json` |
| **`m2t49zf6xr-1.zip`** *(Original Local RENFAST Archive)* | `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e` *(from `PHASEC_VERIFICATION.json:4`, `PHASEC_README.md:18`)* | `f796f0fa585701d66bd8f6b0ed096bb30f4376eff3359cb32ccbf1fd64d08a4e` | **MATCH** (`VERIFIED`) | `D:\patent\m2t49zf6xr-1.zip` |
| **`PROTO_QUANTIFY.py`** *(Legacy Prototype CLI Script — outside the 8 V3-F1 frozen assets)* | `a1390e8c...` *(pre-2026-11-18 Phase 1 baseline noted in `STAGE3B_DATA_PERMISSION_AUDIT.md:194`)* | `0b1f03f39006b0f90b4111be8c6821c0ae8544f08c41465fc529950be9b02c57` | **MISMATCH** *(Historical Pre-Stage-3B Edit)* | `D:\patent\prototype\PROTO_QUANTIFY.py` |

---

## 3. FORENSIC RESOLUTION OF SEED `20261122` RECORDS

### 3.1 Authoritative Phase C Records for Seed `20261122`
1. **Primary Metadata Record (`D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_metadata.json`, written `2026-11-16T16:06:36Z`):**
   - Line 13: `"checkpoint": "PHASEC_UNET_seed_20261122_checkpoint.pt"`
   - Line 14: `"checkpoint_sha256": "df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b"`
2. **Independent Phase C Verification Record (`D:\patent\stage2A_audit\PHASEC_VERIFICATION.json`, written `2026-11-16T16:29:02Z`):**
   - Lines 6–9: `"ensemble_checkpoint_sha256": ["df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b", "0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38"]`
3. **Phase C Narrative Reports (`PHASEC_REPORT.md:84` and `PHASEC_README.md:41`, written `2026-11-16`):**
   - Both record `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`.
4. **V3-F1 and V3-F1.1 Manifests (`V3F1_TEST_RESULTS.md:57,117`, `tests/unit/test_v3f1_evaluation_workflow.py:177`, `tests/unit/test_v3f1_1_forensic_reconciliation.py:124`):**
   - All record `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`.
5. **Actual File on Disk (`D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt`):**
   - Size: `31,059,865` bytes; modification time: `2026-11-16T16:04:14.034981+00:00` (`2026-11-16 21:34:14+05:30`).
   - Direct SHA-256: `df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b`.

### 3.2 Root Cause of Any Apparent Seed `20261122` Hash / Provenance Confusion
An exhaustive regex scan of all `64`-character hexadecimal digests across `D:\patent\` identified **two** distinct documentary phenomena associated with `PHASEC_UNET_seed_20261122`:

1. **Different File (`.json` Metadata Sidecar vs. `.pt` Binary Checkpoint in `PATENT_VERIFICATION.md`):**
   - In `D:\patent\patent_prep\PATENT_VERIFICATION.md` (line 75), the table of inspected text/JSON files records:
     `PHASEC_UNET_seed_20261122_metadata.json` $\rightarrow$ `b72daa0173d18e9e1b4cff11f3a3a6b301e572af25a115759e5c6ff6b9689677`.
   - Direct SHA-256 calculation proves `b72daa01...` is the exact digest of the `834`-byte JSON metadata file (`PHASEC_UNET_seed_20261122_metadata.json`), whereas `df33949e...` (recorded inside that very JSON file at line 14 and in `PATENT_DISCLOSURE_CHECKLIST.md:23`) is the exact digest of the `31,059,865`-byte PyTorch checkpoint (`PHASEC_UNET_seed_20261122_checkpoint.pt`).
   - **Cause Classification:** **A different file (`_metadata.json` vs. `_checkpoint.pt`)** — both files are bit-for-bit intact and mutually consistent (`PHASEC_UNET_seed_20261122_metadata.json` embeds the exact hash of `PHASEC_UNET_seed_20261122_checkpoint.pt`).
2. **PRNG Seed Integer `20261122` Misread as a Calendar Date in Early Audits:**
   - The filename substring `20261122` is an 8-digit integer random seed (`PHASEC_run.py:38`: `TRAIN_SEEDS = (20261122, 20261123)`), not a `2026-11-22` creation timestamp. The checkpoint was written on `2026-11-16T16:04:14Z` and has never been overwritten.

---

## 4. INTEGRITY VERDICT BY ASSET

- **8 / 8 V3-F1 & V3-F1.1 Frozen Assets (`checkpoint_best.pt`, `PHASEC_UNET_seed_20261122_checkpoint.pt`, `PHASEC_UNET_seed_20261123_checkpoint.pt`, `frozen_model_state.pt`, `resnet50-11ad3fa6.pth`, `PHASEC_ood_feature_stats.json`, `PROTO_VALIDATE.py`, `PROTO_TESTS.py`):** **`VERIFIED_ENGINEERING`** — 100% bit-for-bit match against all authoritative creation records.
- **4 / 4 Supporting Phase C / Archive Records (`PHASEC_UNET_seed_20261122_metadata.json`, `PHASEC_UNET_seed_20261123_metadata.json`, `PHASEC_VERIFICATION.json`, `m2t49zf6xr-1.zip`):** **`VERIFIED_ENGINEERING`** — 100% bit-for-bit match against `PATENT_VERIFICATION.md` and `PHASEC_README.md`.
- **Legacy `D:\patent\prototype\PROTO_QUANTIFY.py` (Not in the 8-asset V3-F1 manifest, but tracked in git):** Modified on `2026-11-18T09:21:38Z` (`14:51:38+05:30`) prior to Stage 3B (`git status: M ../prototype/PROTO_QUANTIFY.py`), as previously disclosed in `STAGE3B_DATA_PERMISSION_AUDIT.md:194` and `STAGE5A_PREFLIGHT_AND_BUG_REPRODUCTION.md:21`.
