# Technical Feature Differentiation Table

For each feature: what the prior art discloses, how RenalFibro-AI actually implements it (with
source reference), and whether it differentiates. **"Differentiates" is only `YES` when the
feature's *scope* is absent from the located art — never merely because the code differs.**

Source references use `file:///` links into the repository.

---

## 1. Quantification features

| Feature | Disclosed by | RenalFibro-AI implementation | Differentiates? |
|---|---|---|---|
| Masson-trichrome collagen/fibrosis quantification | A1 (claim 2), A2, B6, B8, Jiang, Zheng | whole platform | **NO** — crowded field |
| DL semantic segmentation of fibrosis | Hermsen, DLRS, Deep-DUET, A2, B7 | frozen U-Net, 7.76 M params, thr 0.5, 4.1 µm/px, 512-px tiles ([baseline_loader](file:///d:/patent/RenalFibro_AI_v2/src/fibrosis_segmentation/baseline_loader.py)) | **NO** |
| Colour / stain normalisation | A2 (SVD basis → reference), Macenko, Reinhard | **not used** in P2 (OD deconvolution instead) | NO (RF is the *simpler* one here) |
| CLAHE | A2 | not used | NO |
| **Optical-density deconvolution** | Ruifrok–Johnston 2001; ImageJ; A2 (OD conversion) | `deconvolve_stain_od()`; `combined_score = 0.65·OD + 0.35·Lab blueness`; masked Otsu `min_thresh=0.14` ([quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L174-L196)) | **NO** — disclosed in kind |
| Multi-component segmentation incl. tissue classes | A2 (C0–C5), Hermsen, DLRS | U-Net fibrosis + cortex/interstitium masks | **NO** |
| Cortex denominator via glomeruli | A2, B7, Jiang | eligible_cortex denominator ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L309-L331)) | **NO** |
| Collagen/tissue area ratio | A2, Jiang | `stained_area_fraction_eligible_tissue` ([quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L199)) | **NO** |
| Banff ci grading | A2, Hermsen | not output | NO |
| Spatial heat-map | A2 | uncertainty heat-map (different purpose) | NO |
| Longitudinal progression | A2 | not implemented | NO |
| Stain-derived area vs biochemical mass separation | partially (measure ratio) | explicit: "NOT biochemical mass" ([quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L231-L234)) | **PARTIAL** — clarity point, weak differentiator |

---

## 2. Measurement-control features (the candidate differentiators)

| Feature | Disclosed by | RenalFibro-AI implementation | Differentiates? |
|---|---|---|---|
| **Two independent, separately-qualified estimation pathways on one image** | not found | P1 U-Net fibrosis **and** P2 classical collagen, kept as separate quantities with distinct `ValueProvenance` (`CLASSICAL_ESTIMATE` vs model) ([quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L1-L6)) | **YES (candidate)** |
| **Inter-pathway disagreement as reliability signal** | not found | `compute_mask_spatial_agreement()`; `disagreement_pp_threshold=15.0`; flagged → reliability reason ([engine.py](file:///d:/patent/RenalFibro_AI_v2/src/measurement/engine.py#L282-L327)), ([reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L336-L339)) | **YES (candidate)** |
| **Measurement-kind × denominator deterministic release policy** | generic gating only (C1–C4) | 16 `MeasurementKind`s; per-kind `_MetricPolicy` (unit/denominator/source/requires_physical_scale); `decide_measurement()` ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L136-L173), [#L277-L433](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L277-L433)) | **YES (candidate)** |
| **Three-state release: REPORTED / DOWNGRADED / SUPPRESSED** | generic | `DecisionStatus` ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L38-L41)) | **PARTIAL** |
| **Reliability tiers incl. explicit REFUSED** | generic | `ReliabilityTier` HIGH_CONFIDENCE_EXPLORATORY / UNCERTAIN / LOW_QUALITY / OUT_OF_DISTRIBUTION / REFUSED; `ReliabilityStatus` ACCEPTED/QUALIFIED/REJECTED/UNAVAILABLE ([reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L30-L48)) | **PARTIAL** |
| **Multi-signal reliability aggregation (named components)** | C1 (quality+OOD+uncertainty) | 8 named components incl. cross_method_agreement + acceptance_policy ([reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L443-L502)) | **PARTIAL** |
| **Physical-scale (MPP x/y + source + scope) gate for mm² metrics** | calibration known; *gating role* not located | `requires_physical_scale` + `calibration_verified` ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L351-L365)) | **YES (candidate)** |
| **Stain-compatibility gate → refusal** | C2 (stain-quality rejection) | `stain_compatibility_status` COMPATIBLE/EXPLORATORY_STAIN/UNSUPPORTED_STAIN; `REFUSED_UNSUPPORTED_STAIN`, `EXPLORATORY_PROXY_ONLY` ([qc_engine.py](file:///d:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py), [quantifier.py](file:///d:/patent/RenalFibro_AI_v2/src/collagen_quantification/quantifier.py#L123-L172)) | **PARTIAL** |
| **Frozen-model checkpoint integrity gate** | not found | `CheckpointIntegrityEvidence.verified` (HMAC of expected/observed SHA-256) ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L51-L67)) | **YES (candidate)** |
| **Input-image SHA-256 + checkpoint SHA-256 bound to each released measurement** | not found | `MeasurementDecision.image_reference`, `model_reference` ([policy.py](file:///d:/patent/RenalFibro_AI_v2/src/renalguard/policy.py#L410-L432)) | **YES (candidate)** |
| **ACCEPTED state withheld until an independently-validated acceptance policy exists** | not found | `acceptance_policy` component UNAVAILABLE; `ACCEPTED` disabled ([reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L491-L495)) | **YES (candidate)** — but see risk note |
| OOD screen | WO2022108912A1 | `rgb_ood_status` vs RENFAST z-scores ([qc_engine.py](file:///d:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py), [reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L424-L471)) | **NO** |
| Uncertainty: entropy + TTA + ensemble | generic ML | `_binary_entropy`, `compute_tta_uncertainty` (id/hflip/vflip/rot90), `compute_ensemble_uncertainty` ([reliability.py](file:///d:/patent/RenalFibro_AI_v2/src/uncertainty/reliability.py#L79-L193)) | **NO** |
| 15-check QC + stain/calibration status | generic QC | `qc_engine.py` | **NO** |
| Provenance hash chain for runs | generic IT | `provenance.py`, `_run_manifest.json` | NO |

---

## 3. Synthesis

- The **differentiating cluster** is the *measurement-control* layer (§2) — specifically the
  **dual-pathway + disagreement** novelty and the **measurement-kind/denominator policy with
  physical-scale + hash prerequisites and withheld ACCEPTED**.
- Everything in §1 (quantification) and the bottom of §2 (QC/OOD/uncertainty) is **disclosed**
  and must be recited only as context/limitations, not as the point of novelty.
- The single most-combined, least-crowded candidate: **"two independent estimators, qualified
  separately, with their disagreement used as a control signal and their release governed by a
  per-measurement deterministic policy."** `[ASSESSMENT]`
