"""Stage V3-C — Molecular Data Ingestion (Bulk RNA-seq & Spatial Transcriptomics).

Supports measured molecular inputs ONLY:
- Bulk RNA-seq CSV/TSV matrices (raw counts, TPM, FPKM, log-normalized)
- AnnData `.h5ad`
- 10x Visium `.h5` (HDF5 feature-barcode matrices)
- 10x Visium `.mtx` / `.mtx.gz` directories (`matrix.mtx`, `features.tsv`, `barcodes.tsv`)
- Spatial coordinate tables (`tissue_positions*.csv`)

Never treats TPM, FPKM, raw counts, and log-normalized values as interchangeable.
"""

from __future__ import annotations

import gzip
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import anndata as ad
import h5py
import numpy as np
import pandas as pd
from scipy import io as sp_io
from scipy import sparse

from data_model.schema import assert_no_direct_pii
from provenance import sha256_bytes, sha256_file


class ExpressionScale(str, Enum):
    RAW_COUNTS = "raw_counts"
    TPM = "tpm"
    FPKM = "fpkm"
    LOG_NORMALIZED = "log_normalized"


@dataclass
class MolecularDataset:
    """Validated in-memory representation of a measured bulk or spatial transcriptomics dataset."""

    expression_df: pd.DataFrame  # rows = samples or spots, cols = gene IDs/symbols (float64)
    assay_type: str  # bulk_rnaseq, spatial_visium, expression_table
    scale: ExpressionScale
    source_name: str
    input_sha256: str
    sample_metadata: pd.DataFrame = field(default_factory=pd.DataFrame)
    gene_metadata: pd.DataFrame = field(default_factory=pd.DataFrame)
    spatial_coords: pd.DataFrame | None = None  # columns: barcode, x_coord, y_coord, in_tissue
    normalization_method: str = "none"
    warnings: list[str] = field(default_factory=list)

    @property
    def n_observations(self) -> int:
        return int(self.expression_df.shape[0])

    @property
    def n_genes(self) -> int:
        return int(self.expression_df.shape[1])

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "assay_type": self.assay_type,
            "scale": self.scale.value,
            "normalization_method": self.normalization_method,
            "source_name": self.source_name,
            "input_sha256": self.input_sha256,
            "n_observations": self.n_observations,
            "n_genes": self.n_genes,
            "has_spatial_coords": self.spatial_coords is not None and not self.spatial_coords.empty,
            "warnings": list(self.warnings),
        }


def _validate_metadata_no_pii(df: pd.DataFrame | None, context: str) -> None:
    if df is None or df.empty:
        return
    assert_no_direct_pii({str(c): "" for c in df.columns}, context=context)


