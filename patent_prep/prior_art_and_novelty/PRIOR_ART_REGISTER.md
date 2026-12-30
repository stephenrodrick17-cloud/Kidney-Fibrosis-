# Prior-Art Register — Bibliographic Records

Search date: **2026-12-30**. Sources consulted: Google Patents (patents.google.com),
PubMed / PMC, DOI landing pages, publisher pages (JASN, Kidney Int Rep, Am J Pathol,
Communications Medicine, SPIE), ScienceDirect, and general web search for Indian patent
records. Verification tags as defined in [README.md](computer://d:\patent\patent_prep\prior_art_and_novelty\README.md).

> **Date caution.** Where a publication or priority date could not be read from the primary
> record, it is marked **TO CONFIRM** (against CNIPA / Espacenet / PATENTSCOPE / InPASS).
> Patent-number *series* only give an approximate era and must not be treated as filing dates.

---

## A. Chinese patents

### A1. CN116245881A / CN116245881B — "Renal interstitial fibrosis assessment method and system based on full-field recognition"
- **Title (CN):** 一种基于全视野识别的肾间质纤维化评估方法及系统
- **Type:** A = application publication; B = grant publication (same family).
- **Application number:** 202310527246 (inferred from patent-image filename `202310527246`). **Filing year 2023** (application-number series). `[VERIFIED]`
- **Publication / priority dates:** **TO CONFIRM** on CNIPA/Espacenet (A-publication believed 2023; B grant date to confirm).
- **Claims:** **10 claims read in full** — see [CLAIM_BY_CLAIM_COMPARISON.md](computer://d:\patent\patent_prep\prior_art_and_novelty\CLAIM_BY_CLAIM_COMPARISON.md). `[VERIFIED]`
- **Technical field:** renal interstitial detection; full-field WSI recognition.
- **Status vs RenalFibro-AI:** CN122089696A explicitly cites CN116245881A as prior art. `[VERIFIED]`

### A2. CN122089696A — "Quantitative evaluation method and system for fibrosis degree images of kidney pathological sections"
- **Title (CN):** 一种肾脏病理切片纤维化程度图像定量评估方法及系统
- **Type:** A = application publication.
- **Publication number series** indicates a **recent** publication (number well above the
  CN116xxxxxx series); **exact publication date and priority date TO CONFIRM** on CNIPA/Espacenet.
- **Claims:** full **claim set could not be retrieved** from the free public record during this
  search; the **complete description/specification was read** (modules 1–5, experimental
  section). Claim-level comparison in this dossier for CN122089696A is therefore conducted
  against **disclosed subject matter (specification)** and is labelled accordingly. `[VERIFIED
  for description; UNVERIFIED for claims]`
- **Disclosed architecture (spec, read in full):**
  - Module 1 — colour-normalisation pre-processing: HSV tissue mask → RGB→optical-density
    conversion → **SVD-based stain basis vector matrix** mapped to a standard reference image
    library → **CLAHE**.
  - Module 2 — **multi-component semantic segmentation** (ResNet-50 encoder + **channel–space
    dual attention** + progressive upsampling decoder); classes C0 background, C1 **blue
    collagen**, C2 red parenchyma, C3 glomerulus, C4 tubule, C5 vessel; tiled inference with
    64-px overlap and probability averaging.
  - Module 3 — fibrosis scoring: **cortex defined by glomerular distribution density**,
    collagen-pixels / eligible-tissue-pixels ratio, **Banff ci** grade, fibrosis area ratio.
  - Module 4 — spatial distribution: sliding-window density matrix → Gaussian → pseudo-colour
    heat-map; spatial variation coefficient; diffuse/mixed/focal pattern.
  - Module 5 — longitudinal follow-up: annual fibrosis progression rate, linear regression,
    rigid registration via glomerular centroid ICP, **closed-loop feedback** from module 5 to
    module 1.
  - Reported results: mean Dice 0.862; blue-collagen Dice 0.841; cross-centre **+10.1%** from
    colour normalisation; 680 Masson slides from 3 centres.
- **Status vs RenalFibro-AI:** **closest obstacle** — see novelty-risk file.

---

## B. Peer-reviewed methods (journal articles)

### B1. Deep-DUET
- Border S. et al. *Deep-DUET: hybrid deep-learning and morphometric framework for renal
  fibrosis quantification.* **Proc. SPIE 12471**, 124710G (2023).
- DOI: 10.1117/12.2654651 · PMID: **37829619** · open copy PMC10568542.
- **Pub. date 2023.** No priority date (academic paper). `[VERIFIED-CITE]`

### B2. DLRS (Deep Learning Renal Segmentation)
- Suzuki, Kojima et al. *…* **Communications Medicine 5(1):3 (2025)**.
- DOI: 10.1038/s43856-024-00708-3 · PMID: **39757253** · PMC11701080.
- Segments WSIs into non-tissue / glomeruli / tubules / interstitium / arteries and detects
  interstitial nuclei; outputs tubulo-interstitial injury scores. Data: Hospital A/B (Japanese CKD).
- **Pub. date 2025.** `[VERIFIED-CITE]`

### B3. Hermsen et al., JASN 2019
- Hermsen M. et al. *Deep Learning–Based Histopathologic Assessment of Kidney Tissue.*
  **JASN 30(10):1968–1979 (2019).** Online ahead of print Sept 2019.
- DOI: 10.1681/ASN.2019020144 · PMID: **31488607**.
- Multi-class CNN segmentation of **PAS**-stained kidney (transplant biopsies + nephrectomies);
  glomeruli Dice 0.95 / 0.94; Banff-component comparison. `[VERIFIED-CITE]`

### B4. Jiang et al., 2021 (renal allograft / fibrosis quantification)
- Jiang et al. *Image Analysis Pipeline for Renal Allograft Evaluation and Fibrosis
  Quantification.* **Kidney Int Rep 2021.** DOI: 10.1016/j.ekir.2021.04.019.
- VGG19 glomeruli detection (F1 = 0.87), automatic cortical ROI, positive-pixel-count fibrosis.
- **Pub. date 2021.** `[VERIFIED-CITE]`

### B5. Zheng et al., Am J Pathol 2021 (deep-learning IFTA on trichrome WSIs)
- Zheng Y. et al. *Deep-Learning–Driven Quantification of Interstitial Fibrosis in Digitized
  Kidney Biopsies.* **Am J Pathol 2021.** DOI: 10.1016/j.ajpath.2021.05.005.
- Trichrome WSIs; OSUWMC (n=67) + KPMP (n=28); DL accuracy 71.8% / 65.0%. `[VERIFIED-CITE]`

### B6. Athavale et al., TRI_IF (trichrome interstitial-fibrosis hybrid model)
- Athavale et al. *A deep learning and morphometric hybrid model for automated quantification of
  kidney interstitial fibrosis in trichrome-stained whole-slide images.* **J. Pathol. Inform.
  (2026)**; ScienceDirect S2153353926001070 · PMC12994085 · PMID **41852656**.
- **Xception + XGBoost regressor** predicts an **image-specific blue-to-red pixel-intensity
  threshold**; trained on **315 NEPTUNE patients / 612 biopsies**; no manual annotations.
- **Pub. date 2026.** `[VERIFIED-CITE]`

### B7. Liu et al., Nephrol Dial Transplant (end-to-end IF assessment)
- Liu et al. *End-to-end interstitial fibrosis assessment of kidney biopsies with a
  machine-learning-based model.* **Nephrol Dial Transplant.**
- Validated cortex / glomerulus / tubule segmentation combined into one model for IF extent.
- **Pub. date TO CONFIRM.** `[VERIFIED-CITE]` (identity), date `[UNVERIFIED]`.

### B8. ResNet-50 trichrome IF classifier (Diagnostic Pathology 2026)
- *Quantification of interstitial fibrosis in digitized kidney biopsies … ResNet-50 transfer
  learning.* **Diagnostic Pathology 2026** (Springer s13000-026-01763-1); PMC12958591; PMID 41639733.
- Trichrome-stained biopsies; accuracy 73% (95% CI 65–81%), κ = 0.68. `[VERIFIED-CITE]`

### B9. Hierarchical IFTA measurement (Measurement, 2022)
- *Interstitial fibrosis and tubular atrophy measurement via …* **Measurement (2022)**
  (ScienceDirect S0263224122010818): whole-tissue (cortex + medulla) Kidney-Tissue Module then
  IFTA Module. `[VERIFIED-CITE]`

### B10. Seminal / foundational (non-patent literature relied upon by the art)
- **Ruifrok & Johnston (2001)** — colour deconvolution of RGB absorbance into stain
  concentrations. Basis of the classical pathway. `[VERIFIED-CITE]`
- **Macenko et al. (2009)**; **Reinhard et al. (2001)** — stain / colour normalisation
  (these are the canonical normalisation methods, used generically). `[VERIFIED-CITE]`
- **ImageJ Colour Deconvolution** (Landini) — widely-published Masson's-trichrome collagen
  quantification workflow (blue channel = collagen). `[VERIFIED-CITE]`
- **Kolachalama et al.** — DL analysis of kidney fibrosis biopsy images for CKD staging.
  `[VERIFIED-CITE]`

---

## C. Patents on image-quality control / measurement acceptance / refusal (neighbouring domain)

### C1. WO2022108912A1 — "Automated medical image quality control system"
- **Published 2022** (WO/2022/108912). Priority `[TO CONFIRM]`.
- Discloses: a first deep-learning network estimating medical-image quality; a second component
  performing **out-of-distribution detection**; a discriminative accept/unacceptable-quality
  model; and a feature that **"prevents the return of unexpected or unacceptable outputs …
  due to uncertainty estimations"**. Applies to medical images generally. `[VERIFIED-CITE]`

### C2. US12387321 — "Medical image analysis system and method for managing digital pathology"
- **Granted** (US grant ~2025; date TO CONFIRM).
- "Catch-and-release" system: configured to **reject digital images if at least one staining
  quality parameter, slide quality parameter, fixation quality parameter, image focus
  parameter, or artefact … is outside a predetermined quality measure or quality score range**. `[VERIFIED-CITE]`

### C3. US10628932 — "Quality indicators for collection of and automated measurement of … images"
- **Granted ~2020.** Discloses quality and **acceptability indicators** determining when images
  are suitable **for automatically performing measurements** (e.g. ejection fraction), using
  AI/DL. `[VERIFIED-CITE]`

### C4. US9008405B2 — "Methods and systems for assessing image quality in … imaging"
- **Granted ~2015.** Image-property + anatomic-localisation-based **image quality score**;
  uncertainty/confidence-interval computation as a quantitative quality metric. `[VERIFIED-CITE]`

### C5. Other adjacent records surfaced (identity only)
- US11268950, US11219630 — engineered renal-tissue assays / TGF-β1 fibrosis **biology**
  (not image analysis). `[VERIFIED-CITE]`
- WO2012159107A1 — inhibition of renal fibrosis (**therapeutics**, not imaging). `[VERIFIED-CITE]`
- CN121784301A — urinary ceruloplasmin **biomarker** for renal fibrosis (not imaging). `[VERIFIED-CITE]`

---

## D. Indian patent records

- Targeted searches of Indian patent records (InPASS), WIPO PATENTSCOPE, Espacenet and Google
  Patents did **not** surface a directly on-point Indian patent directed to
  *automated Masson's-trichrome renal collagen/fibrosis quantification with an AI-versus-classical
  reliability-gated measurement control*. `[VERIFIED-CITE]` (search outcome)
- **This is a negative search result, not proof of absence.** A formal InPASS/Espacenet/PATENTSCOPE
  professional search with CPC/IPC classes (G06T7/0012, G06T2207/30024, G06T2207/30084,
  G16H30/40, A61B5/00) and a legal-status report remains **required** — see
  [MISSING_EVIDENCE.md](computer://d:\patent\patent_prep\prior_art_and_novelty\MISSING_EVIDENCE.md). `[ASSESSMENT]`

---

## E. Project-internal evidence sources (not prior art — cited for support only)

- `patent_prep/experiments/technical_benefit/TECHNICAL_BENEFIT_REPORT.md`
- `patent_prep/experiments/collagen_validation/COLLAGEN_VALIDATION_REPORT.md`
- `patent_prep/PATENT_EVIDENCE_REGISTER.md`
- Source: `RenalFibro_AI_v2/src/renalguard/policy.py`,
  `src/uncertainty/reliability.py`,
  `src/collagen_quantification/quantifier.py`,
  `src/quality_control/qc_engine.py`,
  `src/measurement/engine.py`.
