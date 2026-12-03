"""Stage V3-C — Molecular Preprocessing, Gene Mapping, QC, Normalization, Batch Checks & BH-FDR DE."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import yaml
from scipy import stats
from statsmodels.stats.multitest import multipletests

from molecular_integration.ingestion import ExpressionScale, MolecularDataset
from provenance import ValueProvenance

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@dataclass(frozen=True)
class MolecularQCReport:
    qc_status: str  # PASS, WARN, FAIL
    n_observations: int
    n_genes: int
    missing_value_fraction: float
    zero_expression_genes: int
    low_library_observations: int
    median_library_size: float
    scale: str
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_candidate_gene_panel(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load configurable candidate fibrosis gene panel from YAML."""
    p = Path(config_path) if config_path is not None else (CONFIG_DIR / "molecular_panel.yaml")
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    return data


def _default_ensembl_to_hgnc(panel_cfg: dict[str, Any] | None = None) -> dict[str, str]:
    cfg = panel_cfg or load_candidate_gene_panel()
    return {str(g["ensembl_id"]).upper(): str(g["symbol"]).upper() for g in cfg.get("genes", [])}


def map_gene_identifiers(
    dataset: MolecularDataset,
    *,
    ensembl_to_hgnc_map: Mapping[str, str] | None = None,
) -> tuple[MolecularDataset, dict[str, Any]]:
    """Validate gene identifiers, strip Ensembl version suffixes, map Ensembl -> HGNC, and deduplicate."""
    mapping = _default_ensembl_to_hgnc()
    if ensembl_to_hgnc_map:
        for k, v in ensembl_to_hgnc_map.items():
            mapping[str(k).split(".")[0].strip().upper()] = str(v).strip().upper()

    raw_cols = [str(c).strip() for c in dataset.expression_df.columns]
    mapped_cols: list[str] = []
    n_ensembl_mapped = 0
    n_unmapped_ensembl = 0
    for c in raw_cols:
        base = c.split(".")[0].upper()
        if base.startswith("ENSG"):
            if base in mapping:
                mapped_cols.append(mapping[base])
                n_ensembl_mapped += 1
            else:
                mapped_cols.append(base)
                n_unmapped_ensembl += 1
        else:
            mapped_cols.append(c.upper())

    df = dataset.expression_df.copy()
    df.columns = mapped_cols

    # Duplicate gene handling: sum ONLY for raw counts; average for TPM/FPKM/log-normalized
    n_duplicates = int(len(mapped_cols) - len(set(mapped_cols)))
    if n_duplicates > 0:
        if dataset.scale == ExpressionScale.RAW_COUNTS:
            df = df.T.groupby(level=0, sort=False).sum().T
            dup_policy = "sum_raw_counts"
        else:
            df = df.T.groupby(level=0, sort=False).mean().T
            dup_policy = "mean_non_count_scale"
    else:
        dup_policy = "none_needed"

    out_ds = MolecularDataset(
        expression_df=df,
        assay_type=dataset.assay_type,
        scale=dataset.scale,
        source_name=dataset.source_name,
        input_sha256=dataset.input_sha256,
        sample_metadata=dataset.sample_metadata.copy(),
        gene_metadata=pd.DataFrame({"gene_symbol": list(df.columns)}, index=list(df.columns)),
        spatial_coords=dataset.spatial_coords.copy() if dataset.spatial_coords is not None else None,
        normalization_method=dataset.normalization_method,
        warnings=list(dataset.warnings),
    )
    report = {
        "n_input_genes": len(raw_cols),
        "n_output_genes": int(df.shape[1]),
        "n_ensembl_mapped": n_ensembl_mapped,
        "n_unmapped_ensembl": n_unmapped_ensembl,
        "n_duplicates_collapsed": n_duplicates,
        "duplicate_policy": dup_policy,
    }
    return out_ds, report


