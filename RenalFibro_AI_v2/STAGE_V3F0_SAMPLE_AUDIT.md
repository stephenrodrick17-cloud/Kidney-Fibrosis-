# Stage V3-F0 — Independent Sample Evaluation & Forensic Output Audit

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Audited Original Run ID:** `v3rep_e3919460f4334c` (`outputs/v3_sample_7e638a91/`, preserved untouched)  
**Input Image:** `media_1795087389635_7e638a91.jpg` (`583 × 546` RGB JPEG, `139,775` bytes, SHA-256 `ee610e71152eb08854d36140c80805c882847cb3a2311c0c109d38899b1a28c6`)  
**Audit Date (UTC):** `2026-11-19`  
**Audit Mode:** Read-only forensic investigation completed prior to any code edits; frozen models and original execution records preserved intact.

---

## 1. Forensic Reconciliation of the Tissue Fraction Discrepancy (`0.9105` vs. `0.90731`)

Direct pixel-level inspection of `media_1795087389635_7e638a91.jpg` (`546 × 583 = 318,318` total pixels) confirmed the exact source of the discrepancy: **the two fractions used different binary masks over the same `318,318`-pixel whole-image denominator.**

| Mask Component | Definition in Code | Exact Pixel Count | Exact Fraction of Whole Image (`318,318` px) |
| :--- | :--- | ---: | ---: |
| **Glass Background (`background_mask`)** | `mean(RGB) >= 245.0` (`stain_deconv.py:50`) | `28,486` | `0.089489` |
| **Raw Foreground Tissue (`foreground_mask`)** | `mean(RGB) < 245.0` (`qc_engine.py:281` & `stain_deconv.py:51`) | **`289,832`** | **`0.910511`** *(rounded to `0.9105` in QC; rounded to `0.910` in original PDF)* |
| **Excluded Artefacts (`artefact_mask`)** | `(mean(RGB) < 38.0 \| green_ink) & foreground_mask` (`stain_deconv.py:53–57`) | **`1,019`** (`1,019` very dark; `0` green ink) | **`0.003201`** (`0.3516%` of foreground) |
| **Eligible Tissue (`tissue_eligible_mask`)** | `foreground_mask & ~artefact_mask` (`stain_deconv.py:58`) | **`288,813`** | **`0.907310`** |

- **Exact Arithmetic Check:** `289,832 - 1,019 = 288,813` (`True`); `28,486 + 289,832 = 318,318` (`True`); `0.910511 - 0.003201 = 0.907310` (`True`).
- **Audit Finding:** There was no calculation error in the masks themselves, but Section 1 of the original v3 report displayed `qc.tissue_fraction` (`0.9105`, rounded to `0.910` in PDF) under the ambiguous label `"Tissue Fraction"` without displaying `artefact_excluded_fraction` (`0.003201`) or `eligible_tissue_fraction` (`0.907310 = 288,813 / 318,318`), creating an unexplained `0.0032` discrepancy against Section 2's `eligible_tissue` denominator.

---

## 2. Forensic Audit of AI Fibrosis vs. Classical Collagen Disagreement (`57.272%` vs. `30.929%`)

Exact mask-alignment analysis confirmed both independent estimators were evaluated on the **identical `eligible_tissue` mask (`288,813` px)** and **identical `whole_image` mask (`318,318` px)**:

| Metric | Whole Image (`318,318` px) | Eligible Tissue (`288,813` px) | Outside Eligible Tissue (`29,505` px) |
| :--- | ---: | ---: | ---: |
| **AI Fibrosis U-Net (`checkpoint_best.pt`, `thr=0.5`)** | `166,267` px (`52.2330%`) | `165,409` px (`57.2720%`) | `858` px (`0` in glass; `858` inside dark artefact mask) |
| **Classical Ruifrok-Johnston OD+Lab Otsu (`thr=0.533`)** | `89,327` px (`28.0622%`) | `89,327` px (`30.9290%`) | `0` px (pre-masked to `eligible_tissue` inside `quantifier.py`) |

### Spatial Overlap Inside `eligible_tissue` (`288,813` px)
- **Intersection (both AI and classical positive):** `79,701` px (**Dice = `0.6258`**, **IoU = `0.4553`**).
- **Classical collagen covered by AI (recall):** `79,701 / 89,327 = 89.22%`.
- **AI-only positive (below Otsu `0.533`):** `85,708` px (`29.68%` of eligible tissue).
- **Collagen-only positive:** `9,626` px (`3.33%` of eligible tissue).
- **Absolute disagreement:** **`26.34 pp`** (exceeds `15.0 pp` warning threshold → `disagreement_flagged = True`).
- **Technical Cause:** The broader classical `B - R >= 2` blue-dominance mask covers `84.51%` of eligible tissue, so Otsu (`0.533`) isolates only the most intensely blue-stained chromophore regions, while the frozen RENFAST U-Net (trained at `~4.1 µm/px` low-magnification cortical fields) marks broader moderate-blue matrix plus out-of-distribution high-magnification intraglomerular structures (no validated compartment model exists to exclude glomeruli). Both independent estimates are mathematically aligned and must be preserved without forcing them to agree.

---

## 3. Provenance & Status Semantics Defect Found

- In original `v3rep_e3919460f4334c`, Section 3 (`section_3_collagen_staining`) reported `"reliability_status": "COMPLETED"` even though the overall run was `SCRATCH_VISUALIZATION`, `OUT_OF_DISTRIBUTION`, and `rejection_recommended = True`.
- Using `"COMPLETED"` as a `reliability_status` conflates **numerical calculation completion** with **measurement validation / reliability**.

---

## 4. Original PDF Layout & Overflow Defects Found (Visual Inspection of Pages 1–3)

Direct visual inspection of original [`outputs/v3_sample_7e638a91/v3_integrated_report.pdf`](file:///D:/patent/RenalFibro_AI_v2/outputs/v3_sample_7e638a91/v3_integrated_report.pdf) confirmed:
1. **Page 1 → Page 2 awkward split:** Section 2 orphaned its final row (`eligible_interstitium`) alone at the top of Page 2 without a repeated header row.
2. **Page 2 Section 3 text overlap & clipping:** Raw string `"Masson's Trichrome — Ruifrok-Johnston optical density colour deconvolution"` collided directly over `"COMPLETED"` in Column 3; the non-mass disclaimer clipped off the right margin.
3. **Page 2 Section 7 right-margin clipping:** Long checkpoint path + SHA-256 string overflowed past the right border.
4. **Page 2 & Page 3 Section 8 text overlap & clipping:** Long capability names collided across `"UNAVAILABLE"` / `"BLOCKED"` in Column 2, Column 3 clipped past the right margin, and the Page 3 continuation lacked a repeated table header.
- **Root Cause:** `_styled_table()` passed raw Python `str` cells instead of ReportLab `Paragraph` flowables, lacked `repeatRows=1`, and lacked `KeepTogether` section grouping.

---

## 5. JSON / CSV / PDF Consistency Audit

- Original JSON and CSV matched on `report_id`, percentages, `UNAVAILABLE` physical areas, `OUT_OF_DISTRIBUTION`, and `rejection_recommended=True`, but the CSV omitted reconciled tissue fractions, `calculation_status`, `validation_status`, and AI-vs-classical disagreement metrics, and original PDF rounded `0.9105` to `0.910` and clipped several strings.
