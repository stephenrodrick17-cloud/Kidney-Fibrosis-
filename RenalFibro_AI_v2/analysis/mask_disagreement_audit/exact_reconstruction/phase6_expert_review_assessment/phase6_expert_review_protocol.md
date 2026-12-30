# Phase 6 - Independent Expert Review Protocol

## Purpose and scope

This protocol prepares a staged, independent visual review of 20 Phase 4 disagreement regions: 10 U-Net-only and 10 collagen-only. It does not assign expert labels, determine which mask is correct, or validate clinical performance.

The Phase 5 worksheet contains no human observations, categories, or confidence values. Phase 6 creates a new blank template; it does not edit the Phase 5 record.

## Proposed review sequence

Use two renal pathologists where available. Give each a distinct anonymized reviewer code. Reviewers should work independently before any consensus discussion.

1. **Original RGB first.** A coordinator presents only the original RGB crop for each indexed region. Do not show the Phase 4 composite or disclose which mask identified the region yet. Record morphology observations before seeing any segmentation. Since Phase 4 files are four-panel composites, the coordinator must present only the original panel for this first stage; do not send the composite at this point.
2. **U-Net mask separately.** After the first observations are recorded and time-stamped, present the U-Net mask crop. Record any additional observation without treating the mask as a reference label.
3. **Collagen mask separately.** Present the classical collagen mask crop independently. Record observations without assuming that collagen-associated color is fibrosis or a correct reference.
4. **Combined overlay last.** Only after both independent mask reviews are recorded, present the agreement/disagreement overlay, including the eligibility-boundary and proximity bands.
5. **Record and classify.** Enter concise, visible-image observations in `reviewer_observations`. If a category is supportable, choose one provisional category from the list below. Leave the category blank or use `Indeterminate` when a reliable visual classification is not possible.
6. **Record confidence and interpretability.** Record confidence in the visual assessment (suggested values: `Low`, `Moderate`, `High`) and whether the region is interpretable. These fields describe visual review only, not confidence in diagnosis or fibrosis severity.
7. **Resolve disagreement.** Compare independently completed worksheets only after both are locked. Record reviewer disagreement. Refer unresolved or clinically consequential differences for consensus review; document the final adjudication and date only after that review.

## Provisional visual categories

These are organizational categories for review, not validated histopathological diagnoses or fibrosis grades:

- Fibrotic-appearing / collagen-rich morphology
- Tubular or other tissue structure
- Tissue boundary
- Staining variation
- Fold, debris or artefact
- Background / non-tissue
- Indeterminate

Do not force a category. The category and observations must come from the human reviewer, not image-processing rules, model predictions, component geometry, or the disagreement class.

## Interpretation safeguards

- U-Net-only does not mean false positive.
- Collagen-only does not mean false negative.
- Neither segmentation method is established as ground truth.
- Morphological appearance alone does not establish fibrosis severity.
- Do not infer named anatomy, diagnostic status, or biological cause from a crop without adequate evidence.
- The review is a research evidence-gathering exercise. It is not clinical decision support and does not itself establish clinical performance.

## Template fields

`phase6_expert_review_template.csv` carries forward component identifiers, image references, area, coordinates, and boundary-distance values from Phase 5. All expert-assessment fields are intentionally blank: reviewer code, observations, category, confidence, interpretability, consensus requirement, reviewer disagreement, final adjudication, and review date.

The worksheet marks no result as accepted, rejected, positive, negative, or ground truth. The image references point to Phase 4 review images. For the original-first stage, use only the original RGB panel as described above; the full four-panel composite is for later stages.
