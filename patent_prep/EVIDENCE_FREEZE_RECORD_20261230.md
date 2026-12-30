# Evidence Freeze Record — 2026-12-30

Dated record of the RenalFibro-AI implementation state at the point of the prior-art
investigation, created to secure the evidence base before any further project changes.

- **Record created (local time):** 2026-12-30 (Asia/Calcutta)
- **Repository root:** `D:\patent`
- **Branch at record time:** `feature/professional-streamlit-dashboard`
- **HEAD at record time:** `ff138220944f596dedc21846b76ae1547a790660`
  ("Add patent claim-to-code audit and RenalFibro source", committed 2026-12-03 21:16:46 +0530)
- **Remotes:** `origin` → `https://github.com/stephenrodrick17-cloud/Kidney-Fibrosis-.git`;
  `patent-work` → `https://github.com/stephenrodrick17-cloud/Patent-work-.git`

---

## 1. Frozen model checkpoints and SHA-256

The frozen U-Net baseline and the verified ensemble seeds are **already tracked in git**
(the `.pt` files are committed; only `*.pth` is git-ignored). Recorded hashes below.

| Role | Path | Size (MB) | SHA-256 |
|---|---|---|---|
| **Frozen baseline U-Net** (P1 fibrosis segmenter) | `stage2A_audit/renfast_baseline_run/checkpoint_best.pt` | 29.6 | `674B0045AB8C5857FA056DC85D691F7E1C30A86479FFE7BA0BE933351B2FBCBB` |
| Ensemble seed 20261122 | `stage2A_audit/PHASEC_UNET_seed_20261122_checkpoint.pt` | 29.6 | `DF33949E87DC8665ADEF0718DF03DB1AEAD62512922063691771E0CE7F441E4B` |
| Ensemble seed 20261123 | `stage2A_audit/PHASEC_UNET_seed_20261123_checkpoint.pt` | 29.6 | `0B54A0D6E77C2BB9B8AA9BC616CC761FD27556CE3A42C8086D5BFBA9D62A1B38` |
| Frozen model state (stage1d) | `stage1d_freeze/frozen_model_state.pt` | 1.0 | `C96568C1E36E4060B2377C0346B86A830A53B9486FA40B9F696C29ED8820AD53` |

