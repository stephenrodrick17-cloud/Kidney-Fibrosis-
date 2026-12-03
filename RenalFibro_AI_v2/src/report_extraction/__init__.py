"""Module G — Pathology Biopsy Report Text Extraction & Non-Coercive Reconciliation."""

from report_extraction.parser import (
    ComparisonRow,
    ComparisonStatus,
    EvidenceSpan,
    ExtractedReportFindings,
    ReportComparisonResult,
    extract_text_from_file,
    parse_biopsy_report_text,
    reconcile_report_with_image,
)

__all__ = [
    "ComparisonRow",
    "ComparisonStatus",
    "EvidenceSpan",
    "ExtractedReportFindings",
    "ReportComparisonResult",
    "extract_text_from_file",
    "parse_biopsy_report_text",
    "reconcile_report_with_image",
]
