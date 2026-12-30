# RenalFibro-AI v3 — Stage V3-E Dataset Acquisition & Permission Specification

**Gate Status:** **STOPPED AT STAGE V3-E — NO DATA DOWNLOADED; AWAITING EXPLICIT APPROVAL**  
**Machine-Readable Specification:** [`v3_dataset_requirements.csv`](file:///D:/patent/RenalFibro_AI_v2/RENALFIBRO_V3_DEVELOPMENT/v3_dataset_requirements.csv)

---

## 1. Local Baseline Asset Audit (Why External Data Are Required)

- **RENFAST local dataset:** Frozen binary fibrosis training baseline (`4.1 µm/px` Masson's Trichrome, 10 filename families in test set; no multi-class renal compartment masks; commercial/patent licensing requires verification before new model training).
- **KPMP local subset:** Unverified reference masks for fibrosis; reuse/redistribution terms require formal DUA confirmation before retraining.
- **Commercial multi-scanner WSIs (`.ndpi`, `.mrxs`, `.scn`, `.bif`, real `.svs`):** `0` authorized slides present locally.
- **Multi-pathologist compartment annotations:** `0` cleared consensus packages present locally.
- **Matched multi-patient histology + bulk RNA-seq / Visium cohorts:** `0` cleared multi-center cohorts present locally.

## 2. Required Dataset Acquisition Packages (Pending Approval)

| Package ID | Target Capability | Required Format & Metadata | Minimum Sample Size | Mandatory Governance & Licensing Gate |
| :--- | :--- | :--- | :--- | :--- |
| **DATA-01** | Multi-scanner physical metrology validation (Feature A) | Calibrated `.svs`, `.ndpi`, `.mrxs` (with `.dat` folder), `.scn`, `.bif`, OME-TIFF slides | $\ge 2\text{–}3$ slides per scanner vendor ($\ge 10\text{–}15$ total) | De-identified, cleared licence/DUA, verified scanner MPP metadata |
| **DATA-02** | External optical stage-micrometer validation (Feature A) | Brightfield microscope captures of NIST-traceable 1 mm / 10 µm stage micrometer + SHA-256 | $\ge 3$ captures per objective (4×, 10×, 20×, 40×) | Instrument ID, objective label, calibration date, ruling tolerance certificate |
| **DATA-03** | Renal compartment segmentation development & internal test (Feature B — Stage V3-F) | Calibrated Masson's Trichrome renal biopsy WSIs across normal to severe IFTA, $\ge 2$ scanners | $\ge 80\text{–}150$ independent patients (patient-stratified 70/15/15 split) | IRB/ethics approval, DUA permitting model training, de-identified patient/slide IDs, blinded 2-pathologist + adjudicator annotations |
| **DATA-04** | External compartment & fibrosis hold-out validation (Features A & B) | Independent center/scanner Masson's Trichrome renal biopsy WSIs | $\ge 30\text{–}50$ independent patients from $\ge 1$ unseen center | Separate institution/scanner, locked test set never used in training/tuning |
| **DATA-05** | Bulk RNA-seq molecular profiling & histology association (Feature C) | Raw count matrices + TPM/sample metadata + verified same-biopsy pairing manifest | $\ge 30\text{–}50$ independent paired patients | IRB/DUA clearance, explicit `case_id` & `sample_id` linkage, batch/library metadata |
| **DATA-06** | Spatial transcriptomics integration (Feature C) | 10x Visium `.h5`/`.mtx` + `tissue_positions.csv` + co-registered high-res Trichrome/H&E tissue image | $\ge 10\text{–}20$ independent patient sections | IRB/DUA clearance, verified spot-to-WSI spatial transform, multi-patient provenance |
| **DATA-07** | Optional multimodal image-to-gene study (Stage V3-G — Deferred) | Multi-center paired calibrated WSIs + measured bulk/spatial RNA-seq | $\ge 150\text{–}300$ independent patients + $\ge 1$ external hold-out center | Separate Stage V3-G approval; NOT required for core v3 platform release |
