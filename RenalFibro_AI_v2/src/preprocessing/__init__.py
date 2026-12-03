"""Preprocessing utilities: Ruifrok-Johnston stain deconvolution, optional normalization, and tiling."""

from preprocessing.stain_deconv import (
    StainDeconvolutionResult,
    compute_tissue_and_artefact_masks,
    deconvolve_stain_od,
    normalize_reinhard,
)
from preprocessing.tiling import (
    TileSpec,
    compute_rescaled_effective_mpp,
    generate_tile_grid,
    rescale_to_target_mpp,
    stitch_tile_probabilities,
    verify_no_double_rescaling,
)

__all__ = [
    "StainDeconvolutionResult",
    "TileSpec",
    "compute_rescaled_effective_mpp",
    "compute_tissue_and_artefact_masks",
    "deconvolve_stain_od",
    "generate_tile_grid",
    "normalize_reinhard",
    "rescale_to_target_mpp",
    "stitch_tile_probabilities",
    "verify_no_double_rescaling",
]
