# Known Technical, Data & Clinical Limitations — RenalFibro-AI v2

1. **No Clinical Validation:** Neither the frozen RENFAST U-Net nor Modules B–I have been clinically validated on external multi-centre cohorts or linked to clinical outcomes (eGFR decline, graft survival, ESRD progression).
2. **Compartment Segmentation Unavailability (`Module B`):** Because no verified, permissioned, multi-class renal compartment dataset exists locally, `eligible_cortex` and `eligible_interstitium` remain strictly `UNAVAILABLE` unless the user provides a validated checkpoint or reference compartment map. Whole-tissue percentages (`eligible_tissue`) are NOT equivalent to Banff cortical IFTA.
3. **RENFAST Training Distribution Blind Spots:**
   - All `50` official test patches in RENFAST exhibit `>= 25.24%` fibrosis; zero `0–5%` or `5–15%` low-fibrosis controls exist in the test split.
   - `4.1 µm/px` reference scale is an undocumented working assumption inferred for the RENFAST benchmark rather than verified scanner header metadata.
   - Brightness sensitivity (`(0.5, 1.5)` scaling failed Phase C stress testing with `-0.0440` Dice drop).
4. **Stain & Scanner Constraints:**
   - Frozen U-Net (`checkpoint_best.pt`) is compatible ONLY with RGB Masson's Trichrome images calibrated near `4.1 µm/px`.
   - KPMP local TRI slides lack confirmed Trichrome staining metadata, pathologist fibrosis masks, and commercial reuse clearance (`DatasetRegistry` blocks training on both `RENFAST_MENDELEY` and `KPMP_VISIUM_HISTOLOGY`).
5. **Collagen vs. Fibrosis Distinction (Module D vs. Module C):** Classical optical-density chromophore staining quantifies **collagen-associated dye absorbance area**, which includes physiological periglomerular/adventitial collagen and cannot measure biochemical collagen concentration or mature morphological scarring architecture by itself.
6. **OCR & Report Parsing Limits (Module G):** Local Tesseract OCR is not installed in the current environment (`shutil.which("tesseract") is None`); native `.txt`, `.md`, `.docx`, and digital text-stream `.pdf` reports parse deterministically, while scanned image-only PDFs cleanly report `OCR_UNAVAILABLE` rather than guessing text.
7. **Molecular Non-Inference (`Module I`):** Histopathology does not reliably measure gene transcript abundance without assay pairing. Module I refuses image-only gene prediction and reports strictly `EXPERIMENTAL` paired correlations only when valid molecular tables are supplied.
8. **Licensing & Patent Status:** Patent has NOT been filed. Neither RENFAST (blank Mendeley licence) nor KPMP currently holds verified commercial/patent redistribution rights in this workspace.
