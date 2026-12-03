from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True

ROOT = Path(r"D:\patent")
SCRATCH_ROOT = ROOT / "scratch"
PROTO_ROOT = ROOT / "prototype"

sys.path.insert(0, str(SCRATCH_ROOT))
sys.path.insert(0, str(PROTO_ROOT))

import PROTO_VALIDATE as validate
import SCRATCH_VISUALIZE as scratch


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class ScratchVisualizationTests(unittest.TestCase):
    def test_1494x1215_rgba_mode_and_warnings(self) -> None:
        # Synthetic 1494 x 1215 RGBA test (matching the spec test case shape/mode)
        arr = np.full((1215, 1494, 4), 255, dtype=np.uint8)
        arr[100:1100, 200:1300, 0] = 180
        arr[100:1100, 200:1300, 1] = 140
        arr[100:1100, 200:1300, 2] = 200
        buf = io.BytesIO()
        Image.fromarray(arr, mode="RGBA").save(buf, format="PNG")
        png_bytes = buf.getvalue()

        with tempfile.TemporaryDirectory(dir=str(SCRATCH_ROOT)) as tmp:
            meta = scratch.run_scratch_visualization(
                png_bytes,
                source_name="image.png",
                input_mpp=None,
                output_dir=tmp,
                tag="rgba_1494x1215_test",
            )
            self.assertEqual(meta["mode"], "SCRATCH_VISUALIZATION")
            self.assertEqual(meta["warning"], "RESEARCH VISUALIZATION ONLY — NOT VALIDATED")
            self.assertEqual(meta["scale_status"], "ASSUMED — UNCALIBRATED")
            self.assertEqual(meta["actual_micrometres_per_pixel"], "NOT AVAILABLE")
            self.assertFalse(meta["strict_validation"]["strict_validation_passed"])
            self.assertEqual(meta["strict_validation"]["strict_validation_status"], "REFUSED")
            self.assertEqual(meta["image_properties"]["original_mode"], "RGBA")
            self.assertEqual(meta["image_properties"]["original_dimensions_wh"], [1494, 1215])
            self.assertEqual(meta["model_execution"]["overlay_dimensions_wh"], [1494, 1215])
            self.assertIn("NOT PRODUCED", meta["prohibited_claims_omitted"]["validated_fibrosis_percentage"])
            self.assertEqual(meta["prohibited_claims_omitted"]["gene_predictions"], "NOT PRODUCED")

            ov_path = Path(meta["outputs"]["overlay_path"])
            self.assertTrue(ov_path.is_file())
            with Image.open(ov_path) as ov_im:
                self.assertEqual(ov_im.size, (1494, 1215))
                self.assertEqual(ov_im.mode, "RGB")
                self.assertEqual(ov_im.info.get("WARNING"), "RESEARCH VISUALIZATION ONLY — NOT VALIDATED")
                self.assertEqual(ov_im.info.get("SCALE_STATUS"), "ASSUMED — UNCALIBRATED")

    def test_strict_validation_files_and_weights_unmodified(self) -> None:
        hashes_csv = PROTO_ROOT / "PROTO_FILE_HASHES.csv"
        strict_paths = {
            r"D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt",
            r"D:\patent\stage2A_audit\run_renfast_baseline.py",
            r"D:\patent\stage2A_audit\PHASEC_ood_feature_stats.json",
            r"D:\patent\prototype\PROTO_VALIDATE.py",
            r"D:\patent\prototype\PROTO_APP.py",
            r"D:\patent\prototype\PROTO_TESTS.py",
            r"D:\patent\prototype\PROTO_WARNINGS.md",
            r"D:\patent\prototype\PROTO_ASSOCIATE.py",
        }
        with hashes_csv.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["path"] in strict_paths:
                    p = Path(row["path"])
                    self.assertTrue(p.is_file(), f"Missing tracked file: {p}")
                    self.assertEqual(sha256_file(p), row["sha256"], f"Hash changed for {p}")

        # Strict validation must still refuse missing mpp and RGBA
        with self.assertRaises(validate.ValidationError):
            validate.validate_image(
                r"C:\Users\asus\.gemini\antigravity\brain\fae17a0a-34da-46b6-8c92-0023518cc729\.user_uploaded\media_1795010395407_fe0354d3.jpg",
                None,
            )
        buf = io.BytesIO()
        Image.new("RGBA", (64, 64), (200, 150, 210, 255)).save(buf, format="PNG")
        with self.assertRaises(validate.ValidationError) as ctx:
            validate.validate_image(buf.getvalue(), 4.1, "rgba_test.png")
        self.assertIn("RGBA", str(ctx.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