def _read_spatial_positions_csv(path: str | Path) -> pd.DataFrame:
    """Parse 10x Visium tissue_positions.csv (with or without header)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Spatial positions file not found: {p}")
    df = pd.read_csv(p)
    cols_lower = {c.strip().lower(): c for c in df.columns}
    if "barcode" in cols_lower:
        bc_col = cols_lower["barcode"]
        in_col = cols_lower.get("in_tissue")
        x_col = cols_lower.get("pxl_col_in_fullres") or cols_lower.get("x_coord") or cols_lower.get("array_col") or cols_lower.get("x")
        y_col = cols_lower.get("pxl_row_in_fullres") or cols_lower.get("y_coord") or cols_lower.get("array_row") or cols_lower.get("y")
        if x_col is None or y_col is None:
            raise ValueError(f"Spatial positions CSV '{p.name}' missing coordinate columns.")
        out = pd.DataFrame(
            {
                "barcode": df[bc_col].astype(str),
                "in_tissue": df[in_col].astype(int) if in_col else 1,
                "x_coord": pd.to_numeric(df[x_col], errors="coerce").astype(float),
                "y_coord": pd.to_numeric(df[y_col], errors="coerce").astype(float),
            }
        )
        return out.dropna(subset=["x_coord", "y_coord"]).reset_index(drop=True)

    # Headerless Visium v1 format: barcode, in_tissue, array_row, array_col, pxl_row_in_fullres, pxl_col_in_fullres
    raw = pd.read_csv(p, header=None)
    if raw.shape[1] < 6:
        raise ValueError(f"Headerless Visium positions file requires >= 6 columns, got {raw.shape[1]}.")
    return pd.DataFrame(
        {
            "barcode": raw.iloc[:, 0].astype(str),
            "in_tissue": pd.to_numeric(raw.iloc[:, 1], errors="coerce").fillna(1).astype(int),
            "y_coord": pd.to_numeric(raw.iloc[:, 4], errors="coerce").astype(float),
            "x_coord": pd.to_numeric(raw.iloc[:, 5], errors="coerce").astype(float),
        }
    ).dropna(subset=["x_coord", "y_coord"]).reset_index(drop=True)


def load_bulk_expression_table(
    source: str | Path | pd.DataFrame,
    *,
    scale: ExpressionScale | str,
    orientation: str = "genes_as_rows",  # "genes_as_rows" or "samples_as_rows"
    id_column: str | None = None,
    metadata_source: str | Path | pd.DataFrame | None = None,
    source_name: str | None = None,
) -> MolecularDataset:
    """Ingest a bulk RNA-seq or validated gene-expression CSV/TSV table with explicit scale checking."""
    scale_enum = ExpressionScale(scale) if not isinstance(scale, ExpressionScale) else scale
    if isinstance(source, pd.DataFrame):
        raw_df = source.copy()
        file_hash = sha256_bytes(raw_df.to_csv().encode("utf-8"))
        name = source_name or "in_memory_dataframe"
    else:
        p = Path(source)
        if not p.is_file():
            raise FileNotFoundError(f"Molecular table not found: {p}")
        sep = "\t" if p.suffix.lower() in {".tsv", ".txt"} else ","
        raw_df = pd.read_csv(p, sep=sep)
        file_hash = sha256_file(p)
        name = source_name or p.name

    if raw_df.empty:
        raise ValueError(f"Molecular table '{name}' is empty.")

    idx_col = id_column or str(raw_df.columns[0])
    if idx_col in raw_df.columns:
        raw_df = raw_df.set_index(idx_col)

    num_df = raw_df.apply(pd.to_numeric, errors="coerce")
    if orientation == "genes_as_rows":
        expr_df = num_df.T
    elif orientation == "samples_as_rows":
        expr_df = num_df
    else:
        raise ValueError(f"Unsupported orientation '{orientation}'. Use 'genes_as_rows' or 'samples_as_rows'.")

    expr_df.index = expr_df.index.astype(str)
    expr_df.columns = expr_df.columns.astype(str)

    warnings: list[str] = []
    if scale_enum == ExpressionScale.RAW_COUNTS:
        finite = expr_df.to_numpy(dtype=np.float64)
        finite = finite[np.isfinite(finite)]
        if finite.size > 0 and (finite < 0).any():
            raise ValueError("RAW_COUNTS matrix contains negative values; verify expression scale.")
        if finite.size > 0 and not np.allclose(finite, np.round(finite), atol=1e-4):
            warnings.append("Scale declared as RAW_COUNTS but non-integer values detected; verify input scale.")

    meta_df = pd.DataFrame(index=expr_df.index)
    if metadata_source is not None:
        if isinstance(metadata_source, pd.DataFrame):
            meta_df = metadata_source.copy()
        else:
            mp = Path(metadata_source)
            sep_m = "\t" if mp.suffix.lower() in {".tsv", ".txt"} else ","
            meta_df = pd.read_csv(mp, sep=sep_m)
        _validate_metadata_no_pii(meta_df, context="molecular_sample_metadata")
        if "sample_id" in meta_df.columns:
            meta_df = meta_df.set_index("sample_id", drop=False)

    gene_meta = pd.DataFrame({"raw_gene_id": list(expr_df.columns)}, index=list(expr_df.columns))
    return MolecularDataset(
        expression_df=expr_df.astype(np.float64),
        assay_type="bulk_rnaseq",
        scale=scale_enum,
        source_name=name,
        input_sha256=file_hash,
        sample_metadata=meta_df,
        gene_metadata=gene_meta,
        spatial_coords=None,
        warnings=warnings,
    )


def load_anndata_h5ad(
    path: str | Path,
    *,
    scale: ExpressionScale | str = ExpressionScale.RAW_COUNTS,
    assay_type: str | None = None,
) -> MolecularDataset:
    """Ingest a measured `.h5ad` AnnData object (bulk or spatial transcriptomics)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"AnnData file not found: {p}")
    scale_enum = ExpressionScale(scale) if not isinstance(scale, ExpressionScale) else scale
    adata = ad.read_h5ad(str(p))
    _validate_metadata_no_pii(adata.obs, context="anndata_obs")

    x = adata.X.toarray() if sparse.issparse(adata.X) else np.asarray(adata.X, dtype=np.float64)
    expr_df = pd.DataFrame(x, index=adata.obs_names.astype(str), columns=adata.var_names.astype(str), dtype=np.float64)

    spatial_df = None
    if "spatial" in adata.obsm:
        coords = np.asarray(adata.obsm["spatial"], dtype=np.float64)
        if coords.ndim == 2 and coords.shape[1] >= 2:
            spatial_df = pd.DataFrame(
                {
                    "barcode": adata.obs_names.astype(str),
                    "x_coord": coords[:, 0],
                    "y_coord": coords[:, 1],
                    "in_tissue": adata.obs["in_tissue"].astype(int).to_numpy()
                    if "in_tissue" in adata.obs.columns
                    else np.ones(len(adata.obs_names), dtype=int),
                }
            )
    eff_assay = assay_type or ("spatial_visium" if spatial_df is not None else "bulk_rnaseq")
    return MolecularDataset(
        expression_df=expr_df,
        assay_type=eff_assay,
        scale=scale_enum,
        source_name=p.name,
        input_sha256=sha256_file(p),
        sample_metadata=adata.obs.copy(),
        gene_metadata=adata.var.copy(),
        spatial_coords=spatial_df,
    )