Checkpoint wiring is defined in [model_config.yaml](file:///d:/patent/RenalFibro_AI_v2/config/model_config.yaml):
`baseline_checkpoint` → `checkpoint_best.pt`; `ensemble_checkpoints` → the two PHASEC seeds.

**Re-verification command (PowerShell):**

```powershell
Get-FileHash -Algorithm SHA256 `
  stage2A_audit\renfast_baseline_run\checkpoint_best.pt, `
  stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt, `
  stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt, `
  stage1d_freeze\frozen_model_state.pt | Select-Object Hash, Path | Format-List
```

---

## 2. Preserved experimental evidence

### 2.1 Collagen validation — `patent_prep/experiments/collagen_validation/`
Scripts: `run_collagen_validation.py`, `build_collagen_figures.py`.
CSVs: `agreement_vs_reference.csv`, `collagen_ablation.csv`,
`collagen_ablation_statistics.csv`, `disagreement_analysis.csv`, `error_analysis.csv`,
`pathway_comparison.csv`, `per_sample.csv`, `region_repeatability.csv`, `repeatability.csv`,
`robustness.csv`, `summary_stats.csv`.
Figures (PDF + PNG): `fig01_pathways_vs_reference`, `fig02_agreement_disagreement`,
`fig03_collagen_ablation`, `fig04_robustness`, `fig05_repeatability`,
`fig06_disagreement_screening`, `fig07_cohort_summary`.
Docs: `COLLAGEN_VALIDATION_REPORT.md`, `COLLAGEN_VALIDATION_PROTOCOL.md`,
`REFERENCE_ANNOTATION_SPEC.md`, `_run_manifest.json`.

### 2.2 Technical-benefit study — `patent_prep/experiments/technical_benefit/`
Scripts: `run_technical_benefit_study.py`, `build_figures.py`, `_preflight.py`, `_probe.py`.
CSVs: `ablation_statistics.csv`, `ablation_study.csv`, `config_comparison.csv`,
`error_vs_coverage.csv`, `per_perturbation.csv`, `per_sample.csv`,
`reliability_acceptance.csv`, `statistics_ci.csv`, `summary_metrics.csv`.
Figures (PDF + PNG): `fig01`–`fig06`.
Docs: `TECHNICAL_BENEFIT_REPORT.md`, `PROTOCOL.md`, `_run_manifest.json`, `_run_full.log`.

### 2.3 Patent-support documents — `patent_prep/`
`PATENT_METHOD_DESCRIPTION.md`, `PATENT_CLAIM_SUPPORT_MAP.md`,
`PATENT_DISCLOSURE_CHECKLIST.md`, `PATENT_EVIDENCE_REGISTER.md`,
`PATENT_INVENTIVE_STEP_QUESTIONS.md`, `PATENT_LIMITATIONS.md`,
`PATENT_ATTORNEY_BRIEFING.md`, `PATENT_PERMISSIONS_REGISTER.md`, `PATENT_VERIFICATION.md`.

---

## 3. Prior-art investigation documents (nine, confirmed present)

Path: `patent_prep/prior_art_and_novelty/` — **9 files present**:

1. `README.md`
2. `PRIOR_ART_REGISTER.md`
3. `PRIOR_ART_COMPARISON_MATRIX.md`
4. `CLAIM_BY_CLAIM_COMPARISON.md`
5. `NOVELTY_RISK_ASSESSMENT.md`
6. `INVENTIVE_STEP_DISCUSSION.md`
7. `TECHNICAL_FEATURE_DIFFERENTIATION.md`
8. `PROPOSED_CLAIM_LIMITATIONS.md`
9. `MISSING_EVIDENCE.md`

---

## 4. Key source modules referenced by the invention (implementation state)

- `RenalFibro_AI_v2/src/renalguard/policy.py` — `decide_measurement()`, 16 `MeasurementKind`s,
  `DecisionStatus` (REPORTED/DOWNGRADED/SUPPRESSED), prerequisite enforcement.
- `RenalFibro_AI_v2/src/uncertainty/reliability.py` — `assess_prediction_reliability()`,
  `ReliabilityTier`, TTA/ensemble uncertainty, `ACCEPTED` disabled.
- `RenalFibro_AI_v2/src/collagen_quantification/quantifier.py` —
  `quantify_collagen_staining()`, Ruifrok–Johnston OD + Lab blueness + masked Otsu.
- `RenalFibro_AI_v2/src/quality_control/qc_engine.py` — 15-check QC, stain/calibration status.
- `RenalFibro_AI_v2/src/measurement/engine.py` — `compute_mask_spatial_agreement()`
  (cross-pathway disagreement, threshold 15 pp).

---

## 5. Git freeze commit and push

- **Freeze commit:** `fc24247f64bbee22db2800c53aab4173e11a894e` ("Freeze evidence:
  RenalFibro-AI curated set + prior-art dossier").
- **Branch:** `main` (the curated set was committed on `main`; the commit is a linear
  descendant of the recorded HEAD `ff13822`).
- **Push target:** `origin/main` → `https://github.com/stephenrodrick17-cloud/Kidney-Fibrosis-.git`
  (fast-forward `d8300e9..fc24247`).
- **Captured scope (curated set):** `RenalFibro_AI_v2/**` (implementation modules including the
  new `renalguard`/dashboard modules), `patent_prep/**` (this record, `experiments/**`,
  `prior_art_and_novelty/**`), `prototype/**`, and the top-level patent audits
  (`PROJECT_FULL_REPORT.md`, `RENALFIBRO_AI_PATENTABILITY_AND_NOVELTY_AUDIT.md`,
  `PATENT_PREPARATION_AUDIT/**`). Excluded: scratch and showcase-only directories.
- **Status:** committed and pushed; `origin/main` and local `main` both resolved to
  `fc24247f64bbee22db2800c53aab4173e11a894e` after the push.
