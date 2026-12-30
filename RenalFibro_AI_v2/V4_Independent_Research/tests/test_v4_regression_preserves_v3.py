"""Regression test ensuring V4 development strictly preserves the frozen V3 release."""

import hashlib
import csv
from pathlib import Path

repo_root = Path("D:/patent/RenalFibro_AI_v2")


def test_v3_frozen_checkpoint_hashes_unmodified():
    """Verify that all frozen model checkpoints and baseline scripts match V3-F1.3 hashes."""
    integrity_csv = repo_root / "V3F1_3_FROZEN_ASSET_INTEGRITY.csv"
    assert integrity_csv.is_file(), "V3F1_3_FROZEN_ASSET_INTEGRITY.csv missing"

    with open(integrity_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fp = Path(row["file_path"])
            assert fp.is_file(), f"Frozen asset missing: {fp}"

            h = hashlib.sha256()
            with open(fp, "rb") as bf:
                while chunk := bf.read(65536):
                    h.update(chunk)
            actual_hash = h.hexdigest().lower()
            expected_hash = row["authoritative_historical_hash"].lower()

            assert actual_hash == expected_hash, (
                f"Frozen asset integrity violation: {row['asset_name']} "
                f"actual {actual_hash} != expected {expected_hash}"
            )


def test_v3_stage4a_test_file_remains_intact():
    """Verify that tests/unit/test_stage4a_output_consistency.py remains intact at 10,465 bytes."""
    t_file = repo_root / "tests" / "unit" / "test_stage4a_output_consistency.py"
    assert t_file.is_file()
    assert t_file.stat().st_size == 10465

    h = hashlib.sha256(t_file.read_bytes()).hexdigest().lower()
    expected = "fce3cde63334c0a1011b9277623d8876a4b60fa12604fce652462d29b55d4122"
    assert h == expected
