"""Stage V3-C — Spatial Transcriptomics Coordinate Mapping & Regional Summarization.

Scientific constraints enforced:
- Preserves spot-level and sample-level identifiers.
- Maps spots to anatomical compartments ONLY when verified compartment masks are supplied;
  otherwise labels anatomical_region='UNAVAILABLE'.
- Explicitly documents that spatial transcriptomics spots (e.g., 55 um 10x Visium spots)
  capture multi-cellular mixtures and MUST NOT be interpreted as single-cell expression.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import pandas as pd

from molecular_integration.ingestion import MolecularDataset
from provenance import ValueProvenance
from tissue_segmentation.compartments import COMPARTMENT_CLASSES

SPATIAL_MULTICELLULAR_DISCLAIMER = (
    "Spatial transcriptomics spots represent multi-cellular capture areas (not single cells) "
    "and exhibit spatial autocorrelation; spot-level summaries must not be interpreted as "
    "independent patient replicates or single-cell expression profiles."
)


def map_spots_to_anatomical_regions(
    dataset: MolecularDataset,
    *,
    compartment_class_map: np.ndarray | None = None,
    coord_scale_x: float = 1.0,
    coord_scale_y: float = 1.0,
    class_names: dict[int, str] | None = None,
) -> pd.DataFrame:
    """Attach spot-level tissue status and optional anatomical region labels to spatial spots."""
    if dataset.spatial_coords is None or dataset.spatial_coords.empty:
        raise ValueError("Dataset does not contain spatial coordinates.")

    spots = dataset.spatial_coords.copy()
    names = class_names or COMPARTMENT_CLASSES
    regions: list[str] = []

    if compartment_class_map is None:
        regions = ["UNAVAILABLE"] * len(spots)
    else:
        h, w = compartment_class_map.shape[:2]
        for _, row in spots.iterrows():
            px = int(round(float(row["x_coord"]) * coord_scale_x))
            py = int(round(float(row["y_coord"]) * coord_scale_y))
            if 0 <= py < h and 0 <= px < w:
                cid = int(compartment_class_map[py, px])
                regions.append(names.get(cid, f"class_{cid}"))
            else:
                regions.append("OUT_OF_BOUNDS")

    spots["anatomical_region"] = regions
    spots["region_provenance"] = (
        ValueProvenance.REFERENCE_ANNOTATION.value
        if compartment_class_map is not None
        else ValueProvenance.UNAVAILABLE.value
    )
    return spots


def summarize_regional_expression(
    dataset: MolecularDataset,
    *,
    annotated_spots: pd.DataFrame | None = None,
    candidate_genes: Sequence[str] = ("COL1A1", "COL1A2", "COL3A1", "ACTA2", "TGFB1", "FN1", "POSTN", "TIMP1"),
) -> dict[str, Any]:
    """Compute regional spatial gene-expression summaries preserving spot-level spatial caveats."""
    if dataset.spatial_coords is None or dataset.spatial_coords.empty:
        return {
            "available": False,
            "provenance": ValueProvenance.UNAVAILABLE.value,
            "disclaimer": SPATIAL_MULTICELLULAR_DISCLAIMER,
            "regions": {},
            "notes": "No spatial coordinates present in molecular dataset.",
        }

    spots = annotated_spots.copy() if annotated_spots is not None else map_spots_to_anatomical_regions(dataset)
    in_tissue = spots[spots["in_tissue"].astype(int) == 1].copy()
    matched_barcodes = [bc for bc in in_tissue["barcode"].astype(str) if bc in dataset.expression_df.index]
    if not matched_barcodes:
        return {
            "available": False,
            "provenance": ValueProvenance.UNAVAILABLE.value,
            "disclaimer": SPATIAL_MULTICELLULAR_DISCLAIMER,
            "regions": {},
            "notes": "No in-tissue spatial barcodes matched expression matrix index.",
        }

    in_tissue = in_tissue[in_tissue["barcode"].astype(str).isin(matched_barcodes)].copy()
    genes_present = [g.upper() for g in candidate_genes if g.upper() in dataset.expression_df.columns]

    region_summaries: dict[str, Any] = {}
    for reg, grp in in_tissue.groupby("anatomical_region"):
        bcs = grp["barcode"].astype(str).tolist()
        sub = dataset.expression_df.loc[bcs, genes_present] if genes_present else pd.DataFrame(index=bcs)
        gene_stats: dict[str, dict[str, float]] = {}
        for g in genes_present:
            vals = sub[g].dropna().to_numpy(dtype=np.float64)
            gene_stats[g] = {
                "mean": round(float(np.mean(vals)), 6) if vals.size else 0.0,
                "median": round(float(np.median(vals)), 6) if vals.size else 0.0,
                "detection_rate": round(float((vals > 0).mean()), 4) if vals.size else 0.0,
            }
        region_summaries[str(reg)] = {
            "n_spots": len(bcs),
            "genes": gene_stats,
        }

    return {
        "available": True,
        "provenance": ValueProvenance.MEASURED.value,
        "n_total_spots": int(len(spots)),
        "n_in_tissue_spots": int(len(in_tissue)),
        "scale": dataset.scale.value,
        "normalization_method": dataset.normalization_method,
        "disclaimer": SPATIAL_MULTICELLULAR_DISCLAIMER,
        "regions": region_summaries,
    }
