# RenalFibro-AI — Full Project, Novelty & Patentability Report

**Prepared:** 2026-12-30  
**Scope:** `D:\patent\` (read-only analysis + approved safe cleanup)  
**Status:** Confidential internal report. Not legal advice. Patent NOT filed — do not publicly disclose.

---

## 1. What the project is

**RenalFibro-AI** is a research software platform for **automated analysis of stained renal (kidney) biopsy images**. Its operational core segments interstitial **fibrosis** with a frozen U-Net, quantifies **collagen-associated stain**, and reports results through a strict quality/calibration/provenance gate that can qualify, downgrade, or **refuse** a measurement.

- **Runnable application:** `D:\patent\RenalFibro_AI_v2\`
- **Language / runtime:** Python 3.13, PyTorch 2.7.1+cu118, Streamlit, SQLite
- **Target hardware:** Windows 11, NVIDIA RTX 3050 Laptop (4 GB VRAM)

---

## 2. Runnable architecture (what actually runs)

### 2.1 Entry points

| Entry point | Command | Purpose |
|---|---|---|
| Streamlit dashboard | `python -m streamlit run src/application/streamlit_app.py` | Main interactive research dashboard |
| Smoke demo | `python scripts/run_smoke_demo.py` | Offline end-to-end run → PDF/JSON/CSV/PNG/SQLite |
| Frozen evaluation | `python scripts/run_v3f1_evaluation.py` | Baseline U-Net + classical collagen on the 20-image cohort |
| Tests | `python -m pytest tests -c pyproject.toml -v` | Unit / integration / regression suite |

### 2.2 Call chain

```text
streamlit_app.py
 └─ application/streamlit_dashboard.py:main()
     └─ application/v3_orchestrator.py:run_v3_integrated_analysis()
         ├─ application/pipeline.py:run_analysis_pipeline()      # histology branch
         │   ├─ ingestion/loader.py                (image / WSI ingest, MPP calibration)
         │   ├─ quality_control/qc_engine.py        (15-check QC + stain gate + OOD screen)
         │   ├─ preprocessing/stain_deconv.py       (tissue & artefact masks)
         │   ├─ preprocessing/tiling.py             (tile / pad / reconstruct)
         │   ├─ tissue_segmentation/compartments.py (compartment masks; UNAVAILABLE by default)
         │   ├─ fibrosis_segmentation/baseline_loader.py (frozen U-Net, SHA-256 verified)
         │   ├─ collagen_quantification/quantifier.py    (Ruifrok–Johnston OD + Lab/Otsu)
         │   ├─ measurement/engine.py               (multi-denominator quantification)
         │   ├─ uncertainty/reliability.py          (TTA / ensemble / entropy → tier)
         │   ├─ renalguard/adapter.py               (measurement acceptance policy)
         │   ├─ report_extraction/parser.py         (optional biopsy-report reconciliation)
         │   └─ molecular_integration/matcher.py    (optional matched molecular data)
         ├─ data_model/database.py                  (SQLite ledger)
         └─ reporting/v3_integrated_report.py       (PDF/JSON/CSV/PNG export)
