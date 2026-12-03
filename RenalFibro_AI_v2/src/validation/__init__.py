"""Pathologist validation and comparison package for RenalFibro-AI."""

from .comparison import (
    ClassValidationResult,
    CohortValidationSummary,
    align_and_compare_expert_vs_ai,
    compare_expert_vs_ai,
    compute_lin_ccc,
    summarize_cohort_validation,
)
from .inter_rater import (
    CohortInterRaterSummary,
    InterRaterComparisonResult,
    compare_inter_rater_annotations,
    compute_pixel_cohens_kappa,
    summarize_cohort_inter_rater_agreement,
)
from .execution_record import (
    ValidationExecutionRecord,
    ValidationRecordLedger,
)
from .provenance_tracker import ValidationTag, tag_value

__all__ = [
    "ClassValidationResult",
    "CohortValidationSummary",
    "ValidationTag",
    "align_and_compare_expert_vs_ai",
    "compare_expert_vs_ai",
    "compute_lin_ccc",
    "summarize_cohort_validation",
    "tag_value",
    "CohortInterRaterSummary",
    "InterRaterComparisonResult",
    "compare_inter_rater_annotations",
    "compute_pixel_cohens_kappa",
    "summarize_cohort_inter_rater_agreement",
    "ValidationExecutionRecord",
    "ValidationRecordLedger",
]
