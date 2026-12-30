# RENALFIBRO-AI V3-F1.2 — FINAL FORENSIC CLOSE-OUT REPORT

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Document:** `V3F1_2_FINAL_CLOSEOUT.md`  
**Close-Out Date (UTC):** `2026-11-20T05:46:00Z`  
**Audit Mode:** Strictly Read-Only Close-Out (Zero Models Trained, Zero Weights/Thresholds Altered, Zero Source/Test Edits)

---

## 1. EXECUTIVE CLOSE-OUT SUMMARY

Stage V3-F1.2 completed a strictly read-only forensic close-out of Stage V3-F1 and Stage V3-F1.1. Every checkpoint hash, test count, cohort identity classification, reference-mask provenance record, OOD domain calculation, KPMP whole-slide calibration transform, physical area conversion, and stratified evaluation metric has been reconciled directly against raw files on disk.

---

## 2. FORMAL CLAIM CLASSIFICATION TABLE (MANDATORY DECISION CATEGORIES)

Per V3-F1.2 governance rules, each major project claim is assigned one of five strict statuses (`VERIFIED_ENGINEERING`, `VERIFIED_COMPUTATIONAL`, `EXPLORATORY_ONLY`, `UNRESOLVED`, `NOT_SUPPORTED`), without using the unqualified word "VALIDATED":

