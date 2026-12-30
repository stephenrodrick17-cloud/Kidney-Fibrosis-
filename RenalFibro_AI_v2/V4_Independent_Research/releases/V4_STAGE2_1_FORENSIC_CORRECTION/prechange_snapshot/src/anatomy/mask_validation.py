"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Validation of mask geometry, probability values, spatial dimensions, and data structures.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(frozen=True)
class MaskValidationDiagnostic:
    """Structured diagnostic report separating software bugs, geometry issues, and anatomical warnings."""

    is_valid: bool
    structural_errors: list[str] = field(default_factory=list)
    geometric_inconsistencies: list[str] = field(default_factory=list)
    anatomical_warnings: list[str] = field(default_factory=list)
    unclassified_pixel_count: int = 0
    unclassified_fraction: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)

    def has_errors(self) -> bool:
        return len(self.structural_errors) > 0 or len(self.geometric_inconsistencies) > 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "structural_errors": self.structural_errors,
            "geometric_inconsistencies": self.geometric_inconsistencies,
            "anatomical_warnings": self.anatomical_warnings,
            "unclassified_pixel_count": self.unclassified_pixel_count,
            "unclassified_fraction": self.unclassified_fraction,
            "details": self.details,
            "disclaimer": "Geometric validity does not establish biological correctness.",
        }


def validate_mask_array(
    mask: np.ndarray,
    expected_shape: tuple[int, int],
    *,
    name: str = "mask",
    allow_empty: bool = True,
) -> list[str]:
    """Validate a binary mask array against shape, type, and value constraints."""
    errors: list[str] = []
    if not isinstance(mask, np.ndarray):
        errors.append(f"Structural error: {name} is not a numpy array (got {type(mask)}).")
        return errors

    if mask.shape != expected_shape:
        errors.append(f"Geometric inconsistency: {name} shape {mask.shape} != expected {expected_shape}.")

    if mask.dtype != np.bool_ and mask.dtype != np.uint8:
        errors.append(f"Structural error: {name} has invalid dtype {mask.dtype} (expected bool or uint8).")

    if np.any(np.isnan(mask)):
        errors.append(f"Structural error: {name} contains unexpected NaN values.")

    if not allow_empty and not np.any(mask):
        errors.append(f"Anatomical warning: {name} is completely empty (zero positive pixels).")

    return errors


def validate_probability_map(
    prob: np.ndarray,
    expected_shape: tuple[int, int],
    *,
    name: str = "probability_map",
) -> list[str]:
    """Validate a probability map against shape, finite values, and [0.0, 1.0] range."""
    errors: list[str] = []
    if not isinstance(prob, np.ndarray):
        errors.append(f"Structural error: {name} is not a numpy array (got {type(prob)}).")
        return errors

    if prob.shape != expected_shape:
        errors.append(f"Geometric inconsistency: {name} shape {prob.shape} != expected {expected_shape}.")

    if not np.issubdtype(prob.dtype, np.floating):
        errors.append(f"Structural error: {name} has non-floating dtype {prob.dtype}.")

    if np.any(np.isnan(prob)):
        errors.append(f"Structural error: {name} contains NaN values.")

    if np.any(np.isinf(prob)):
        errors.append(f"Structural error: {name} contains infinite values.")

    finite_mask = ~np.isnan(prob)
    if np.any(finite_mask):
        min_val, max_val = float(np.nanmin(prob)), float(np.nanmax(prob))
        if min_val < -1e-6 or max_val > 1.0 + 1e-6:
            errors.append(f"Structural error: {name} values out of bounds [{min_val:.4f}, {max_val:.4f}] (must be in [0.0, 1.0]).")

    return errors


