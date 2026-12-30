# Phase 5 - Structured Morphological Review Protocol

## Purpose and scope

This worksheet prepares a human, non-diagnostic morphological review of the major disagreement regions selected in Phase 4. It does not rerun inference or create/modify any segmentation. It contains 20 entries: 10 U-Net-only components and 10 collagen-only components.

## How to use the worksheet

1. Open the image named in `image_filename` from the Phase 4 directory. Each image contains aligned original-image, U-Net mask, collagen mask, and agreement/boundary-overlay panels.
2. Record objective visual observations in `reviewer_observations`; do not infer a clinical diagnosis from a mask label.
3. If appropriate, select one provisional `morphological_category` from the list below. Leave it blank if uncertain; do not force a classification.
4. Record confidence in `visual_assessment_confidence` (suggested values: Low, Moderate, High). This is confidence in the visual categorization only, not confidence in diagnosis or fibrosis severity.
5. `expert_pathology_review_required` is prefilled as recommended because these are selected major-disagreement review candidates. The reviewer may document a decision in their observations or the column.

The `reviewer_observations`, `morphological_category`, and `visual_assessment_confidence` cells are intentionally blank for human assessment. No category was assigned automatically. The component geometry and boundary values are copied from the Phase 4 index; coordinates use x-right/y-down, zero-based pixels, and inclusive component bounding-box endpoints.

## Provisional morphological categories

Choose only after visual review; these are organizational categories, not diagnostic conclusions:

- Fibrotic-appearing / collagen-rich morphology
- Tubular or other tissue structure
- Tissue boundary
- Staining variation
- Fold, debris or artefact
- Background / non-tissue
- Indeterminate

## Interpretation safeguards

- **U-Net-only does not mean false positive.** It means only that the U-Net mask marks the pixel/component positive while the classical collagen mask does not.
- **Collagen-only does not mean false negative.** It means only that the classical collagen mask marks the pixel/component positive while the U-Net mask does not.
- **Neither segmentation method is established as ground truth.** The worksheet provides no accuracy labels.
- **Morphological appearance alone does not establish fibrosis severity.** Expert annotation, clinical context, and an appropriate validation design would be needed for such conclusions.
- Do not infer named anatomy, diagnostic status, or biological cause from the disagreement class alone. Keep uncertain regions unclassified/indeterminate.

## Provenance and integrity

- Phase 4 source files read: 23.
- SHA-256 of the sorted Phase 4 relative-path/hash manifest: `0df5a73fc90ddb291c6d74dbad42a9149aec75053d7a27185291c1ed6d2e3941`.
- Phase 4 source manifest was rechecked after generation and matched exactly.
- New files are saved in the separate `phase5_morphological_review` directory. Phase 2, Phase 3, Phase 4, and database records were not modified.
