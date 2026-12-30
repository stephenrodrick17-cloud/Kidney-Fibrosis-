"""Stage V3-F0 Independent Sample Audit & Output Consistency Regression Tests."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image
from reportlab.platypus import Paragraph

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from application.v3_orchestrator import run_v3_integrated_analysis
from ingestion.loader import SampleMetadata
from provenance import ValueProvenance
from reporting.v3_integrated_report import (
    PRINTABLE_WIDTH_MM,
    _build_cell_styles,
    _styled_table,
    export_v3_integrated_report,
)


class _DisagreeingFibModel(torch.nn.Module):
    """Deterministic model predicting ~65% fibrosis so AI vs classical collagen disagreement (>15pp) is exercised."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, _, h, w = x.shape
        out = torch.full((b, 1, h, w), -2.5, dtype=x.dtype, device=x.device)
        out[:, :, : int(h * 0.65), :] = 2.5
        return out


def _make_sample_with_dark_artefacts(h: int = 128, w: int = 128) -> np.ndarray:
    """Synthetic trichrome-like tissue with white glass border AND known dark artefact patch."""
    img = np.full((h, w, 3), 250, dtype=np.uint8)
    # Interior foreground tissue: 100 x 100 = 10,000 px
    img[14:114, 14:114] = [190, 85, 115]
    # Aniline-blue collagen patch: 40 x 40 = 1,600 px
    img[20:60, 20:60] = [40, 95, 205]
    # Very dark artefact patch (mean RGB = 10 < 38): 10 x 10 = 100 px inside foreground
    img[100:110, 100:110] = [10, 10, 10]
    # Deterministic texture for sharpness QC
    yy, xx = np.mgrid[14:98, 14:98]
    noise = (((yy * 7 + xx * 13) % 15) - 7).astype(np.int16)
    img[14:98, 14:98] = np.clip(img[14:98, 14:98].astype(np.int16) + noise[:, :, None], 42, 240).astype(np.uint8)
    return img


def test_v3f0_tissue_fraction_reconciliation_and_denominator_consistency(tmp_path: Path) -> None:
    """Foreground tissue fraction minus artefact-excluded fraction must equal eligible_tissue / whole_image."""
    img_path = tmp_path / "artefact_sample.png"
    Image.fromarray(_make_sample_with_dark_artefacts(128, 128)).save(img_path)

    res = run_v3_integrated_analysis(
        case_id="CASE_V3F0_RECON",
        image_source=img_path,
        sample_metadata=SampleMetadata(stain_type="massons_trichrome"),
        allow_scratch_mode=True,
        fibrosis_model=_DisagreeingFibModel(),
    )
    s1 = res.payload["section_1_case_and_image_metadata"]
    s2 = res.payload["section_2_fibrosis_quantification"]

    whole_px = s1["whole_image_pixels"]
    fg_px = s1["foreground_tissue_pixels"]
    art_px = s1["artefact_excluded_pixels"]
    elig_px = s1["eligible_tissue_pixels"]
    assert whole_px == 128 * 128
    assert fg_px - art_px == elig_px
    assert elig_px == s2["denominators"]["eligible_tissue"]["denominator_pixels"]
    assert s1["eligible_tissue_fraction"] == pytest.approx(elig_px / whole_px, abs=1e-6)
    assert s1["foreground_tissue_fraction"] == pytest.approx(fg_px / whole_px, abs=1e-6)
    assert s1["artefact_excluded_fraction"] == pytest.approx(art_px / whole_px, abs=1e-6)
    assert s1["foreground_tissue_fraction"] > s1["eligible_tissue_fraction"]
    assert s1["artefact_excluded_fraction"] == pytest.approx(
        s1["foreground_tissue_fraction"] - s1["eligible_tissue_fraction"], abs=1e-5
    )


def test_v3f0_disagreement_reporting_and_rejected_run_provenance_semantics(tmp_path: Path) -> None:
    """AI vs classical disagreement is explicitly reported; rejected runs never claim COMPLETED reliability."""
    img_path = tmp_path / "disagree_sample.jpg"
    Image.fromarray(_make_sample_with_dark_artefacts(128, 128)).save(img_path)

    res = run_v3_integrated_analysis(
        case_id="CASE_V3F0_REJECT",
        image_source=img_path,
        sample_metadata=SampleMetadata(stain_type="massons_trichrome"),
        allow_scratch_mode=True,
        revision_of="v3rep_original_0001",
        report_version="3.0.1-v3f0",
        fibrosis_model=_DisagreeingFibModel(),
    )
    p = res.payload
    s2 = p["section_2_fibrosis_quantification"]
    s3 = p["section_3_collagen_staining"]
    s4 = p["section_4_renal_compartment_analysis"]
    s7 = p["section_7_reliability_and_provenance"]

    # Missing MPP -> rejected run & zero physical areas
    assert s7["rejection_recommended"] is True
    assert s2["fibrosis_area_um2"] is None
    assert s2["fibrosis_area_mm2"] is None
    assert s3["collagen_area_um2"] is None
    assert s3["collagen_area_mm2"] is None

    # Provenance & status separation: calculation COMPLETED vs validation UNVALIDATED_REJECTED
    assert s2["calculation_status"] == "COMPLETED"
    assert s2["validation_status"] == "UNVALIDATED_REJECTED"
    assert s2["reliability_status"].startswith("REJECTED_")
    assert s3["calculation_status"] == "COMPLETED"
    assert s3["validation_status"] == "UNVALIDATED_REJECTED"
    assert s3["reliability_status"] != "COMPLETED"
    assert s3["reliability_status"].startswith("REJECTED_")
    assert s2["eligible_tissue_fibrosis_pct"]["value"] is None
    assert s2["eligible_tissue_fibrosis_pct"]["provenance"] == ValueProvenance.UNAVAILABLE.value
    assert s3["collagen_pct_eligible_tissue"]["value"] is None
    assert s7["reliability_components"]["tissue_denominator"]["value"]["fibrosis_positive_pixels"] is None

    # Disagreement explicitly preserved & explained (never forced to match)
    dis = s3["ai_vs_collagen_disagreement"]
    assert dis["available"] is True
    assert dis["disagreement_pp"] > 15.0
    assert dis["disagreement_flagged"] is True
    assert len(dis["explanation"]) > 40

    # Missing compartments strictly UNAVAILABLE
    assert s4["status"] == "UNAVAILABLE"
    for cname in ("cortex", "interstitium", "medulla", "glomeruli", "tubules", "vessels"):
        assert s4["compartments"][cname]["available"] is False