def perform_full_mask_validation(
    *,
    image_shape_hw: tuple[int, int],
    tissue_mask: np.ndarray | None,
    glomerulus_mask: np.ndarray | None = None,
    tubule_mask: np.ndarray | None = None,
    vessel_mask: np.ndarray | None = None,
    candidate_interstitium_mask: np.ndarray | None = None,
    artefact_mask: np.ndarray | None = None,
    unknown_mask: np.ndarray | None = None,
) -> MaskValidationDiagnostic:
    """Execute comprehensive multi-mask diagnostic check across all anatomical layers."""
    structural_errors: list[str] = []
    geometric_inconsistencies: list[str] = []
    anatomical_warnings: list[str] = []
    details: dict[str, Any] = {}

    h, w = image_shape_hw
    total_px = h * w

    masks_to_check = {
        "tissue_mask": tissue_mask,
        "glomerulus_mask": glomerulus_mask,
        "tubule_mask": tubule_mask,
        "vessel_mask": vessel_mask,
        "candidate_interstitium_mask": candidate_interstitium_mask,
        "artefact_mask": artefact_mask,
        "unknown_mask": unknown_mask,
    }

    # 1. Individual mask structural checks
    for name, m in masks_to_check.items():
        if m is not None:
            errs = validate_mask_array(m, image_shape_hw, name=name)
            for e in errs:
                if e.startswith("Structural error:"):
                    structural_errors.append(e)
                elif e.startswith("Geometric inconsistency:"):
                    geometric_inconsistencies.append(e)
                else:
                    anatomical_warnings.append(e)
            details[f"{name}_positive_pixels"] = int(m.astype(bool).sum())

    # 2. Tissue coverage check
    if tissue_mask is not None and tissue_mask.shape == image_shape_hw:
        t_px = int(tissue_mask.astype(bool).sum())
        t_frac = float(t_px) / float(total_px)
        if t_frac < 0.20:
            anatomical_warnings.append(f"Low tissue coverage ({t_frac*100:.1f}% < 20.0%).")

        # 3. Sum of compartments vs tissue foreground
        comp_sum = np.zeros(image_shape_hw, dtype=np.int32)
        for name in ["glomerulus_mask", "tubule_mask", "vessel_mask", "candidate_interstitium_mask"]:
            if masks_to_check[name] is not None and masks_to_check[name].shape == image_shape_hw:
                comp_sum += masks_to_check[name].astype(np.int32)

        # Pixels with multi-label overlap (>1 compartment positive)
        multi_label_px = int((comp_sum > 1).sum())
        if multi_label_px > 0:
            multi_label_frac = float(multi_label_px) / float(max(t_px, 1))
            details["compartment_overlap_pixels"] = multi_label_px
            details["compartment_overlap_fraction"] = multi_label_frac
            if multi_label_frac > 0.05:
                anatomical_warnings.append(
                    f"Excessive inter-compartment overlap: {multi_label_px:,} px ({multi_label_frac*100:.1f}% of tissue)."
                )

        # Unclassified tissue check (tissue pixels with zero compartment assignment)
        unclassified_px = int((tissue_mask.astype(bool) & (comp_sum == 0)).sum())
        unclassified_frac = float(unclassified_px) / float(max(t_px, 1))
        details["unclassified_tissue_pixels"] = unclassified_px
        details["unclassified_tissue_fraction"] = unclassified_frac
        if unclassified_frac > 0.50:
            anatomical_warnings.append(
                f"High unclassified tissue fraction: {unclassified_px:,} px ({unclassified_frac*100:.1f}% of tissue)."
            )
    else:
        unclassified_px = 0
        unclassified_frac = 0.0

    is_valid = len(structural_errors) == 0 and len(geometric_inconsistencies) == 0

    return MaskValidationDiagnostic(
        is_valid=is_valid,
        structural_errors=structural_errors,
        geometric_inconsistencies=geometric_inconsistencies,
        anatomical_warnings=anatomical_warnings,
        unclassified_pixel_count=unclassified_px,
        unclassified_fraction=unclassified_frac,
        details=details,
    )