def run_molecular_qc(
    dataset: MolecularDataset,
    *,
    min_library_size: float = 100.0,
    max_missing_fraction: float = 0.20,
) -> MolecularQCReport:
    """Assess missingness, zero-expression genes, and library-size quality."""
    arr = dataset.expression_df.to_numpy(dtype=np.float64)
    total_cells = max(1, arr.size)
    missing_frac = float(np.isnan(arr).sum() / total_cells)
    filled = np.nan_to_num(arr, nan=0.0)
    zero_genes = int((filled.sum(axis=0) <= 0).sum())
    lib_sizes = filled.sum(axis=1)
    median_lib = float(np.median(lib_sizes)) if lib_sizes.size > 0 else 0.0
    low_lib = int((lib_sizes < min_library_size).sum()) if dataset.scale == ExpressionScale.RAW_COUNTS else 0

    warns: list[str] = list(dataset.warnings)
    status = "PASS"
    if missing_frac > max_missing_fraction:
        status = "FAIL"
        warns.append(f"Missing-value fraction ({missing_frac:.2%}) exceeds threshold {max_missing_fraction:.0%}.")
    elif missing_frac > 0:
        status = "WARN"
        warns.append(f"Expression matrix contains {missing_frac:.2%} missing values.")

    if dataset.scale == ExpressionScale.RAW_COUNTS and low_lib > 0:
        if low_lib == dataset.n_observations:
            status = "FAIL"
        elif status == "PASS":
            status = "WARN"
        warns.append(f"{low_lib}/{dataset.n_observations} observations below min library size ({min_library_size}).")

    if zero_genes == dataset.n_genes and dataset.n_genes > 0:
        status = "FAIL"
        warns.append("All genes have zero expression across observations.")

    return MolecularQCReport(
        qc_status=status,
        n_observations=dataset.n_observations,
        n_genes=dataset.n_genes,
        missing_value_fraction=round(missing_frac, 6),
        zero_expression_genes=zero_genes,
        low_library_observations=low_lib,
        median_library_size=round(median_lib, 2),
        scale=dataset.scale.value,
        warnings=tuple(warns),
    )


def normalize_expression(dataset: MolecularDataset) -> MolecularDataset:
    """Apply scale-appropriate normalization without conflating raw counts, TPM/FPKM, and log scales."""
    df = dataset.expression_df.copy().fillna(0.0)
    warns = list(dataset.warnings)

    if dataset.scale == ExpressionScale.RAW_COUNTS:
        arr = np.clip(df.to_numpy(dtype=np.float64), 0.0, None)
        row_sums = arr.sum(axis=1, keepdims=True)
        row_sums = np.where(row_sums <= 0, 1.0, row_sums)
        cpm = (arr / row_sums) * 1_000_000.0
        norm_arr = np.log1p(cpm)
        norm_method = "log1p_cpm"
    elif dataset.scale in (ExpressionScale.TPM, ExpressionScale.FPKM):
        arr = np.clip(df.to_numpy(dtype=np.float64), 0.0, None)
        norm_arr = np.log2(arr + 1.0)
        norm_method = f"log2_{dataset.scale.value}_plus1"
    elif dataset.scale == ExpressionScale.LOG_NORMALIZED:
        norm_arr = df.to_numpy(dtype=np.float64)
        norm_method = "already_log_normalized_passthrough"
        warns.append("Input declared LOG_NORMALIZED; preserved without re-applying log transformation.")
    else:
        raise ValueError(f"Unsupported expression scale: {dataset.scale}")

    norm_df = pd.DataFrame(norm_arr, index=df.index, columns=df.columns, dtype=np.float64)
    return MolecularDataset(
        expression_df=norm_df,
        assay_type=dataset.assay_type,
        scale=dataset.scale,
        source_name=dataset.source_name,
        input_sha256=dataset.input_sha256,
        sample_metadata=dataset.sample_metadata.copy(),
        gene_metadata=dataset.gene_metadata.copy(),
        spatial_coords=dataset.spatial_coords.copy() if dataset.spatial_coords is not None else None,
        normalization_method=norm_method,
        warnings=warns,
    )


