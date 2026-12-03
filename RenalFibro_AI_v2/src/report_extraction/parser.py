"""Module G — Structured Biopsy Report Extraction (.txt/.docx/.pdf) & Reconciliation Engine."""

from __future__ import annotations

import base64
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from measurement.engine import QuantitativeMeasurementReport
from provenance import ValueProvenance
from quality_control.qc_engine import normalize_stain_key
from tissue_segmentation.compartments import CompartmentAvailabilityStatus


class ComparisonStatus(str, Enum):
    AGREE = "AGREE"
    DISAGREE = "DISAGREE"
    MISSING_IN_REPORT = "MISSING_IN_REPORT"
    UNAVAILABLE_IN_AI = "UNAVAILABLE_IN_AI"
    DENOMINATOR_MISMATCH_EXPLORATORY = "DENOMINATOR_MISMATCH_EXPLORATORY"


@dataclass(frozen=True)
class EvidenceSpan:
    field_name: str
    value: str | float | None
    quote: str | None
    start_char: int | None
    end_char: int | None
    provenance: ValueProvenance = ValueProvenance.USER_CLINICAL_REPORT

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["provenance"] = self.provenance.value
        return payload


@dataclass(frozen=True)
class ExtractedReportFindings:
    source_name: str
    extraction_method: str
    extraction_status: str  # OK, OCR_UNAVAILABLE, PARTIAL_OR_EMPTY
    raw_text_length: int
    specimen_id: EvidenceSpan
    tissue_type: EvidenceSpan
    cortical_involvement: EvidenceSpan
    glomerular_findings: EvidenceSpan
    tubulointerstitial_findings: EvidenceSpan
    interstitial_fibrosis: EvidenceSpan
    interstitial_fibrosis_pct_reported: EvidenceSpan
    tubular_atrophy: EvidenceSpan
    vascular_findings: EvidenceSpan
    stains_performed: EvidenceSpan
    reported_diagnosis: EvidenceSpan
    fibrosis_grade_reported: EvidenceSpan
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "extraction_method": self.extraction_method,
            "extraction_status": self.extraction_status,
            "raw_text_length": self.raw_text_length,
            "specimen_id": self.specimen_id.to_dict(),
            "tissue_type": self.tissue_type.to_dict(),
            "cortical_involvement": self.cortical_involvement.to_dict(),
            "glomerular_findings": self.glomerular_findings.to_dict(),
            "tubulointerstitial_findings": self.tubulointerstitial_findings.to_dict(),
            "interstitial_fibrosis": self.interstitial_fibrosis.to_dict(),
            "interstitial_fibrosis_pct_reported": self.interstitial_fibrosis_pct_reported.to_dict(),
            "tubular_atrophy": self.tubular_atrophy.to_dict(),
            "vascular_findings": self.vascular_findings.to_dict(),
            "stains_performed": self.stains_performed.to_dict(),
            "reported_diagnosis": self.reported_diagnosis.to_dict(),
            "fibrosis_grade_reported": self.fibrosis_grade_reported.to_dict(),
            "notes": self.notes,
        }


@dataclass(frozen=True)
class ComparisonRow:
    domain: str
    image_derived_value: str
    report_stated_value: str
    status: ComparisonStatus
    evidence_quote: str | None
    notes: str

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = self.status.value
        return payload


@dataclass(frozen=True)
class ReportComparisonResult:
    rows: tuple[ComparisonRow, ...]
    summary_notes: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rows": [r.to_dict() for r in self.rows],
            "summary_notes": self.summary_notes,
        }


