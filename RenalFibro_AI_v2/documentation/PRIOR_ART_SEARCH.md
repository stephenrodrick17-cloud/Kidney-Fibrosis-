# Prior-Art Search & Competitive Landscape Review — RenalFibro-AI v2

**Date:** 2026-11-19  
**Confidentiality Notice:** Internal research preparation only. **Do NOT declare novelty or patentability**; formal freedom-to-operate (FTO) and patentability searches must be performed by a registered patent attorney across PatSnap / Derwent / Espacenet / IPO databases.

---

## 1. Search Scope & Honest Limitations
Open-web literature and patent context searches were performed for renal fibrosis digital pathology, Trichrome/Picrosirius quantification, multi-class kidney compartment segmentation, cross-modal pathology report reconciliation, uncertainty-gated selective abstention, and Indian Patents Act Section 3(k) / Section 3(i) guidelines.

**Critical Retrieval Gap:** Full verbatim patent specifications and independent/dependent claims for **`CN122089696A`** and **`CN116245881A`** (named in initial project briefs) did **not** resolve with verified claim text in open public search indexes during this session and therefore **remain UNVERIFIED prior-art documents requiring direct CNIPA / Espacenet certified retrieval** before filing any patent application.

---

## 2. Reviewed Public Prior-Art References

| Reference | Source / Date / ID | Core Technical Teaching | Observed Overlap & Remaining Differences / Questions |
|---|---|---|---|
| **Jiang et al.** (*Image Analysis Pipeline for Renal Allograft Evaluation and Fibrosis Quantification*) | *Kidney Int Rep* 2021; 6(7):1878–1887 (`DOI: 10.1016/j.ekir.2021.04.019`) | Masson's trichrome kidney allograft WSI pipeline using VGG19 glomeruli detection (`F1=0.87`), cortical ROI selection around glomeruli (`F1=0.83`), and positive-pixel fibrosis counting inside cortical ROIs. | **Overlap:** Automated trichrome cortical ROI localization + fibrosis area fraction calculation. **Potential Difference:** Does not integrate cross-modal NLP biopsy report reconciliation with denominator-mismatch flagging (`DENOMINATOR_MISMATCH_EXPLORATORY`), calibrated anisotropic MPP verification, decoupled chromophore OD vs. CNN disagreement uncertainty gating, or explicit refusal of missing compartment denominators. |
| **Athavale et al. (TRI_IF)** (*A deep learning and morphometric hybrid model for automated quantification of kidney interstitial fibrosis in trichrome-stained WSI*) | *J Pathol Inform* 2026 | Hybrid Xception + XGBoost pipeline predicting image-specific blue-to-red pixel intensity thresholds dynamically on trichrome WSIs (validated on NEPTUNE). | **Overlap:** Combining deep-learning prediction with morphometric Trichrome blue-vs-red thresholding on kidney biopsies. **Potential Difference:** `TRI_IF` uses deep features to adapt a single morphometric B/R threshold rather than preserving a decoupled multi-module integrity gate (15-check QC/stain gate + Ruifrok–Johnston OD deconvolution + TTA/ensemble uncertainty abstention + strict non-conflated 4-denominator hierarchy + verbatim report reconciliation). |
| **Hermsen et al.** | *JASN* 2019 (`DOI: 10.1681/asn.2019020144`) | Multi-class CNN semantic segmentation of PAS-stained kidney biopsies (glomeruli, tubules, interstitium). | **Overlap:** Multi-class renal tissue compartment segmentation concept (`Module B`). **Difference:** Focuses on PAS compartment classification rather than coupled Masson/Sirius collagen deconvolution, anisotropic physical calibration gating, report reconciliation, or uncertainty-triggered prediction abstention. |
| **AJP 2021 Renal Interstitial Fibrosis Study** | *Am J Pathol* 2021 (`DOI: 10.1016/j.ajpath.2021.05.005`) | Deep-learning quantification of interstitial fibrosis on digitized Masson's trichrome kidney biopsies. | **Overlap:** Deep learning IFTA % estimation vs. pathologist reads. **Difference:** Standard supervised segmentation pipeline lacking explicit OOD/stain/calibration refusal state machine and report-vs-image discrepancy reconciliation. |
| **`CN122089696A` & `CN116245881A`** | User-referenced Chinese patent applications (`UNVERIFIED IN FULL`) | Flagged by prior project scope as related to computational kidney pathology / renal fibrosis image analysis / cross-center segmentation. | **MANDATORY ACTION:** Full English translations, family members, priority dates, and claim trees **must** be obtained by patent counsel before assuming non-infringement or inventive step over either document. |
| **Multimodal Pathology Report Reconciliation & Uncertainty Rejection Art** | Literature/patents on selective classification (TTA/ensemble entropy abstention) & NLP-WSI mismatch detection | General oncology/pathology methods using MC-dropout/ensembles to route high-uncertainty WSIs to humans or flag text-image grading mismatches. | **Risk Assessment:** High prior-art density exists in generic oncology WSI uncertainty routing and VLM report auditing; novelty in RenalFibro-AI v2 must rest on the *specific technical coupling* (physical anisotropic MPP calibration + stain-gated decoupled CNN/chromophore OD cross-check + strict renal 4-denominator locking + automated refusal under unverified denominators/report discrepancies). |

---

## 3. Jurisdiction Check — Indian Patents Act (Sections 3(k) & 3(i))
Under the **Indian Patents Act, 1970** and **CRI Guidelines**:
1. **Section 3(k) (`computer program per se` / `algorithms`):** Claiming neural network weights, U-Net equations, or pure statistical aggregation risks rejection unless anchored to a concrete **technical effect** in digital image-processing instrumentation/pipelines (e.g., automated optical-calibration normalization, stain-vector domain gating reducing erroneous resource execution, physical-unit calibrated spatial masking).
2. **Section 3(i) (`method of diagnosis`):** Any claim reciting *"diagnosing chronic kidney disease"*, *"grading patient IFTA stage"*, or *"determining graft suitability"* faces high rejection risk in India. Claims must strictly recite **technical image-processing, quality-gating, spatial mask generation, physical area computation, and data-consistency verification steps** without claiming medical diagnosis.
