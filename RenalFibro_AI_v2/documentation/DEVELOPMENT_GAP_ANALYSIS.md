# RenalFibro-AI v2 — Development Gap Analysis

**Date:** 2026-11-19  
**Purpose:** Identify what cannot currently be claimed or trained, and separate software engineering deliverables from blocked empirical validation tasks.

---

## 1. Critical Scientific & Data Blockers (Cannot Be Bypassed by Code)

1. **No Verified Expert Interstitial Fibrosis Ground Truth on Real Whole Slides:** `0` pathologist-drawn fibrosis masks exist on KPMP `_TRI_` slides (`PHASEB_REVIEW_FORM.csv` blank; `PHASEB2` `0` returned). Supervised retraining on KPMP is strictly blocked.
2. **No Aligned Cortical / Non-Fibrotic Compartment Denominator on Trichrome WSIs:** `11` `Seg_Masks_Features` automated masks exist only on `PAS` slides (`S-*_PAS_*`), whose slide IDs and dimensions do not match `_TRI_` slides.
3. **Unresolved Data & Weight Reuse Terms:** RENFAST licence is blank; KPMP commercial/patent reuse terms are unconfirmed. Training new production weights on RENFAST or KPMP is prohibited until cleared.
4. **No Confirmed Masson's Trichrome Protocol on KPMP:** Catalog `TRI stain` lacks protocol verification; `H&E`, `PAS`, `TOL`, `AF/SHG`, `IF`, and `Visium` images cannot be treated as Masson's trichrome.
5. **No Validated Reference Cohort or Pathology Score:** `164-10` and `164-22` have `<1%` sparse masks and unverified histology; KPMP descriptor workbook scores are absent locally.
6. **Image-to-Gene Prediction Failed Twice (`Stage 1d`, `GENE2`):** Predicting genes from histology is scientifically unsupported and permanently excluded.

---

## 2. Software Engineering Gaps Addressed in `RenalFibro_AI_v2`

| Gap in Legacy Workspace | Required Solution in `RenalFibro_AI_v2` |
|---|---|
| `NRM2_KidneyFibro_AI\` has `52` zero-byte `.py` files | Build clean, tested, modular `src/` package inside `D:\patent\RenalFibro_AI_v2\`. |
| Single ambiguous "% fibrosis" in legacy prototype | Implement **Module E** with 4 explicitly separated denominators (`Whole Image`, `Tissue`, `Cortical`, `Interstitial`) and strict availability gating (never mix unvalidated compartments). |
| Fibrosis mask conflated with collagen colour (`B - R >= 2`) | Implement **Module D** (stain-specific colour deconvolution, Lab/HSV separation, artefact exclusion, classical threshold vs. optional ML comparator) separately from **Module C** (fibrosis segmentation). |
| `PROTO_VALIDATE.py` checks only format, MPP, RGB OOD, and 20% tissue | Upgrade **Module A** (`quality_control`) to check blur/Laplacian focus, saturation/brightness/contrast, stain-specific policy (`Masson's Trichrome`, `Sirius Red`, `PAS`, `H&E`, `Unknown`), non-square MPP, and WSI tiling. |
| Uncertainty (`PHASEC` entropy) was uncalibrated & disconnected | Build **Module F** combining TTA/MC/ensemble disagreement, quality-aware confidence tiers (`HIGH`, `UNCERTAIN`, `LOW_QUALITY`, `OOD`, `EXPERIMENTAL`), and automatic refusal. |
| No biopsy report parser / reconciliation | Build **Module G** supporting `.txt`, `.docx` (OOXML), `.pdf` (text streams + OCR hook), preserving exact report text & source spans, and separating pathologist findings vs. AI estimates. |
| No PDF report export or SQLite audit trail | Build **Module H** (ReportLab PDF + JSON + CSV + annotated overlays) and SQLite provenance tracking. |
| Molecular integration mixed or ad hoc | Isolate **Module I** for genuine matched RNA/Visium/targeted assays only. |