def _extract_docx_text(path: Path) -> str:
    texts: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return ""
        root = ET.fromstring(zf.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for para in root.findall(".//w:p", ns):
            runs = [t.text for t in para.findall(".//w:t", ns) if t.text]
            if runs:
                texts.append("".join(runs))
    return "\n".join(texts)


def _extract_pdf_text_pure_python(raw: bytes) -> str:
    """Best-effort pure-Python PDF text stream extractor (uses pypdf if present)."""
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(str_or_io := __import__("io").BytesIO(raw))
        _ = str_or_io
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        pass

    chunks: list[str] = []
    # Decompress FlateDecode & optional ASCII85Decode streams
    stream_pattern = re.compile(rb"stream[\r\n]*(.*?)[\r\n]*endstream", re.DOTALL)
    candidate_blocks = [raw]
    for m in stream_pattern.finditer(raw):
        stream_data = m.group(1).strip()
        if b"~>" in stream_data:
            try:
                idx = stream_data.index(b"~>") + 2
                stream_data = base64.a85decode(stream_data[:idx], adobe=True)
            except Exception:
                pass
        try:
            candidate_blocks.append(zlib.decompress(stream_data))
        except Exception:
            candidate_blocks.append(stream_data)

    # Extract text strictly from BT ... ET text-object blocks (handles Tj, TJ arrays, ', ")
    bt_pattern = re.compile(rb"BT\b(.*?)\bET", re.DOTALL)
    lit_pattern = re.compile(rb"\(((?:\\.|[^\\()])*)\)")
    for blk in candidate_blocks:
        for bt in bt_pattern.finditer(blk):
            line_parts: list[str] = []
            for tm in lit_pattern.finditer(bt.group(1)):
                s = tm.group(1)
                s = s.replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\")
                decoded = s.decode("latin-1", errors="ignore")
                if decoded:
                    line_parts.append(decoded)
            joined = "".join(line_parts).strip()
            if joined and any(ch.isalnum() for ch in joined):
                chunks.append(joined)
    return "\n".join(chunks).strip()


def extract_text_from_file(path: str | Path) -> tuple[str, str, str]:
    """Return `(text, extraction_method, status)` for `.txt`, `.md`, `.docx`, `.pdf`, or image files."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Biopsy report file not found: {p}")

    ext = p.suffix.lower()
    if ext in {".txt", ".md"}:
        return p.read_text(encoding="utf-8", errors="replace"), f"native_{ext.lstrip('.')}", "OK"

    if ext == ".docx":
        txt = _extract_docx_text(p)
        status = "OK" if txt.strip() else "PARTIAL_OR_EMPTY"
        return txt, "ooxml_docx", status

    if ext == ".pdf":
        txt = _extract_pdf_text_pure_python(p.read_bytes())
        if txt.strip():
            return txt, "pdf_text_stream", "OK"
        # Scanned PDF fallback check
        if shutil.which("tesseract") is None:
            return "", "pdf_text_stream_then_ocr_unavailable", "OCR_UNAVAILABLE"
        return "", "pdf_text_stream_empty", "PARTIAL_OR_EMPTY"

    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        if shutil.which("tesseract") is None:
            return "", "image_ocr_unavailable", "OCR_UNAVAILABLE"
        try:
            import pytesseract  # type: ignore
            from PIL import Image

            txt = pytesseract.image_to_string(Image.open(p))
            return txt, "tesseract_ocr", "OK" if txt.strip() else "PARTIAL_OR_EMPTY"
        except Exception:
            return "", "tesseract_ocr_failed", "OCR_UNAVAILABLE"

    raise ValueError(f"Unsupported biopsy report extension '{ext}'.")


def _search_span(
    text: str,
    field_name: str,
    patterns: list[re.Pattern[str]],
    *,
    numeric: bool = False,
) -> EvidenceSpan:
    for pat in patterns:
        m = pat.search(text)
        if m:
            raw_val = m.group(m.lastindex or 0).strip()
            val: str | float | None = raw_val
            if numeric:
                try:
                    val = float(raw_val)
                except ValueError:
                    val = None
            return EvidenceSpan(
                field_name=field_name,
                value=val,
                quote=m.group(0).strip(),
                start_char=m.start(),
                end_char=m.end(),
            )
    return EvidenceSpan(field_name=field_name, value=None, quote=None, start_char=None, end_char=None)


def parse_biopsy_report_text(
    text: str,
    *,
    source_name: str = "inline_text",
    extraction_method: str = "direct_text",
    extraction_status: str | None = None,
) -> ExtractedReportFindings:
    """Extract verbatim-grounded structured pathology findings without fabricating missing fields."""
    status = extraction_status or ("OK" if text.strip() else "PARTIAL_OR_EMPTY")
    flags = re.IGNORECASE | re.MULTILINE

    specimen_id = _search_span(
        text,
        "specimen_id",
        [
            re.compile(r"(?:specimen|biopsy|case|accession|sample)\s*(?:id|no\.?|number|#)?\s*[:\-]\s*([A-Za-z0-9_\-\/]+)", flags),
        ],
    )
    tissue_type = _search_span(
        text,
        "tissue_type",
        [
            re.compile(r"(?:tissue\s*type|adequacy|cores?)\s*[:\-]\s*([^\n.;]+)", flags),
            re.compile(r"\b(renal\s+cortex(?:\s+and\s+medulla)?|corticomedullary\s+junction|renal\s+medulla|native\s+kidney\s+biopsy|allograft\s+kidney\s+biopsy)\b", flags),
        ],
    )
    cortical_involvement = _search_span(
        text,
        "cortical_involvement",
        [
            re.compile(r"(?:cortical\s+involvement|cortex)\s*[:\-]\s*([^\n]+)", flags),
            re.compile(r"\b([^\n.;]*?\bcort(?:ex|ical)\b[^\n.;]*)", flags),
        ],
    )
    glomerular = _search_span(
        text,
        "glomerular_findings",
        [
            re.compile(r"(?:glomerul(?:i|ar)[^:\n]*)\s*[:\-]\s*([^\n]+)", flags),
            re.compile(r"\b(\d+\s*(?:of|/)\s*\d+\s*glomeruli[^\n.;]*)", flags),
        ],
    )
    tubulointerstitial = _search_span(
        text,
        "tubulointerstitial_findings",
        [
            re.compile(r"(?:tubulointerstiti(?:um|al)[^:\n]*)\s*[:\-]\s*([^\n]+)", flags),
        ],
    )
    interstitial_fibrosis = _search_span(
        text,
        "interstitial_fibrosis",
        [
            re.compile(r"(?:interstitial\s+fibrosis(?:\s*(?:\(IFTA\)|and\s+tubular\s+atrophy))?)\s*[:\-]\s*([^\n]+)", flags),
            re.compile(r"([^\n.;]*\b(?:interstitial\s+fibrosis|IFTA)\b[^\n.;]*)", flags),
        ],
    )
    fib_pct = _search_span(
        text,
        "interstitial_fibrosis_pct_reported",
        [
            re.compile(r"(?:interstitial\s+fibrosis|IFTA|fibrosis)[^\n%]{0,45}?(\d+(?:\.\d+)?)\s*%", flags),
            re.compile(r"(\d+(?:\.\d+)?)\s*%\s*(?:cortical\s+)?(?:interstitial\s+fibrosis|IFTA|fibrosis)", flags),
        ],
        numeric=True,
    )
    tubular_atrophy = _search_span(
        text,
        "tubular_atrophy",
        [
            re.compile(r"(?:tubular\s+atrophy)\s*[:\-]?\s*([^\n.;]+)", flags),
        ],
    )
    vascular = _search_span(
        text,
        "vascular_findings",
        [
            re.compile(r"(?:vessels?|vascular(?:\s+findings)?|arteri(?:es|oles))\s*[:\-]\s*([^\n]+)", flags),
        ],
    )
    stains = _search_span(
        text,
        "stains_performed",
        [
            re.compile(r"(?:stains?(?:\s+performed)?|special\s+stains?)\s*[:\-]\s*([^\n]+)", flags),
            re.compile(r"\b((?:H&E|PAS|Masson'?s?\s*trichrome|Jones|Silver|Picrosirius\s*Red)(?:\s*[,;&/]+\s*(?:H&E|PAS|Masson'?s?\s*trichrome|Jones|Silver|Picrosirius\s*Red))+)\b", flags),
        ],
    )
    diagnosis = _search_span(
        text,
        "reported_diagnosis",
        [
            re.compile(r"(?:final\s+diagnosis|impression|diagnosis|conclusion)\s*[:\-]\s*([^\n]+)", flags),
        ],
    )
    grade = _search_span(
        text,
        "fibrosis_grade_reported",
        [
            re.compile(r"(?:fibrosis\s+grade|Banff\s+ci\s+score|IFTA\s+grade)\s*[:\-]\s*([^\n]+)", flags),
            re.compile(r"\b(ci[0-3]|none|minimal|mild|moderate|severe)\s+(?:interstitial\s+fibrosis|IFTA|fibrosis)\b", flags),
        ],
    )

    notes = (
        "All extracted fields cite verbatim quotes and character offsets. "
        "Unmatched fields remain None (never guessed)."
    )
    if status == "OCR_UNAVAILABLE":
        notes = "Scanned PDF/image report cannot be OCR'd because local Tesseract OCR is not installed."

    return ExtractedReportFindings(
        source_name=source_name,
        extraction_method=extraction_method,
        extraction_status=status,
        raw_text_length=len(text),
        specimen_id=specimen_id,
        tissue_type=tissue_type,
        cortical_involvement=cortical_involvement,
        glomerular_findings=glomerular,
        tubulointerstitial_findings=tubulointerstitial,
        interstitial_fibrosis=interstitial_fibrosis,
        interstitial_fibrosis_pct_reported=fib_pct,
        tubular_atrophy=tubular_atrophy,
        vascular_findings=vascular,
        stains_performed=stains,
        reported_diagnosis=diagnosis,
        fibrosis_grade_reported=grade,
        notes=notes,
    )


def _grade_band_from_pct(pct: float) -> str:
    if pct <= 5.0:
        return "minimal/ci0 (<=5%)"
    if pct <= 25.0:
        return "mild/ci1 (6-25%)"
    if pct <= 50.0:
        return "moderate/ci2 (26-50%)"
    return "severe/ci3 (>50%)"


def reconcile_report_with_image(
    extracted: ExtractedReportFindings,
    measurements: QuantitativeMeasurementReport | None,
    *,
    image_stain_type: str,
    compartment_status: CompartmentAvailabilityStatus,
    tolerance_pp: float = 10.0,
) -> ReportComparisonResult:
    """Compare image-derived outputs vs biopsy report non-coercively, flagging denominator mismatches."""
    rows: list[ComparisonRow] = []

    # 1. Stain mentioned vs image stain
    if extracted.stains_performed.value is None:
        rows.append(
            ComparisonRow(
                domain="Stain Protocol",
                image_derived_value=image_stain_type,
                report_stated_value="MISSING_IN_REPORT",
                status=ComparisonStatus.MISSING_IN_REPORT,
                evidence_quote=None,
                notes="Biopsy report did not explicitly list stain names matching extraction patterns.",
            )
        )
    else:
        rep_s = str(extracted.stains_performed.value).lower()
        canon_img_stain = normalize_stain_key(image_stain_type)
        img_match = (
            ("trichrome" in rep_s and canon_img_stain == "massons_trichrome")
            or ("sirius" in rep_s and canon_img_stain == "sirius_red")
            or ("pas" in rep_s and canon_img_stain == "pas")
            or ("h&e" in rep_s and canon_img_stain == "he")
        )
        rows.append(
            ComparisonRow(
                domain="Stain Protocol",
                image_derived_value=image_stain_type,
                report_stated_value=str(extracted.stains_performed.value),
                status=ComparisonStatus.AGREE if img_match else ComparisonStatus.DISAGREE,
                evidence_quote=extracted.stains_performed.quote,
                notes=(
                    "Stain name appears among stains listed in biopsy report."
                    if img_match
                    else "Image stain does not match stains explicitly listed in report."
                ),
            )
        )

    # 2. Tissue compartment availability vs report
    if compartment_status == CompartmentAvailabilityStatus.UNAVAILABLE:
        rows.append(
            ComparisonRow(
                domain="Renal Tissue Compartments (Cortex / Glomeruli / Tubules)",
                image_derived_value="UNAVAILABLE (no validated compartment model)",
                report_stated_value=str(extracted.tissue_type.value or extracted.cortical_involvement.value or "MISSING_IN_REPORT"),
                status=ComparisonStatus.UNAVAILABLE_IN_AI,
                evidence_quote=extracted.tissue_type.quote or extracted.cortical_involvement.quote,
                notes="Compartment breakdown unavailable in AI; report compartment findings are retained verbatim.",
            )
        )
    else:
        rows.append(
            ComparisonRow(
                domain="Renal Tissue Compartments (Cortex / Interstitium)",
                image_derived_value=compartment_status.value,
                report_stated_value=str(extracted.tissue_type.value or "MISSING_IN_REPORT"),
                status=(
                    ComparisonStatus.MISSING_IN_REPORT
                    if extracted.tissue_type.value is None
                    else ComparisonStatus.AGREE
                ),
                evidence_quote=extracted.tissue_type.quote,
                notes="Compartment map present.",
            )
        )

    # 3. Quantitative interstitial fibrosis percentage comparison (with strict denominator check)
    rep_pct = extracted.interstitial_fibrosis_pct_reported.value
    interst = measurements.denominators.get("eligible_interstitium") if measurements else None
    tissue = measurements.denominators.get("eligible_tissue") if measurements else None

    if interst is not None and interst.available and interst.fibrosis_area_percent.value is not None:
        ai_pct = float(interst.fibrosis_area_percent.value)
        ai_desc = f"{ai_pct:.2f}% (eligible_interstitium, AI)"
        if isinstance(rep_pct, (int, float)):
            diff = abs(ai_pct - float(rep_pct))
            st = ComparisonStatus.AGREE if diff <= tolerance_pp else ComparisonStatus.DISAGREE
            rows.append(
                ComparisonRow(
                    domain="Interstitial Fibrosis %",
                    image_derived_value=ai_desc,
                    report_stated_value=f"{float(rep_pct):.1f}% (grade: {_grade_band_from_pct(float(rep_pct))})",
                    status=st,
                    evidence_quote=extracted.interstitial_fibrosis_pct_reported.quote,
                    notes=f"Absolute difference {diff:.2f} pp (tolerance {tolerance_pp:.1f} pp).",
                )
            )
        else:
            rows.append(
                ComparisonRow(
                    domain="Interstitial Fibrosis %",
                    image_derived_value=ai_desc,
                    report_stated_value=str(extracted.interstitial_fibrosis.value or "MISSING_IN_REPORT"),
                    status=ComparisonStatus.MISSING_IN_REPORT,
                    evidence_quote=extracted.interstitial_fibrosis.quote,
                    notes="Numeric fibrosis % missing in report.",
                )
            )
    else:
        # Interstitial denominator unavailable; only tissue-level AI estimate may exist
        if tissue is not None and tissue.fibrosis_area_percent.value is not None and isinstance(rep_pct, (int, float)):
            ai_t = float(tissue.fibrosis_area_percent.value)
            rows.append(
                ComparisonRow(
                    domain="Interstitial Fibrosis % (Denominator Caution)",
                    image_derived_value=f"{ai_t:.2f}% (eligible_tissue; interstitium UNAVAILABLE)",
                    report_stated_value=f"{float(rep_pct):.1f}% (pathologist IFTA / cortical interstitium)",
                    status=ComparisonStatus.DENOMINATOR_MISMATCH_EXPLORATORY,
                    evidence_quote=extracted.interstitial_fibrosis_pct_reported.quote,
                    notes=(
                        "DENOMINATOR MISMATCH: AI measured fibrosis over whole eligible tissue, whereas "
                        "biopsy reports typically evaluate cortical interstitial fibrosis/IFTA. Not directly equivalent."
                    ),
                )
            )
        else:
            rows.append(
                ComparisonRow(
                    domain="Interstitial Fibrosis %",
                    image_derived_value="UNAVAILABLE_IN_AI",
                    report_stated_value=str(
                        extracted.interstitial_fibrosis_pct_reported.value
                        or extracted.interstitial_fibrosis.value
                        or "MISSING_IN_REPORT"
                    ),
                    status=(
                        ComparisonStatus.UNAVAILABLE_IN_AI
                        if (rep_pct is not None or extracted.interstitial_fibrosis.value is not None)
                        else ComparisonStatus.MISSING_IN_REPORT
                    ),
                    evidence_quote=extracted.interstitial_fibrosis.quote,
                    notes="Cannot reconcile quantitative interstitial fibrosis without compatible AI measurement.",
                )
            )

    # 4. Tubular atrophy & Diagnosis (AI does not diagnose diseases or score tubular atrophy)
    rows.append(
        ComparisonRow(
            domain="Clinical Diagnosis & Tubular Atrophy",
            image_derived_value="UNAVAILABLE_IN_AI (research fibrosis segmentation tool does not issue diagnoses)",
            report_stated_value=str(extracted.reported_diagnosis.value or "MISSING_IN_REPORT"),
            status=ComparisonStatus.UNAVAILABLE_IN_AI,
            evidence_quote=extracted.reported_diagnosis.quote,
            notes="Clinical diagnosis remains strictly the pathologist's domain.",
        )
    )

    return ReportComparisonResult(
        rows=tuple(rows),
        summary_notes=(
            "Report comparison preserves user-reported pathology wording verbatim and explicitly flags "
            "unavailable AI denominators rather than fabricating agreement."
        ),
    )
