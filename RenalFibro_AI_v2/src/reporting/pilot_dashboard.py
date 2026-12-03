"""Pathologist Pilot Operational Dashboard for RenalFibro-AI.

Tracks operational throughput and workflow readiness without fabricating patient statistics:
- Cases received, QC verified, awaiting raters, double-annotated, adjudicated, eligible for evaluation.
- Detailed breakdown of excluded cases and rejection reasons.
- Text, Markdown, and JSON serialization.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PilotDashboardSummary:
    """Operational metrics tracking pilot cohort progression through the annotation workflow."""
    study_id: str
    total_cases_received: int = 0
    cases_passing_qc: int = 0
    cases_awaiting_annotations: int = 0
    cases_with_two_independent_annotations: int = 0
    cases_adjudicated: int = 0
    cases_eligible_for_ai_comparison: int = 0
    cases_excluded: int = 0
    exclusion_reasons: Dict[str, int] = field(default_factory=dict)
    notes: str = "Operational status summary only; no patient clinical data displayed."

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def render_markdown(self) -> str:
        """Render pilot dashboard summary as GitHub Flavored Markdown."""
        lines = [
            f"# Pathologist Pilot Operational Dashboard — {self.study_id}",
            "",
            "| Operational Stage | Count | Percentage of Received |",
            "| :--- | :---: | :---: |",
            f"| **Total Cases Received** | {self.total_cases_received} | 100.0% |",
            f"| Cases Passing Technical QC | {self.cases_passing_qc} | {self._pct(self.cases_passing_qc)} |",
            f"| Cases Awaiting Rater Submissions | {self.cases_awaiting_annotations} | {self._pct(self.cases_awaiting_annotations)} |",
            f"| Cases with Two Independent Annotations | {self.cases_with_two_independent_annotations} | {self._pct(self.cases_with_two_independent_annotations)} |",
            f"| Cases Adjudicated (Consensus Reached) | {self.cases_adjudicated} | {self._pct(self.cases_adjudicated)} |",
            f"| **Cases Eligible for AI vs. Expert Comparison** | **{self.cases_eligible_for_ai_comparison}** | **{self._pct(self.cases_eligible_for_ai_comparison)}** |",
            f"| Cases Excluded | {self.cases_excluded} | {self._pct(self.cases_excluded)} |",
            "",
        ]

        if self.exclusion_reasons:
            lines.extend([
                "### Exclusion Breakdown",
                "",
                "| Reason for Exclusion | Count |",
                "| :--- | :---: |",
            ])
            for reason, cnt in self.exclusion_reasons.items():
                lines.append(f"| {reason} | {cnt} |")
            lines.append("")

        lines.extend([
            "> [!NOTE]",
            "> This dashboard reflects technical and annotation workflow progress only.",
            "> No diagnostic claims, clinical interpretations, or fabricated patient metrics are asserted.",
        ])

        return "\n".join(lines)

    def _pct(self, val: int) -> str:
        if self.total_cases_received == 0:
            return "0.0%"
        return f"{(val / self.total_cases_received) * 100.0:.1f}%"


def build_pilot_dashboard(
    cohort_cases: List[Dict[str, Any]],
    study_id: str = "PILOT_RENALFIBRO_2026",
) -> PilotDashboardSummary:
    """Compile operational dashboard summary from cohort case records."""
    total = len(cohort_cases)
    qc_pass = 0
    awaiting = 0
    two_raters = 0
    adjudicated = 0
    eligible = 0
    excluded = 0
    reasons: Dict[str, int] = {}

    for c in cohort_cases:
        inc = c.get("inclusion_status", "INCLUDED")
        if inc == "EXCLUDED":
            excluded += 1
            r = c.get("exclusion_reason", "Unspecified exclusion")
            reasons[r] = reasons.get(r, 0) + 1
            continue

        qc_pass += 1
        status = c.get("annotation_status", "PENDING_RATERS")
        if status in ("PENDING_RATERS", "AWAITING_RATERS", "RATER_1_DONE"):
            awaiting += 1
        elif status == "BOTH_RATERS_DONE":
            two_raters += 1
        elif status in ("ADJUDICATED", "CONSENSUS_READY", "CONSENSUS_REACHED"):
            two_raters += 1
            adjudicated += 1
            eligible += 1

    return PilotDashboardSummary(
        study_id=study_id,
        total_cases_received=total,
        cases_passing_qc=qc_pass,
        cases_awaiting_annotations=awaiting,
        cases_with_two_independent_annotations=two_raters,
        cases_adjudicated=adjudicated,
        cases_eligible_for_ai_comparison=eligible,
        cases_excluded=excluded,
        exclusion_reasons=reasons,
    )
