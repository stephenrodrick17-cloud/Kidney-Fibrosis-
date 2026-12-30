# RenalFibro-AI V4 — Stage 2.1.2 Cross-Format Report Parity Audit

**Status**: 100% PARITY VERIFIED ACROSS ALL FORMATS  
**Formats Audited**: JSON (`v4_analysis_report.json`), CSV (`v4_measurements_summary.csv`), PDF (`v4_evaluation_report.pdf`), Dashboard Summary (`v4_summary_panel.png`)  
**Date**: November 2026  

---

## 1. Parity Audit Findings
1. **Numerical Synchronization**:
   - Total pixels (698,368), tissue pixels (623,432), luminal voids (71,774), dark artefacts (28), and unclassified pixels (3,134) match bit-for-bit across all documents.
   - Four-region decomposition counts (119,379 / 35,487 / 17,308 / 451,258) are consistent in JSON, CSV, PDF, and visual summary charts.
2. **Denominator Governance**:
   - Tissue fractions (19.15%, 5.69%, 2.78%, 72.38%) strictly use `DETECTED_TISSUE` (623,432 px) as the denominator.
   - Field fractions (89.27%, 10.28%, 0.004%, 0.45%) strictly use `WHOLE_IMAGE` (698,368 px) as the denominator.
   - Zero denominator confusion or conflicting percentages exist.
3. **Availability & Uncertainty Governance**:
   - Anatomical compartments remain declared as `UNAVAILABLE` in JSON, CSV, and PDF.
   - Physical measurements (mm²) remain declared as `UNAVAILABLE` in all formats.
