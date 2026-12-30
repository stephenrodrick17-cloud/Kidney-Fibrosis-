"""Preflight: verify import chain, frozen model load (no retraining), and one end-to-end sample."""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

V2 = Path(r"D:\patent\RenalFibro_AI_v2")
SRC = V2 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def check(label, fn):
    try:
        fn()
        print(f"[OK]   {label}")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {label}: {type(exc).__name__}: {exc}")
        traceback.print_exc(limit=2)
        return False


print("python:", sys.version.split()[0])
check("import torch/cv2/numpy/PIL", lambda: __import__("torch") and __import__("cv2") and __import__("numpy"))
check("import openslide", lambda: __import__("openslide"))
check("import tifffile", lambda: __import__("tifffile"))
check("import scipy", lambda: __import__("scipy"))
check("import matplotlib", lambda: __import__("matplotlib"))

import numpy as np  # noqa: E402

MPP_OK = check("import ingestion.loader", lambda: __import__("ingestion.loader", fromlist=["ingest_image"]))
check("import quality_control.qc_engine", lambda: __import__("quality_control.qc_engine", fromlist=["evaluate_quality_control"]))
check("import fibrosis_segmentation.baseline_loader", lambda: __import__("fibrosis_segmentation.baseline_loader", fromlist=["load_verified_baseline_unet"]))
check("import collagen_quantification.quantifier", lambda: __import__("collagen_quantification.quantifier", fromlist=["quantify_collagen_staining"]))
check("import uncertainty.reliability", lambda: __import__("uncertainty.reliability", fromlist=["assess_prediction_reliability"]))
check("import renalguard.policy", lambda: __import__("renalguard.policy", fromlist=["decide_measurement"]))
check("import renalguard.adapter", lambda: __import__("renalguard.adapter", fromlist=["build_measurement_evidence"]))
check("import measurement.engine", lambda: __import__("measurement.engine", fromlist=["DenominatorMeasurement"]))
check("import fibrosis_segmentation.metrics", lambda: __import__("fibrosis_segmentation.metrics", fromlist=["compute_binary_segmentation_metrics"]))
check("import preprocessing.stain_deconv", lambda: __import__("preprocessing.stain_deconv", fromlist=["compute_tissue_and_artefact_masks"]))

# Frozen model load (read-only, SHA verified)
try:
    from fibrosis_segmentation.baseline_loader import load_verified_baseline_unet
    model, sha, thr, path = load_verified_baseline_unet(device="cpu")
    print(f"[OK]   frozen model load: {path.name} sha={sha[:12]}... thr={thr} params={sum(p.numel() for p in model.parameters())}")
except Exception as exc:  # noqa: BLE001
    print(f"[FAIL] frozen model load: {exc}")

# One end-to-end sample
try:
    import cv2
    from PIL import Image
    from fibrosis_segmentation.baseline_loader import predict_probability_map
    from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics
    from preprocessing.stain_deconv import compute_tissue_and_artefact_masks
    from collagen_quantification.quantifier import quantify_collagen_staining

    img_p = Path(r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\IMAGES\1004762.png")
    msk_p = Path(r"D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\1004762.tif")
    rgb = np.asarray(Image.open(img_p).convert("RGB"), dtype=np.uint8)
    gt_raw = cv2.imread(str(msk_p), cv2.IMREAD_UNCHANGED)
    print(f"     image {rgb.shape} dtype={rgb.dtype}; gt raw shape={None if gt_raw is None else gt_raw.shape} dtype={None if gt_raw is None else gt_raw.dtype}")
    masks = compute_tissue_and_artefact_masks(rgb)
    print(f"     mask keys: {list(masks.keys())}")
    el = masks["tissue_eligible_mask"]
    inf = predict_probability_map(rgb, model=model, device="cpu", threshold=0.5)
    gt = (gt_raw > 0) if gt_raw is not None else None
    if gt is not None and gt.shape != rgb.shape[:2]:
        gt = cv2.resize(gt.astype(np.uint8), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    m = compute_binary_segmentation_metrics(inf.binary_mask_preview, gt)
    col = quantify_collagen_staining(rgb, "massons_trichrome", eligible_tissue_mask=el, allow_exploratory_proxy=True)
    print(f"     U-Net vs GT dice={m.dice:.4f} iou={m.iou:.4f}; GT fib frac={m.gt_positive_fraction:.4f}")
    print(f"     collagen status={col.status} method={col.method} frac={col.stained_area_fraction_eligible_tissue}")
    print("[OK]   end-to-end sample")
except Exception as exc:  # noqa: BLE001
    print(f"[FAIL] end-to-end sample: {exc}")
    traceback.print_exc()