| # | Claim / System Component | Assigned Status | Exact Scope, Reference, Samples & Conditions |
| :-: | :--- | :---: | :--- |
| 1 | **Cryptographic immutability of all 8 V3-F1/V3-F1.1 frozen assets** (`checkpoint_best.pt`, `PHASEC_UNET_seed_20261122_checkpoint.pt`, `PHASEC_UNET_seed_20261123_checkpoint.pt`, `frozen_model_state.pt`, `resnet50-11ad3fa6.pth`, `PHASEC_ood_feature_stats.json`, `PROTO_VALIDATE.py`, `PROTO_TESTS.py`) + 4 Phase C/archive files | **`VERIFIED_ENGINEERING`** | Direct `hashlib.sha256` calculation matches authoritative creation records (`run_metadata.json`, `PHASEC_UNET_seed_*_metadata.json`, `PHASEC_VERIFICATION.json`, `PATENT_VERIFICATION.md`) bit-for-bit (`12/12` match). Apparent confusion over seed `20261122` in `PATENT_VERIFICATION.md:75` is traced to hashing the `834`-byte JSON sidecar (`b72daa01...`) vs. the `31,059,865`-byte `.pt` checkpoint (`df33949e...`). |
| 2 | **Test-count reconciliation across V3-F1 (`115` pytest / `131` total), full 19-file suite (`120` pytest / `136` total), and current live disk state (`114` pytest / `130` total)** | **`VERIFIED_ENGINEERING`** | Live `pytest --collect-only` (`114/114` passing) + `PROTO_TESTS.py` (`14/14` passing) + `SCRATCH_TESTS.py` (`2/2` passing) = `130/130` passing. The `-1` net pytest difference vs. V3-F1 (`115 -> 114`) is caused by `tests/unit/test_stage4a_output_consistency.py` (`6` tests) being truncated to `0` bytes on disk at `2026-11-20T03:57:26Z` while `tests/unit/test_v3f1_1_forensic_reconciliation.py` added `5` tests ($115 - 6 + 5 = 114$). The intact `10,465`-byte Stage 4A test file (`fce3cde6...`) is preserved in the Stage 5A preflight backup ZIP. |
| 3 | **Cohort identity stratification ($N=20$ images = `8` verified KPMP patients + `8` RENFAST filename-family clusters + `4` unknown-identity user uploads)** | **`VERIFIED_COMPUTATIONAL`** | KPMP participant/slide IDs verified against `PHASEB_region_manifest.csv`, `PHASEB_slide_audit.csv`, and local `.svs` headers (`1` region per participant across `8` slides). RENFAST patient IDs and user-upload patient/slide IDs are omitted in source archives. |
| 4 | **Category A — Frozen RENFAST U-Net agreement against dataset-supplied `REFERENCE_MASK` (`MANUAL_FIBROSIS`) on $N=8$ RENFAST test patches (1 per filename family)** | **`VERIFIED_COMPUTATIONAL`** | Recomputed directly from `checkpoint_best.pt` (`threshold=0.50`) against `FIBROSIS_TEST/MANUAL_FIBROSIS/*.tif` on $N=8$ test patches (`1004762`..`1004790`): whole-canvas macro Dice $= 0.9191 \pm 0.0428$ (pop) / $\pm 0.0458$ (sample), IoU $= 0.8531 \pm 0.0697$ (pop) / $\pm 0.0745$ (sample), Precision $= 0.8854$, Recall $= 0.9634$. Evaluates replication of uncertified dataset reference masks, **not** clinical diagnostic accuracy. |
| 5 | **Category B — Algorithmic overlap and discordance between frozen U-Net and classical Ruifrok–Johnston OD + Lab-Otsu collagen quantification ($N=20$ images)** | **`VERIFIED_COMPUTATIONAL`** | Recomputed on `eligible_tissue` denominator across $N=20$ images: RENFAST ($N=8$) macro Dice $= 0.9073 \pm 0.0189$ (pop) / $\pm 0.0202$ (sample); User Scratch ($N=4$) Dice $= 0.4777 \pm 0.1746$ (pop); KPMP ($N=8$) Dice $= 0.3568 \pm 0.3622$ (pop); Overall ($N=20$) Dice $= 0.6012 \pm 0.3509$ (pop) / $\pm 0.3600$ (sample), mean disagreement $= 5.57 \pm 7.63\text{ pp}$ (pop) / $\pm 7.82\text{ pp}$ (sample) (correcting the hand-estimated `6.94 ± 8.16 pp` and overall SDs in V3-F1.1). |
| 6 | **OOD pixel-domain reconciliation (`7e638a91`: Case A whole-canvas $z = +3.0860$ `UNUSUAL` vs. Case B foreground-only $z = +2.8787$ `IN_RANGE`, and 3 User Scratch flips across $N=20$)** | **`VERIFIED_COMPUTATIONAL`** | Exact mathematical reproduction from `media_1795087389635_7e638a91.jpg` (`ee610e71...`) and `PHASEC_ood_feature_stats.json` (`b4c74547...`). Proves `qc_engine.py:298–299` (Case A) matches `PHASEC_run.py:658–664` training fit, whereas `run_v3f1_evaluation.py:395–402` (Case B) introduced a foreground-masking domain mismatch that flips `V3F1_USER_001`, `V3F1_USER_002`, and `V3F1_USER_004`. |
| 7 | **KPMP physical calibration provenance, slide-ID correction (`V3F1_KPMP_005..008`), Level 2 $\to$ Level 0 coordinates, and $519 \to 512$ rescaled physical areas ($\text{mm}^2$)** | **`VERIFIED_COMPUTATIONAL`** | All 8 KPMP `.svs` files verified via `openslide.OpenSlide` (native MPP $0.2527\ \mu\text{m}$, Level 2 downsample $16.0014\times\text{--}16.0047\times$, `0 px` coordinate error). Reconciled 4 mistranscribed slide IDs and copy-pasted MPPs on `V3F1_KPMP_005..008` in `run_v3f1_evaluation.py` and quantified the $-2.679\%\text{ to }-2.716\%$ area underestimation caused by omitting the $519/512$ resize factor. |
| 8 | **Category C — External KPMP patient-level fibrosis distributions ($N=8$ verified participants)** | **`EXPLORATORY_ONLY`** | Patient-level AI fibrosis mean $= 4.47\%$ (median $0.49\%$, pop SD $6.72\%$, sample SD $7.19\%$), true rescaled AI fibrosis area mean $= 0.1953\ \text{mm}^2$ (range $0.0000\text{--}0.8693\ \text{mm}^2$) on $N=8$ KPMP participants. Strictly `EXPLORATORY_ONLY` because $8/8$ ($100\%$) are flagged `UNUSUAL` OOD ($|z| = 3.70\text{--}5.14 > 3.0$) and lack pathologist fibrosis reference masks on KPMP TRI slides. |
| 9 | **Dimensionless pixel-level fibrosis & collagen visualization on uncalibrated or in-distribution research images** | **`EXPLORATORY_ONLY`** | Permitted for exploratory research visualization ($10/20$ eligible under historical Case B OOD; $9/20$ eligible under canonical Case A OOD) with explicit `SCRATCH_UNCALIBRATED` / `RESEARCH USE ONLY` disclaimers and suppressed physical $\text{mm}^2$ values. |
| 10 | **RENFAST and KPMP commercial/patent-filing dataset licensing clearance, RENFAST annotator credentials, and RENFAST physical pixel spacing** | **`UNRESOLVED`** | Local archives contain no signed DUA, archived written owner permission, per-mask pathologist credentials, or RENFAST hardware MPP metadata (`STAGE3B_DATA_PERMISSION_AUDIT.md`, `V3F1_1_REFERENCE_MASK_PROVENANCE.md`). |
| 11 | **External metrological accuracy of scanner header MPP tags (`openslide.mpp-x/y = 0.2527`)** | **`UNRESOLVED`** | SVS header tags provide nominal optical pixel spacing for software calibration arithmetic, but external metrological accuracy against a physical NIST-traceable stage micrometer on the same slide is unverified. |
| 12 | **Renal compartment segmentation (cortex, medulla, glomeruli, tubules, vessels, interstitium) and compartment-specific fibrosis quantification** | **`NOT_SUPPORTED`** | Architecture and trainer scaffolds exist (`src/tissue_segmentation/`), but `0` trained or validated compartment checkpoints exist on disk. All compartment metrics must remain `UNAVAILABLE`. |
| 13 | **Predicting or inferring transcriptomic gene expression from histology images, or claiming clinical / Banff `ci` / IFTA diagnostic validity** | **`NOT_SUPPORTED`** | Stage 1d image-to-gene probe failed cross-participant validation (`Spearman = 0.1154` FAIL) and is permanently disabled (`MultimodalPredictionDisabledError`). Zero clinical, diagnostic, or multi-pathologist consensus validation exists. |

