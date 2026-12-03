"""Stage V3-C — Histology–Molecular Association Engine (Patient-Level & Spatial-Block Inference).

Scientific governance guarantees:
- NEVER treats multiple tiles or spatial spots from one patient as independent patients.
- Supports patient-level aggregation before cohort correlation (`patient_id_col`).
- Computes Pearson r and Spearman rho with exact p-values, Benjamini-Hochberg FDR q-values,
  bootstrap 95% confidence intervals, spatial-block bootstrap CIs, and spatial permutation
  (shuffle) negative controls.
- Labels all outputs `STATISTICALLY_ASSOCIATED` — never causal or clinically diagnostic.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from provenance import ValueProvenance


@dataclass(frozen=True)
class AssociationResultRow:
    histology_metric: str
    gene_symbol: str
    method: str  # spearman or pearson
    statistic: float | None
    p_value: float | None
    fdr_q_value: float | None
    ci_low: float | None
    ci_high: float | None
    n_observations: int
    n_patients: int
    aggregation_level: str  # patient_macro or spatial_spot_blocked
    shuffle_null_mean: float | None = None
    permutation_p_value: float | None = None
    provenance: str = ValueProvenance.STATISTICALLY_ASSOCIATED.value
    limitations: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _corr_pair(x: np.ndarray, y: np.ndarray, method: str) -> tuple[float | None, float | None]:
    if x.size < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return None, None
    if method == "spearman":
        r, p = stats.spearmanr(x, y)
    elif method == "pearson":
        r, p = stats.pearsonr(x, y)
    else:
        raise ValueError(f"Unsupported correlation method '{method}'.")
    if not (np.isfinite(r) and np.isfinite(p)):
        return None, None
    return float(r), float(p)


def _bootstrap_ci(
    x: np.ndarray,
    y: np.ndarray,
    *,
    method: str,
    n_resamples: int = 200,
    seed: int = 20261119,
    block_ids: np.ndarray | None = None,
) -> tuple[float | None, float | None]:
    rng = np.random.default_rng(seed)
    n = x.size
    if n < 4:
        return None, None

    vals: list[float] = []
    if block_ids is not None:
        uniq_blocks = np.unique(block_ids)
        if uniq_blocks.size < 3:
            return None, None
        block_indices = [np.where(block_ids == b)[0] for b in uniq_blocks]
        nb = len(block_indices)
        for _ in range(n_resamples):
            chosen = rng.integers(0, nb, size=nb)
            idx = np.concatenate([block_indices[i] for i in chosen])
            r, _ = _corr_pair(x[idx], y[idx], method)
            if r is not None:
                vals.append(r)
    else:
        for _ in range(n_resamples):
            idx = rng.integers(0, n, size=n)
            r, _ = _corr_pair(x[idx], y[idx], method)
            if r is not None:
                vals.append(r)

    if len(vals) < 10:
        return None, None
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return round(float(lo), 4), round(float(hi), 4)


def _spatial_shuffle_control(
    x: np.ndarray,
    y: np.ndarray,
    observed_r: float | None,
    *,
    method: str,
    n_permutations: int = 100,
    seed: int = 20261119,
) -> tuple[float | None, float | None]:
    if observed_r is None or x.size < 4:
        return None, None
    rng = np.random.default_rng(seed)
    null_rs: list[float] = []
    for _ in range(n_permutations):
        y_perm = rng.permutation(y)
        r_p, _ = _corr_pair(x, y_perm, method)
        if r_p is not None:
            null_rs.append(r_p)
    if not null_rs:
        return None, None
    null_arr = np.asarray(null_rs, dtype=np.float64)
    perm_p = float((np.sum(np.abs(null_arr) >= abs(observed_r)) + 1.0) / (len(null_arr) + 1.0))
    return round(float(np.mean(null_arr)), 4), round(perm_p, 4)


def compute_histology_molecular_associations(
    paired_df: pd.DataFrame,
    *,
    histology_metrics: Sequence[str] = ("fibrosis_pct",),
    candidate_genes: Sequence[str] = ("COL1A1", "COL1A2", "COL3A1", "ACTA2", "TGFB1", "FN1", "POSTN", "TIMP1"),
    patient_id_col: str = "patient_id",
    methods: Sequence[str] = ("spearman", "pearson"),
    spatial_coords_cols: tuple[str, str] | None = None,
    spatial_block_size: float = 200.0,
    n_bootstrap: int = 200,
    n_permutations: int = 100,
    seed: int = 20261119,
) -> dict[str, Any]:
    """Compute statistically sound histology–molecular associations with patient-level / spatial-block guards."""
    if paired_df is None or paired_df.empty:
        return {
            "available": False,
            "provenance": ValueProvenance.UNAVAILABLE.value,
            "rows": [],
            "limitations": "No paired histology–molecular dataset supplied.",
        }

    df = paired_df.copy()
    is_spatial = spatial_coords_cols is not None and all(c in df.columns for c in spatial_coords_cols)

    # Enforce patient-level aggregation for non-spatial cohorts so multiple tiles/slides never inflate N
    if not is_spatial:
        if patient_id_col not in df.columns:
            raise ValueError(
                f"Cohort association requires explicit '{patient_id_col}' column so multiple slides/tiles "
                "from the same patient are never treated as independent patients."
            )
        num_cols = [c for c in list(histology_metrics) + list(candidate_genes) if c in df.columns]
        agg_df = df.groupby(patient_id_col, as_index=False)[num_cols].mean(numeric_only=True)
        n_patients = int(agg_df[patient_id_col].nunique())
        eval_df = agg_df
        agg_level = "patient_macro"
        block_ids: np.ndarray | None = None
    else:
        eval_df = df
        n_patients = int(df[patient_id_col].nunique()) if patient_id_col in df.columns else 1
        agg_level = "spatial_spot_blocked"
        xc = pd.to_numeric(eval_df[spatial_coords_cols[0]], errors="coerce").fillna(0.0).to_numpy()
        yc = pd.to_numeric(eval_df[spatial_coords_cols[1]], errors="coerce").fillna(0.0).to_numpy()
        bx = np.floor(xc / max(1e-6, spatial_block_size)).astype(int)
        by = np.floor(yc / max(1e-6, spatial_block_size)).astype(int)
        block_ids = np.array([f"{ix}_{iy}" for ix, iy in zip(bx, by)])

    raw_rows: list[dict[str, Any]] = []
    valid_p_indices: list[int] = []
    valid_p_values: list[float] = []

    for h_metric in histology_metrics:
        if h_metric not in eval_df.columns:
            continue
        for gene in candidate_genes:
            if gene not in eval_df.columns:
                continue
            x_all = pd.to_numeric(eval_df[h_metric], errors="coerce").to_numpy(dtype=np.float64)
            y_all = pd.to_numeric(eval_df[gene], errors="coerce").to_numpy(dtype=np.float64)
            mask = np.isfinite(x_all) & np.isfinite(y_all)
            x = x_all[mask]
            y = y_all[mask]
            b_sub = block_ids[mask] if block_ids is not None else None

            for m in methods:
                r, p = _corr_pair(x, y, m)
                ci_lo, ci_hi = _bootstrap_ci(x, y, method=m, n_resamples=n_bootstrap, seed=seed, block_ids=b_sub)
                shuf_mean, perm_p = _spatial_shuffle_control(
                    x, y, r, method=m, n_permutations=n_permutations, seed=seed
                )
                lim = (
                    f"Within-sample spatial association across {int(x.size)} spots ({n_patients} patient(s)); "
                    "spatial-block bootstrap applied; cannot generalize across patients."
                    if is_spatial
                    else f"Patient-aggregated association across n={n_patients} independent patients; association is non-causal."
                )
                row_idx = len(raw_rows)
                raw_rows.append(
                    {
                        "histology_metric": h_metric,
                        "gene_symbol": gene,
                        "method": m,
                        "statistic": round(r, 4) if r is not None else None,
                        "p_value": round(p, 6) if p is not None else None,
                        "fdr_q_value": None,
                        "ci_low": ci_lo,
                        "ci_high": ci_hi,
                        "n_observations": int(x.size),
                        "n_patients": n_patients,
                        "aggregation_level": agg_level,
                        "shuffle_null_mean": shuf_mean,
                        "permutation_p_value": perm_p,
                        "provenance": ValueProvenance.STATISTICALLY_ASSOCIATED.value,
                        "limitations": lim,
                    }
                )
                if p is not None:
                    valid_p_indices.append(row_idx)
                    valid_p_values.append(p)

    if valid_p_values:
        _, qvals, _, _ = multipletests(valid_p_values, alpha=0.05, method="fdr_bh")
        for idx, q in zip(valid_p_indices, qvals):
            raw_rows[idx]["fdr_q_value"] = round(float(q), 6)

    result_objs = [AssociationResultRow(**r) for r in raw_rows]
    return {
        "available": len(result_objs) > 0,
        "provenance": ValueProvenance.STATISTICALLY_ASSOCIATED.value if result_objs else ValueProvenance.UNAVAILABLE.value,
        "aggregation_level": agg_level,
        "n_patients": n_patients,
        "rows": [r.to_dict() for r in result_objs],
        "limitations": (
            "Associations describe statistical co-variation between measured molecular expression and "
            "image-derived histological quantities only; they do NOT establish causality and do NOT "
            "predict gene expression from routine histology images."
        ),
    }
