"""Stage 4A — Output Consistency and Sample Validation Regression Tests.

Verifies:
1. JSON/PDF/CSV measurement availability consistency.
2. Missing MPP blocks physical area (mm2) but preserves dimensionless pixel fractions.
3. Rejection status propagation across all reports.
4. Missing renal compartment output honesty (no fabricated cortical/interstitial numbers).
5. Frozen baseline checkpoint hash immutability.
6. No gene-expression inference from images alone.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from application.pipeline import run_analysis_pipeline
from fibrosis_segmentation.architectures import UNetBaseline
from ingestion.loader import SampleMetadata
from provenance import ValidationMode, ValueProvenance, sha256_file
from reporting.exporter import export_analysis_outputs


@pytest.fixture
def mock_trichrome_bytes() -> bytes:
    """Generate a 256x256 synthetic trichrome kidney patch with collagen and tubules as PNG bytes."""
    rng = np.random.RandomState(42)
    # Background / cytoplasm reddish-pink (tubules)
    img = np.full((256, 256, 3), [190, 110, 110], dtype=np.uint8)
    # Add blue collagen fibers in interstitium
    col_mask = rng.rand(256, 256) < 0.20
    img[col_mask] = [40, 70, 180]
    # Add small white lumina
    lum_mask = rng.rand(256, 256) < 0.05
    img[lum_mask] = [245, 245, 245]
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, format="PNG")
    return buf.getvalue()


def test_json_pdf_csv_measurement_availability_consistency(tmp_path: Path, mock_trichrome_bytes: bytes):
    """Verify that JSON, PDF, and CSV share identical denominator availability decisions."""
    out_dir = tmp_path / "consistency_run"
    meta = SampleMetadata(specimen_id="CONSISTENCY_01", stain_type="massons_trichrome")

    res = run_analysis_pipeline(
        mock_trichrome_bytes,
        metadata=meta,
        source_name="test_patch.png",
        allow_scratch_mode=True,
        fibrosis_model=UNetBaseline().eval(),
    )

    exp = export_analysis_outputs(
        res.payload,
        raw_rgb=res.rgb_preview,
        fibrosis_mask=res.fibrosis_mask,
        collagen_mask=res.collagen_mask,
        uncertainty_map=res.uncertainty_heatmap,
        output_dir=out_dir,
        ledger_db_path=out_dir / "ledger.db",
    )

    # 1. Parse JSON
    parsed_json = json.loads(Path(exp["json"]).read_text(encoding="utf-8"))
    json_denoms = parsed_json["measurements"]["denominators"]
    assert set(json_denoms.keys()) == {
        "whole_image",
        "eligible_tissue",
        "eligible_cortex",
        "eligible_interstitium",
    }
    assert json_denoms["whole_image"]["available"] is True
    assert json_denoms["eligible_tissue"]["available"] is True
    assert json_denoms["eligible_cortex"]["available"] is False
    assert json_denoms["eligible_interstitium"]["available"] is False

    # 2. Parse CSV
    csv_rows = []
    with open(exp["csv"], "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            csv_rows.append(r)

    assert len(csv_rows) == 4
    csv_by_name = {r["denominator"]: r for r in csv_rows}
    assert set(csv_by_name.keys()) == set(json_denoms.keys())

    for dname, jd in json_denoms.items():
        cr = csv_by_name[dname]
        # Availability boolean matches
        assert (cr["available"].lower() == "true") == jd["available"]

        # Pixel count matches
        if jd["denominator_pixels"] is not None:
            assert int(cr["pixels"]) == jd["denominator_pixels"]
        else:
            assert cr["pixels"] == ""

        # Area in mm2 is blocked (None / empty) because MPP is missing
        assert jd["denominator_area_mm2"] is None
        assert cr["area_mm2"] == ""

        # Fibrosis % matches
        jf_val = jd["fibrosis_area_percent"]["value"]
        if jf_val is not None:
            assert float(cr["fibrosis_pct"]) == pytest.approx(jf_val, abs=1e-4)
            assert cr["fibrosis_provenance"] == jd["fibrosis_area_percent"]["provenance"]
        else:
            assert cr["fibrosis_pct"] == ""
            assert cr["fibrosis_provenance"] == ValueProvenance.UNAVAILABLE.value

        # Collagen % matches
        jc_val = jd["collagen_area_percent"]["value"]
        if jc_val is not None:
            assert float(cr["collagen_pct"]) == pytest.approx(jc_val, abs=1e-4)
            assert cr["collagen_provenance"] == jd["collagen_area_percent"]["provenance"]
        else:
            assert cr["collagen_pct"] == ""
            assert cr["collagen_provenance"] == ValueProvenance.UNAVAILABLE.value

    # 3. PDF is successfully generated and non-empty
    pdf_p = Path(exp["pdf"])
    assert pdf_p.is_file()
    assert pdf_p.stat().st_size > 5000


def test_missing_mpp_blocks_physical_area_but_preserves_pixel_fractions(mock_trichrome_bytes: bytes):
    """Ensure missing MPP blocks mm2 metric areas but does not zero out pixel fractions."""
    meta = SampleMetadata(specimen_id="NOMPP_01", stain_type="massons_trichrome")
    res = run_analysis_pipeline(
        mock_trichrome_bytes,
        metadata=meta,
        allow_scratch_mode=True,
        fibrosis_model=UNetBaseline().eval(),
    )

    meas = res.measurements
    assert meas is not None
    assert not meas.calibration_verified
    assert meas.mpp_x is None
    assert meas.mpp_y is None
    assert meas.pixel_area_um2 is None

    # Available denominators have valid pixel counts and percentages
    d_tis = meas.denominators["eligible_tissue"]
    assert d_tis.available is True
    assert d_tis.denominator_pixels > 0
    assert d_tis.denominator_area_mm2 is None  # BLOCKED
    assert d_tis.fibrosis_area_mm2 is None  # BLOCKED
    assert d_tis.collagen_area_mm2 is None  # BLOCKED

    # Dimensionless pixel percentages are PRESERVED
    assert d_tis.fibrosis_area_percent.value is not None
    assert 0.0 <= d_tis.fibrosis_area_percent.value <= 100.0
    assert d_tis.fibrosis_area_percent.provenance == ValueProvenance.SCRATCH_UNCALIBRATED

    assert d_tis.collagen_area_percent.value is not None
    assert 0.0 <= d_tis.collagen_area_percent.value <= 100.0
    assert d_tis.collagen_area_percent.provenance == ValueProvenance.SCRATCH_UNCALIBRATED


def test_rejection_status_propagation(tmp_path: Path, mock_trichrome_bytes: bytes):
    """Verify that uncalibrated pixel fractions are qualified and explicitly marked across exports."""
    out_dir = tmp_path / "reject_prop"
    meta = SampleMetadata(specimen_id="REJECT_01", stain_type="massons_trichrome")
    res = run_analysis_pipeline(
        mock_trichrome_bytes,
        metadata=meta,
        allow_scratch_mode=True,
        fibrosis_model=UNetBaseline().eval(),
    )

    # Pixel fractions are explicitly uncalibrated and qualified; physical areas remain unavailable.
    assert res.payload["reliability"]["decision_status"] == "QUALIFIED"
    assert res.payload["reliability"]["rejection_recommended"] is False

    exp = export_analysis_outputs(
        res.payload,
        raw_rgb=res.rgb_preview,
        fibrosis_mask=res.fibrosis_mask,
        collagen_mask=res.collagen_mask,
        uncertainty_map=res.uncertainty_heatmap,
        output_dir=out_dir,
    )

    # Check CSV carries the qualified decision and keeps the scratch percentage explicit.
    with open(exp["csv"], "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            assert r["rejection_recommended"].lower() == "false"
            assert r["reliability_tier"] == "UNCERTAIN"
            assert r["measurement_decision"] == "QUALIFIED"


def test_empty_or_missing_compartment_output(mock_trichrome_bytes: bytes):
    """Confirm that renal compartments (cortex, interstitium) are marked UNAVAILABLE without fabricated numbers."""
    meta = SampleMetadata(specimen_id="COMP_TEST", stain_type="massons_trichrome")
    res = run_analysis_pipeline(
        mock_trichrome_bytes,
        metadata=meta,
        allow_scratch_mode=True,
        fibrosis_model=UNetBaseline().eval(),
    )

    meas = res.measurements
    assert meas is not None
    for c_name in ("eligible_cortex", "eligible_interstitium"):
        d = meas.denominators[c_name]
        assert d.available is False
        assert d.denominator_pixels is None
        assert d.denominator_area_mm2 is None
        assert d.fibrosis_area_percent.value is None
        assert d.fibrosis_area_percent.provenance == ValueProvenance.UNAVAILABLE
        assert d.collagen_area_percent.value is None
        assert d.collagen_area_percent.provenance == ValueProvenance.UNAVAILABLE
        assert "Compartment" in d.notes or "unavailable" in d.notes.lower()


def test_frozen_checkpoint_hashes_unmodified():
    """Verify bit-for-bit immutability of frozen baseline checkpoints."""
    expected = {
        r"D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt": (
            "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb"
        ),
        r"D:\patent\stage2A_audit\PHASEC_UNET_seed_20261122_checkpoint.pt": (
            "df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b"
        ),
        r"D:\patent\stage2A_audit\PHASEC_UNET_seed_20261123_checkpoint.pt": (
            "0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38"
        ),
        r"D:\patent\stage1d_freeze\frozen_model_state.pt": (
            "c96568c1e36e4060b2377c0346b86a830a53b9486fa40b9f696c29ed8820ad53"
        ),
    }
    for path_str, exp_sha in expected.items():
        p = Path(path_str)
        if p.is_file():
            actual_sha = hashlib.sha256(p.read_bytes()).hexdigest()
            assert actual_sha == exp_sha, f"Checkpoint {p.name} SHA-256 corrupted!"


def test_no_gene_expression_inference_from_images(mock_trichrome_bytes: bytes):
    """Enforce invariance: pure image input never hallucinates gene expression levels."""
    meta = SampleMetadata(specimen_id="MOL_GUARD_01", stain_type="massons_trichrome")
    res = run_analysis_pipeline(
        mock_trichrome_bytes,
        metadata=meta,
        allow_scratch_mode=True,
        molecular_df=None,  # No molecular data provided
        fibrosis_model=UNetBaseline().eval(),
    )

    assert res.payload["molecular"] is None
    # Confirm no gene names or transcripts exist anywhere in measurements or fibrosis results
    payload_str = json.dumps(res.payload)
    for forbidden in ("COL1A1", "ACTA2", "TGFB1", "POSTN", "FN1"):
        assert forbidden not in payload_str, f"Forbidden gene '{forbidden}' hallucinated from image alone!"