```

### 2.3 Module map (subpackage → role → runtime?)

| Subpackage | Role | On runtime path? |
|---|---|---|
| `application` | Orchestration + dashboard | Yes |
| `ingestion` | Loader, WSI pyramid handling, MPP calibration | Yes |
| `quality_control` | Stain gate, tissue eligibility, OOD screen, mode decision | Yes |
| `preprocessing` | Stain deconvolution, tiling | Yes |
| `fibrosis_segmentation` | Frozen U-Net baseline + comparison architectures | Yes (inference); `trainer/losses/metrics` = training only |
| `collagen_quantification` | Classical stain OD quantification | Yes |
| `measurement` | Multi-denominator + physical-area calculation | Yes |
| `uncertainty` | TTA/ensemble/entropy reliability + rejection | Yes |
| `renalguard` | Measurement acceptance policy (REPORTED / DOWNGRADED / SUPPRESSED) | Yes (optional flag) |
| `report_extraction` | Biopsy report parser | Optional |
| `molecular_integration` | Matched-data association; image→gene is disabled by design | Optional |
| `reporting` | PDF/JSON/CSV/PNG exporters, safety, visuals | Yes |
| `data_model` | SQLite persistence + schema | Optional |
| `annotation` | Pathologist annotation tooling | No (standalone) |
| `validation` | Expert comparison / inter-rater | No (evaluation only) |

---

## 3. Model and evidence (verified values)

| Item | Value |
|---|---|
| Architecture | 4-stage 2D U-Net, no BatchNorm, `DoubleConv` 3→32→64→128→256→512→…→1 |
| Parameters | **7,760,097** |
| Checkpoint | `D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt` (29.6 MB) |
| SHA-256 | `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb` |
| Threshold / target MPP / tile | 0.5 / 4.1 µm·px⁻¹ / 512 |
| RENFAST test (n=50) | image-macro Dice **0.9153**; family-macro Dice **0.9119** (95% CI 0.88724–0.93405) |
| Colour baseline | Dice 0.8417 (paired Δ = +0.087, CI 0.073–0.100) |
| Additional checkpoints | 2× PHASEC seed U-Nets (ensemble); `stage1d_freeze/frozen_model_state.pt` (failed gene probe); cached ResNet-50 |

**Test-unit caveat:** test groups are *filename families*, not verified patients/slides. No external, real-biopsy, or clinical validation is established.

---

## 4. Other top-level areas of `D:\patent\`

| Area | Nature |
|---|---|
| `RenalFibro_AI_v2\src\` | **Runnable application** |
| `RenalFibro_AI_v2\V4_Independent_Research\` | Independent research fork (own `src/`, `scripts/`, `tests/`, `releases/`) |
| `RenalFibro_AI_v2\{analysis,CODEBASE_DISCOVERY_AUDIT,DASHBOARD_UPGRADE_REPORT,RENALFIBRO_V3_DEVELOPMENT,RENALGUARD_DEVELOPMENT,STAGE5A_IMPLEMENTATION,releases,outputs,config,documentation}\` | Audit / spec / snapshot / report material |
| `stage0_audit … stage_SHOWCASE` (~25 folders) | Per-stage experiment + audit trails (reports, CSVs, hashes, scripts) |
| `stage2A_audit\` | RENFAST training/eval scripts + **frozen checkpoint** + Phase A/B/C evidence |
| `patent_prep\`, `PATENT_PREPARATION_AUDIT\`, root `*.md` | Patent preparation + prior-art + limitations |
| `prototype\`, `scratch\`, `plan_a_plan_b\` | Early prototype / scratch / exploratory data |
| `housekeeping\` | Inventory + storage CSVs |
| `NRM2_KidneyFibro_AI\` | **Removed** — dead scaffold (all source zero-byte) |
| `data\` (15.8 GB), `working\` (5.8 GB), `16410\` (2.7 GB), `16420\` (1.5 GB) | Datasets / WSIs / spatial transcriptomics |

---

## 5. Novelty assessment

### 5.1 Strongest candidate inventive combination

A **reliability-controlled, quality-gated measurement-acceptance system** that emits a quantitative fibrosis/collagen value **only when** all of the following pass, otherwise qualifies/downgrades/refuses:

1. stain-compatibility gate,
2. physical pixel-spacing (MPP) verification (explicit `UNAVAILABLE` area if absent),
3. tissue-eligibility + **non-conflated multi-denominator** measurement (whole-image / eligible-tissue / cortex / interstitium),
4. OOD RGB screening,
5. AI-vs-classical (U-Net vs stain-OD) disagreement,
6. TTA/ensemble uncertainty,
7. SHA-256 provenance across inputs, checkpoint, and outputs.

Source support: `src/quality_control/qc_engine.py`, `src/uncertainty/reliability.py`, `src/measurement/engine.py`, `src/ingestion/calibration.py`, `src/provenance.py`, `src/reporting/exporter.py`.

### 5.2 Strong secondary candidates

- MPP-preserving WSI reconstruction (native vs preview MPP, level/coordinate mapping, mismatch guard).
- Multi-denominator fibrosis measurement with explicit conflation prevention.
- Stain-specific OD companion quantification (technical stain-area method only).
- Hierarchical 10-class renal compartment taxonomy + paired histology–molecular association (with image→gene disabled).

### 5.3 Prior art that blocks novelty

| Reference | Overlap |
|---|---|
| **CN122089696A** (pending) | Trichrome normalization/OD, multi-component segmentation, fibrosis/cortex ratio, heatmaps, longitudinal analysis — closest overall |
| **CN116245881A/B** (B granted CN) | Full-field renal interstitial fibrosis evaluation, area ratios/scores, trend analysis |
| **Deep-DUET** (SPIE 2023) | Hybrid deep-learning + morphometric renal fibrosis quantification |
| **DLRS** (Commun Med 2025) | DL tubulo-interstitial injury scoring from WSIs |
| **Hermsen 2019 (JASN)** | Multi-class PAS kidney compartment CNN segmentation |
| **Jiang 2021 (Kidney Int Rep)** | VGG19 glomeruli detection + cortical ROI fibrosis counting |
| **Athavale TRI_IF (J Pathol Inform 2026)** | Xception+XGBoost dynamic trichrome thresholding (NEPTUNE) |

Conventional (not independently novel): U-Net, fixed thresholding, OD deconvolution, Otsu, TTA/ensemble entropy, OOD z-score, WSI tiling/blending, MPP→area conversion, SHA-256, PDF/CSV reports, generic selective abstention.

---

## 6. Patentability gaps and risks

**Critical**
1. No measured technical benefit demonstrated for the candidate mechanism (no error-vs-coverage experiment).
2. **MPP contradiction:** active config/pipeline = 4.1 µm/px; a V4 forensic note = 0.50 µm/px; training script records no physical MPP.
3. Data/model rights unresolved (RENFAST licence blank; KPMP reuse terms unstated; derivative weights inherit the issue).
4. Close prior art (CN patents) with unverified full claim text.
5. Prior public disclosure uncertainty (a past session records code pushed to GitHub).

**High**
6. No independent patient/slide-level external cohort or pathologist-adjudicated reference.
7. No trained compartment models; V4 anatomy is deterministic/subtraction-based.
8. Uncertainty↔error association not established; ensemble did not improve Dice; OOD flag caught 0/50 test images.
9. V4 full-slide reconstruction allocates slide-sized RAM (memmap helper not wired).
10. Brightness/saturation robustness failed pre-registered criteria.
11. Incomplete specification enablement (exact frozen training metadata, deployment schema).

**India-specific**
- **§3(k):** software/algorithms risk exclusion unless anchored to a concrete technical effect.
- **§3(i):** any "diagnosis/prognosis/graft-suitability" framing is high-risk.
- **§10 / CRI Guidelines 2025:** sufficiency and claim-to-effect support required.

---

## 7. Recommended best path to patentability

1. **Reframe the invention** as a *computer-implemented technical measurement-control and refusal system* (not diagnosis). Anchor to technical effect: calibration-gated spatial masking, non-conflated denominators, controlled publication/refusal of numbers, resource/error reduction.
2. **Resolve scale provenance** (4.1 vs 0.50 µm/px) from dataset metadata and actual training inputs.
3. **Produce the missing evidence**: error-vs-coverage curve, physical-area invariance, MPP perturbation study, patient-level external validation with pathologist reference.
4. **Clear rights** (RENFAST/KPMP + derivative weights) and commission a **prior-art/claim chart** vs the CN patents.
5. **Consult a registered Indian patent agent now**, confidentially, for disclosure/publication triage and filing-date strategy — before any public release.

**Verdict:** NO-GO for a broad "clinical fibrosis measurement" filing on current evidence; **CONDITIONAL GO** for confidential claim development around the gated measurement-control system, WSI calibration, and multi-denominator integrity claims after the evidence gaps above are closed.

---

## 8. Cleanup performed (approved: safe cleanup only)

Removed:
- `50` `__pycache__` directories and stray `*.pyc` (build caches, excluding `.venv`)
- `2` `.pytest_cache` directories
- `18` superseded `stage_FA\*_CORRECTED.*` files (each had a newer `*_FINAL.*` counterpart)
- `NRM2_KidneyFibro_AI\` (dead scaffold; all source files zero-byte)

Kept (deliberately):
- All application source, configs, tests, scripts
- All model checkpoints and SHA-256 / provenance / audit evidence (they *are* the patent evidence trail)
- All datasets (needed to re-run / reproduce)

### Optional further cleanup (not executed — awaiting your decision)
- `stage_NRM2` earlier versioned duplicates (`*_v2/_v3/_v4` where a newer `*_v5`/`_FINAL` exists).
- `V4_Independent_Research\releases\...\prechange_snapshot\` (superseded source copies).
- Consolidate audit/evidence docs into a single `_PATENT_EVIDENCE/` folder.

> Deleting audit, hash, or provenance files is **not** recommended before filing — they are the support evidence referenced throughout `patent_prep/`.
