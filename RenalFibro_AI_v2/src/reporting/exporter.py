"""Module H Exporters — Structured JSON, CSV, ReportLab PDF & Local SQLite Ledger."""

from __future__ import annotations

import csv
from html import escape
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from provenance import RESEARCH_DISCLAIMER, ValidationMode, ValueProvenance
from reporting.safety import redact_rejected_pipeline_payload
from reporting.visuals import render_summary_panel


class ProvenanceLedger:
    """Local SQLite metadata ledger preserving hashes, denominators & verdicts without data egress."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS analysis_runs (
                    run_id TEXT PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    sample_name TEXT NOT NULL,
                    input_sha256 TEXT NOT NULL,
                    stain_type TEXT NOT NULL,
                    validation_mode TEXT NOT NULL,
                    quality_score REAL NOT NULL,
                    reliability_tier TEXT NOT NULL,
                    rejection_recommended INTEGER NOT NULL,
                    measurement_decision TEXT NOT NULL DEFAULT 'UNAVAILABLE',
                    output_dir TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS denominator_measurements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    denominator_name TEXT NOT NULL,
                    available INTEGER NOT NULL,
                    fibrosis_pct REAL,
                    fibrosis_provenance TEXT NOT NULL,
                    collagen_pct REAL,
                    collagen_provenance TEXT NOT NULL,
                    area_mm2 REAL,
                    FOREIGN KEY(run_id) REFERENCES analysis_runs(run_id)
                );
                CREATE TABLE IF NOT EXISTS report_comparisons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    status TEXT NOT NULL,
                    report_stated TEXT,
                    image_derived TEXT,
                    FOREIGN KEY(run_id) REFERENCES analysis_runs(run_id)
                );
                """
            )
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(analysis_runs)").fetchall()
            }
            if "measurement_decision" not in columns:
                conn.execute(
                    "ALTER TABLE analysis_runs ADD COLUMN measurement_decision "
                    "TEXT NOT NULL DEFAULT 'UNAVAILABLE'"
                )

    def record_run(self, payload: dict[str, Any], *, output_dir: str) -> str:
        payload = redact_rejected_pipeline_payload(payload)
        run_id = payload.get("run_id") or uuid.uuid4().hex[:16]
        ts = payload.get("timestamp_utc") or datetime.now(timezone.utc).isoformat()
        ing = payload["ingestion"]
        qc = payload["quality_control"]
        rel = payload["reliability"]

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analysis_runs
                (run_id, timestamp_utc, sample_name, input_sha256, stain_type, validation_mode,
                 quality_score, reliability_tier, rejection_recommended, measurement_decision, output_dir)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    ts,
                    ing["source_name"],
                    ing["input_sha256"],
                    qc["stain_type"],
                    payload["mode"],
                    float(qc["image_quality_score"]),
                    rel["tier"],
                    1 if rel["rejection_recommended"] else 0,
                    rel.get("decision_status", "UNAVAILABLE"),
                    output_dir,
                ),
            )
            meas = payload.get("measurements")
            if meas:
                for dname, dval in meas["denominators"].items():
                    conn.execute(
                        """
                        INSERT INTO denominator_measurements
                        (run_id, denominator_name, available, fibrosis_pct, fibrosis_provenance,
                         collagen_pct, collagen_provenance, area_mm2)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            run_id,
                            dname,
                            1 if dval["available"] else 0,
                            dval["fibrosis_area_percent"]["value"],
                            dval["fibrosis_area_percent"]["provenance"],
                            dval["collagen_area_percent"]["value"],
                            dval["collagen_area_percent"]["provenance"],
                            dval["denominator_area_mm2"],
                        ),
                    )
            rep_cmp = payload.get("report_comparison")
            if rep_cmp:
                for row in rep_cmp.get("rows", []):
                    conn.execute(
                        """
                        INSERT INTO report_comparisons
                        (run_id, domain, status, report_stated, image_derived)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            run_id,
                            row["domain"],
                            row["status"],
                            row["report_stated_value"],
                            row["image_derived_value"],
                        ),
                    )
            renalguard = payload.get("renalguard")
            if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS renalguard_measurement_decisions (
                        run_id TEXT NOT NULL,
                        measurement_id TEXT NOT NULL,
                        decision_state TEXT NOT NULL,
                        released_value REAL,
                        unit TEXT NOT NULL,
                        denominator_identity TEXT NOT NULL,
                        calibration_status TEXT NOT NULL,
                        reason_codes_json TEXT NOT NULL,
                        evidence_json TEXT NOT NULL,
                        PRIMARY KEY (run_id, measurement_id),
                        FOREIGN KEY(run_id) REFERENCES analysis_runs(run_id)
                    )
                    """
                )
                for decision in renalguard["decisions"]:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO renalguard_measurement_decisions
                        (run_id, measurement_id, decision_state, released_value, unit,
                         denominator_identity, calibration_status, reason_codes_json, evidence_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            run_id,
                            decision["measurement_id"],
                            decision["status"],
                            decision["value"],
                            decision["unit"],
                            decision["denominator_identity"],
                            decision["calibration_status"],
                            json.dumps(decision["reason_codes"], sort_keys=True),
                            json.dumps(decision["evidence"], sort_keys=True, default=str),
                        ),
                    )
        return run_id

    def fetch_recent_runs(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM analysis_runs ORDER BY timestamp_utc DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]


def generate_pdf_report(
    payload: dict[str, Any],
    *,
    panel_image_path: Path | None,
    pdf_path: Path,
) -> Path:
    """Generate structured Sections A-H ReportLab PDF report."""
    payload = redact_rejected_pipeline_payload(payload)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    reliability_cell_style = ParagraphStyle(
        "ReliabilityComponentCell",
        parent=styles["BodyText"],
        fontSize=6.5,
        leading=7.5,
        splitLongWords=1,
    )
    story: list[Any] = []

    mode = payload["mode"]
    story.append(Paragraph("RenalFibro-AI v2 — Quantitative Histopathology Research Report", styles["Title"]))
    story.append(Paragraph(f"<b>Validation Mode:</b> {mode}", styles["Normal"]))
    story.append(Paragraph(f"<b>Mandatory Disclaimer:</b> {RESEARCH_DISCLAIMER}", styles["BodyText"]))

    ing = payload["ingestion"]
    qc = payload["quality_control"]
    rel = payload["reliability"]
    fib_meta = payload.get("fibrosis") or {}
    meas = payload.get("measurements")

    if rel.get("rejection_recommended"):
        reasons_txt = "; ".join(str(r) for r in (rel.get("reasons") or [])) or "Rejection criteria triggered."
        banner = Table(
            [[Paragraph(
                f"<b>CAUTION / REJECTION RECOMMENDED ({rel.get('tier', 'REFUSED')}):</b> {reasons_txt}",
                styles["BodyText"],
            )]],
            colWidths=[174 * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fce8e6")),
                    ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#c5221f")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(Spacer(1, 2 * mm))
        story.append(banner)

    story.append(Spacer(1, 5 * mm))

    # Section B & C table
    story.append(Paragraph("Sections B & C — Provenance, Calibration & Quality Assessment", styles["Heading2"]))
    cal_source = ing.get("mpp_source") or (meas.get("calibration_source") if meas else None) or "UNAVAILABLE"
    cal_id = ing.get("calibration_id") or (meas.get("calibration_id") if meas else None) or "N/A"
    cal_unc = ing.get("calibration_uncertainty_rel")
    cal_unc_str = f"±{cal_unc * 100:.2f}% linear" if cal_unc is not None else "N/A"
    cal_invalid = ing.get("calibration_invalid_reason") or qc.get("calibration_invalid_reason")
    cal_detail = f"{cal_source} (id={cal_id}, unc={cal_unc_str})"
    if cal_invalid:
        cal_detail += f" [INVALID: {cal_invalid}]"

    ckpt_sha = str(fib_meta.get("checkpoint_sha256") or "N/A")
    ckpt_thresh = fib_meta.get("threshold")
    sw_ver = payload.get("software_version", "unknown")
    git_rev = payload.get("git_commit") or "unknown"

    meta_rows = [
        ["Field", "Value"],
        ["Run ID / Timestamp (UTC)", f"{payload['run_id']} / {payload['timestamp_utc']}"],
        ["Software Version / Git Commit", f"{sw_ver} / {str(git_rev)[:12]}"],
        ["Sample Name", str(ing["source_name"])],
        ["Input SHA-256", str(ing["input_sha256"])[:32] + "..."],
        [
            "Checkpoint SHA-256 / Threshold",
            f"{ckpt_sha[:24]}{'...' if len(ckpt_sha) > 24 else ''} / thr={ckpt_thresh}",
        ],
        [
            "Format & Native vs Analysed Size",
            f"{ing['image_format']} native={ing['width']}x{ing['height']}, "
            f"analysed={ing.get('preview_width', ing['width'])}x{ing.get('preview_height', ing['height'])} ({ing['original_mode']})",
        ],
        ["Stain / Compatibility", f"{qc['stain_type']} ({qc['stain_compatibility_status']})"],
        [
            "Native vs Analysed Spacing (um/px)",
            f"native=({qc.get('native_mpp_x')}, {qc.get('native_mpp_y')}) | "
            f"array=({qc['mpp_x']}, {qc['mpp_y']}) [lvl={qc.get('analysed_level')}, {qc['calibration_status']}]",
        ],
        ["Calibration Source / Uncertainty", cal_detail],
        ["QC Score / Tissue Fraction", f"{qc['image_quality_score']:.1f}/100 ({qc['tissue_fraction']*100:.1f}% foreground)"],
        ["RGB OOD Status", str(qc["rgb_ood_status"])],
        ["Reliability Tier / Rejection", f"{rel['tier']} (reject={rel['rejection_recommended']})"],
        ["Fibrosis Measurement Decision", str(rel.get("decision_status", "UNAVAILABLE"))],
    ]
    t1 = Table(meta_rows, colWidths=[62 * mm, 112 * mm])
    t1.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
            ]
        )
    )
    story.append(t1)
    story.append(Spacer(1, 4 * mm))

    component_rows = [["Reliability Component", "Status", "Value", "Reason"]]
    for name, component in (rel.get("components") or {}).items():
        value_text = json.dumps(component.get("value"), sort_keys=True, default=str)
        if len(value_text) > 180:
            value_text = value_text[:177] + "..."
        reason_text = str(component.get("reason") or "")
        if len(reason_text) > 280:
            reason_text = reason_text[:277] + "..."
        component_rows.append(
            [
                Paragraph(escape(str(name)), reliability_cell_style),
                Paragraph(escape(str(component.get("status", "UNAVAILABLE"))), reliability_cell_style),
                Paragraph(escape(value_text), reliability_cell_style),
                Paragraph(escape(reason_text), reliability_cell_style),
            ]
        )
    if len(component_rows) > 1:
        story.append(Paragraph("Reliability Components", styles["Heading3"]))
        component_table = Table(component_rows, colWidths=[34 * mm, 24 * mm, 48 * mm, 66 * mm], repeatRows=1)
        component_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#40566d")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 6.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(component_table)
        for reason in rel.get("reasons") or []:
            story.append(Paragraph(f"Decision reason: {escape(str(reason))}", styles["BodyText"]))
        story.append(Spacer(1, 4 * mm))

    # Section D visuals
    if panel_image_path and panel_image_path.is_file():
        story.append(Paragraph("Section D — Segmentation, Collagen & Uncertainty Visual Panel", styles["Heading2"]))
        with Image.open(panel_image_path) as im:
            iw, ih = im.size
        disp_w = 172 * mm
        disp_h = disp_w * (ih / max(1, iw))
        if disp_h > 110 * mm:
            disp_h = 110 * mm
            disp_w = disp_h * (iw / max(1, ih))
        story.append(RLImage(str(panel_image_path), width=disp_w, height=disp_h))
        story.append(Spacer(1, 4 * mm))

    # Section E & F measurements
    story.append(Paragraph("Sections E & F — Multi-Denominator Measurements (Strict Separation)", styles["Heading2"]))
    denom_rows = [
        [
            "Denominator",
            "Avail",
            "Denom Area (mm2)",
            "Fibrosis Area (mm2)",
            "Fibrosis % (Prov.)",
            "Collagen % (Prov.)",
        ]
    ]
    if meas:
        for dname, d in meas["denominators"].items():
            f_val = d["fibrosis_area_percent"]
            c_val = d["collagen_area_percent"]
            f_str = f"{f_val['value']:.2f}% ({f_val['provenance']})" if f_val["value"] is not None else f"N/A ({f_val['provenance']})"
            c_str = f"{c_val['value']:.2f}% ({c_val['provenance']})" if c_val["value"] is not None else f"N/A ({c_val['provenance']})"
            area_str = f"{d['denominator_area_mm2']:.4f}" if d["denominator_area_mm2"] is not None else "UNAVAILABLE"
            fib_mm2 = d.get("fibrosis_area_mm2")
            fib_unc = d.get("fibrosis_area_uncertainty_mm2")
            if fib_mm2 is not None:
                fib_area_str = f"{fib_mm2:.4f}" + (f" ±{fib_unc:.4f}" if fib_unc is not None else "")
            else:
                fib_area_str = "UNAVAILABLE"
            denom_rows.append([dname, str(d["available"]), area_str, fib_area_str, f_str, c_str])
    else:
        denom_rows.append(["ALL", "False", "UNAVAILABLE", "UNAVAILABLE", "REFUSED", "REFUSED"])

    t2 = Table(denom_rows, colWidths=[28 * mm, 13 * mm, 25 * mm, 28 * mm, 40 * mm, 40 * mm])
    t2.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5234")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
            ]
        )
    )
    story.append(t2)
    story.append(Spacer(1, 4 * mm))

    renalguard = payload.get("renalguard")
    if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
        story.append(Paragraph("RenalGuard — Measurement-Specific Release Decisions", styles["Heading2"]))
        decision_rows = [["Measurement", "State", "Released value", "Denominator", "Reason codes"]]
        for decision in renalguard["decisions"]:
            value = decision.get("value")
            value_text = "WITHHELD" if value is None else f"{value} {decision.get('unit', '')}".strip()
            codes = ", ".join(str(code) for code in decision.get("reason_codes", [])) or "—"
            decision_rows.append(
                [
                    Paragraph(escape(str(decision.get("measurement_id", ""))), reliability_cell_style),
                    Paragraph(escape(str(decision.get("status", ""))), reliability_cell_style),
                    Paragraph(escape(value_text), reliability_cell_style),
                    Paragraph(escape(str(decision.get("denominator_identity", ""))), reliability_cell_style),
                    Paragraph(escape(codes), reliability_cell_style),
                ]
            )
        decision_table = Table(
            decision_rows,
            colWidths=[38 * mm, 24 * mm, 30 * mm, 36 * mm, 46 * mm],
            repeatRows=1,
        )
        decision_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#40566d")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 6.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(decision_table)
        story.append(Spacer(1, 4 * mm))

    # Section H Report comparison & molecular
    rep_cmp = payload.get("report_comparison")
    if rep_cmp:
        story.append(Paragraph("Section H — Biopsy Report Reconciliation", styles["Heading2"]))
        c_rows = [["Domain", "Status", "Image Value", "Report Value"]]
        for r in rep_cmp["rows"]:
            c_rows.append(
                [
                    r["domain"][:34],
                    r["status"],
                    r["image_derived_value"][:40],
                    r["report_stated_value"][:40],
                ]
            )
        t3 = Table(c_rows, colWidths=[42 * mm, 36 * mm, 48 * mm, 48 * mm])
        t3.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5c3a1f")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ]
            )
        )
        story.append(t3)

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm)
    doc.build(story)
    return pdf_path


def export_analysis_outputs(
    payload: dict[str, Any],
    *,
    raw_rgb: np.ndarray,
    fibrosis_mask: np.ndarray | None,
    collagen_mask: np.ndarray | None,
    uncertainty_map: np.ndarray | None,
    output_dir: str | Path,
    ledger_db_path: str | Path | None = None,
) -> dict[str, str]:
    """Write PNG summary panel, JSON payload, CSV denominator summary, PDF report, and SQLite row."""
    payload = redact_rejected_pipeline_payload(payload)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    mode = ValidationMode(payload["mode"])

    panel_path = out / "summary_panel.png"
    panel = render_summary_panel(raw_rgb, fibrosis_mask, collagen_mask, uncertainty_map, mode=mode)
    panel.save(panel_path)

    json_path = out / "analysis_report.json"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    csv_path = out / "measurements_summary.csv"
    meas = payload.get("measurements")
    rel = payload.get("reliability", {})
    ing = payload.get("ingestion", {})
    rej_reasons = "; ".join(str(r) for r in (rel.get("reasons") or []))
    mpp_x_val = meas.get("mpp_x") if meas else ing.get("mpp_x")
    mpp_y_val = meas.get("mpp_y") if meas else ing.get("mpp_y")
    cal_src_val = (meas.get("calibration_source") if meas else None) or ing.get("mpp_source") or "UNAVAILABLE"
    cal_id_val = (meas.get("calibration_id") if meas else None) or ing.get("calibration_id") or ""
    cal_at_val = (meas.get("calibrated_at_utc") if meas else None) or ing.get("calibrated_at_utc") or ""
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "run_id",
                "mode",
                "denominator",
                "available",
                "pixels",
                "area_mm2",
                "fibrosis_pct",
                "fibrosis_provenance",
                "collagen_pct",
                "collagen_provenance",
                "reliability_tier",
                "rejection_recommended",
                "area_um2",
                "fibrosis_pixels",
                "fibrosis_area_um2",
                "fibrosis_area_mm2",
                "fibrosis_area_uncertainty_mm2",
                "collagen_area_um2",
                "collagen_area_mm2",
                "mpp_x",
                "mpp_y",
                "calibration_source",
                "calibration_id",
                "calibrated_at_utc",
                "rejection_reasons",
                "measurement_decision",
                "reliability_components",
            ]
        )
        reliability_components = json.dumps(rel.get("components") or {}, sort_keys=True, default=str)
        if meas and "denominators" in meas:
            for dname, d in meas["denominators"].items():
                writer.writerow(
                    [
                        payload["run_id"],
                        mode.value,
                        dname,
                        d["available"],
                        d["denominator_pixels"] if d["denominator_pixels"] is not None else "",
                        d["denominator_area_mm2"] if d["denominator_area_mm2"] is not None else "",
                        d["fibrosis_area_percent"]["value"] if d["fibrosis_area_percent"]["value"] is not None else "",
                        d["fibrosis_area_percent"]["provenance"],
                        d["collagen_area_percent"]["value"] if d["collagen_area_percent"]["value"] is not None else "",
                        d["collagen_area_percent"]["provenance"],
                        rel.get("tier", "UNKNOWN"),
                        rel.get("rejection_recommended", False),
                        d.get("denominator_area_um2") if d.get("denominator_area_um2") is not None else "",
                        d.get("fibrosis_positive_pixels") if d.get("fibrosis_positive_pixels") is not None else "",
                        d.get("fibrosis_area_um2") if d.get("fibrosis_area_um2") is not None else "",
                        d.get("fibrosis_area_mm2") if d.get("fibrosis_area_mm2") is not None else "",
                        d.get("fibrosis_area_uncertainty_mm2") if d.get("fibrosis_area_uncertainty_mm2") is not None else "",
                        d.get("collagen_area_um2") if d.get("collagen_area_um2") is not None else "",
                        d.get("collagen_area_mm2") if d.get("collagen_area_mm2") is not None else "",
                        mpp_x_val if mpp_x_val is not None else "",
                        mpp_y_val if mpp_y_val is not None else "",
                        cal_src_val,
                        cal_id_val,
                        cal_at_val,
                        rej_reasons,
                        rel.get("decision_status", "UNAVAILABLE"),
                        reliability_components,
                    ]
                )
        else:
            writer.writerow(
                [
                    payload["run_id"],
                    mode.value,
                    "all",
                    False,
                    "",
                    "",
                    "",
                    ValueProvenance.UNAVAILABLE.value,
                    "",
                    ValueProvenance.UNAVAILABLE.value,
                    rel.get("tier", "REJECTED"),
                    rel.get("rejection_recommended", True),
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    mpp_x_val if mpp_x_val is not None else "",
                    mpp_y_val if mpp_y_val is not None else "",
                    cal_src_val,
                    cal_id_val,
                    cal_at_val,
                    rej_reasons,
                    rel.get("decision_status", "UNAVAILABLE"),
                    reliability_components,
                ]
            )

    pdf_path = generate_pdf_report(payload, panel_image_path=panel_path, pdf_path=out / "analysis_report.pdf")

    exported = {
        "panel_png": str(panel_path),
        "json": str(json_path),
        "csv": str(csv_path),
        "pdf": str(pdf_path),
    }
    renalguard = payload.get("renalguard")
    if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
        decision_csv_path = out / "measurement_decisions.csv"
        with decision_csv_path.open("w", newline="", encoding="utf-8") as decision_file:
            writer = csv.writer(decision_file)
            writer.writerow(
                [
                    "run_id",
                    "measurement_id",
                    "decision_state",
                    "released_value",
                    "unit",
                    "denominator_identity",
                    "prerequisites",
                    "failed_prerequisites",
                    "reason_codes",
                    "calibration_status",
                    "image_reference",
                    "model_reference",
                ]
            )
            for decision in renalguard["decisions"]:
                writer.writerow(
                    [
                        payload["run_id"],
                        decision["measurement_id"],
                        decision["status"],
                        decision["value"] if decision["value"] is not None else "",
                        decision["unit"],
                        decision["denominator_identity"],
                        json.dumps(decision["prerequisites"], sort_keys=True),
                        json.dumps(decision["failed_prerequisites"], sort_keys=True),
                        json.dumps(decision["reason_codes"], sort_keys=True),
                        decision["calibration_status"],
                        decision.get("image_reference") or "",
                        decision.get("model_reference") or "",
                    ]
                )
        exported["decision_csv"] = str(decision_csv_path)
    if ledger_db_path is not None:
        ledger = ProvenanceLedger(ledger_db_path)
        ledger.record_run(payload, output_dir=str(out))
        exported["sqlite_ledger"] = str(ledger_db_path)
    return exported