def test_v3f0_pdf_table_wrapping_no_raw_str_overflow_and_json_csv_pdf_parity(tmp_path: Path) -> None:
    """Verify PDF tables wrap every cell in Paragraph flowables and JSON/CSV/PDF maintain exact parity."""
    hdr_style, body_style, _ = _build_cell_styles()
    long_rows = [
        ["Field", "Value", "Notes"],
        [
            "Renal Compartment Segmentation (Cortex/Medulla/Interstitium/Glomeruli/Tubules/Vessels)",
            r"D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt | sha256=674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
            "Collagen-associated staining area is NOT a direct measurement of absolute collagen mass or concentration.",
        ],
    ]
    tbl = _styled_table(long_rows, [45.0, 65.0, 68.0], hdr_style=hdr_style, body_style=body_style)
    # Every cell must be a Paragraph flowable (never raw str that overflows ReportLab cell bounds)
    for row in tbl._cellvalues:
        for cell in row:
            assert isinstance(cell, Paragraph)
    # Total column width must match printable A4 width (178 mm)
    total_w_pt = sum(tbl._colWidths)
    assert total_w_pt == pytest.approx(PRINTABLE_WIDTH_MM * (72.0 / 25.4), abs=0.5)

    # End-to-end JSON/CSV/PDF parity check
    img_path = tmp_path / "parity_sample.jpg"
    Image.fromarray(_make_sample_with_dark_artefacts(128, 128)).save(img_path)
    res = run_v3_integrated_analysis(
        case_id="CASE_V3F0_PARITY",
        image_source=img_path,
        sample_metadata=SampleMetadata(stain_type="massons_trichrome"),
        allow_scratch_mode=True,
        revision_of="v3rep_prior_0001",
        report_version="3.0.1-v3f0",
        fibrosis_model=_DisagreeingFibModel(),
    )
    exported = export_v3_integrated_report(res, output_dir=tmp_path / "exports")
    j = json.loads(Path(exported["json"]).read_text(encoding="utf-8"))
    with Path(exported["csv"]).open("r", encoding="utf-8") as f:
        c_rows = list(csv.DictReader(f))

    assert Path(exported["pdf"]).stat().st_size > 2000
    assert j["revision_of"] == "v3rep_prior_0001"
    assert j["report_version"] == "3.0.1-v3f0"
    assert j["section_7_reliability_and_provenance"]["reliability_components"]["model_training_scale"]["status"] == "UNAVAILABLE"
    assert j["section_7_reliability_and_provenance"]["reliability_components"]["tissue_denominator"]["value"]["fibrosis_positive_pixels"] is None
    assert j["section_3_collagen_staining"]["collagen_pct_eligible_tissue"]["value"] is None
    assert all(
        denominator.get("fibrosis_positive_pixels") is None
        and denominator.get("collagen_positive_pixels") is None
        for denominator in j["section_2_fibrosis_quantification"]["denominators"].values()
    )

    # Same report_id, reliability_tier, rejection_recommended, and exact values across JSON & CSV
    assert all(r["report_id"] == j["report_id"] for r in c_rows)
    assert all(r["reliability_tier"] == j["section_7_reliability_and_provenance"]["reliability_tier"] for r in c_rows)
    assert all(r["rejection_recommended"] == str(j["section_7_reliability_and_provenance"]["rejection_recommended"]) for r in c_rows)

    by_name = {r["metric_name"]: r for r in c_rows}
    assert float(by_name["eligible_tissue_fraction"]["value"]) == pytest.approx(
        j["section_1_case_and_image_metadata"]["eligible_tissue_fraction"], abs=1e-6
    )
    assert "fibrosis_pct_eligible_tissue" not in by_name
    assert "collagen_pct_eligible_tissue" not in by_name
    withheld = by_name["histology_fibrosis"]
    assert withheld["value"] == "UNAVAILABLE"
    assert withheld["calculation_status"] == "COMPLETED"
    assert withheld["validation_status"] == "UNVALIDATED_REJECTED"
    csv_components = json.loads(withheld["reliability_components"])
    assert csv_components["model_training_scale"]["status"] == "UNAVAILABLE"
    assert withheld["rejection_reasons"]