def load_visium_h5(
    h5_path: str | Path,
    *,
    spatial_positions_path: str | Path | None = None,
) -> MolecularDataset:
    """Ingest a 10x Visium HDF5 feature-barcode matrix (`filtered_feature_bc_matrix.h5`)."""
    p = Path(h5_path)
    if not p.is_file():
        raise FileNotFoundError(f"Visium HDF5 file not found: {p}")
    with h5py.File(p, "r") as hf:
        if "matrix" not in hf:
            raise ValueError(f"HDF5 file '{p.name}' lacks 10x 'matrix' group.")
        grp = hf["matrix"]
        data = grp["data"][:]
        indices = grp["indices"][:]
        indptr = grp["indptr"][:]
        shape = tuple(int(v) for v in grp["shape"][:])
        barcodes = [b.decode("utf-8") if isinstance(b, bytes) else str(b) for b in grp["barcodes"][:]]
        feat_grp = grp["features"]
        feat_ids = [b.decode("utf-8") if isinstance(b, bytes) else str(b) for b in feat_grp["id"][:]]
        feat_names = (
            [b.decode("utf-8") if isinstance(b, bytes) else str(b) for b in feat_grp["name"][:]]
            if "name" in feat_grp
            else feat_ids
        )
    # 10x CSC matrix is (n_features, n_barcodes) -> transpose to (n_barcodes, n_features)
    mat_csc = sparse.csc_matrix((data, indices, indptr), shape=shape)
    dense = mat_csc.T.toarray().astype(np.float64)
    expr_df = pd.DataFrame(dense, index=barcodes, columns=feat_names)
    gene_meta = pd.DataFrame({"gene_id": feat_ids, "gene_symbol": feat_names})

    spatial_df = _read_spatial_positions_csv(spatial_positions_path) if spatial_positions_path is not None else None
    return MolecularDataset(
        expression_df=expr_df,
        assay_type="spatial_visium",
        scale=ExpressionScale.RAW_COUNTS,
        source_name=p.name,
        input_sha256=sha256_file(p),
        sample_metadata=pd.DataFrame({"barcode": barcodes}, index=barcodes),
        gene_metadata=gene_meta,
        spatial_coords=spatial_df,
    )


def load_visium_mtx_dir(
    mtx_dir: str | Path,
    *,
    spatial_positions_path: str | Path | None = None,
) -> MolecularDataset:
    """Ingest a 10x Visium `.mtx` / `.mtx.gz` directory (`matrix.mtx`, `features.tsv`, `barcodes.tsv`)."""
    d = Path(mtx_dir)
    if not d.is_dir():
        raise FileNotFoundError(f"10x MTX directory not found: {d}")

    def _find_one(candidates: tuple[str, ...]) -> Path:
        for c in candidates:
            p = d / c
            if p.is_file():
                return p
        raise FileNotFoundError(f"None of {candidates} found in {d}")

    mtx_file = _find_one(("matrix.mtx.gz", "matrix.mtx"))
    feat_file = _find_one(("features.tsv.gz", "features.tsv", "genes.tsv.gz", "genes.tsv"))
    bc_file = _find_one(("barcodes.tsv.gz", "barcodes.tsv"))

    if mtx_file.suffix == ".gz":
        with gzip.open(mtx_file, "rb") as f:
            mat = sp_io.mmread(f).tocsc()
    else:
        mat = sp_io.mmread(str(mtx_file)).tocsc()

    feat_df = pd.read_csv(feat_file, sep="\t", header=None)
    bc_df = pd.read_csv(bc_file, sep="\t", header=None)
    barcodes = bc_df.iloc[:, 0].astype(str).tolist()
    feat_ids = feat_df.iloc[:, 0].astype(str).tolist()
    feat_names = feat_df.iloc[:, 1].astype(str).tolist() if feat_df.shape[1] >= 2 else feat_ids

    dense = mat.T.toarray().astype(np.float64)
    expr_df = pd.DataFrame(dense, index=barcodes, columns=feat_names)
    gene_meta = pd.DataFrame({"gene_id": feat_ids, "gene_symbol": feat_names})

    spatial_df = _read_spatial_positions_csv(spatial_positions_path) if spatial_positions_path is not None else None
    return MolecularDataset(
        expression_df=expr_df,
        assay_type="spatial_visium",
        scale=ExpressionScale.RAW_COUNTS,
        source_name=d.name,
        input_sha256=sha256_file(mtx_file),
        sample_metadata=pd.DataFrame({"barcode": barcodes}, index=barcodes),
        gene_metadata=gene_meta,
        spatial_coords=spatial_df,
    )
