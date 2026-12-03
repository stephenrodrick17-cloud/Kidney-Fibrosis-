"""Shared synthetic histology, anisotropic TIFF, .docx/.pdf report, and molecular fixtures."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import tifffile
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


@pytest.fixture
def synthetic_trichrome_rgb() -> np.ndarray:
    """Create a 512x512 synthetic Masson's Trichrome-like cortex tile (red tubules + blue collagen septa)."""
    rng = np.random.default_rng(20261119)
    # Pale glass margins + red/pink renal tubular parenchyma
    img = np.full((512, 512, 3), 250, dtype=np.uint8)
    # Central tissue core
    img[32:480, 32:480] = np.array([215, 120, 145], dtype=np.uint8)
    # Add tubular lumina (pale circular spots) and ponceau pink cytoplasm
    yy, xx = np.ogrid[:512, :512]
    for cy in range(70, 460, 75):
        for cx in range(70, 460, 75):
            r2 = (yy - cy) ** 2 + (xx - cx) ** 2
            img[r2 < 24**2] = [205, 85, 115]
            img[r2 < 10**2] = [248, 248, 250]
    # Add prominent Aniline Blue collagen bands (high B, low R)
    img[140:168, 40:470] = [42, 110, 215]
    img[310:345, 50:460] = [38, 102, 205]
    img[60:450, 245:268] = [48, 115, 220]
    noise = rng.integers(-6, 7, size=img.shape)
    return np.clip(img.astype(np.int32) + noise, 0, 255).astype(np.uint8)


@pytest.fixture
def synthetic_sirius_red_rgb() -> np.ndarray:
    """Create a 256x256 synthetic Picrosirius Red tile (intense red collagen on pale/green background)."""
    img = np.full((256, 256, 3), 240, dtype=np.uint8)
    img[16:240, 16:240] = [195, 215, 195]  # Fast Green counterstained tubules
    img[80:115, 20:235] = [210, 32, 38]  # Strong Sirius Red collagen fiber band
    img[160:190, 20:235] = [198, 28, 35]
    return img


@pytest.fixture
def anisotropic_trichrome_tiff_path(tmp_path: Path, synthetic_trichrome_rgb: np.ndarray) -> Path:
    """Write a TIFF with explicit anisotropic resolution (2.5 um/px X, 4.1 um/px Y — both inside [2.05, 6.15])."""
    p = tmp_path / "aniso_trichrome.tif"
    # pixels per cm: X = 10000 / 2.5 = 4000 px/cm; Y = 10000 / 4.1 = 2439.0244 px/cm
    tifffile.imwrite(
        p,
        synthetic_trichrome_rgb,
        resolution=(4000.0, 2439.0244),
        resolutionunit="CENTIMETER",
    )
    return p


@pytest.fixture
def synthetic_docx_report_path(tmp_path: Path) -> Path:
    """Build a genuine OOXML .docx clinical biopsy report without needing python-docx."""
    p = tmp_path / "sample_biopsy_report.docx"
    xml_body = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>Specimen ID: BX-2026-0419</w:t></w:r></w:p>
    <w:p><w:r><w:t>Tissue Type: Renal cortex and medulla needle core biopsy.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Special Stains Performed: H&amp;E, PAS, Masson's trichrome, Jones silver.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Glomeruli: 14 glomeruli sampled, 2 globally sclerotic.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Interstitial Fibrosis (IFTA): Moderate interstitial fibrosis involving approximately 30% of cortical parenchyma.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Tubular Atrophy: Moderate tubular atrophy involving ~30% of cortex.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Vascular Findings: Mild arteriolar hyalinosis.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Final Diagnosis: Moderate chronic tubulointerstitial nephropathy (ci2).</w:t></w:r></w:p>
  </w:body>
</w:document>"""
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("word/document.xml", xml_body)
    return p


@pytest.fixture
def synthetic_pdf_report_path(tmp_path: Path) -> Path:
    p = tmp_path / "sample_biopsy_report.pdf"
    c = canvas.Canvas(str(p), pagesize=letter)
    c.drawString(50, 740, "Specimen ID: BX-PDF-9001")
    c.drawString(50, 720, "Tissue Type: Renal cortex biopsy core.")
    c.drawString(50, 700, "Stains Performed: Masson's trichrome and PAS.")
    c.drawString(50, 680, "Interstitial Fibrosis: 18% mild interstitial fibrosis.")
    c.drawString(50, 660, "Final Diagnosis: Mild chronic interstitial change (ci1).")
    c.save()
    return p


@pytest.fixture
def synthetic_molecular_df() -> pd.DataFrame:
    rng = np.random.default_rng(123)
    fib = np.linspace(2.0, 55.0, 40)
    return pd.DataFrame(
        {
            "spot_id": [f"spot_{i:02d}" for i in range(40)],
            "spot_fibrosis_pct": fib,
            "COL1A1": 0.4 * fib + rng.normal(0, 1.5, 40) + 5.0,
            "COL3A1": 0.3 * fib + rng.normal(0, 2.0, 40) + 4.0,
            "ACTA2": 0.2 * fib + rng.normal(0, 2.5, 40) + 6.0,
            "TGFB1": rng.normal(3.0, 1.0, 40).clip(0.0),
        }
    )


def rgb_to_rgba_png_bytes(rgb: np.ndarray) -> bytes:
    rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, dtype=np.uint8)])
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def encode_rgba_png():
    return rgb_to_rgba_png_bytes
