"""Regression tests verifying frozen baseline SHA-256 parity and zero mutation of legacy files."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from fibrosis_segmentation.baseline_loader import (
    load_ensemble_unets,
    load_verified_baseline_unet,
    predict_probability_map,
)
from provenance import sha256_file

BASE_CKPT = Path(r"D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt")
BASE_SHA = "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb"
PROTO_VALIDATE = Path(r"D:\patent\prototype\PROTO_VALIDATE.py")


def test_frozen_baseline_checksum_and_architecture_parity(synthetic_trichrome_rgb: np.ndarray) -> None:
    if not BASE_CKPT.is_file():
        import pytest

        pytest.skip("Legacy checkpoint_best.pt not found at expected read-only path.")

    assert sha256_file(BASE_CKPT) == BASE_SHA
    model, loaded_sha, thresh, _ = load_verified_baseline_unet()
    assert loaded_sha == BASE_SHA
    assert thresh == 0.5
    assert sum(p.numel() for p in model.parameters()) == 7_760_097

    ensemble = load_ensemble_unets()
    assert len(ensemble) == 3

    res = predict_probability_map(
        synthetic_trichrome_rgb,
        model=model,
        source_mpp_x=4.1,
        source_mpp_y=4.1,
        target_mpp=4.1,
    )
    assert res.probability_map_preview.shape == (512, 512)
    assert 0.0 <= float(res.probability_map_preview.min()) <= float(res.probability_map_preview.max()) <= 1.0
    assert PROTO_VALIDATE.is_file()
