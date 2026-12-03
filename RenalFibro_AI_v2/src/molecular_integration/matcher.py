"""Module I — Experimental Matched Molecular / Spatial Transcriptomics Companion.

Design invariant:
- Never predicts gene expression from H&E/Trichrome histology alone.
- Only analyzes genuine matched molecular measurements (spot-level Visium CSV or bulk RNA
  paired cohorts) and always labels outputs `EXPERIMENTAL` (not clinically validated).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

from provenance import ValueProvenance

CANDIDATE_FIBROSIS_GENES: tuple[str, ...] = (
    "COL1A1",
    "COL1A2",
    "COL3A1",
    "ACTA2",
    "TGFB1",
    "FN1",
    "POSTN",
    "TIMP1",
)


@dataclass(frozen=True)
class MolecularGeneCorrelation:
    gene: str
    n_observations: int
    detection_rate: float
    mean_expression: float
    spearman_rho_vs_fibrosis: float | None
    pearson_r_vs_fibrosis: float | None
    provenance: ValueProvenance = ValueProvenance.EXPERIMENTAL

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["provenance"] = self.provenance.value
        return payload


@dataclass(frozen=True)
class MolecularIntegrationResult:
    status: str  # COMPLETED_EXPERIMENTAL, REFUSED_NO_MATCHED_DATA, REFUSED_UNPAIRED_SAMPLE
    provenance: ValueProvenance
    sample_id_image: str
    sample_id_molecular: str | None
    n_spots_or_samples: int
    correlations: tuple[MolecularGeneCorrelation, ...]
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "provenance": self.provenance.value,
            "sample_id_image": self.sample_id_image,
            "sample_id_molecular": self.sample_id_molecular,
            "n_spots_or_samples": self.n_spots_or_samples,
            "correlations": [c.to_dict() for c in self.correlations],
            "disclaimer": self.disclaimer,
        }


def _spearman_simple(x: np.ndarray, y: np.ndarray) -> float | None:
    if x.size < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return None
    rx = pd.Series(x).rank(method="average").to_numpy(dtype=np.float64)
    ry = pd.Series(y).rank(method="average").to_numpy(dtype=np.float64)
    return float(np.corrcoef(rx, ry)[0, 1])


def analyze_matched_molecular_data(
    *,
    image_sample_id: str,
    molecular_df: pd.DataFrame | None = None,
    molecular_sample_id: str | None = None,
    fibrosis_score_column: str = "spot_fibrosis_pct",
    candidate_genes: tuple[str, ...] = CANDIDATE_FIBROSIS_GENES,
) -> MolecularIntegrationResult:
    """Analyze paired spot/sample gene expression vs image-derived fibrosis percentages."""
    disclaimer = (
        "EXPERIMENTAL RESEARCH COMPANION ONLY: Requires genuine paired molecular assays. "
        "Does not predict genes from histology alone and is NOT clinically validated."
    )
    if molecular_df is None or molecular_df.empty:
        return MolecularIntegrationResult(
            status="REFUSED_NO_MATCHED_DATA",
            provenance=ValueProvenance.UNAVAILABLE,
            sample_id_image=image_sample_id,
            sample_id_molecular=None,
            n_spots_or_samples=0,
            correlations=(),
            disclaimer=disclaimer,
        )

    if molecular_sample_id is not None and image_sample_id and molecular_sample_id != image_sample_id:
        return MolecularIntegrationResult(
            status="REFUSED_UNPAIRED_SAMPLE",
            provenance=ValueProvenance.UNAVAILABLE,
            sample_id_image=image_sample_id,
            sample_id_molecular=molecular_sample_id,
            n_spots_or_samples=0,
            correlations=(),
            disclaimer=f"Sample ID mismatch: image='{image_sample_id}' vs molecular='{molecular_sample_id}'. " + disclaimer,
        )

    if fibrosis_score_column not in molecular_df.columns:
        raise ValueError(
            f"Matched molecular dataframe must include '{fibrosis_score_column}' column for spatial pairing."
        )

    fib_vals = molecular_df[fibrosis_score_column].to_numpy(dtype=np.float64)
    valid_mask = np.isfinite(fib_vals)
    results: list[MolecularGeneCorrelation] = []

    for gene in candidate_genes:
        if gene not in molecular_df.columns:
            continue
        g_vals = molecular_df[gene].to_numpy(dtype=np.float64)
        mask = valid_mask & np.isfinite(g_vals)
        if mask.sum() == 0:
            continue
        x = fib_vals[mask]
        y = g_vals[mask]
        det_rate = float((y > 0).mean())
        mean_exp = float(y.mean())
        pearson = float(np.corrcoef(x, y)[0, 1]) if (x.size >= 3 and np.std(x) > 1e-12 and np.std(y) > 1e-12) else None
        spearman = _spearman_simple(x, y)
        results.append(
            MolecularGeneCorrelation(
                gene=gene,
                n_observations=int(mask.sum()),
                detection_rate=det_rate,
                mean_expression=mean_exp,
                spearman_rho_vs_fibrosis=spearman,
                pearson_r_vs_fibrosis=pearson,
                provenance=ValueProvenance.EXPERIMENTAL,
            )
        )

    return MolecularIntegrationResult(
        status="COMPLETED_EXPERIMENTAL",
        provenance=ValueProvenance.EXPERIMENTAL,
        sample_id_image=image_sample_id,
        sample_id_molecular=molecular_sample_id or image_sample_id,
        n_spots_or_samples=int(valid_mask.sum()),
        correlations=tuple(results),
        disclaimer=disclaimer,
    )
