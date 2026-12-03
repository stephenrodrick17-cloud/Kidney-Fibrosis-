"""Molecular bioinformatics & histology–molecular association package (RenalFibro-AI v3)."""

from molecular_integration.association import AssociationResultRow, compute_histology_molecular_associations
from molecular_integration.ingestion import (
    ExpressionScale,
    MolecularDataset,
    load_anndata_h5ad,
    load_bulk_expression_table,
    load_visium_h5,
    load_visium_mtx_dir,
)
from molecular_integration.matcher import (
    CANDIDATE_FIBROSIS_GENES,
    MolecularGeneCorrelation,
    MolecularIntegrationResult,
    analyze_matched_molecular_data,
)
from molecular_integration.multimodal_disabled import (
    MULTIMODAL_PREDICTION_ENABLED,
    MultimodalPredictionDisabledError,
    get_multimodal_prediction_status,
    predict_genes_from_histology,
)
from molecular_integration.preprocessing import (
    MolecularQCReport,
    extract_candidate_panel_profile,
    load_candidate_gene_panel,
    map_gene_identifiers,
    normalize_expression,
    run_batch_diagnostics,
    run_differential_expression,
    run_molecular_qc,
)
from molecular_integration.spatial import (
    SPATIAL_MULTICELLULAR_DISCLAIMER,
    map_spots_to_anatomical_regions,
    summarize_regional_expression,
)

__all__ = [
    "AssociationResultRow",
    "CANDIDATE_FIBROSIS_GENES",
    "ExpressionScale",
    "MULTIMODAL_PREDICTION_ENABLED",
    "MolecularDataset",
    "MolecularGeneCorrelation",
    "MolecularIntegrationResult",
    "MolecularQCReport",
    "MultimodalPredictionDisabledError",
    "SPATIAL_MULTICELLULAR_DISCLAIMER",
    "analyze_matched_molecular_data",
    "compute_histology_molecular_associations",
    "extract_candidate_panel_profile",
    "get_multimodal_prediction_status",
    "load_anndata_h5ad",
    "load_bulk_expression_table",
    "load_candidate_gene_panel",
    "load_visium_h5",
    "load_visium_mtx_dir",
    "map_gene_identifiers",
    "map_spots_to_anatomical_regions",
    "normalize_expression",
    "predict_genes_from_histology",
    "run_batch_diagnostics",
    "run_differential_expression",
    "run_molecular_qc",
    "summarize_regional_expression",
]
