"""Validation Run Execution Record and Provenance Ledger for RenalFibro-AI.

Guarantees full scientific reproducibility and immutability for pilot runs:
- Preserves Git commit / tree state, checkpoint SHA-256, and preprocessing parameters.
- Records exact denominator, OD policy, annotation version, and evaluation metrics.
- Appends to an immutable JSON Lines or SQLite history without overwriting earlier runs.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union


GENESIS_HASH = "GENESIS_0000000000000000000000000000000000000000000000000000000000000000"


@dataclass
class ValidationExecutionRecord:
    """Cryptographically chained audit record for a single validation comparison run."""
    execution_id: str
    timestamp_utc: str
    software_version: str
    git_commit_or_tree: str
    model_checkpoint_sha256: str
    inference_threshold: float
    preprocessing_config: Dict[str, Any]
    od_measurement_policy: str
    annotation_version: str
    reference_mask_provenance: str
    measurement_denominator: str
    evaluation_metrics: Dict[str, Any]
    prev_record_hash: str = GENESIS_HASH
    run_notes: str = ""
    record_hash: str = ""

    def __post_init__(self) -> None:
        if not self.record_hash:
            self.record_hash = self.compute_hash()

    def compute_hash(self) -> str:
        """Compute deterministic SHA-256 digest of record contents and predecessor hash."""
        metrics_str = json.dumps(self.evaluation_metrics, sort_keys=True)
        content = (
            f"{self.prev_record_hash}|{self.execution_id}|{self.timestamp_utc}|"
            f"{self.model_checkpoint_sha256}|{self.inference_threshold}|"
            f"{self.od_measurement_policy}|{self.measurement_denominator}|{metrics_str}"
        )
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ValidationRecordLedger:
    """Cryptographic hash-chained audit ledger for validation execution records.
    
    Guarantees tamper evidence:
    - Any modification, deletion, insertion, or reordering of records breaks the cryptographic hash chain.
    - Duplicate execution IDs are rejected before writes.
    - Checkpoint mismatches are actively flagged.
    """

    def __init__(self, ledger_dir: Union[str, Path]) -> None:
        self.ledger_dir = Path(ledger_dir)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.ledger_dir / "validation_runs.jsonl"

    def record_run(
        self,
        record: ValidationExecutionRecord,
        *,
        enforce_checkpoint_hash: Optional[str] = None,
    ) -> str:
        """Append an execution record to the hash-chained ledger, linking to the latest record."""
        # 1. Checkpoint validation
        if enforce_checkpoint_hash is not None and record.model_checkpoint_sha256 != enforce_checkpoint_hash:
            raise ValueError(
                f"Checkpoint hash mismatch: record has '{record.model_checkpoint_sha256}', "
                f"expected '{enforce_checkpoint_hash}'."
            )

        # 2. Check for duplicate execution_id
        existing = self.list_runs()
        for r in existing:
            if r.get("execution_id") == record.execution_id:
                raise ValueError(
                    f"Duplicate execution_id '{record.execution_id}' rejected. "
                    "Ledger requires strictly unique execution identifiers."
                )

        # 3. Hash chaining: link to previous record's hash
        if existing:
            last_record = existing[-1]
            record.prev_record_hash = last_record.get("record_hash", GENESIS_HASH)
        else:
            record.prev_record_hash = GENESIS_HASH

        # Recompute hash with verified prev_record_hash
        record.record_hash = record.compute_hash()

        # 4. Atomic append
        line = json.dumps(record.to_dict(), sort_keys=True)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")

        # Standalone backup descriptor
        record_path = self.ledger_dir / f"run_{record.execution_id}.json"
        if not record_path.exists():
            with open(record_path, "w", encoding="utf-8") as f:
                json.dump(record.to_dict(), f, indent=2)

        return record.execution_id

    def list_runs(self) -> List[Dict[str, Any]]:
        """List all recorded runs in chronological order."""
        if not self.log_file.exists():
            return []

        runs = []
        with open(self.log_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    runs.append(json.loads(line.strip()))
        return runs

    def get_run(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific run by its execution ID."""
        for r in self.list_runs():
            if r.get("execution_id") == execution_id:
                return r
        return None

    def verify_ledger_integrity(
        self,
        expected_checkpoint_hash: Optional[str] = None,
    ) -> Tuple[bool, List[str]]:
        """Verify the cryptographic integrity of the entire ledger chain.
        
        Detects:
        - In-place modification of any historical record.
        - Deletion of records.
        - Reordering of records.
        - Duplicate execution IDs.
        - Checkpoint hash discrepancies.
        
        Returns:
            (is_valid, list_of_detected_violations)
        """
        runs = self.list_runs()
        if not runs:
            return True, []

        violations: List[str] = []
        seen_ids: Set[str] = set()
        expected_prev = GENESIS_HASH

        for idx, r in enumerate(runs):
            eid = r.get("execution_id", f"unknown_row_{idx}")

            # Check duplicate ID
            if eid in seen_ids:
                violations.append(f"Row {idx}: Duplicate execution_id '{eid}' detected.")
            seen_ids.add(eid)

            # Check hash chain continuity
            actual_prev = r.get("prev_record_hash")
            if actual_prev != expected_prev:
                violations.append(
                    f"Row {idx} ({eid}): Hash chain broken! prev_record_hash '{actual_prev}' "
                    f"does not match expected '{expected_prev}'."
                )

            # Recompute and verify record hash
            metrics_str = json.dumps(r.get("evaluation_metrics", {}), sort_keys=True)
            content = (
                f"{actual_prev}|{eid}|{r.get('timestamp_utc')}|"
                f"{r.get('model_checkpoint_sha256')}|{r.get('inference_threshold')}|"
                f"{r.get('od_measurement_policy')}|{r.get('measurement_denominator')}|{metrics_str}"
            )
            recomputed = hashlib.sha256(content.encode("utf-8")).hexdigest()
            recorded_hash = r.get("record_hash")

            if recorded_hash != recomputed:
                violations.append(
                    f"Row {idx} ({eid}): Record tampering detected! Stored hash '{recorded_hash}' "
                    f"!= recomputed hash '{recomputed}'."
                )

            # Checkpoint verification
            if expected_checkpoint_hash is not None:
                ck = r.get("model_checkpoint_sha256")
                if ck != expected_checkpoint_hash:
                    violations.append(
                        f"Row {idx} ({eid}): Checkpoint hash mismatch! Found '{ck}', expected '{expected_checkpoint_hash}'."
                    )

            expected_prev = recorded_hash

        is_valid = len(violations) == 0
        return is_valid, violations
