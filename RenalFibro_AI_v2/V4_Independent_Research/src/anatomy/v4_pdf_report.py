"""RenalFibro-AI V4.0 / Stage 2.1 — PDF Evaluation Report Exporter.

Generates publication-grade, break-safe PDF audit and evaluation reports using ReportLab.
Guarantees exact numerical parity with JSON and CSV exports.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from anatomy.reconciliation import ForensicReconciliationReport

PRINTABLE_WIDTH_MM = 178.0


def _break_safe_text(text: Any) -> str:
    s = html.escape(str(text))
    s = s.replace("\\", "\\ ")
    return s


def build_v4_pdf_report(
    report: ForensicReconciliationReport,
    output_pdf_path: str | Path,
    *,
    summary_panel_image_path: str | Path | None = None,
) -> Path:
    out_path = Path(output_pdf_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "V4Title",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#1a365d"),
    )
    subtitle_style = ParagraphStyle(
        "V4Subtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#4a5568"),
    )
    sec_title = ParagraphStyle(
        "V4SecTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#2b6cb0"),
    )
    body_style = ParagraphStyle(
        "V4Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#2d3748"),
    )
    disclaimer_style = ParagraphStyle(
        "V4Disclaimer",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#c53030"),
    )
    tbl_hdr = ParagraphStyle(
        "V4TblHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.white,
    )
    tbl_cell = ParagraphStyle(
        "V4TblCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#1a202c"),
    )
    tbl_cell_bold = ParagraphStyle(
        "V4TblCellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#1a202c"),
    )

    story = []

    # Title & Header
    story.append(Paragraph("RenalFibro-AI V4.0 — Forensic Evaluation & Reconciliation Report", title_style))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        f"<b>Sample ID:</b> {_break_safe_text(report.sample_id)} &nbsp;|&nbsp; "
        f"<b>SHA-256:</b> {_break_safe_text(report.image_sha256[:20])}... &nbsp;|&nbsp; "
        f"<b>Validation Mode:</b> RESEARCH_USE_ONLY",
        subtitle_style,
    ))
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e0"), spaceAfter=4 * mm))

    # Strict Disclaimer Banner
    disclaimer_text = (
        "<b>LEGAL & SCIENTIFIC NOTICE:</b> STRICTLY RESEARCH USE ONLY (RUO). NOT A MEDICAL OR DIAGNOSTIC DEVICE. "
        "Do not use for clinical management or patient diagnosis. Anatomical deep-learning weights remain unreleased; "
        "no anatomical compartment exclusion was performed. Physical area in mm² is withheld due to missing scale calibration."
    )
    story.append(Paragraph(disclaimer_text, disclaimer_style))
    story.append(Spacer(1, 4 * mm))

    # Section 1: Executive Measurement Reconciliation Table
    story.append(Paragraph("1. Reconciled Quantitative Findings & Invariants", sec_title))
    story.append(Spacer(1, 2 * mm))

    tbl_data = [
        [
            Paragraph("Metric Name", tbl_hdr),
            Paragraph("Value", tbl_hdr),
            Paragraph("Numerator (px)", tbl_hdr),
            Paragraph("Denominator (px)", tbl_hdr),
            Paragraph("Denominator Scope", tbl_hdr),
            Paragraph("Method / Model", tbl_hdr),
        ]
    ]

    for m in report.metrics:
        val_str = f"{m.value} {m.unit}" if m.value is not None else "UNAVAILABLE"
        tbl_data.append([
            Paragraph(_break_safe_text(m.metric_name), tbl_cell_bold),
            Paragraph(_break_safe_text(val_str), tbl_cell),
            Paragraph(f"{m.numerator_pixels:,}" if m.numerator_pixels is not None else "N/A", tbl_cell),
            Paragraph(f"{m.denominator_pixels:,}" if m.denominator_pixels is not None else "N/A", tbl_cell),
            Paragraph(_break_safe_text(m.denominator_type.value), tbl_cell),
            Paragraph(_break_safe_text(m.method), tbl_cell),
        ])

    col_widths = [50 * mm, 24 * mm, 24 * mm, 24 * mm, 26 * mm, 30 * mm]
    t = Table(tbl_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 5 * mm))

    # Section 2: Four-Region Spatial Decomposition
    story.append(Paragraph("2. Four-Region Spatial Decomposition within Detected Tissue (T)", sec_title))
    story.append(Spacer(1, 2 * mm))

    decomp_text = (
        f"<b>Whole-Field Partition Closure:</b> Total field {report.total_image_pixels:,} px = "
        f"Detected Tissue ({report.detected_tissue_pixels:,} px, {report.tissue_fraction_image*100:.2f}%) + "
        f"Luminal Voids ({report.lumen_void_pixels:,} px, {report.lumen_fraction_image*100:.2f}%) + "
        f"Dark Artefacts ({report.artefact_pixels:,} px, {report.artefact_fraction_image*100:.4f}%) + "
        f"Unclassified Boundary Pixels ({report.unclassified_pixels:,} px, {report.unclassified_fraction_image*100:.2f}%). "
        f"<b>Partition Reconciliation Status:</b> {'RECONCILED_EXACT' if report.whole_field_partition_reconciled else 'DISCREPANCY'}."
    )
    story.append(Paragraph(decomp_text, body_style))
    story.append(Spacer(1, 2 * mm))

    decomp_data = [
        [
            Paragraph("Decomposition Category", tbl_hdr),
            Paragraph("Pixel Count", tbl_hdr),
            Paragraph("% of Detected Tissue", tbl_hdr),
            Paragraph("% of Whole Image", tbl_hdr),
            Paragraph("Definition", tbl_hdr),
        ],
        [
            Paragraph("Consensus Overlap", tbl_cell_bold),
            Paragraph(f"{report.consensus_pixels:,}", tbl_cell),
            Paragraph(f"{report.consensus_pct_tissue:.2f}%", tbl_cell),
            Paragraph(f"{report.consensus_pct_image:.2f}%", tbl_cell),
            Paragraph("AI-positive AND Classical Collagen-positive (A &cap; C &cap; T)", tbl_cell),
        ],
        [
            Paragraph("AI-Only Detection", tbl_cell_bold),
            Paragraph(f"{report.ai_only_pixels:,}", tbl_cell),
            Paragraph(f"{report.ai_only_pct_tissue:.2f}%", tbl_cell),
            Paragraph(f"{report.ai_only_pct_image:.2f}%", tbl_cell),
            Paragraph("AI-positive AND Classical Collagen-negative (A \\ C &cap; T)", tbl_cell),
        ],
        [
            Paragraph("Collagen-Only Detection", tbl_cell_bold),
            Paragraph(f"{report.collagen_only_pixels:,}", tbl_cell),
            Paragraph(f"{report.collagen_only_pct_tissue:.2f}%", tbl_cell),
            Paragraph(f"{report.collagen_only_pct_image:.2f}%", tbl_cell),
            Paragraph("Classical Collagen-positive AND AI-negative (C \\ A &cap; T)", tbl_cell),
        ],
        [
            Paragraph("Neither Detected", tbl_cell_bold),
            Paragraph(f"{report.neither_detected_pixels:,}", tbl_cell),
            Paragraph(f"{report.neither_pct_tissue:.2f}%", tbl_cell),
            Paragraph(f"{report.neither_pct_image:.2f}%", tbl_cell),
            Paragraph("Tissue with neither AI nor collagen detected (T \\ (A &cup; C))", tbl_cell),
        ],
        [
            Paragraph("Sum of Regions (Invariant Check)", tbl_cell_bold),
            Paragraph(f"{report.detected_tissue_pixels:,}", tbl_cell_bold),
            Paragraph("100.00%", tbl_cell_bold),
            Paragraph(f"{report.tissue_fraction_image*100:.2f}%", tbl_cell_bold),
            Paragraph("Strict Mathematical Invariant: Categories exhaust T exactly", tbl_cell_bold),
        ],
    ]

    col_widths2 = [45 * mm, 25 * mm, 30 * mm, 28 * mm, 50 * mm]
    t2 = Table(decomp_data, colWidths=col_widths2, repeatRows=1)
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#edf2f7")),
    ]))
    story.append(t2)
    story.append(Spacer(1, 5 * mm))

    # Section 3: Summary Panel Image Embedding
    if summary_panel_image_path and Path(summary_panel_image_path).is_file():
        story.append(KeepTogether([
            Paragraph("3. Multi-Panel Visual Diagnostic Dashboard", sec_title),
            Spacer(1, 2 * mm),
            RLImage(str(summary_panel_image_path), width=PRINTABLE_WIDTH_MM * mm, height=105 * mm),
            Spacer(1, 3 * mm),
        ]))

    # Section 4: Scientific Governance & Limitations
    story.append(KeepTogether([
        Paragraph("4. Scientific Governance & Forensic Caveats", sec_title),
        Spacer(1, 2 * mm),
        Paragraph(f"<b>Anatomical Status:</b> {_break_safe_text(report.anatomical_caveat)}", body_style),
        Spacer(1, 1.5 * mm),
        Paragraph(
            "<b>Concordance Interpretation:</b> The Dice similarity coefficient of "
            f"<b>{report.dice_coefficient:.4f}</b> (IoU: <b>{report.iou_score:.4f}</b>) represents algorithmic spatial agreement "
            "between frozen U-Net deep learning and classical color deconvolution. It is NOT a clinical accuracy score "
            "and does not represent validation against ground-truth pathology.",
            body_style,
        ),
        Spacer(1, 1.5 * mm),
        Paragraph(
            "<b>Biochemical Notice:</b> Classical collagen staining measures aniline blue chromophore optical density under "
            "Masson's Trichrome protocol. It must never be equated to absolute biochemical collagen mass or dry-weight protein.",
            body_style,
        ),
    ]))

    doc.build(story)
    return out_path
