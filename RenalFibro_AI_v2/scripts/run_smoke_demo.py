"""Reproducible offline smoke demonstration generating PDF, PNG, JSON, CSV & SQLite artifacts."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from application.pipeline import run_analysis_pipeline  # noqa: E402
from ingestion.loader import SampleMetadata  # noqa: E402
from reporting.exporter import export_analysis_outputs  # noqa: E402


def _make_synthetic_trichrome() -> np.ndarray:
    rng = np.random.default_rng(20261119)
    img = np.full((512, 512, 3), 250, dtype=np.uint8)
    img[32:480, 32:480] = np.array([215, 120, 145], dtype=np.uint8)
    yy, xx = np.ogrid[:512, :512]
    for cy in range(70, 460, 75):
        for cx in range(70, 460, 75):
            r2 = (yy - cy) ** 2 + (xx - cx) ** 2
            img[r2 < 24**2] = [205, 85, 115]
            img[r2 < 10**2] = [248, 248, 250]
    img[140:168, 40:470] = [42, 110, 215]
    img[310:345, 50:460] = [38, 102, 205]
    img[60:450, 245:268] = [48, 115, 220]
    noise = rng.integers(-6, 7, size=img.shape)
    return np.clip(img.astype(np.int32) + noise, 0, 255).astype(np.uint8)


def main() -> None:
    out_base = ROOT / "outputs"
    ledger = out_base / "renal_fibro_ledger.db"
    tri = _make_synthetic_trichrome()

    # 1. Calibrated Trichrome run using frozen verified baseline checkpoint + TTA + biopsy report
    tiff_buf = io.BytesIO()
    tifffile.imwrite(tiff_buf, tri, resolution=(2439.0244, 2439.0244), resolutionunit="CENTIMETER")
    cal_dir = out_base / "smoke_calibrated_trichrome"
    cal_dir.mkdir(parents=True, exist_ok=True)
    tiff_path = cal_dir / "synthetic_trichrome_4_1um.tif"
    tiff_path.write_bytes(tiff_buf.getvalue())

    report_txt = (
        "Specimen ID: SYNTH-DEMO-001\n"
        "Tissue Type: Renal cortex core.\n"
        "Special Stains: Masson's trichrome, PAS.\n"
        "Interstitial Fibrosis: Mild interstitial fibrosis approximately 22%.\n"
        "Final Diagnosis: Synthetic test report for pipeline reconciliation demonstration.\n"
    )
    res_cal = run_analysis_pipeline(
        tiff_path,
        metadata=SampleMetadata(specimen_id="SYNTH-DEMO-001", stain_type="massons_trichrome"),
        allow_scratch_mode=False,
        run_tta=True,
        biopsy_report_text=report_txt,
    )
    exp_cal = export_analysis_outputs(
        res_cal.payload,
        raw_rgb=res_cal.rgb_preview,
        fibrosis_mask=res_cal.fibrosis_mask,
        collagen_mask=res_cal.collagen_mask,
        uncertainty_map=res_cal.uncertainty_heatmap,
        output_dir=cal_dir,
        ledger_db_path=ledger,
    )
    print("CALIBRATED_MODE:", res_cal.mode.value)
    print("CALIBRATED_RELIABILITY:", res_cal.payload["reliability"]["tier"])
    print("CALIBRATED_EXPORTS:", exp_cal)

    # 2. Scratch uncalibrated RGBA run
    rgba_buf = io.BytesIO()
    Image.fromarray(np.dstack([tri, np.full(tri.shape[:2], 255, dtype=np.uint8)]), mode="RGBA").save(
        rgba_buf, format="PNG"
    )
    scr_dir = out_base / "smoke_scratch_uncalibrated"
    scr_dir.mkdir(parents=True, exist_ok=True)
    res_scr = run_analysis_pipeline(
        rgba_buf.getvalue(),
        metadata=SampleMetadata(specimen_id="SYNTH-SCRATCH-001", stain_type="unknown"),
        source_name="uncalibrated_rgba.png",
        allow_scratch_mode=True,
    )
    exp_scr = export_analysis_outputs(
        res_scr.payload,
        raw_rgb=res_scr.rgb_preview,
        fibrosis_mask=res_scr.fibrosis_mask,
        collagen_mask=res_scr.collagen_mask,
        uncertainty_map=res_scr.uncertainty_heatmap,
        output_dir=scr_dir,
        ledger_db_path=ledger,
    )
    print("SCRATCH_MODE:", res_scr.mode.value)
    print("SCRATCH_MEASUREMENTS_IS_NONE:", res_scr.measurements is None)
    print("SCRATCH_EXPORTS:", exp_scr)


if __name__ == "__main__":
    main()
