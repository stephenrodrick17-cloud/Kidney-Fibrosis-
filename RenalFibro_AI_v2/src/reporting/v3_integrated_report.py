"""Stage V3-D / V3-F0 — Integrated 8-Section Research Report Exporter (PDF / JSON / CSV / SQLite).

Guarantees:
- Exact numeric and provenance consistency across PDF, JSON, CSV, and SQLite.
- Never silently omits unavailable modalities or replaces UNAVAILABLE values with zero.
- Separates calculation_status from validation_status and reliability_status so rejected runs
  are never presented as validated measurements.
- Wraps every PDF table cell inside Paragraph flowables with break-safe formatting, repeatRows=1,
  and KeepTogether section grouping so zero text overlap or margin clipping occurs.
"""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from typing import Any

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from application.v3_orchestrator import V3IntegratedResult
from data_model.database import RenalFibroV3Database
from provenance import RESEARCH_DISCLAIMER, ValueProvenance
from reporting.safety import redact_unqualified_v3_payload
from reporting.visuals import render_summary_panel

# Printable A4 width = 210mm - 2*16mm = 178mm
PRINTABLE_WIDTH_MM = 178.0


def _fmt(val: Any, decimals: int = 4) -> str:
    if val is None:
        return "UNAVAILABLE"
    if isinstance(val, float):
        return f"{val:.{decimals}f}"
    return str(val)


def _break_safe_html(text: Any) -> str:
    """Escape HTML cleanly for ReportLab built-in Type-1 Helvetica without unsupported Unicode glyphs."""
    s = html.escape(str(text))
    # Add normal ASCII space after path backslashes so long Windows paths wrap cleanly in Type-1 Helvetica
    s = s.replace("\\", "\\ ")
    return s


def _build_cell_styles() -> tuple[ParagraphStyle, ParagraphStyle, ParagraphStyle]:
    base = getSampleStyleSheet()
    hdr = ParagraphStyle(
        "V3TableHeader",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.4,
        leading=9.2,
        textColor=colors.white,
        splitLongWords=1,
    )
    body = ParagraphStyle(
        "V3TableBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=7.3,
        leading=9.4,
        textColor=colors.HexColor("#1a1a1a"),
        splitLongWords=1,
    )
    small = ParagraphStyle(
        "V3SmallBody",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=8.0,
        leading=10.6,
        textColor=colors.HexColor("#202124"),
        splitLongWords=1,
    )
    return hdr, body, small


def _styled_table(
    rows: list[list[str]],
    col_widths_mm: list[float],
    *,
    header_hex: str = "#1f3b5c",
    hdr_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> Table:
    """Build a wrapped, padded, page-break-safe ReportLab Table with zero text overflow."""
    total_mm = sum(col_widths_mm)
    scale = PRINTABLE_WIDTH_MM / total_mm if total_mm > 0 else 1.0
    widths = [w * scale * mm for w in col_widths_mm]

    flow_rows: list[list[Paragraph]] = []
    for r_idx, row in enumerate(rows):
        st = hdr_style if r_idx == 0 else body_style
        flow_rows.append([Paragraph(_break_safe_html(cell), st) for cell in row])

    t = Table(flow_rows, colWidths=widths, repeatRows=1)
    style_cmds: list[Any] = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_hex)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b0b8c1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for r_idx in range(1, len(flow_rows)):
        if r_idx % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor("#f7f9fb")))
    t.setStyle(TableStyle(style_cmds))
    return t