def run_batch_diagnostics(
    expr_df: pd.DataFrame,
    batch_labels: Sequence[str],
) -> dict[str, Any]:
    """Assess potential batch effects using PC1 ANOVA / Kruskal-Wallis across batch labels."""
    batches = pd.Series(list(batch_labels), index=expr_df.index).astype(str)
    uniq = sorted(batches.unique().tolist())
    if len(uniq) < 2 or expr_df.shape[0] < 4 or expr_df.shape[1] < 1:
        return {
            "available": False,
            "n_batches": len(uniq),
            "batch_effect_detected": False,
            "notes": "At least 2 batches and 4 observations are required for batch diagnostics.",
        }

    x = expr_df.fillna(0.0).to_numpy(dtype=np.float64)
    x_centered = x - x.mean(axis=0, keepdims=True)
    _, s, _ = np.linalg.svd(x_centered, full_matrices=False)
    total_var = float(np.sum(s**2))
    pc1_var_ratio = float((s[0] ** 2) / total_var) if total_var > 1e-12 else 0.0
    # Project onto PC1
    u, _, _ = np.linalg.svd(x_centered, full_matrices=False)
    pc1 = u[:, 0] * s[0]

    groups = [pc1[batches.to_numpy() == b] for b in uniq]
    groups = [g for g in groups if len(g) >= 1]
    if len(groups) < 2 or min(len(g) for g in groups) < 2:
        return {
            "available": False,
            "n_batches": len(uniq),
            "pc1_variance_explained": round(pc1_var_ratio, 4),
            "batch_effect_detected": False,
            "notes": "Each batch requires >=2 observations for statistical batch testing.",
        }

    f_stat, p_val = stats.f_oneway(*groups)
    kw_stat, kw_p = stats.kruskal(*groups)
    detected = bool(np.isfinite(p_val) and p_val < 0.05)
    return {
        "available": True,
        "n_batches": len(uniq),
        "batches": uniq,
        "pc1_variance_explained": round(pc1_var_ratio, 4),
        "anova_f": round(float(f_stat), 4) if np.isfinite(f_stat) else None,
        "anova_p": round(float(p_val), 6) if np.isfinite(p_val) else None,
        "kruskal_h": round(float(kw_stat), 4) if np.isfinite(kw_stat) else None,
        "kruskal_p": round(float(kw_p), 6) if np.isfinite(kw_p) else None,
        "batch_effect_detected": detected,
        "notes": (
            "Significant batch-associated shift on PC1 (p < 0.05); adjust or stratify downstream analyses."
            if detected
            else "No statistically significant PC1 batch shift detected (p >= 0.05)."
        ),
    }


def run_differential_expression(
    dataset: MolecularDataset,
    group_labels: Sequence[str],
    *,
    case_group: str,
    control_group: str,
    method: str = "mannwhitneyu",  # "mannwhitneyu" or "welch_t"
    fdr_alpha: float = 0.05,
) -> pd.DataFrame:
    """Compute per-gene differential expression with Benjamini-Hochberg FDR adjustment."""
    df = dataset.expression_df.fillna(0.0)
    labels = np.asarray([str(g) for g in group_labels])
    if len(labels) != df.shape[0]:
        raise ValueError(f"group_labels length ({len(labels)}) != n_observations ({df.shape[0]}).")

    idx_case = labels == str(case_group)
    idx_ctrl = labels == str(control_group)
    if idx_case.sum() < 2 or idx_ctrl.sum() < 2:
        raise ValueError(
            f"Differential expression requires >=2 observations per group; "
            f"got {case_group}={int(idx_case.sum())}, {control_group}={int(idx_ctrl.sum())}."
        )

    is_log = dataset.normalization_method.startswith("log") or dataset.scale == ExpressionScale.LOG_NORMALIZED
    rows: list[dict[str, Any]] = []
    pvals: list[float] = []

    for gene in df.columns:
        v_case = df.loc[idx_case, gene].to_numpy(dtype=np.float64)
        v_ctrl = df.loc[idx_ctrl, gene].to_numpy(dtype=np.float64)
        m_case = float(np.mean(v_case))
        m_ctrl = float(np.mean(v_ctrl))
        if is_log:
            # If natural log1p_cpm, convert difference to log2 scale; if log2, direct difference
            conv = (1.0 / np.log(2.0)) if dataset.normalization_method == "log1p_cpm" else 1.0
            log2_fc = float((m_case - m_ctrl) * conv)
        else:
            log2_fc = float(np.log2((m_case + 1e-6) / (m_ctrl + 1e-6)))

        if method == "mannwhitneyu":
            if np.allclose(v_case, v_ctrl) and np.std(np.concatenate([v_case, v_ctrl])) < 1e-12:
                stat, p = 0.0, 1.0
            else:
                res = stats.mannwhitneyu(v_case, v_ctrl, alternative="two-sided")
                stat, p = float(res.statistic), float(res.pvalue)
        elif method == "welch_t":
            res = stats.ttest_ind(v_case, v_ctrl, equal_var=False, nan_policy="omit")
            stat = float(res.statistic) if np.isfinite(res.statistic) else 0.0
            p = float(res.pvalue) if np.isfinite(res.pvalue) else 1.0
        else:
            raise ValueError(f"Unsupported DE method '{method}'. Use 'mannwhitneyu' or 'welch_t'.")

        p = min(1.0, max(0.0, p))
        pvals.append(p)
        rows.append(
            {
                "gene_symbol": str(gene),
                "case_group": str(case_group),
                "control_group": str(control_group),
                "n_case": int(idx_case.sum()),
                "n_control": int(idx_ctrl.sum()),
                "mean_case": round(m_case, 6),
                "mean_control": round(m_ctrl, 6),
                "log2_fold_change": round(log2_fc, 6),
                "test_method": method,
                "statistic": round(stat, 6),
                "p_value": p,
                "provenance": ValueProvenance.MEASURED.value,
            }
        )

    out = pd.DataFrame(rows)
    if not out.empty:
        _, qvals, _, _ = multipletests(pvals, alpha=fdr_alpha, method="fdr_bh")
        out["fdr_q_value"] = qvals
        out["direction"] = np.where(
            (out["fdr_q_value"] < fdr_alpha) & (out["log2_fold_change"] > 0),
            "UP",
            np.where((out["fdr_q_value"] < fdr_alpha) & (out["log2_fold_change"] < 0), "DOWN", "NOT_SIGNIFICANT"),
        )
        out = out.sort_values(["fdr_q_value", "p_value"], ascending=True).reset_index(drop=True)
    return out


