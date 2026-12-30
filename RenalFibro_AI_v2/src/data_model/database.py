"""Unified 15-Table Relational SQLite Database for RenalFibro-AI v3.

Stores pseudonymous case/sample/slide/image/tile/calibration/annotation/inference/
measurement/molecular/spatial/association/report/provenance records locally with
foreign-key enforcement and local hash-chained execution provenance.

Note: Local SQLite storage provides local integrity and hash-chain tamper evidence;
cryptographic immutability requires independent external signing or WORM anchoring.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from data_model.schema import (
    CalibrationRecordDB,
    CaseRecord,
    ImageRecord,
    MolecularSampleRecord,
    SlideRecord,
    TissueSampleRecord,
    assert_no_direct_pii,
)

GENESIS_EXEC_HASH = "V3_GENESIS_00000000000000000000000000000000000000000000000000000000"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RenalFibroV3Database:
    """Unified pseudonymous relational SQLite store for RenalFibro-AI v3."""

    SCHEMA_VERSION = "3.1.0"

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS cases (
                    case_id TEXT PRIMARY KEY,
                    study_id TEXT NOT NULL,
                    cohort_label TEXT,
                    created_at_utc TEXT NOT NULL,
                    notes TEXT
                );

                CREATE TABLE IF NOT EXISTS tissue_samples (
                    sample_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    modality_scope TEXT NOT NULL,
                    tissue_type TEXT NOT NULL,
                    pairing_provenance TEXT,
                    linked_sample_id TEXT,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(case_id) REFERENCES cases(case_id)
                );

                CREATE TABLE IF NOT EXISTS slides (
                    slide_id TEXT PRIMARY KEY,
                    sample_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    stain TEXT NOT NULL,
                    scanner TEXT,
                    magnification TEXT,
                    section_info TEXT,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(sample_id) REFERENCES tissue_samples(sample_id),
                    FOREIGN KEY(case_id) REFERENCES cases(case_id)
                );

                CREATE TABLE IF NOT EXISTS images (
                    image_id TEXT PRIMARY KEY,
                    slide_id TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    input_sha256 TEXT NOT NULL,
                    image_format TEXT NOT NULL,
                    width_px INTEGER NOT NULL,
                    height_px INTEGER NOT NULL,
                    is_wsi INTEGER NOT NULL,
                    pyramid_levels INTEGER NOT NULL DEFAULT 1,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(slide_id) REFERENCES slides(slide_id)
                );

                CREATE TABLE IF NOT EXISTS wsi_tiles (
                    tile_id TEXT PRIMARY KEY,
                    image_id TEXT NOT NULL,
                    tile_index INTEGER NOT NULL,
                    selected_level INTEGER NOT NULL,
                    level_x INTEGER NOT NULL,
                    level_y INTEGER NOT NULL,
                    tile_w INTEGER NOT NULL,
                    tile_h INTEGER NOT NULL,
                    tile_mpp_x REAL,
                    tile_mpp_y REAL,
                    eligible_tissue_pixels INTEGER,
                    fibrosis_pixels INTEGER,
                    collagen_pixels INTEGER,
                    FOREIGN KEY(image_id) REFERENCES images(image_id)
                );

                CREATE TABLE IF NOT EXISTS calibration_records (
                    calibration_id TEXT PRIMARY KEY,
                    image_id TEXT NOT NULL,
                    mpp_x REAL,
                    mpp_y REAL,
                    native_mpp_x REAL,
                    native_mpp_y REAL,
                    calibration_source TEXT NOT NULL,
                    verified INTEGER NOT NULL,
                    relative_uncertainty REAL,
                    invalid_reason TEXT,
                    calibrated_at_utc TEXT NOT NULL,
                    FOREIGN KEY(image_id) REFERENCES images(image_id)
                );

                CREATE TABLE IF NOT EXISTS annotations (
                    annotation_id TEXT PRIMARY KEY,
                    slide_id TEXT NOT NULL,
                    image_id TEXT,
                    annotator_id TEXT NOT NULL,
                    rater_arm TEXT,
                    annotation_class TEXT NOT NULL,
                    review_status TEXT NOT NULL,
                    package_sha256 TEXT,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(slide_id) REFERENCES slides(slide_id),
                    FOREIGN KEY(image_id) REFERENCES images(image_id)
                );

                CREATE TABLE IF NOT EXISTS model_inferences (
                    inference_id TEXT PRIMARY KEY,
                    image_id TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    checkpoint_sha256 TEXT NOT NULL,
                    threshold REAL,
                    validation_mode TEXT NOT NULL,
                    streaming_mode INTEGER NOT NULL DEFAULT 0,
                    quality_score REAL,
                    reliability_tier TEXT NOT NULL,
                    rejection_recommended INTEGER NOT NULL,
                    rejection_reasons TEXT,
                    measurement_decision TEXT NOT NULL DEFAULT 'UNAVAILABLE',
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(image_id) REFERENCES images(image_id)
                );

                CREATE TABLE IF NOT EXISTS physical_measurements (
                    measurement_id TEXT PRIMARY KEY,
                    inference_id TEXT NOT NULL,
                    denominator_name TEXT NOT NULL,
                    available INTEGER NOT NULL,
                    denominator_pixels INTEGER,
                    denominator_area_um2 REAL,
                    denominator_area_mm2 REAL,
                    fibrosis_pixels INTEGER,
                    fibrosis_area_um2 REAL,
                    fibrosis_area_mm2 REAL,
                    fibrosis_area_uncertainty_mm2 REAL,
                    fibrosis_pct REAL,
                    fibrosis_provenance TEXT NOT NULL,
                    collagen_pixels INTEGER,
                    collagen_area_um2 REAL,
                    collagen_area_mm2 REAL,
                    collagen_pct REAL,
                    collagen_provenance TEXT NOT NULL,
                    FOREIGN KEY(inference_id) REFERENCES model_inferences(inference_id)
                );

                CREATE TABLE IF NOT EXISTS molecular_samples (
                    mol_sample_id TEXT PRIMARY KEY,
                    sample_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    assay_type TEXT NOT NULL,
                    expression_scale TEXT NOT NULL,
                    normalization_method TEXT NOT NULL,
                    n_genes INTEGER NOT NULL,
                    n_observations INTEGER NOT NULL,
                    qc_status TEXT NOT NULL,
                    input_sha256 TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(sample_id) REFERENCES tissue_samples(sample_id),
                    FOREIGN KEY(case_id) REFERENCES cases(case_id)
                );

                CREATE TABLE IF NOT EXISTS gene_expressions (
                    expr_id TEXT PRIMARY KEY,
                    mol_sample_id TEXT NOT NULL,
                    gene_id TEXT NOT NULL,
                    gene_symbol TEXT NOT NULL,
                    expression_value REAL,
                    expression_scale TEXT NOT NULL,
                    normalization_method TEXT,
                    is_candidate_panel INTEGER NOT NULL DEFAULT 0,
                    log2_fold_change REAL,
                    p_value REAL,
                    fdr_q_value REAL,
                    direction TEXT,
                    qc_status TEXT,
                    provenance TEXT NOT NULL,
                    FOREIGN KEY(mol_sample_id) REFERENCES molecular_samples(mol_sample_id)
                );

                CREATE TABLE IF NOT EXISTS spatial_spots (
                    spot_id TEXT PRIMARY KEY,
                    mol_sample_id TEXT NOT NULL,
                    barcode TEXT NOT NULL,
                    x_coord REAL NOT NULL,
                    y_coord REAL NOT NULL,
                    in_tissue INTEGER NOT NULL DEFAULT 1,
                    anatomical_region TEXT,
                    local_fibrosis_pct REAL,
                    total_counts REAL,
                    FOREIGN KEY(mol_sample_id) REFERENCES molecular_samples(mol_sample_id)
                );

                CREATE TABLE IF NOT EXISTS histology_molecular_associations (
                    assoc_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    inference_id TEXT,
                    mol_sample_id TEXT NOT NULL,
                    histology_metric TEXT NOT NULL,
                    gene_symbol TEXT NOT NULL,
                    method TEXT NOT NULL,
                    statistic REAL,
                    p_value REAL,
                    fdr_q_value REAL,
                    ci_low REAL,
                    ci_high REAL,
                    n_observations INTEGER NOT NULL,
                    n_patients INTEGER NOT NULL,
                    shuffle_null_mean REAL,
                    provenance TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(case_id) REFERENCES cases(case_id),
                    FOREIGN KEY(inference_id) REFERENCES model_inferences(inference_id),
                    FOREIGN KEY(mol_sample_id) REFERENCES molecular_samples(mol_sample_id)
                );

                CREATE TABLE IF NOT EXISTS integrated_reports (
                    report_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    inference_id TEXT,
                    mol_sample_id TEXT,
                    execution_mode TEXT NOT NULL,
                    report_version TEXT NOT NULL,
                    modalities_present TEXT NOT NULL,
                    pdf_path TEXT,
                    json_path TEXT,
                    csv_path TEXT,
                    created_at_utc TEXT NOT NULL,
                    FOREIGN KEY(case_id) REFERENCES cases(case_id),
                    FOREIGN KEY(inference_id) REFERENCES model_inferences(inference_id),
                    FOREIGN KEY(mol_sample_id) REFERENCES molecular_samples(mol_sample_id)
                );

                CREATE TABLE IF NOT EXISTS execution_provenance (
                    exec_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    software_version TEXT NOT NULL,
                    git_commit TEXT NOT NULL,
                    checkpoint_sha256 TEXT,
                    config_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    record_hash TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    FOREIGN KEY(case_id) REFERENCES cases(case_id)
                );
                """
            )
            inference_columns = {
                str(row["name"])
                for row in conn.execute("PRAGMA table_info(model_inferences)").fetchall()
            }
            if "measurement_decision" not in inference_columns:
                conn.execute(
                    "ALTER TABLE model_inferences "
                    "ADD COLUMN measurement_decision TEXT NOT NULL DEFAULT 'UNAVAILABLE'"
                )

    def list_tables(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            return [str(r["name"]) for r in rows]

    def upsert_case(self, rec: CaseRecord, *, extra_metadata: dict[str, Any] | None = None) -> str:
        assert_no_direct_pii(extra_metadata, context="case")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cases (case_id, study_id, cohort_label, created_at_utc, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rec.case_id, rec.study_id, rec.cohort_label, rec.created_at_utc, rec.notes),
            )
        return rec.case_id

    def upsert_tissue_sample(self, rec: TissueSampleRecord, *, extra_metadata: dict[str, Any] | None = None) -> str:
        assert_no_direct_pii(extra_metadata, context="tissue_sample")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO tissue_samples
                (sample_id, case_id, modality_scope, tissue_type, pairing_provenance, linked_sample_id, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.sample_id,
                    rec.case_id,
                    rec.modality_scope,
                    rec.tissue_type,
                    rec.pairing_provenance,
                    rec.linked_sample_id,
                    rec.created_at_utc,
                ),
            )
        return rec.sample_id

    def upsert_slide(self, rec: SlideRecord) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO slides
                (slide_id, sample_id, case_id, stain, scanner, magnification, section_info, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.slide_id,
                    rec.sample_id,
                    rec.case_id,
                    rec.stain,
                    rec.scanner,
                    rec.magnification,
                    rec.section_info,
                    rec.created_at_utc,
                ),
            )
        return rec.slide_id

    def upsert_image(self, rec: ImageRecord) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO images
                (image_id, slide_id, source_name, input_sha256, image_format, width_px, height_px, is_wsi, pyramid_levels, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.image_id,
                    rec.slide_id,
                    rec.source_name,
                    rec.input_sha256,
                    rec.image_format,
                    int(rec.width_px),
                    int(rec.height_px),
                    1 if rec.is_wsi else 0,
                    int(rec.pyramid_levels),
                    rec.created_at_utc,
                ),
            )
        return rec.image_id

    def record_wsi_tiles(
        self,
        image_id: str,
        tile_manifest: list[dict[str, Any]],
        *,
        measurement_decision: str | None = None,
        renalguard_decisions: dict[str, str] | None = None,
    ) -> int:
        if not tile_manifest:
            return 0
        include_measurements = measurement_decision != "REJECTED" or renalguard_decisions is not None
        include_fibrosis = (
            renalguard_decisions.get("fibrosis_tissue_percent") in {"REPORTED", "DOWNGRADED"}
            if renalguard_decisions is not None
            else include_measurements
        )
        include_collagen = (
            renalguard_decisions.get("collagen_tissue_percent") in {"REPORTED", "DOWNGRADED"}
            if renalguard_decisions is not None
            else include_measurements
        )
        with self._connect() as conn:
            for t in tile_manifest:
                tid = f"{image_id}_t{t.get('tile_index', 0)}"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO wsi_tiles
                    (tile_id, image_id, tile_index, selected_level, level_x, level_y, tile_w, tile_h,
                     tile_mpp_x, tile_mpp_y, eligible_tissue_pixels, fibrosis_pixels, collagen_pixels)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tid,
                        image_id,
                        int(t.get("tile_index", 0)),
                        int(t.get("selected_level", 0)),
                        int(t.get("level_x", 0)),
                        int(t.get("level_y", 0)),
                        int(t.get("tile_w", 0)),
                        int(t.get("tile_h", 0)),
                        t.get("tile_mpp_x"),
                        t.get("tile_mpp_y"),
                        t.get("eligible_tissue_pixels") if include_measurements else None,
                        t.get("fibrosis_pixels") if include_fibrosis else None,
                        t.get("collagen_pixels") if include_collagen else None,
                    ),
                )
        return len(tile_manifest)

    def upsert_calibration(self, rec: CalibrationRecordDB) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO calibration_records
                (calibration_id, image_id, mpp_x, mpp_y, native_mpp_x, native_mpp_y,
                 calibration_source, verified, relative_uncertainty, invalid_reason, calibrated_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.calibration_id,
                    rec.image_id,
                    rec.mpp_x,
                    rec.mpp_y,
                    rec.native_mpp_x,
                    rec.native_mpp_y,
                    rec.calibration_source,
                    1 if rec.verified else 0,
                    rec.relative_uncertainty,
                    rec.invalid_reason,
                    rec.calibrated_at_utc,
                ),
            )
        return rec.calibration_id

    def record_annotation(
        self,
        *,
        annotation_id: str,
        slide_id: str,
        image_id: str | None,
        annotator_id: str,
        annotation_class: str,
        review_status: str,
        rater_arm: str | None = None,
        package_sha256: str | None = None,
    ) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO annotations
                (annotation_id, slide_id, image_id, annotator_id, rater_arm,
                 annotation_class, review_status, package_sha256, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    annotation_id,
                    slide_id,
                    image_id,
                    annotator_id,
                    rater_arm,
                    annotation_class,
                    review_status,
                    package_sha256,
                    _utc_now(),
                ),
            )
        return annotation_id

    def record_inference_and_measurements(
        self,
        *,
        inference_id: str,
        image_id: str,
        payload: dict[str, Any],
    ) -> str:
        fib = payload.get("fibrosis") or {}
        qc = payload.get("quality_control") or {}
        rel = payload.get("reliability") or {}
        meas = payload.get("measurements")
        renalguard = payload.get("renalguard")
        renalguard_enabled = isinstance(renalguard, dict) and renalguard.get("enabled") is True
        if rel.get("decision_status") == "REJECTED" and not renalguard_enabled:
            meas = None
        ts = payload.get("timestamp_utc") or _utc_now()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO model_inferences
                (inference_id, image_id, model_name, checkpoint_sha256, threshold,
                 validation_mode, streaming_mode, quality_score, reliability_tier,
                 rejection_recommended, rejection_reasons, measurement_decision, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inference_id,
                    image_id,
                    str(fib.get("checkpoint") or "UNAVAILABLE"),
                    str(fib.get("checkpoint_sha256") or "UNAVAILABLE"),
                    fib.get("threshold"),
                    str(payload.get("mode", "REFUSED")),
                    1 if fib.get("streaming_mode") else 0,
                    qc.get("image_quality_score"),
                    str(rel.get("tier", "REFUSED")),
                    1 if rel.get("rejection_recommended", True) else 0,
                    "; ".join(str(r) for r in (rel.get("reasons") or [])),
                    str(rel.get("decision_status", "UNAVAILABLE")),
                    ts,
                ),
            )
            if meas and "denominators" in meas:
                all_denoms = dict(meas["denominators"])
                all_denoms.update(meas.get("additional_compartments") or {})
                for dname, d in all_denoms.items():
                    mid = f"{inference_id}_{dname}"
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO physical_measurements
                        (measurement_id, inference_id, denominator_name, available,
                         denominator_pixels, denominator_area_um2, denominator_area_mm2,
                         fibrosis_pixels, fibrosis_area_um2, fibrosis_area_mm2,
                         fibrosis_area_uncertainty_mm2, fibrosis_pct, fibrosis_provenance,
                         collagen_pixels, collagen_area_um2, collagen_area_mm2,
                         collagen_pct, collagen_provenance)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            mid,
                            inference_id,
                            dname,
                            1 if d.get("available") else 0,
                            d.get("denominator_pixels"),
                            d.get("denominator_area_um2"),
                            d.get("denominator_area_mm2"),
                            d.get("fibrosis_positive_pixels"),
                            d.get("fibrosis_area_um2"),
                            d.get("fibrosis_area_mm2"),
                            d.get("fibrosis_area_uncertainty_mm2"),
                            d["fibrosis_area_percent"]["value"],
                            d["fibrosis_area_percent"]["provenance"],
                            d.get("collagen_positive_pixels"),
                            d.get("collagen_area_um2"),
                            d.get("collagen_area_mm2"),
                            d["collagen_area_percent"]["value"],
                            d["collagen_area_percent"]["provenance"],
                        ),
                    )
            if renalguard_enabled:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS renalguard_measurement_decisions (
                        inference_id TEXT NOT NULL,
                        measurement_id TEXT NOT NULL,
                        decision_state TEXT NOT NULL,
                        released_value REAL,
                        unit TEXT NOT NULL,
                        denominator_identity TEXT NOT NULL,
                        calibration_status TEXT NOT NULL,
                        reason_codes_json TEXT NOT NULL,
                        evidence_json TEXT NOT NULL,
                        PRIMARY KEY (inference_id, measurement_id),
                        FOREIGN KEY(inference_id) REFERENCES model_inferences(inference_id)
                    )
                    """
                )
                for decision in renalguard["decisions"]:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO renalguard_measurement_decisions
                        (inference_id, measurement_id, decision_state, released_value, unit,
                         denominator_identity, calibration_status, reason_codes_json, evidence_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            inference_id,
                            decision["measurement_id"],
                            decision["status"],
                            decision["value"],
                            decision["unit"],
                            decision["denominator_identity"],
                            decision["calibration_status"],
                            json.dumps(decision["reason_codes"], sort_keys=True),
                            json.dumps(decision["evidence"], sort_keys=True, default=str),
                        ),
                    )
        return inference_id

    def upsert_molecular_sample(self, rec: MolecularSampleRecord) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO molecular_samples
                (mol_sample_id, sample_id, case_id, assay_type, expression_scale,
                 normalization_method, n_genes, n_observations, qc_status,
                 input_sha256, source_name, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.mol_sample_id,
                    rec.sample_id,
                    rec.case_id,
                    rec.assay_type,
                    rec.expression_scale,
                    rec.normalization_method,
                    int(rec.n_genes),
                    int(rec.n_observations),
                    rec.qc_status,
                    rec.input_sha256,
                    rec.source_name,
                    rec.created_at_utc,
                ),
            )
        return rec.mol_sample_id

    def record_gene_expressions(self, mol_sample_id: str, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        with self._connect() as conn:
            for idx, r in enumerate(rows):
                eid = r.get("expr_id") or f"{mol_sample_id}_{r.get('gene_symbol', idx)}"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO gene_expressions
                    (expr_id, mol_sample_id, gene_id, gene_symbol, expression_value,
                     expression_scale, normalization_method, is_candidate_panel,
                     log2_fold_change, p_value, fdr_q_value, direction, qc_status, provenance)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        eid,
                        mol_sample_id,
                        str(r.get("gene_id", r.get("gene_symbol", ""))),
                        str(r.get("gene_symbol", "")),
                        r.get("expression_value"),
                        str(r.get("expression_scale", "unknown")),
                        r.get("normalization_method"),
                        1 if r.get("is_candidate_panel") else 0,
                        r.get("log2_fold_change"),
                        r.get("p_value"),
                        r.get("fdr_q_value"),
                        r.get("direction"),
                        r.get("qc_status"),
                        str(r.get("provenance", "MEASURED")),
                    ),
                )
        return len(rows)

    def record_spatial_spots(self, mol_sample_id: str, spots: list[dict[str, Any]]) -> int:
        if not spots:
            return 0
        with self._connect() as conn:
            for s in spots:
                sid = s.get("spot_id") or f"{mol_sample_id}_{s['barcode']}"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO spatial_spots
                    (spot_id, mol_sample_id, barcode, x_coord, y_coord, in_tissue,
                     anatomical_region, local_fibrosis_pct, total_counts)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sid,
                        mol_sample_id,
                        str(s["barcode"]),
                        float(s["x_coord"]),
                        float(s["y_coord"]),
                        1 if s.get("in_tissue", True) else 0,
                        s.get("anatomical_region"),
                        s.get("local_fibrosis_pct"),
                        s.get("total_counts"),
                    ),
                )
        return len(spots)

    def record_associations(
        self,
        *,
        case_id: str,
        inference_id: str | None,
        mol_sample_id: str,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0
        ts = _utc_now()
        with self._connect() as conn:
            for idx, r in enumerate(rows):
                aid = r.get("assoc_id") or f"{case_id}_{mol_sample_id}_{r.get('gene_symbol', idx)}_{r.get('method', 'spearman')}"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO histology_molecular_associations
                    (assoc_id, case_id, inference_id, mol_sample_id, histology_metric,
                     gene_symbol, method, statistic, p_value, fdr_q_value, ci_low, ci_high,
                     n_observations, n_patients, shuffle_null_mean, provenance, created_at_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        aid,
                        case_id,
                        inference_id,
                        mol_sample_id,
                        str(r.get("histology_metric", "fibrosis_pct")),
                        str(r.get("gene_symbol", "")),
                        str(r.get("method", "spearman")),
                        r.get("statistic"),
                        r.get("p_value"),
                        r.get("fdr_q_value"),
                        r.get("ci_low"),
                        r.get("ci_high"),
                        int(r.get("n_observations", 0)),
                        int(r.get("n_patients", 0)),
                        r.get("shuffle_null_mean"),
                        str(r.get("provenance", "STATISTICALLY_ASSOCIATED")),
                        ts,
                    ),
                )
        return len(rows)

    def record_integrated_report(
        self,
        *,
        report_id: str,
        case_id: str,
        inference_id: str | None,
        mol_sample_id: str | None,
        execution_mode: str,
        modalities_present: list[str],
        pdf_path: str | None = None,
        json_path: str | None = None,
        csv_path: str | None = None,
    ) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO integrated_reports
                (report_id, case_id, inference_id, mol_sample_id, execution_mode,
                 report_version, modalities_present, pdf_path, json_path, csv_path, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report_id,
                    case_id,
                    inference_id,
                    mol_sample_id,
                    execution_mode,
                    self.SCHEMA_VERSION,
                    json.dumps(modalities_present),
                    pdf_path,
                    json_path,
                    csv_path,
                    _utc_now(),
                ),
            )
        return report_id

    def append_execution_provenance(
        self,
        *,
        case_id: str,
        software_version: str,
        git_commit: str,
        checkpoint_sha256: str | None,
        config: dict[str, Any],
    ) -> dict[str, str]:
        exec_id = f"exec_{uuid.uuid4().hex[:16]}"
        ts = _utc_now()
        cfg_json = json.dumps(config, sort_keys=True)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT record_hash FROM execution_provenance ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            prev_hash = str(row["record_hash"]) if row is not None else GENESIS_EXEC_HASH
            raw = f"{prev_hash}|{exec_id}|{case_id}|{software_version}|{git_commit}|{checkpoint_sha256 or ''}|{cfg_json}|{ts}"
            rec_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            conn.execute(
                """
                INSERT INTO execution_provenance
                (exec_id, case_id, software_version, git_commit, checkpoint_sha256,
                 config_json, prev_hash, record_hash, timestamp_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (exec_id, case_id, software_version, git_commit, checkpoint_sha256, cfg_json, prev_hash, rec_hash, ts),
            )
        return {"exec_id": exec_id, "prev_hash": prev_hash, "record_hash": rec_hash}

    def verify_provenance_chain(self) -> tuple[bool, int]:
        """Verify local hash chain integrity across all execution_provenance rows."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM execution_provenance ORDER BY rowid ASC").fetchall()
        expected_prev = GENESIS_EXEC_HASH
        for r in rows:
            if r["prev_hash"] != expected_prev:
                return False, len(rows)
            raw = (
                f"{r['prev_hash']}|{r['exec_id']}|{r['case_id']}|{r['software_version']}|"
                f"{r['git_commit']}|{r['checkpoint_sha256'] or ''}|{r['config_json']}|{r['timestamp_utc']}"
            )
            recomputed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            if recomputed != r["record_hash"]:
                return False, len(rows)
            expected_prev = recomputed
        return True, len(rows)

    def fetch_case_summary(self, case_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            case = conn.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
            if case is None:
                return {}
            samples = [dict(r) for r in conn.execute("SELECT * FROM tissue_samples WHERE case_id = ?", (case_id,)).fetchall()]
            slides = [dict(r) for r in conn.execute("SELECT * FROM slides WHERE case_id = ?", (case_id,)).fetchall()]
            mol = [dict(r) for r in conn.execute("SELECT * FROM molecular_samples WHERE case_id = ?", (case_id,)).fetchall()]
            reports = [dict(r) for r in conn.execute("SELECT * FROM integrated_reports WHERE case_id = ?", (case_id,)).fetchall()]
            return {
                "case": dict(case),
                "tissue_samples": samples,
                "slides": slides,
                "molecular_samples": mol,
                "integrated_reports": reports,
            }