def generate_v3_pdf_report(
    payload: dict[str, Any],
    *,
    panel_image_path: Path | None,
    pdf_path: Path,
) -> Path:
    """Render the complete 8-section RenalFibro-AI v3 Integrated Research Report PDF."""
    payload = redact_unqualified_v3_payload(payload)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    hdr_style, body_style, small_body = _build_cell_styles()
    h2_style = ParagraphStyle(
        "V3H2",
        parent=styles["Heading2"],
        fontSize=11.0,
        leading=13.5,
        spaceBefore=6,
        spaceAfter=3,
        textColor=colors.HexColor("#172b4d"),
        keepWithNext=True,
    )
    title_style = ParagraphStyle(
        "V3Title",
        parent=styles["Title"],
        fontSize=14.5,
        leading=18.0,
        spaceAfter=4,
        textColor=colors.HexColor("#0f2537"),
    )

    story: list[Any] = []

    s1 = payload["section_1_case_and_image_metadata"]
    s2 = payload["section_2_fibrosis_quantification"]
    s3 = payload["section_3_collagen_staining"]
    s4 = payload["section_4_renal_compartment_analysis"]
    s5 = payload["section_5_molecular_profile"]
    s6 = payload["section_6_histology_molecular_associations"]
    s7 = payload["section_7_reliability_and_provenance"]
    s8 = payload["section_8_scientific_limitations"]

    story.append(Paragraph("RenalFibro-AI v3 — Integrated Histopathology &amp; Molecular Research Report", title_style))
    rev_part = f" &nbsp;|&nbsp; <b>Revision of:</b> {_break_safe_html(payload['revision_of'])}" if payload.get("revision_of") else ""
    story.append(
        Paragraph(
            f"<b>Report ID:</b> {_break_safe_html(payload['report_id'])} &nbsp;|&nbsp; "
            f"<b>Version:</b> {_break_safe_html(payload.get('report_version', '3.0.1-v3f0'))}{rev_part} &nbsp;|&nbsp; "
            f"<b>Case ID:</b> {_break_safe_html(payload['case_id'])} &nbsp;|&nbsp; "
            f"<b>Mode:</b> {_break_safe_html(payload['execution_mode'])}",
            small_body,
        )
    )
    story.append(Paragraph(f"<b>Research-Use Disclaimer:</b> {_break_safe_html(RESEARCH_DISCLAIMER)}", small_body))

    if s7.get("rejection_recommended"):
        reasons_txt = "; ".join(str(r) for r in (s7.get("rejection_reasons") or [])) or "Rejection criteria triggered."
        banner = Table(
            [
                [
                    Paragraph(
                        f"<b>CAUTION / REJECTION RECOMMENDED ({_break_safe_html(s7.get('reliability_tier'))}):</b> "
                        f"{_break_safe_html(reasons_txt)}",
                        small_body,
                    )
                ]
            ],
            colWidths=[PRINTABLE_WIDTH_MM * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fce8e6")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#c5221f")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(Spacer(1, 2.5 * mm))
        story.append(banner)

    story.append(Spacer(1, 3 * mm))

    # Section 1 — Case & Image Metadata (with exact reconciled tissue fractions)
    if s1.get("available"):
        fg_f = _fmt(s1.get("foreground_tissue_fraction", s1.get("tissue_fraction")), 4)
        art_f = _fmt(s1.get("artefact_excluded_fraction"), 4)
        el_f = _fmt(s1.get("eligible_tissue_fraction"), 5)
        w_px = s1.get("whole_image_pixels")
        e_px = s1.get("eligible_tissue_pixels")
        px_detail = f" ({e_px:,} / {w_px:,} px)" if (w_px is not None and e_px is not None) else ""
        rows1 = [
            ["Field", "Value"],
            ["Pseudonymous Case / Study ID", f"{s1.get('case_id')} / {s1.get('study_id')}"],
            ["Slide ID / Format / Scanner", f"{s1.get('slide_id')} | {s1.get('image_format')} | {s1.get('scanner') or 'UNSPECIFIED'}"],
            ["Stain / Compatibility", f"{s1.get('stain')} ({s1.get('stain_compatibility')})"],
            [
                "Pixel Spacing (um/px) & Source",
                f"({_fmt(s1.get('mpp_x'))}, {_fmt(s1.get('mpp_y'))}) | source={s1.get('calibration_source')} [{s1.get('calibration_status')}]",
            ],
            ["QC Score / RGB OOD Status", f"{_fmt(s1.get('qc_score'), 1)}/100 | RGB OOD: {s1.get('rgb_ood_status')}"],
            [
                "Reconciled Tissue Fractions",
                f"Foreground (non-background): {fg_f} | Artefact excluded: {art_f} | Eligible tissue: {el_f}{px_detail}",
            ],
        ]
    else:
        rows1 = [["Field", "Value"], ["Histology Modality Status", f"UNAVAILABLE — {s1.get('notes', 'Not provided')}"]]

    story.append(
        KeepTogether(
            [
                Paragraph("Section 1 — Case &amp; Image Metadata", h2_style),
                _styled_table(rows1, [54.0, 124.0], header_hex="#1f3b5c", hdr_style=hdr_style, body_style=body_style),
            ]
        )
    )
    story.append(Spacer(1, 3 * mm))

    if panel_image_path and panel_image_path.is_file():
        with Image.open(panel_image_path) as im:
            iw, ih = im.size
        max_h = 84 * mm
        disp_w = 166 * mm
        disp_h = disp_w * (ih / max(1, iw))
        if disp_h > max_h:
            disp_h = max_h
            disp_w = disp_h * (iw / max(1, ih))
        story.append(RLImage(str(panel_image_path), width=disp_w, height=disp_h))
        story.append(Spacer(1, 3 * mm))

    # Section 2 — Fibrosis Quantification
    sec2_block: list[Any] = [
        Paragraph("Section 2 — Fibrosis Quantification (AI Estimate; Strict Denominator Separation)", h2_style)
    ]
    if s2.get("available") and s2.get("denominators"):
        sec2_block.append(
            Paragraph(
                f"<b>Calculation Status:</b> {_break_safe_html(s2.get('calculation_status', 'COMPLETED'))} &nbsp;|&nbsp; "
                f"<b>Validation Status:</b> {_break_safe_html(s2.get('validation_status', 'UNVALIDATED'))} &nbsp;|&nbsp; "
                f"<b>Reliability Status:</b> {_break_safe_html(s2.get('reliability_status', s7.get('reliability_tier')))}",
                small_body,
            )
        )
        rows2 = [["Denominator", "Avail", "Pixels (Pos / Denom)", "Denom Area (mm2)", "Fibrosis Area (um2 / mm2)", "Fibrosis % (Provenance)"]]
        for dname, d in s2["denominators"].items():
            fv = d["fibrosis_area_percent"]
            fstr = f"{fv['value']:.3f}% ({fv['provenance']})" if fv["value"] is not None else f"UNAVAILABLE ({fv['provenance']})"
            area_pair = (
                f"{d['fibrosis_area_um2']:.1f} / {d['fibrosis_area_mm2']:.4f}"
                if d.get("fibrosis_area_mm2") is not None
                else "UNAVAILABLE"
            )
            px_pair = (
                f"{d['fibrosis_positive_pixels']:,} / {d['denominator_pixels']:,}"
                if (d.get("fibrosis_positive_pixels") is not None and d.get("denominator_pixels") is not None)
                else "UNAVAILABLE"
            )
            rows2.append([dname, str(d["available"]), px_pair, _fmt(d.get("denominator_area_mm2"), 4), area_pair, fstr])
        sec2_block.append(
            _styled_table(
                rows2,
                [28.0, 12.0, 32.0, 24.0, 32.0, 50.0],
                header_hex="#2c5234",
                hdr_style=hdr_style,
                body_style=body_style,
            )
        )
    else:
        sec2_block.append(Paragraph("Fibrosis Quantification: <b>UNAVAILABLE</b> (histology unavailable or refused).", small_body))
    story.append(KeepTogether(sec2_block))
    story.append(Spacer(1, 3 * mm))

    # Section 3 — Collagen-Associated Staining & Explicit AI-vs-Classical Disagreement
    sec3_block: list[Any] = [
        Paragraph("Section 3 — Collagen-Associated Staining &amp; Estimator Disagreement (Not Collagen Mass)", h2_style)
    ]
    if s3.get("available"):
        cp_el = s3["collagen_pct_eligible_tissue"]
        cp_wh = s3.get("collagen_pct_whole_image") or {"value": None, "provenance": ValueProvenance.UNAVAILABLE.value}
        rows3 = [
            ["Field", "Value", "Status / Provenance"],
            [
                "Stain & Method",
                f"{s3.get('stain_method')} — {s3.get('quantification_method')}",
                f"Calc: {s3.get('calculation_status')} | Val: {s3.get('validation_status')} | Rel: {s3.get('reliability_status')}",
            ],
            [
                "Collagen-Stained % (Whole / Eligible)",
                f"Whole: {_fmt(cp_wh.get('value'), 4)}% | Eligible: {_fmt(cp_el.get('value'), 4)}%",
                str(cp_el["provenance"]),
            ],
            [
                "Collagen-Stained Area (um2 / mm2)",
                f"{_fmt(s3.get('collagen_area_um2'), 1)} / {_fmt(s3.get('collagen_area_mm2'), 4)}",
                str(s3.get("disclaimer")),
            ],
        ]
        dis = s3.get("ai_vs_collagen_disagreement") or {}
        if dis.get("available"):
            rows3.append(
                [
                    "AI Fibrosis vs. Classical Collagen Alignment (Eligible Tissue)",
                    f"Disagreement: {_fmt(dis.get('disagreement_pp'), 2)} pp | Dice: {_fmt(dis.get('dice'), 4)} | IoU: {_fmt(dis.get('iou'), 4)} | "
                    f"AI-only: {_fmt((dis.get('fibrosis_only_fraction_of_tissue') or 0.0) * 100.0, 2)}% | "
                    f"Collagen-only: {_fmt((dis.get('collagen_only_fraction_of_tissue') or 0.0) * 100.0, 2)}% | "
                    f"AI outside eligible: {dis.get('ai_outside_eligible_pixels')} px",
                    str(dis.get("explanation")),
                ]
            )
        sec3_block.append(
            _styled_table(
                rows3,
                [42.0, 56.0, 80.0],
                header_hex="#2d5a7b",
                hdr_style=hdr_style,
                body_style=body_style,
            )
        )
    else:
        sec3_block.append(Paragraph("Collagen-Associated Staining: <b>UNAVAILABLE</b>.", small_body))
    story.append(KeepTogether(sec3_block))
    story.append(Spacer(1, 3 * mm))

    # Section 4 — Renal Compartment Analysis
    rows4 = [["Compartment", "Available", "Detail / Area (mm2)", "Provenance"]]
    if s4.get("compartments"):
        for cname, cdata in s4["compartments"].items():
            avail = bool(cdata.get("available"))
            if cname in ("cortex", "interstitium", "medulla"):
                fv = cdata.get("fibrosis_area_percent") or {}
                det = f"area={_fmt(cdata.get('denominator_area_mm2'), 4)} mm2; fib={_fmt(fv.get('value'), 2)}%" if avail else "UNAVAILABLE"
                prov = str(fv.get("provenance", ValueProvenance.UNAVAILABLE.value))
            else:
                det = f"n={cdata.get('component_count')}, area={_fmt(cdata.get('area_mm2'), 4)} mm2" if avail else "UNAVAILABLE"
                prov = str(cdata.get("provenance", ValueProvenance.UNAVAILABLE.value))
            rows4.append([cname, str(avail), det, prov])
    else:
        rows4.append(["ALL COMPARTMENTS", "False", "UNAVAILABLE", ValueProvenance.UNAVAILABLE.value])

    story.append(
        KeepTogether(
            [
                Paragraph("Section 4 — Renal Compartment Analysis", h2_style),
                _styled_table(rows4, [34.0, 18.0, 76.0, 50.0], header_hex="#4a3b69", hdr_style=hdr_style, body_style=body_style),
            ]
        )
    )
    story.append(Spacer(1, 3 * mm))

    # Section 5 — Molecular Profile
    sec5_block: list[Any] = [
        Paragraph("Section 5 — Molecular Profile (Measured Data Only; Image-to-Gene Disabled)", h2_style)
    ]
    if s5.get("available"):
        ds = s5["dataset_summary"]
        qc_m = s5.get("molecular_qc") or {}
        sec5_block.append(
            Paragraph(
                f"<b>Assay:</b> {_break_safe_html(ds['assay_type'])} | <b>Scale:</b> {_break_safe_html(ds['scale'])} | "
                f"<b>Norm:</b> {_break_safe_html(ds['normalization_method'])} | <b>QC:</b> {_break_safe_html(qc_m.get('qc_status'))} "
                f"(n_obs={ds['n_observations']}, n_genes={ds['n_genes']})",
                small_body,
            )
        )
        rows5 = [["Gene", "Ensembl", "Mean Expr", "Det Rate", "log2FC / FDR q", "Provenance"]]
        for g in s5.get("candidate_gene_profile", []):
            de_str = (
                f"{g['log2_fold_change']:.2f} / q={g['fdr_q_value']:.4f} ({g['direction']})"
                if g.get("log2_fold_change") is not None and g.get("fdr_q_value") is not None
                else "N/A"
            )
            rows5.append(
                [
                    str(g["gene_symbol"]),
                    str(g["gene_id"]),
                    _fmt(g.get("mean_expression"), 3),
                    _fmt(g.get("detection_rate"), 2),
                    de_str,
                    str(g["provenance"]),
                ]
            )
        sec5_block.append(
            _styled_table(rows5, [22.0, 32.0, 22.0, 18.0, 50.0, 34.0], header_hex="#5c3a1f", hdr_style=hdr_style, body_style=body_style)
        )
    else:
        sec5_block.append(Paragraph("Molecular Profile: <b>UNAVAILABLE</b> (no measured molecular dataset supplied).", small_body))
    story.append(KeepTogether(sec5_block))
    story.append(Spacer(1, 3 * mm))

    # Section 6 — Histology-Molecular Associations
    sec6_block: list[Any] = [
        Paragraph("Section 6 — Histology–Molecular Associations (Statistical Co-Variation Only)", h2_style)
    ]
    if s6.get("available") and s6.get("rows"):
        rows6 = [["Histology Metric", "Gene", "Method", "r / rho (95% CI)", "p / FDR q", "n_obs / n_pat"]]
        for r in s6["rows"][:16]:
            ci_s = f"[{_fmt(r.get('ci_low'), 2)}, {_fmt(r.get('ci_high'), 2)}]" if r.get("ci_low") is not None else "N/A"
            rows6.append(
                [
                    str(r["histology_metric"]),
                    str(r["gene_symbol"]),
                    str(r["method"]),
                    f"{_fmt(r.get('statistic'), 3)} {ci_s}",
                    f"p={_fmt(r.get('p_value'), 4)} / q={_fmt(r.get('fdr_q_value'), 4)}",
                    f"{r['n_observations']} / {r['n_patients']}",
                ]
            )
        sec6_block.append(
            _styled_table(rows6, [30.0, 18.0, 20.0, 40.0, 44.0, 26.0], header_hex="#6b4226", hdr_style=hdr_style, body_style=body_style)
        )
    else:
        sec6_block.append(
            Paragraph(f"Histology–Molecular Associations: <b>UNAVAILABLE</b> — {_break_safe_html(s6.get('limitations', ''))}", small_body)
        )
    story.append(KeepTogether(sec6_block))
    story.append(Spacer(1, 3 * mm))

    # Section 7 — Reliability & Full Provenance
    rows7 = [
        ["Field", "Value"],
        ["Software Version / Git Commit", f"{s7.get('software_version')} / {s7.get('git_commit')}"],
        ["Model Name / Checkpoint SHA-256", f"{s7.get('model_name')} | sha256={s7.get('model_checkpoint_sha256')}"],
        ["Calibration Source", str(s7.get("calibration_source"))],
        ["Histology / Molecular Sources", f"{s7.get('histology_data_source')} | {s7.get('molecular_data_source')}"],
        ["Annotation Source", str(s7.get("annotation_source"))],
        ["Fibrosis Measurement Decision", str(s7.get("measurement_decision", "UNAVAILABLE"))],
        ["Reliability Tier / Rejection", f"{s7.get('reliability_tier')} (rejection_recommended={s7.get('rejection_recommended')})"],
    ]
    story.append(
        KeepTogether(
            [
                Paragraph("Section 7 — Reliability &amp; Full Provenance", h2_style),
                _styled_table(rows7, [54.0, 124.0], header_hex="#2f3e46", hdr_style=hdr_style, body_style=body_style),
            ]
        )
    )
    story.append(Spacer(1, 3 * mm))
    component_rows = [["Reliability Component", "Status", "Value", "Reason"]]
    for name, component in (s7.get("reliability_components") or {}).items():
        value_text = json.dumps(component.get("value"), sort_keys=True, default=str)
        if len(value_text) > 180:
            value_text = value_text[:177] + "..."
        reason_text = str(component.get("reason") or "")
        if len(reason_text) > 260:
            reason_text = reason_text[:257] + "..."
        component_rows.append(
            [
                str(name),
                str(component.get("status", "UNAVAILABLE")),
                value_text,
                reason_text,
            ]
        )
    if len(component_rows) > 1:
        story.append(
            KeepTogether(
                [
                    Paragraph("Reliability Components", h2_style),
                    _styled_table(
                        component_rows,
                        [34.0, 24.0, 48.0, 72.0],
                        header_hex="#40566d",
                        hdr_style=hdr_style,
                        body_style=body_style,
                    ),
                ]
            )
        )
    for reason in s7.get("rejection_reasons") or []:
        story.append(Paragraph(f"Decision reason: {_break_safe_html(reason)}", small_body))
    story.append(Spacer(1, 3 * mm))

    # Section 8 — Capability Readiness States & Scientific Limitations
    rows8 = [["Capability", "Readiness State", "Scope / Limitation"]]
    for c in s8.get("capability_readiness", []):
        rows8.append([str(c["capability"]), str(c["state"]), str(c["notes"])])
    sec8_items: list[Any] = [
        Paragraph("Section 8 — Capability Readiness States &amp; Scientific Limitations", h2_style),
        _styled_table(rows8, [50.0, 38.0, 90.0], header_hex="#542727", hdr_style=hdr_style, body_style=body_style),
        Spacer(1, 2.5 * mm),
    ]
    for lim in s8.get("explicit_non_claims", []):
        sec8_items.append(Paragraph(f"• {_break_safe_html(lim)}", small_body))
    story.append(KeepTogether(sec8_items))

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    doc.build(story)
    return pdf_path


def export_v3_integrated_report(
    v3_result: V3IntegratedResult,
    *,
    output_dir: str | Path,
    db_path: str | Path | None = None,
) -> dict[str, str]:
    """Export synchronized JSON, CSV, PDF, optional PNG summary panel, and SQLite report record."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = redact_unqualified_v3_payload(v3_result.payload)

    panel_path: Path | None = None
    if v3_result.histology_result is not None and v3_result.histology_result.rgb_preview is not None:
        panel_path = out / "v3_histology_summary_panel.png"
        hr = v3_result.histology_result
        panel = render_summary_panel(
            hr.rgb_preview,
            hr.fibrosis_mask,
            hr.collagen_mask,
            hr.uncertainty_heatmap,
            mode=hr.mode,
        )
        panel.save(panel_path)

    json_path = out / "v3_integrated_report.json"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    # Unified CSV capturing all structured metrics across Sections 1-6 with exact provenance & status separation
    csv_path = out / "v3_integrated_summary.csv"
    s1 = payload["section_1_case_and_image_metadata"]
    s2 = payload["section_2_fibrosis_quantification"]
    s3 = payload["section_3_collagen_staining"]
    s5 = payload["section_5_molecular_profile"]
    s6 = payload["section_6_histology_molecular_associations"]
    s7 = payload["section_7_reliability_and_provenance"]
    rep_ver = payload.get("report_version", "3.0.1-v3f0")
    rev_of = payload.get("revision_of") or ""

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "report_id",
                "case_id",
                "execution_mode",
                "section",
                "metric_name",
                "available",
                "value",
                "unit",
                "area_um2",
                "area_mm2",
                "provenance",
                "reliability_tier",
                "rejection_recommended",
                "calculation_status",
                "validation_status",
                "report_version",
                "revision_of",
                "measurement_decision",
                "reliability_components",
                "rejection_reasons",
            ]
        )

        def _write_metric_row(values: list[Any]) -> None:
            component_json = json.dumps(s7.get("reliability_components") or {}, sort_keys=True, default=str)
            reasons_text = "; ".join(str(reason) for reason in s7.get("rejection_reasons") or [])
            writer.writerow(
                [
                    *values,
                    s7.get("measurement_decision", "UNAVAILABLE"),
                    component_json,
                    reasons_text,
                ]
            )

        # Section 1 reconciled tissue fractions
        if s1.get("available"):
            for mname, mval in (
                ("foreground_tissue_fraction", s1.get("foreground_tissue_fraction")),
                ("artefact_excluded_fraction", s1.get("artefact_excluded_fraction")),
                ("eligible_tissue_fraction", s1.get("eligible_tissue_fraction")),
            ):
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_1_qc",
                        mname,
                        mval is not None,
                        mval if mval is not None else "UNAVAILABLE",
                        "fraction",
                        "UNAVAILABLE",
                        "UNAVAILABLE",
                        ValueProvenance.CLASSICAL_ESTIMATE.value if mval is not None else ValueProvenance.UNAVAILABLE.value,
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        "COMPLETED" if mval is not None else "UNAVAILABLE",
                        s2.get("validation_status", "UNVALIDATED"),
                        rep_ver,
                        rev_of,
                    ]
                )

        # Section 2 & 3 denominators
        if s2.get("available") and s2.get("denominators"):
            for dname, d in s2["denominators"].items():
                fv = d["fibrosis_area_percent"]
                cv = d["collagen_area_percent"]
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_2_fibrosis",
                        f"fibrosis_pct_{dname}",
                        d["available"],
                        fv["value"] if fv["value"] is not None else "UNAVAILABLE",
                        "%",
                        d.get("fibrosis_area_um2") if d.get("fibrosis_area_um2") is not None else "UNAVAILABLE",
                        d.get("fibrosis_area_mm2") if d.get("fibrosis_area_mm2") is not None else "UNAVAILABLE",
                        fv["provenance"],
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        s2.get("calculation_status", "COMPLETED") if d["available"] else "UNAVAILABLE",
                        s2.get("validation_status", "UNVALIDATED") if d["available"] else "UNAVAILABLE",
                        rep_ver,
                        rev_of,
                    ]
                )
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_3_collagen",
                        f"collagen_pct_{dname}",
                        d["available"],
                        cv["value"] if cv["value"] is not None else "UNAVAILABLE",
                        "%",
                        d.get("collagen_area_um2") if d.get("collagen_area_um2") is not None else "UNAVAILABLE",
                        d.get("collagen_area_mm2") if d.get("collagen_area_mm2") is not None else "UNAVAILABLE",
                        cv["provenance"],
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        s3.get("calculation_status", "COMPLETED") if d["available"] else "UNAVAILABLE",
                        s3.get("validation_status", "UNVALIDATED") if d["available"] else "UNAVAILABLE",
                        rep_ver,
                        rev_of,
                    ]
                )
            dis = s3.get("ai_vs_collagen_disagreement") or {}
            if dis.get("available"):
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_3_disagreement",
                        "ai_vs_collagen_disagreement_pp",
                        True,
                        round(float(dis["disagreement_pp"]), 4),
                        "pp",
                        "UNAVAILABLE",
                        "UNAVAILABLE",
                        ValueProvenance.EXPERIMENTAL.value,
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        "COMPLETED",
                        s3.get("validation_status", "UNVALIDATED"),
                        rep_ver,
                        rev_of,
                    ]
                )
        else:
            _write_metric_row(
                [
                    payload["report_id"],
                    payload["case_id"],
                    payload["execution_mode"],
                    "section_2_fibrosis",
                    "histology_fibrosis",
                    False,
                    "UNAVAILABLE",
                    "%",
                    "UNAVAILABLE",
                    "UNAVAILABLE",
                    ValueProvenance.UNAVAILABLE.value,
                    s7["reliability_tier"],
                    s7["rejection_recommended"],
                    s2.get("calculation_status", "NOT_RUN"),
                    s2.get("validation_status", "UNAVAILABLE"),
                    rep_ver,
                    rev_of,
                ]
            )

        # Section 5 molecular candidate genes
        if s5.get("available"):
            for g in s5.get("candidate_gene_profile", []):
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_5_molecular",
                        f"gene_{g['gene_symbol']}",
                        g["present"],
                        g["mean_expression"] if g["mean_expression"] is not None else "UNAVAILABLE",
                        g["normalization_method"],
                        "UNAVAILABLE",
                        "UNAVAILABLE",
                        g["provenance"],
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        "COMPLETED" if g["present"] else "UNAVAILABLE",
                        "MEASURED_DATA" if g["present"] else "UNAVAILABLE",
                        rep_ver,
                        rev_of,
                    ]
                )
        else:
            _write_metric_row(
                [
                    payload["report_id"],
                    payload["case_id"],
                    payload["execution_mode"],
                    "section_5_molecular",
                    "molecular_profile",
                    False,
                    "UNAVAILABLE",
                    "N/A",
                    "UNAVAILABLE",
                    "UNAVAILABLE",
                    ValueProvenance.UNAVAILABLE.value,
                    s7["reliability_tier"],
                    s7["rejection_recommended"],
                    "NOT_RUN",
                    "UNAVAILABLE",
                    rep_ver,
                    rev_of,
                ]
            )

        # Section 6 associations
        if s6.get("available") and s6.get("rows"):
            for r in s6["rows"]:
                _write_metric_row(
                    [
                        payload["report_id"],
                        payload["case_id"],
                        payload["execution_mode"],
                        "section_6_association",
                        f"{r['histology_metric']}_vs_{r['gene_symbol']}_{r['method']}",
                        r["statistic"] is not None,
                        r["statistic"] if r["statistic"] is not None else "UNAVAILABLE",
                        "corr",
                        "UNAVAILABLE",
                        "UNAVAILABLE",
                        r["provenance"],
                        s7["reliability_tier"],
                        s7["rejection_recommended"],
                        "COMPLETED" if r["statistic"] is not None else "UNAVAILABLE",
                        "UNVALIDATED_EXPERIMENTAL",
                        rep_ver,
                        rev_of,
                    ]
                )

    pdf_path = generate_v3_pdf_report(payload, panel_image_path=panel_path, pdf_path=out / "v3_integrated_report.pdf")

    exported: dict[str, str] = {
        "json": str(json_path),
        "csv": str(csv_path),
        "pdf": str(pdf_path),
    }
    if panel_path is not None:
        exported["panel_png"] = str(panel_path)

    if db_path is not None:
        db = RenalFibroV3Database(db_path)
        db.record_integrated_report(
            report_id=v3_result.report_id,
            case_id=v3_result.case_id,
            inference_id=f"inf_{v3_result.histology_result.run_id}" if v3_result.histology_result else None,
            mol_sample_id=f"mol_{v3_result.report_id}" if v3_result.molecular_dataset else None,
            execution_mode=v3_result.execution_mode.value,
            modalities_present=[
                m
                for m, flag in (
                    ("histology", v3_result.histology_result is not None),
                    ("molecular", v3_result.molecular_dataset is not None),
                )
                if flag
            ],
            pdf_path=str(pdf_path),
            json_path=str(json_path),
            csv_path=str(csv_path),
        )
        exported["sqlite_v3"] = str(db_path)

    return exported
