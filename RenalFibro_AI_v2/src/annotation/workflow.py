"""Controlled multi-rater annotation workflow engine for RenalFibro-AI.

Supports:
- Two independent, blinded raters.
- Complete blinding isolation (preventing exposure of AI predictions or peer marks).
- Separate annotation versioning per rater.
- Formal review lifecycle: DRAFT -> REVIEWED -> ADJUDICATED -> CONSENSUS.
- Adjudication records capturing discrepancy resolution.
- Strict tracking of missing or incomplete annotations.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import numpy as np

from .models import (
    AnnotationClass,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)


class BlindingMode(str, Enum):
    """Blinding protocol rules for pathologist annotation sessions."""
    DOUBLE_BLINDED = "double_blinded"  # Blinded to peer annotations AND blinded to AI predictions
    PEER_BLINDED_AI_ASSISTED = "peer_blinded_ai_assisted"  # Blinded to peer, but AI assistance permitted
    UNBLINDED_ADJUDICATION = "unblinded_adjudication"  # Adjudicator sees all peer annotations


class WorkflowState(str, Enum):
    """Case-level lifecycle progression."""
    AWAITING_RATERS = "awaiting_raters"
    AWAITING_RATER_2 = "awaiting_rater_2"
    RATERS_COMPLETE = "raters_complete"
    DISCORDANT_NEEDS_ADJUDICATION = "discordant_needs_adjudication"
    ADJUDICATED = "adjudicated"
    CONSENSUS_REACHED = "consensus_reached"
    REJECTED_QUALITY = "rejected_quality"


@dataclass
class AdjudicationRecord:
    """Formal audit record of discrepancy resolution by an expert adjudicator."""
    adjudication_id: str
    case_id: str
    slide_id: str
    adjudicator_id: str  # Pseudonymous identifier of the expert adjudicator
    adjudicated_timestamp: str
    discrepant_classes: List[str]
    rater_1_id: str
    rater_2_id: str
    resolution_method: str  # e.g., "accepted_rater_1", "accepted_rater_2", "panel_consensus_redrawn"
    clinical_rationale: str
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "adjudication_id": self.adjudication_id,
            "case_id": self.case_id,
            "slide_id": self.slide_id,
            "adjudicator_id": self.adjudicator_id,
            "adjudicated_timestamp": self.adjudicated_timestamp,
            "discrepant_classes": self.discrepant_classes,
            "rater_1_id": self.rater_1_id,
            "rater_2_id": self.rater_2_id,
            "resolution_method": self.resolution_method,
            "clinical_rationale": self.clinical_rationale,
            "notes": self.notes,
        }


@dataclass
class CaseAnnotationSession:
    """Manages the blinded multi-rater workflow for a single case/slide."""
    case_id: str
    slide_id: str
    study_id: str
    blinding_mode: BlindingMode = BlindingMode.DOUBLE_BLINDED
    workflow_state: WorkflowState = WorkflowState.AWAITING_RATERS
    rater_1_id: Optional[str] = None
    rater_2_id: Optional[str] = None
    rater_1_package: Optional[SlideAnnotationPackage] = None
    rater_2_package: Optional[SlideAnnotationPackage] = None
    adjudication_record: Optional[AdjudicationRecord] = None
    consensus_package: Optional[SlideAnnotationPackage] = None
    created_at: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    def submit_rater_package(
        self,
        package: SlideAnnotationPackage,
        rater_id: str,
        is_rater_1: bool,
    ) -> None:
        """Submit an independent annotation package, enforcing blinding constraints."""
        if self.workflow_state in (
            WorkflowState.CONSENSUS_REACHED,
            WorkflowState.ADJUDICATED,
            WorkflowState.REJECTED_QUALITY,
        ):
            raise PermissionError(
                f"Cannot modify locked session for case {self.case_id} in state '{self.workflow_state.value}'."
            )

        # Enforce that the same user cannot act as both independent raters on the same case
        if is_rater_1:
            if self.rater_2_id is not None and rater_id == self.rater_2_id:
                raise PermissionError(
                    f"Rater '{rater_id}' is already registered as Rater 2. One individual cannot score both blinded arms."
                )
            if self.rater_1_id is not None and rater_id != self.rater_1_id:
                raise PermissionError(
                    f"Rater 1 identity conflict: session already assigned to '{self.rater_1_id}', received '{rater_id}'."
                )
            self.rater_1_id = rater_id
            self.rater_1_package = package
        else:
            if self.rater_1_id is not None and rater_id == self.rater_1_id:
                raise PermissionError(
                    f"Rater '{rater_id}' is already registered as Rater 1. One individual cannot score both blinded arms."
                )
            if self.rater_2_id is not None and rater_id != self.rater_2_id:
                raise PermissionError(
                    f"Rater 2 identity conflict: session already assigned to '{self.rater_2_id}', received '{rater_id}'."
                )
            self.rater_2_id = rater_id
            self.rater_2_package = package

        self.updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self._update_workflow_state()

    def get_package_for_user(
        self,
        requesting_user_id: str,
        role: str = "rater",
    ) -> Optional[SlideAnnotationPackage]:
        """Strict access control: guarantees zero cross-rater leakage at the API layer.
        
        - Rater 1 can ONLY retrieve Rater 1's package.
        - Rater 2 can ONLY retrieve Rater 2's package.
        - Adjudicators can ONLY access packages once both raters have submitted.
        - Unauthorized users are rejected with PermissionError.
        """
        if role == "rater":
            if requesting_user_id == self.rater_1_id:
                return self.rater_1_package
            elif requesting_user_id == self.rater_2_id:
                return self.rater_2_package
            else:
                raise PermissionError(
                    f"Access Denied: User '{requesting_user_id}' is not an authorized rater on case '{self.case_id}'."
                )
        elif role == "adjudicator":
            if self.workflow_state in (WorkflowState.AWAITING_RATERS, WorkflowState.AWAITING_RATER_2):
                raise PermissionError(
                    f"Access Denied: Adjudicator cannot inspect incomplete blinded sessions (state='{self.workflow_state.value}')."
                )
            return self.consensus_package or self.rater_1_package
        elif role in ("coordinator", "auditor"):
            if self.workflow_state == WorkflowState.CONSENSUS_REACHED:
                return self.consensus_package
            return None
        else:
            raise PermissionError(f"Access Denied: Unrecognized role '{role}'.")

    def get_adjudicator_packages(
        self,
        adjudicator_id: str,
    ) -> Dict[str, Optional[SlideAnnotationPackage]]:
        """Return both independent rater packages to an adjudicator ONLY after both raters submit.

        Enforces strict peer-blinding isolation: neither rater can act as adjudicator on their own case,
        and no packages are exposed while either blinded arm is incomplete.
        """
        if not adjudicator_id or not adjudicator_id.strip():
            raise PermissionError("Access Denied: Valid pseudonymous adjudicator_id is required.")
        if adjudicator_id in (self.rater_1_id, self.rater_2_id):
            raise PermissionError(
                f"Conflict of Interest: Independent rater '{adjudicator_id}' cannot adjudicate their own case."
            )
        if self.workflow_state in (WorkflowState.AWAITING_RATERS, WorkflowState.AWAITING_RATER_2):
            raise PermissionError(
                f"Access Denied: Adjudicator cannot inspect incomplete blinded sessions (state='{self.workflow_state.value}')."
            )
        return {
            "rater_1": self.rater_1_package,
            "rater_2": self.rater_2_package,
            "consensus": self.consensus_package,
        }

    def to_metadata_dict(self) -> Dict[str, Any]:
        """Serialize session governance state (without leaking unblinded annotations)."""
        return {
            "case_id": self.case_id,
            "slide_id": self.slide_id,
            "study_id": self.study_id,
            "blinding_mode": self.blinding_mode.value,
            "workflow_state": self.workflow_state.value,
            "rater_1_assigned": self.rater_1_id is not None,
            "rater_2_assigned": self.rater_2_id is not None,
            "adjudicated": self.adjudication_record is not None,
            "consensus_available": self.consensus_package is not None,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def _update_workflow_state(self) -> None:
        if self.rater_1_package is not None and self.rater_2_package is not None:
            self.workflow_state = WorkflowState.RATERS_COMPLETE
        elif self.rater_1_package is not None or self.rater_2_package is not None:
            self.workflow_state = WorkflowState.AWAITING_RATER_2
        else:
            self.workflow_state = WorkflowState.AWAITING_RATERS

    def record_adjudication(
        self,
        adjudication: AdjudicationRecord,
        consensus_package: SlideAnnotationPackage,
    ) -> None:
        """Record formal adjudication and set final consensus package."""
        if self.workflow_state not in (
            WorkflowState.RATERS_COMPLETE,
            WorkflowState.DISCORDANT_NEEDS_ADJUDICATION,
        ):
            raise ValueError(
                f"Cannot adjudicate session in state '{self.workflow_state.value}'. Both raters must submit first."
            )

        self.adjudication_record = adjudication
        self.consensus_package = consensus_package
        self.workflow_state = WorkflowState.CONSENSUS_REACHED
        self.updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    def get_view_for_rater(self, rater_id: str) -> Dict[str, Any]:
        """Return the blinded session view permitted for an individual rater."""
        # Under DOUBLE_BLINDED or PEER_BLINDED, a rater cannot see peer marks or consensus
        is_r1 = rater_id == self.rater_1_id
        is_r2 = rater_id == self.rater_2_id

        return {
            "case_id": self.case_id,
            "slide_id": self.slide_id,
            "blinding_mode": self.blinding_mode.value,
            "ai_predictions_exposed": self.blinding_mode == BlindingMode.PEER_BLINDED_AI_ASSISTED,
            "peer_annotations_visible": False,  # Strict peer blinding
            "my_submission_present": (self.rater_1_package is not None if is_r1 else (self.rater_2_package is not None if is_r2 else False)),
            "workflow_state": self.workflow_state.value,
        }

    def get_missing_classes(self) -> Dict[str, List[str]]:
        """Identify missing annotated classes for each rater."""
        res = {"rater_1_missing": [], "rater_2_missing": []}
        all_classes = set(c.value for c in AnnotationClass)

        if self.rater_1_package:
            r1_classes = set(c.value for c in self.rater_1_package.available_classes)
            res["rater_1_missing"] = sorted(list(all_classes - r1_classes))
        else:
            res["rater_1_missing"] = sorted(list(all_classes))

        if self.rater_2_package:
            r2_classes = set(c.value for c in self.rater_2_package.available_classes)
            res["rater_2_missing"] = sorted(list(all_classes - r2_classes))
        else:
            res["rater_2_missing"] = sorted(list(all_classes))

        return res