def extract_candidate_panel_profile(
    dataset: MolecularDataset,
    *,
    de_results: pd.DataFrame | None = None,
    panel_config: dict[str, Any] | None = None,
    qc_report: MolecularQCReport | None = None,
) -> list[dict[str, Any]]:
    """Extract structured candidate fibrosis gene panel profile from measured molecular data."""
    cfg = panel_config or load_candidate_gene_panel()
    de_lookup = (
        de_results.set_index("gene_symbol").to_dict(orient="index")
        if de_results is not None and not de_results.empty
        else {}
    )
    qc_state = qc_report.qc_status if qc_report is not None else "UNASSESSED"
    profile: list[dict[str, Any]] = []

    for entry in cfg.get("genes", []):
        sym = str(entry["symbol"]).upper()
        ens = str(entry["ensembl_id"])
        if sym in dataset.expression_df.columns:
            vals = dataset.expression_df[sym].dropna().to_numpy(dtype=np.float64)
            mean_v = round(float(np.mean(vals)), 6) if vals.size > 0 else None
            med_v = round(float(np.median(vals)), 6) if vals.size > 0 else None
            det = round(float((vals > 0).mean()), 4) if vals.size > 0 else 0.0
            de_row = de_lookup.get(sym)
            profile.append(
                {
                    "gene_id": ens,
                    "gene_symbol": sym,
                    "present": True,
                    "mean_expression": mean_v,
                    "median_expression": med_v,
                    "detection_rate": det,
                    "expression_scale": dataset.scale.value,
                    "normalization_method": dataset.normalization_method,
                    "log2_fold_change": de_row.get("log2_fold_change") if de_row else None,
                    "p_value": de_row.get("p_value") if de_row else None,
                    "fdr_q_value": de_row.get("fdr_q_value") if de_row else None,
                    "direction": de_row.get("direction") if de_row else None,
                    "data_source": dataset.source_name,
                    "qc_status": qc_state,
                    "provenance": ValueProvenance.MEASURED.value,
                    "notes": str(entry.get("notes", "")),
                }
            )
        else:
            profile.append(
                {
                    "gene_id": ens,
                    "gene_symbol": sym,
                    "present": False,
                    "mean_expression": None,
                    "median_expression": None,
                    "detection_rate": None,
                    "expression_scale": dataset.scale.value,
                    "normalization_method": dataset.normalization_method,
                    "log2_fold_change": None,
                    "p_value": None,
                    "fdr_q_value": None,
                    "direction": None,
                    "data_source": dataset.source_name,
                    "qc_status": qc_state,
                    "provenance": ValueProvenance.UNAVAILABLE.value,
                    "notes": "Gene not present in measured molecular matrix.",
                }
            )
    return profile
