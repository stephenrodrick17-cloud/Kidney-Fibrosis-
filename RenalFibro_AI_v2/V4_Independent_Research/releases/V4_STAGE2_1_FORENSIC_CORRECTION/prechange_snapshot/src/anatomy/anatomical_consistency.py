"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Anatomical consistency validation, multi-compartment conflict detection, and overlap reporting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(frozen=True)
class AnatomicalConsistencyReport:
    """Report detailing pairwise overlap, contradictory predictions, and unclassified regions."""

    is_consistent: bool
    overlap_matrix: dict[str, dict[str, int]]  # Pairwise overlap pixel counts
    overlap_fractions: dict[str, float]        # Overlap relative to smaller compartment
    contradictions_detected: list[str] = field(default_factory=list)
    unclassified_tissue_pixels: int = 0
    unclassified_tissue_fraction: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_consistent": self.is_consistent,
            "overlap_matrix": self.overlap_matrix,
            "overlap_fractions": self.overlap_fractions,
            "contradictions_detected": self.contradictions_detected,
            "unclassified_tissue_pixels": self.unclassified_tissue_pixels,
            "unclassified_tissue_fraction": self.unclassified_tissue_fraction,
            "recommendations": self.recommendations,
            "safeguard_note": "Conflicting predictions are preserved; pixels are never silently deleted.",
        }


def check_anatomical_consistency(
    compartment_masks: dict[str, np.ndarray],
    *,
    tissue_mask: np.ndarray | None = None,
    overlap_tolerance_fraction: float = 0.02,
) -> AnatomicalConsistencyReport:
    """Evaluate biological and geometric plausibility across all segmented compartment masks.
    
    Pairs evaluated:
      - Glomerulus vs. Vessel: Glomerular tufts and interlobular vessels should not overlap (except vascular pole).
      - Glomerulus vs. Tubule: Glomeruli and tubular epithelium are mutually exclusive.
      - Tubule vs. Vessel: Tubules and vessels are distinct functional units.
      - Interstitium vs. (Glomeruli ∪ Tubules ∪ Vessels): Candidate interstitium must not overlap excluded structures.
    """
    names = list(compartment_masks.keys())
    overlap_matrix: dict[str, dict[str, int]] = {n: {} for n in names}
    overlap_fractions: dict[str, float] = {}
    contradictions: list[str] = []
    recommendations: list[str] = []

    # Verify all provided masks share identical 2D shape
    first_shape = next(iter(compartment_masks.values())).shape if compartment_masks else (0, 0)
    for name, mask in compartment_masks.items():
        if mask.shape != first_shape:
            contradictions.append(f"Dimension mismatch: {name} shape {mask.shape} != {first_shape}")

    # Compute pairwise overlaps
    for i, name1 in enumerate(names):
        mask1 = compartment_masks[name1].astype(bool)
        px1 = int(mask1.sum())
        for j, name2 in enumerate(names):
            if i >= j:
                continue
            mask2 = compartment_masks[name2].astype(bool)
            px2 = int(mask2.sum())

            overlap_px = int((mask1 & mask2).sum())
            overlap_matrix[name1][name2] = overlap_px
            overlap_matrix[name2][name1] = overlap_px

            pair_key = f"{name1}_vs_{name2}"
            min_px = min(px1, px2) if min(px1, px2) > 0 else 1
            overlap_frac = float(overlap_px) / float(min_px)
            overlap_fractions[pair_key] = overlap_frac

            # Conflict evaluation rules
            if overlap_px > 0:
                if ("glomerulus" in name1 and "tubule" in name2) or ("tubule" in name1 and "glomerulus" in name2):
                    if overlap_frac > overlap_tolerance_fraction:
                        contradictions.append(
                            f"Anatomical contradiction: Glomerulus and Tubule overlap by {overlap_px:,} px "
                            f"({overlap_frac*100:.1f}% of smaller structure > {overlap_tolerance_fraction*100:.1f}% threshold)."
                        )
                        recommendations.append("Examine glomerular boundary dilation; tubules should not infiltrate tuft.")

                elif ("glomerulus" in name1 and "vessel" in name2) or ("vessel" in name1 and "glomerulus" in name2):
                    if overlap_frac > 0.05:  # slight vascular pole overlap may occur
                        contradictions.append(
                            f"Suspicious overlap: Glomerulus and Vessel overlap by {overlap_px:,} px ({overlap_frac*100:.1f}%)."
                        )

                elif "candidate_interstitium" in (name1, name2):
                    other = name2 if "candidate_interstitium" == name1 else name1
                    if other in ("glomerulus", "tubule", "vessel", "artefact"):
                        contradictions.append(
                            f"Exclusion leak: Candidate interstitium overlaps excluded {other} by {overlap_px:,} px."
                        )
                        recommendations.append(f"Ensure subtraction logic completely excludes {other} mask.")

    # Check unclassified tissue
    unclass_px = 0
    unclass_frac = 0.0
    if tissue_mask is not None and tissue_mask.shape == first_shape:
        t_px = int(tissue_mask.astype(bool).sum())
        all_assigned = np.zeros(first_shape, dtype=bool)
        for m in compartment_masks.values():
            all_assigned |= m.astype(bool)
        unclass_px = int((tissue_mask.astype(bool) & (~all_assigned)).sum())
        unclass_frac = float(unclass_px) / float(max(t_px, 1))

    is_consistent = len(contradictions) == 0

    return AnatomicalConsistencyReport(
        is_consistent=is_consistent,
        overlap_matrix=overlap_matrix,
        overlap_fractions=overlap_fractions,
        contradictions_detected=contradictions,
        unclassified_tissue_pixels=unclass_px,
        unclassified_tissue_fraction=unclass_frac,
        recommendations=recommendations,
    )