---

## 3. EXPLICIT CLOSE-OUT DETERMINATIONS

### 3.1 What Is Verified
- **Cryptographic Asset Integrity:** All 8 frozen checkpoints/scripts in the V3-F1/V3-F1.1 manifest and all 4 Phase C metadata/archive files match their authoritative historical SHA-256 hashes bit-for-bit (`12/12` verified).
- **Test Suite Reproducibility & Discrepancy Root Cause:** All currently collected tests pass (`114/114` pytest + `14/14` `PROTO_TESTS.py` + `2/2` `SCRATCH_TESTS.py` = `130/130`). The exact 1-test difference relative to V3-F1 (`115` vs. `114`) is fully accounted for by `tests/unit/test_stage4a_output_consistency.py` (`6` tests, preserved in the Stage 5A backup ZIP) being truncated to `0` bytes on disk at `2026-11-20T03:57:26Z` after `tests/unit/test_v3f1_1_forensic_reconciliation.py` (`5` tests) was added.
- **Forensic & Mathematical Reproducibility:** All per-image and subgroup metrics across Categories A, B, and C, both Case A and Case B OOD $z$-scores across all 20 images, all 8 KPMP `.svs` OpenSlide headers and coordinate transforms, and all 8 rescaled physical areas ($\text{mm}^2$) are reproduced from source data and scripts.

### 3.2 What Remains Unresolved
1. **On-Disk Restoration of `tests/unit/test_stage4a_output_consistency.py`:** Left at `0` bytes during this read-only close-out to obey *"Do not modify tests to make counts match"*; ready for one-step restoration from `RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip` (`10,465` bytes, SHA-256 `fce3cde6...`) upon authorization.
2. **Evaluation Script Alignment (`scripts/run_v3f1_evaluation.py`):** The historical V3-F1 script still contains (a) foreground-masked OOD extraction (Case B) rather than canonical whole-canvas extraction (Case A), (b) four hardcoded non-existent slide IDs and copy-pasted MPPs for `V3F1_KPMP_005..008`, and (c) unrescaled Level 2 MPP instead of post-resize $\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times 519/512$. These were not edited in V3-F1.2 so historical outputs remain untouched.
3. **External Data Governance:** RENFAST and KPMP commercial/patent licensing documentation, RENFAST per-mask annotator credentials and physical MPP, KPMP Stage B2 pathologist annotations (`0/20` received), and external stage-micrometer calibration remain unresolved.

