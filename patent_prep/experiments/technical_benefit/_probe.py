"""Probe dataset shape, GT mask format, and ingest/MPP behaviour. Read-only."""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

V2 = Path(r"D:\patent\RenalFibro_AI_v2")
SRC = V2 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

IMAGES = Path(r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES")
MASKS = Path(r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS")

names = sorted(p.name for p in IMAGES.glob("*.png"))
print("n_images:", len(names))
for nm in names[:5]:
    img = np.asarray(Image.open(IMAGES / nm).convert("RGB"), dtype=np.uint8)
    gt = cv2.imread(str(MASKS / (Path(nm).stem + ".tif")), cv2.IMREAD_UNCHANGED)
    print(f"{nm}: img {img.shape} {img.dtype}; gt shape={None if gt is None else gt.shape} dtype={None if gt is None else gt.dtype} uniq={np.unique(gt)[:10] if gt is not None else None}")

# Family grouping
fams = [n.split("_")[0] for n in names]
from collections import Counter
print("n_families:", len(set(fams)))
print("family sizes:", Counter(fams))

# Ingest one image and inspect calibration
from ingestion.loader import SampleMetadata, ingest_image

ing = ingest_image(IMAGES / names[0], SampleMetadata(stain_type="massons_trichrome", specimen_id=names[0]))
print("ingest: is_wsi", ing.is_wsi, "rgb_preview", None if ing.rgb_preview is None else ing.rgb_preview.shape)
print("ingest: mpp", ing.mpp_x, ing.mpp_y, "source", ing.mpp_source, "native", ing.native_mpp_x, ing.native_mpp_y)
print("ingest: sha", ing.input_sha256[:12], "fmt", ing.image_format, "mode", ing.original_mode)

from quality_control.qc_engine import evaluate_quality_control

qc = evaluate_quality_control(ing, SampleMetadata(stain_type="massons_trichrome", specimen_id=names[0]))
print("qc: score", qc.image_quality_score, "stain", qc.stain_compatibility_status, "cal", qc.calibration_status,
      "tissue", qc.tissue_suitability, round(qc.tissue_fraction, 3), "ood", qc.rgb_ood_status, "elig", qc.processing_eligibility.value)
print("qc: refusals", qc.refusal_reasons)
print("qc: warnings", qc.artefact_warnings)
print("qc: ood_z", qc.rgb_ood_z_scores)
