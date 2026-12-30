# RenalFibro-AI v3 — Blinded Multi-Pathologist Annotation Protocol

**Supporting Modules:** [`src/annotation/models.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/models.py), [`src/annotation/workflow.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/workflow.py), [`src/annotation/manifest.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/manifest.py), [`src/annotation/wsi_format.py`](file:///D:/patent/RenalFibro_AI_v2/src/annotation/wsi_format.py), [`src/validation/inter_rater.py`](file:///D:/patent/RenalFibro_AI_v2/src/validation/inter_rater.py)

---

## 1. Governance & Blinding Rules

1. **Two Independent Blinded Renal Pathologists (`BlindingMode.DOUBLE_BLINDED`):** Rater 1 and Rater 2 annotate identical de-identified slides independently without access to peer annotations OR AI model predictions.
2. **API-Enforced Isolation:** `CaseAnnotationSession` prevents a single user from submitting both arms, prevents peer package retrieval (`get_package_for_user`), and prevents adjudicator access until both raters complete submission (`get_adjudicator_packages`).
3. **Independent Expert Adjudication:** A third senior renal pathologist (`adjudicator_id` strictly distinct from `rater_1_id` and `rater_2_id`) reviews discordant regions (Dice < 0.80 or fibrosis area disagreement > 5 pp) and records an immutable `AdjudicationRecord` + final `consensus_package`.
4. **De-Identification & Strict Manifest Allowlisting:** All study manifests pass `annotation/manifest.py` strict allowlisting (rejecting patient names, MRNs, DOBs, and unexpected free-text columns).

## 2. Hierarchical 10-Class Annotation Taxonomy

- **Macro-Anatomical Layer:** `cortex`, `medulla`, `capsule_perirenal`, `excluded_or_artefactual` (folds, ink, crush, cautery, out-of-focus).
- **Micro-Anatomical Layer:** `interstitium`, `glomeruli`, `tubules`, `vessels`, `other_renal_structure`.
- **Pathological Layer:** `fibrosis_positive`, `collagen_positive` (optional), `renal_tissue`.
- Overlapping polygons across layers are preserved in `WSI_CARTESIAN_IMAGE_V1` (`wsi_format.py`, explicit Level-0 Cartesian pixel origin, native MPP-x/y, pyramid level, anisotropic downsample factors) — never silently conflated with RFC 7946 geographic coordinates.

## 3. Inter-Rater Quality Gates Before Stage V3-F Training

- Track per-class inter-rater Dice, IoU, Cohen's kappa, ICC, and Bland-Altman area bias across all double-annotated cases.
- Only cases reaching `WorkflowState.CONSENSUS_REACHED` are eligible for `AnnotationTier.EXPERT_ADJUDICATED` registration in `DatasetRegistry`.
