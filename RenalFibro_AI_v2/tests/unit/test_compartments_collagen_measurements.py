"""Unit tests for Modules B, C (architectures/losses/metrics), D (collagen), and E (denominators)."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from collagen_quantification.quantifier import quantify_collagen_staining
from fibrosis_segmentation.architectures import build_fibrosis_model, count_parameters
from fibrosis_segmentation.losses import get_loss_fn
from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics
from measurement.engine import compute_quantification_agreement, compute_quantitative_measurements
from provenance import ValueProvenance
from tissue_segmentation.compartments import (
    CompartmentAvailabilityStatus,
    segment_compartments,
)


def test_module_b_unavailability_gate_and_reference_compartments(synthetic_trichrome_rgb: np.ndarray) -> None:
    # Default call with no validated weights & no ref mask MUST return UNAVAILABLE (no guessing!)
    comp_unavail = segment_compartments(synthetic_trichrome_rgb)
    assert comp_unavail.status == CompartmentAvailabilityStatus.UNAVAILABLE
    assert comp_unavail.eligible_cortex_mask is None
    assert comp_unavail.eligible_interstitium_mask is None

    # With caller-supplied reference compartment labels (1=interstitial cortex, 3=glom, 4=tubules, 6=capsule)
    ref = np.zeros(synthetic_trichrome_rgb.shape[:2], dtype=np.int32)
    ref[32:480, 32:480] = 1
    ref[100:150, 100:150] = 3  # glomerulus excluded from interstitium
    ref[32:45, 32:480] = 6  # capsule excluded from both cortex and interstitium

    comp_ref = segment_compartments(synthetic_trichrome_rgb, reference_compartment_mask=ref)
    assert comp_ref.status == CompartmentAvailabilityStatus.REFERENCE_ANNOTATION_ONLY
    assert comp_ref.eligible_cortex_mask is not None
    assert comp_ref.eligible_interstitium_mask is not None
    assert not comp_ref.eligible_interstitium_mask[120, 120]  # Glomerulus excluded
    assert comp_ref.eligible_cortex_mask[120, 120]  # Glomerulus still inside cortex
    assert not comp_ref.eligible_cortex_mask[35, 200]  # Capsule excluded from both


def test_collagen_quantification_trichrome_sirius_and_he_refusal(
    synthetic_trichrome_rgb: np.ndarray,
    synthetic_sirius_red_rgb: np.ndarray,
) -> None:
    tri_res = quantify_collagen_staining(synthetic_trichrome_rgb, "massons_trichrome")
    assert tri_res.status == "COMPLETED"
    assert tri_res.stained_area_fraction_eligible_tissue is not None
    assert 0.05 < tri_res.stained_area_fraction_eligible_tissue < 0.60

    sr_res = quantify_collagen_staining(synthetic_sirius_red_rgb, "sirius_red")
    assert sr_res.status == "COMPLETED"
    assert sr_res.stained_area_fraction_eligible_tissue is not None
    assert 0.05 < sr_res.stained_area_fraction_eligible_tissue < 0.70

    he_refused = quantify_collagen_staining(synthetic_trichrome_rgb, "he", allow_exploratory_proxy=False)
    assert he_refused.status == "REFUSED_UNSUPPORTED_STAIN"
    assert he_refused.collagen_mask is None

    he_scratch = quantify_collagen_staining(synthetic_trichrome_rgb, "he", allow_exploratory_proxy=True)
    assert he_scratch.status == "EXPLORATORY_PROXY_ONLY"
    assert he_scratch.provenance == ValueProvenance.SCRATCH_UNCALIBRATED


def test_four_denominators_never_conflated_and_anisotropic_area() -> None:
    shape = (100, 100)
    eligible_tissue = np.zeros(shape, dtype=bool)
    eligible_tissue[:80, :100] = True  # 8000 px
    fib_mask = np.zeros(shape, dtype=bool)
    fib_mask[:20, :100] = True  # 2000 px inside tissue => 20% of whole_image, 25% of eligible_tissue
    col_mask = fib_mask.copy()

    # Case 1: Compartments unavailable -> cortical and interstitial MUST be None / UNAVAILABLE
    comp_unavail = segment_compartments(np.zeros((100, 100, 3), dtype=np.uint8))
    rep = compute_quantitative_measurements(
        shape,
        eligible_tissue_mask=eligible_tissue,
        compartments=comp_unavail,
        fibrosis_mask=fib_mask,
        collagen_mask=col_mask,
        mpp_x=2.0,
        mpp_y=4.0,
        calibration_verified=True,
    )
    assert rep.denominators["whole_image"].fibrosis_area_percent.value == pytest.approx(20.0)
    assert rep.denominators["eligible_tissue"].fibrosis_area_percent.value == pytest.approx(25.0)
    assert rep.denominators["whole_image"].denominator_area_mm2 == pytest.approx(10000 * 8.0 / 1e6)
    assert not rep.denominators["eligible_cortex"].available
    assert rep.denominators["eligible_cortex"].fibrosis_area_percent.provenance == ValueProvenance.UNAVAILABLE
    assert not rep.denominators["eligible_interstitium"].available

    stats = compute_quantification_agreement([10.0, 20.0, 30.0, 40.0], [11.0, 19.0, 29.0, 41.0])
    assert stats.mae_pp == pytest.approx(1.0)
    assert stats.lins_ccc is not None and stats.lins_ccc > 0.98


@pytest.mark.parametrize("arch", ["unet_baseline", "attention_unet", "unet_plus_plus", "deeplabv3_plus"])
def test_architectures_losses_and_segmentation_metrics(arch: str) -> None:
    model = build_fibrosis_model(arch)
    model.eval()
    total, _ = count_parameters(model)
    if arch == "unet_baseline":
        assert total == 7_760_097
    x = torch.rand((2, 3, 64, 64))
    y = (torch.rand((2, 1, 64, 64)) > 0.7).float()
    out = model(x)
    assert out.shape == (2, 1, 64, 64)

    for loss_name in ("bce_dice", "focal_dice", "tversky"):
        loss = get_loss_fn(loss_name)(out, y)
        assert torch.isfinite(loss)

    m_empty = compute_binary_segmentation_metrics(np.zeros((32, 32), dtype=bool), np.zeros((32, 32), dtype=bool))
    assert m_empty.dice == 1.0 and m_empty.hausdorff_95_px == 0.0

    pred = np.zeros((64, 64), dtype=bool)
    gt = np.zeros((64, 64), dtype=bool)
    pred[10:30, 10:30] = True
    gt[12:32, 12:32] = True
    m = compute_binary_segmentation_metrics(pred, gt)
    assert 0.5 < m.dice < 1.0 and m.boundary_f1_2px is not None and m.hausdorff_95_px is not None