### 3.3 Which Historical Results Remain Reproducible
- **Phase A & Phase C Baseline Results (`PHASEC_VERIFICATION.json`):** `50`-image RENFAST test set frozen U-Net image-macro Dice (`0.9153306336`), colour-threshold family-macro Dice (`0.8249237312`), and 3-seed ensemble Brier score (`0.0466317452`) are bit-for-bit reproducible (`0.0` difference).
- **Stage V3-F0 Run (`v3rep_791507eff4e740`) & Stage V3-F1 Cohort Run (`V3F1_SAMPLE_MANIFEST.csv`):** All 20 per-image AI fractions, classical collagen fractions, algorithmic Dice/IoU, reference-mask Dice/IoU/Precision/Recall, and both Case A and Case B OOD $z$-scores are 100% reproducible from the unmodified source images and frozen checkpoints.

### 3.4 Which Claims Are Permitted vs. Prohibited
- **Permitted Claims:**
  - Software engineering verification of the modular v3 pipeline, multi-denominator accounting, streaming WSI tiling, container-tag MPP arithmetic, OOD/disagreement rejection gates, and SQLite hash-chain provenance (`VERIFIED_ENGINEERING`).
  - Benchmark replication of dataset-supplied `REFERENCE_MASK` annotations (`MANUAL_FIBROSIS`) on $N=8$ RENFAST filename-family clusters (whole-canvas macro Dice `0.9191`, eligible-tissue macro Dice `0.9255`) (`VERIFIED_COMPUTATIONAL`).
  - Algorithmic concordance between frozen U-Net and Ruifrok–Johnston OD collagen quantification on in-distribution RENFAST patches (macro Dice `0.9073`) vs. divergence on high-power glomerular fields and OOD KPMP slides (`VERIFIED_COMPUTATIONAL`).
  - Exploratory patient-level summary distributions on $N=8$ verified KPMP participants (`100%` flagged OOD and rejected from clinical reporting) (`EXPLORATORY_ONLY`).
- **Prohibited Claims:**
  - Claiming "20 independent patients" (only `8` verified patients exist in the 20-image cohort).
  - Claiming RENFAST `MANUAL_FIBROSIS` masks represent certified multi-pathologist clinical ground truth.
  - Pooling Categories A, B, and C into a single overall model accuracy score.
  - Claiming external metrological ground-truth calibration from unverified SVS header tags without a stage micrometer or without accounting for $519 \to 512$ crop rescaling.
  - Claiming validated renal compartment segmentation, Banff `ci` / IFTA grading, histology-to-gene expression prediction, or clinical/diagnostic device validation.

---

## 4. READINESS VERDICT & CONCISE RECOMMENDATION FOR NEXT STAGE

**Can the project safely proceed to the next scientific development stage?**  
**YES — CONDITIONALLY**, provided all downstream development and reporting enforce the three-category metric separation, preserve all frozen checkpoints untouched, and respect the `EXPLORATORY_ONLY` / `UNRESOLVED` boundaries above.

### Concise Actionable Recommendation (For Next Authorized Stage)
1. **Authorize a targeted maintenance patch (Stage V3-F1.3 / Preflight Cleanup)** to:
   - Restore the `10,465`-byte `tests/unit/test_stage4a_output_consistency.py` from `RenalFibro_AI_v2_preflight_backup_20261119_090701Z.zip` so the full 19-file pytest suite runs all `120` pytest tests (`136` total unique tests).
   - Update `scripts/run_v3f1_evaluation.py` (writing to a new versioned output manifest rather than overwriting `V3F1_SAMPLE_MANIFEST.csv`) to record both canonical whole-canvas OOD (`Case A`) and foreground-masked OOD (`Case B`), use the verified OpenSlide slide IDs (`S-2107-015180`, `S-2109-007005`, `S-2108-000599`, `S-2001-005361`) and Level 2 MPPs for `KPMP_005..008`, and apply the post-resize effective pixel spacing ($\text{MPP}_{\text{eff}} = \text{MPP}_{\text{L2}} \times 519/512$) for physical area conversion.
2. **Keep model training and external dataset downloads blocked** until legally archived dataset permissions (`CLEARED` status) and board-certified pathologist annotations with verified patient/slide linkage and calibrated pixel spacing are ingested into the dataset registry.
