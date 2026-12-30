"""Tests for anatomical model registry, weight validation, and licensing governance gate."""

import hashlib
import tempfile
import sys
from pathlib import Path
import pytest

v4_src = Path(__file__).resolve().parents[1] / "src"
if str(v4_src) not in sys.path:
    sys.path.insert(0, str(v4_src))

from anatomy.availability import AnatomyAvailabilityStatus, SemanticClass
from anatomy.model_registry import (
    AnatomicalModelRecord,
    AnatomicalModelRegistry,
    get_default_v4_anatomical_registry,
)


def test_default_registry_initialization():
    """Verify default V4 model registry initializes with all unweighted candidates marked UNAVAILABLE."""
    reg = get_default_v4_anatomical_registry()
    models = reg.list_models()
    assert len(models) >= 3

    for m in models:
        avail, reason = m.check_operational_readiness()
        assert avail == AnatomyAvailabilityStatus.UNAVAILABLE
        assert "Missing or corrupted weights" in reason or "no trained weights" in reason


def test_model_weight_verification_detects_mismatch():
    """Verify that verify_weights verifies SHA-256 and detects corrupted files."""
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as f:
        f.write(b"fake model weight bytes 12345")
        f_path = Path(f.name)

    correct_hash = hashlib.sha256(b"fake model weight bytes 12345").hexdigest()
    wrong_hash = "0000000000000000000000000000000000000000000000000000000000000000"

    try:
        # 1. Matching hash
        rec_good = AnatomicalModelRecord(
            model_id="test_model_good",
            architecture="UNet",
            target_class=SemanticClass.GLOMERULUS,
            repository_url="https://test.local",
            publication_doi="10.1000/test",
            code_licence="MIT",
            weight_licence="MIT",
            training_dataset="Synthetic",
            training_annotation_provenance="Test",
            commercial_use_permitted=True,
            redistribution_permitted=True,
            fine_tuning_permitted=True,
            supported_stains=["pas"],
            supported_tissue="kidney",
            expected_mpp_range=(0.25, 0.50),
            expected_input_channels=3,
            output_classes=["bg", "glom"],
            validation_status="BENCHMARKED",
            weight_path=f_path,
            expected_sha256=correct_hash,
        )
        ok, msg = rec_good.verify_weights()
        assert ok
        status, _ = rec_good.check_operational_readiness()
        assert status == AnatomyAvailabilityStatus.AVAILABLE

        # 2. Corrupted hash
        rec_bad = AnatomicalModelRecord(
            model_id="test_model_bad",
            architecture="UNet",
            target_class=SemanticClass.GLOMERULUS,
            repository_url="https://test.local",
            publication_doi="10.1000/test",
            code_licence="MIT",
            weight_licence="MIT",
            training_dataset="Synthetic",
            training_annotation_provenance="Test",
            commercial_use_permitted=True,
            redistribution_permitted=True,
            fine_tuning_permitted=True,
            supported_stains=["pas"],
            supported_tissue="kidney",
            expected_mpp_range=(0.25, 0.50),
            expected_input_channels=3,
            output_classes=["bg", "glom"],
            validation_status="BENCHMARKED",
            weight_path=f_path,
            expected_sha256=wrong_hash,
        )
        ok, msg = rec_bad.verify_weights()
        assert not ok
        assert "Checksum mismatch" in msg

    finally:
        if f_path.exists():
            f_path.unlink()


def test_licensing_gate_blocks_restricted_use():
    """Verify that licensing gate blocks commercial deployment when commercial_use_permitted is False."""
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as f:
        f.write(b"model data")
        f_path = Path(f.name)

    h = hashlib.sha256(b"model data").hexdigest()

    try:
        rec_nc = AnatomicalModelRecord(
            model_id="academic_only_model",
            architecture="UNet",
            target_class=SemanticClass.GLOMERULUS,
            repository_url="https://test.local",
            publication_doi="10.1000/test",
            code_licence="GPL-3.0",
            weight_licence="CC-BY-NC-4.0",
            training_dataset="Academic",
            training_annotation_provenance="Test",
            commercial_use_permitted=False,
            redistribution_permitted=True,
            fine_tuning_permitted=True,
            supported_stains=["pas"],
            supported_tissue="kidney",
            expected_mpp_range=(0.25, 0.50),
            expected_input_channels=3,
            output_classes=["bg", "glom"],
            validation_status="BENCHMARKED",
            weight_path=f_path,
            expected_sha256=h,
        )

        # Non-commercial query succeeds
        status, _ = rec_nc.check_operational_readiness(require_commercial=False)
        assert status == AnatomyAvailabilityStatus.AVAILABLE

        # Commercial query is BLOCKED_BY_LICENCE
        status, reason = rec_nc.check_operational_readiness(require_commercial=True)
        assert status == AnatomyAvailabilityStatus.BLOCKED_BY_LICENCE
        assert "Commercial use prohibited" in reason

    finally:
        if f_path.exists():
            f_path.unlink()
