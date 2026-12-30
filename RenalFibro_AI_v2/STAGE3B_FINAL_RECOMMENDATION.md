# RenalFibro-AI v2 — Stage 3B Final Recommendation & Data Acquisition Roadmap

**Project Scope:** `D:\patent\RenalFibro_AI_v2\`  
**Audit Date:** 2026-11-19  
**Related Stage 3B Deliverables:**  
- [STAGE3B_DATA_PERMISSION_AUDIT.md](file:///D:/patent/RenalFibro_AI_v2/STAGE3B_DATA_PERMISSION_AUDIT.md)  
- [STAGE3B_DATA_SCIENTIFIC_ELIGIBILITY.md](file:///D:/patent/RenalFibro_AI_v2/STAGE3B_DATA_SCIENTIFIC_ELIGIBILITY.md)  
- [STAGE3B_RENFAST_COUNT_RECONCILIATION.csv](file:///D:/patent/RenalFibro_AI_v2/STAGE3B_RENFAST_COUNT_RECONCILIATION.csv)  
- [STAGE3B_DATASET_DECISION_MATRIX.csv](file:///D:/patent/RenalFibro_AI_v2/STAGE3B_DATASET_DECISION_MATRIX.csv)

---

## 1. Clear Acceptance Determination: Zero Existing Datasets Qualify

**Across all `15` evaluated dataset groups (`DS01`–`DS15`), `0` real biological datasets currently satisfy both legal permission clearance and scientific eligibility for commercial development, patent-supported clinical validation, or `Module B` / `Module C` / `Module D` model training:**

1. **RENFAST (`DS01` Fibrosis / `DS02` Vessel):** Blocked from `CLEARED` status by a local licence-documentation conflict (live Mendeley `10.17632/m2t49zf6xr` lookup shows `CC BY 4.0`, whereas `m2t49zf6xr-1.zip` contains `0` licence files, local permission registers are blank, and `PREREG_RENFAST_BASELINE.md` records non-redistribution owner wording) **AND** ineligible for external clinical/patent validation due to missing physical MPP metadata (`4.1 µm/px` assumed), missing scanner/magnification metadata, unresolved patient/slide IDs behind `17` filename families, `0/50` test tiles below `25.24%` fibrosis, and `0` compartment annotations. (`DS02` Vessel is further disqualified by PAS stain, vessel target, and `7/7` test family leakage.)
2. **KPMP Local & Remote Datasets (`DS03`–`DS09`):** `Access = open` in catalog snapshots does **not** grant commercial or patent rights without verifying applicable `CC BY 4.0` DOIs (`100/140` matched local files carry blank DOIs; `8/24` Stage 1d files lack DOIs) or executing a formal KPMP commercial/ancillary DUA (`4,092` controlled rows remain strictly off-limits). Scientifically, local KPMP `_TRI_` WSIs have **`0/40` `PHASEB` & `0/20` `PHASEB2` completed pathologist masks**, **`0/28` clinical IFTA scores**, unverified Masson's stain SOP, mismatched `S-*` slide IDs between `PAS` `Seg_Masks_Features` (`DS04`) and `_TRI_` (`DS03`), and unretrieved `KPMP TIV Descriptor Scores 10.12.2026.xlsx` (`ERR_ABORTED`/TLS error).
3. **External Public / Proxy / Demo Cohorts (`DS10` GEO `GSE333529`, `DS11` Stage EXT `6` candidates, `DS12` Stage PXY repos, `DS14` Scratch JPEGs):** `0/6` Stage EXT candidates met criteria; `GSE333529` is a mouse/human UV-skin-kidney lupus Visium H&E study lacking commercial licence or fibrosis masks; `SarderLab` requires confidential server uploads (`PROHIBITED`); `vkola-lab/ajpa2021` provides no weights/data; `Phikon-v2` (`DS13A`) is `PROHIBITED` for commercial/patent embodiments under Owkin's non-commercial licence.

**Mandatory Freeze Action Confirmed:** `DatasetRegistry` (`D:\patent\RenalFibro_AI_v2\data\dataset_registry\registry.json`) MUST remain locked against real-data training, frozen weights (`checkpoint_best.pt`, `PHASEC_UNET_seed_*.pt`, `frozen_model_state.pt`) MUST remain strictly non-clinical/read-only, and synthetic QA phantoms (`DS15`) MUST be labeled as software verification fixtures only.

---

## 2. Recommended Next Legally & Scientifically Appropriate Data Acquisition Route

### Primary Route (Recommended for Patent Filing Support & Commercialization): Commission a Purpose-Built Multi-Centre Biopsy Cohort
To replace all unverified public datasets cleanly before commercial training or clinical claims:

1. **Legal, IRB & Commercial Ownership Framework (Pre-Download Gate):**
   - Execute an **IRB-approved Data Acquisition / Sponsored Research / Commercial Licensing Agreement** with an academic nephropathology centre or accredited commercial biobank supplying de-identified human kidney biopsies.
   - The executed agreement must **explicitly permit**:
     - Internal R&D and **commercial AI model training**;
     - Creation, ownership, and commercial deployment of **derivative trained model weights**;
     - Inclusion of anonymized technical diagrams, quantitative performance metrics, and non-identifying illustrative image figures in **patent applications and regulatory submissions (FDA/CE)**.
   - Archive the signed contract PDF/hash locally under `RenalFibro_AI_v2\documentation\` and `PATENT_PERMISSIONS_REGISTER.md` before ingesting any slide into `DatasetRegistry`.

2. **Scientific Acquisition Specification (Aligning with `NEXT_EXPERIMENTAL_PLAN.md`):**
   - **Sample Size & Patient Separation:** Minimum **$\ge 60$–$100$ unique patients** (`1` primary biopsy core/block per split unit; strict patient-ID key), partitioned `~60% train / 20% val / 20% locked external-site test`.
   - **Full-Spectrum Severity Sampling:** Stratified recruitment across **normal/minimal (`0–5%`, $n \ge 20$)**, **mild (`6–25%`, $n \ge 20$)**, and **moderate-to-severe (`>25%`, $n \ge 20$)** interstitial fibrosis — directly resolving RENFAST's `>= 25.24%` spectrum gap — plus intentional **negative-control stains** (`PAS`, `H&E`, `Jones Silver`) to validate `Module A` rejection (`100%` refusal rate).
   - **Staining & Scanner Provenance:** Written lab **Masson's Trichrome SOP** (plus paired **Picrosirius Red** serial sections on a sub-cohort for `Module D` optical-density & polarized-collagen calibration), scanned across **$\ge 2$ scanner vendors** (e.g., Aperio + Hamamatsu) with verified level-0 native `MPP_X`/`MPP_Y`, objective magnification, and intact pyramid `.svs`/`.ndpi`/`.tiff` headers.
   - **Multi-Reader Pathologist Ground Truth (Unblocking `Module B`, `C`, `E`, `F`):**
     - $\ge 2$ blinded board-certified renal pathologists annotating **co-registered Trichrome ROI masks** for BOTH:
       - `Fibrosis / Collagen` (interstitial fibrosis separating pathological scarring from physiological Bowman's capsule/vascular adventitia), AND
       - **7 Renal Tissue Compartments** (`background`, `cortex`, `medulla`, `glomeruli`, `tubules`, `arteries/arterioles`, `capsule/artefacts`) directly on the Trichrome WSI so `Module B` achieves clinically valid **`eligible_cortex`** and **`eligible_interstitium`** Banff denominators.
     - Paired slide-level **visual IFTA % (`0–100%`)** and **Banff `ci0–ci3`** grades, adjudicated by a 3rd senior nephropathologist when reader visual estimates diverge by `> 10 pp`.

---

### Secondary Interim Actions (Hygiene & Legal Clean-Up on Existing Assets)

1. **Resolve RENFAST (`DS01`) Compliance Paper Trail (Before Any Internal Benchmark Citation):**
   - Have patent/legal counsel archive either (a) the exact verbatim text of the owner written permission referenced in `PREREG_RENFAST_BASELINE.md` into `PHASEA_PERMISSION_RECORD.md` and `PATENT_PERMISSIONS_REGISTER.md`, or (b) an archived snapshot of Mendeley DOI `10.17632/m2t49zf6xr.1` confirming `CC BY 4.0` scope, Salvi et al. (*Electronics* 2020) attribution terms, and non-conflict with proprietary product weights. Even once legally archived, keep RENFAST restricted to **internal algorithmic baseline comparisons only**.
2. **Optional KPMP Remediation Route (Only If Institutional Collaboration Is Desired):**
   - Execute a formal KPMP Data Use Agreement / Ancillary Study approval covering commercial-entity evaluation and external pathologist annotation; verify per-file `CC BY 4.0` DOIs across all local files (resolving the `100/140` non-DOI local files and `8/24` Stage 1d files); verify Trichrome staining reagents; and complete `PHASEB2` blinded pathologist annotation before running any evaluation.
3. **Strict Quarantine & Exclusion Rules:**
   - **Never use** `Phikon-v2` (`DS13A`), remote unapproved DSA uploads (`DS12A`), unverified scratch JPEGs (`DS14`), incomplete `.crdownload` folders (`16420\`), or KPMP `controlled` files (`DS09B`) in model development or patent examples.
   - **Software Commercial Packaging Check (`SW01`):** Exclude bundled `slidescape` (`GPL-2.0-only`) and `GIMP` (`GPL-3.0`) from any commercial distribution, and obtain formal SBOM review for `OpenSlide` (`LGPL-2.1-only`), `h5py`, and CUDA libraries.
   - **Patent Filing Discipline:** Until Route A clinical validation passes pre-registered targets (Lin's CCC $\ge 0.85$, `0–25%` stratum MAE $\le 5.0\text{ pp}$, calibrated selective AUROC $\ge 0.85$), describe `RenalFibro-AI v2` technical innovations (WSI pyramid-aware calibrated scale propagation, gated multi-denominator histomorphometry, dual AI/OD mask-disagreement reliability logic, non-coercive report span reconciliation) strictly as **system architecture and software embodiments** tested on synthetic QA fixtures, without claiming clinical accuracy or diagnostic generalization.
