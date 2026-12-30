"""Typed, non-scientific presentation adapters for the Streamlit dashboard."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from application.v3_orchestrator import V3IntegratedResult
from reporting.safety import redact_unqualified_v3_payload


@dataclass(frozen=True)
class MeasurementDisplayRow:
    denominator: str
    available: bool
    denominator_pixels: int | None
    fibrosis_positive_pixels: int | None
    fibrosis_percent: float | None
    fibrosis_area_um2: float | None
    fibrosis_area_mm2: float | None
    collagen_positive_pixels: int | None
    collagen_percent: float | None
    collagen_area_um2: float | None
    collagen_area_mm2: float | None
    fibrosis_provenance: str
    collagen_provenance: str


@dataclass(frozen=True)
class TileDisplayRow:
    tile_index: int
    selected_level: int | None
    x: int | None
    y: int | None
    width: int | None
    height: int | None
    eligible_tissue_pixels: int | None
    fibrosis_pixels: int | None
    collagen_pixels: int | None


def is_rejected(result: V3IntegratedResult | None) -> bool:
    """Treat either backend decision source as authoritative for safe display."""
    if result is None:
        return False
    renalguard = result.payload.get("renalguard")
    if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
        decisions = renalguard.get("decisions") or []
        return bool(decisions) and all(item.get("status") == "SUPPRESSED" for item in decisions)
    report_decision = (
        result.payload.get("section_7_reliability_and_provenance", {}).get("measurement_decision")
    )
    pipeline_decision = None
    if result.histology_result is not None:
        pipeline_decision = (
            result.histology_result.payload.get("reliability", {}).get("decision_status")
        )
    return report_decision == "REJECTED" or pipeline_decision == "REJECTED"


def safe_report_payload(result: V3IntegratedResult | None) -> dict[str, Any]:
    """Return canonical report data with rejected measurements defensively withheld."""
    if result is None:
        return {}
    payload = deepcopy(result.payload)
    if isinstance(payload.get("renalguard"), dict) and payload["renalguard"].get("enabled") is True:
        return redact_unqualified_v3_payload(payload)
    if result.histology_result is not None:
        decision = (
            result.histology_result.payload.get("reliability", {}).get("decision_status")
        )
        if decision == "REJECTED":
            section7 = payload.setdefault("section_7_reliability_and_provenance", {})
            section7["measurement_decision"] = "REJECTED"
            section7["rejection_recommended"] = True
        elif decision is not None and decision != "QUALIFIED":
            section7 = payload.setdefault("section_7_reliability_and_provenance", {})
            section7["measurement_decision"] = "UNAVAILABLE"
    return redact_unqualified_v3_payload(payload)


def _tracked_value(data: dict[str, Any], key: str) -> tuple[float | None, str]:
    value = data.get(key)
    if not isinstance(value, dict):
        return None, "UNAVAILABLE"
    return value.get("value"), str(value.get("provenance", "UNAVAILABLE"))


def measurement_display_rows(result: V3IntegratedResult | None) -> list[MeasurementDisplayRow]:
    """Map already-computed denominators into UI rows without calculating measurements."""
    if result is None:
        return []
    payload = safe_report_payload(result)
    section2 = payload.get("section_2_fibrosis_quantification") or {}
    rows: list[MeasurementDisplayRow] = []
    releasable = (
        payload.get("section_7_reliability_and_provenance", {}).get("measurement_decision")
        == "QUALIFIED"
    )
    renalguard = payload.get("renalguard")
    decisions = {
        item["measurement_id"]: item
        for item in (renalguard.get("decisions") or [])
    } if isinstance(renalguard, dict) and renalguard.get("enabled") is True else {}
    for denominator_name, values in (section2.get("denominators") or {}).items():
        fibrosis_percent, fibrosis_provenance = _tracked_value(values, "fibrosis_area_percent")
        collagen_percent, collagen_provenance = _tracked_value(values, "collagen_area_percent")
        if decisions:
            denominator_key = {
                "whole_image": "whole_image",
                "eligible_tissue": "tissue",
                "eligible_cortex": "cortex",
                "eligible_interstitium": "interstitium",
            }.get(str(denominator_name))
            if denominator_key is None:
                continue
            fibrosis_allowed = decisions.get(
                f"fibrosis_{denominator_key}_percent", {}
            ).get("status") in {"REPORTED", "DOWNGRADED"}
            collagen_allowed = decisions.get(
                f"collagen_{denominator_key}_percent", {}
            ).get("status") in {"REPORTED", "DOWNGRADED"}
            fibrosis_area_allowed = decisions.get(
                f"fibrosis_{denominator_key}_area_mm2", {}
            ).get("status") in {"REPORTED", "DOWNGRADED"}
            collagen_area_allowed = decisions.get(
                f"collagen_{denominator_key}_area_mm2", {}
            ).get("status") in {"REPORTED", "DOWNGRADED"}
            rows.append(
                MeasurementDisplayRow(
                    denominator=str(denominator_name),
                    available=bool(values.get("available")) and (fibrosis_allowed or collagen_allowed),
                    denominator_pixels=values.get("denominator_pixels"),
                    fibrosis_positive_pixels=values.get("fibrosis_positive_pixels") if fibrosis_allowed else None,
                    fibrosis_percent=fibrosis_percent if fibrosis_allowed else None,
                    fibrosis_area_um2=values.get("fibrosis_area_um2") if fibrosis_area_allowed else None,
                    fibrosis_area_mm2=values.get("fibrosis_area_mm2") if fibrosis_area_allowed else None,
                    collagen_positive_pixels=values.get("collagen_positive_pixels") if collagen_allowed else None,
                    collagen_percent=collagen_percent if collagen_allowed else None,
                    collagen_area_um2=values.get("collagen_area_um2") if collagen_area_allowed else None,
                    collagen_area_mm2=values.get("collagen_area_mm2") if collagen_area_allowed else None,
                    fibrosis_provenance=fibrosis_provenance if fibrosis_allowed else "UNAVAILABLE",
                    collagen_provenance=collagen_provenance if collagen_allowed else "UNAVAILABLE",
                )
            )
            continue
        if not releasable:
            rows.append(
                MeasurementDisplayRow(
                    denominator=str(denominator_name),
                    available=False,
                    denominator_pixels=None,
                    fibrosis_positive_pixels=None,
                    fibrosis_percent=None,
                    fibrosis_area_um2=None,
                    fibrosis_area_mm2=None,
                    collagen_positive_pixels=None,
                    collagen_percent=None,
                    collagen_area_um2=None,
                    collagen_area_mm2=None,
                    fibrosis_provenance="UNAVAILABLE",
                    collagen_provenance="UNAVAILABLE",
                )
            )
            continue
        rows.append(
            MeasurementDisplayRow(
                denominator=str(denominator_name),
                available=bool(values.get("available")),
                denominator_pixels=values.get("denominator_pixels"),
                fibrosis_positive_pixels=values.get("fibrosis_positive_pixels"),
                fibrosis_percent=fibrosis_percent,
                fibrosis_area_um2=values.get("fibrosis_area_um2"),
                fibrosis_area_mm2=values.get("fibrosis_area_mm2"),
                collagen_positive_pixels=values.get("collagen_positive_pixels"),
                collagen_percent=collagen_percent,
                collagen_area_um2=values.get("collagen_area_um2"),
                collagen_area_mm2=values.get("collagen_area_mm2"),
                fibrosis_provenance=fibrosis_provenance,
                collagen_provenance=collagen_provenance,
            )
        )
    return rows


def tile_display_rows(result: V3IntegratedResult | None) -> list[TileDisplayRow]:
    """Map WSI tile metadata to UI rows, omitting measurements for rejected runs."""
    if result is None or result.histology_result is None:
        return []
    resolution = result.histology_result.payload.get("resolution_metadata") or {}
    manifest = resolution.get("tile_manifest") or []
    releasable = (
        safe_report_payload(result)
        .get("section_7_reliability_and_provenance", {})
        .get("measurement_decision")
        == "QUALIFIED"
    )
    renalguard = safe_report_payload(result).get("renalguard")
    decisions = {
        item["measurement_id"]: item
        for item in (renalguard.get("decisions") or [])
    } if isinstance(renalguard, dict) and renalguard.get("enabled") is True else {}
    fibrosis_allowed = (
        decisions.get("fibrosis_tissue_percent", {}).get("status") in {"REPORTED", "DOWNGRADED"}
        if decisions
        else releasable
    )
    collagen_allowed = (
        decisions.get("collagen_tissue_percent", {}).get("status") in {"REPORTED", "DOWNGRADED"}
        if decisions
        else releasable
    )
    rows: list[TileDisplayRow] = []
    for tile in manifest:
        if not isinstance(tile, dict):
            continue
        rows.append(
            TileDisplayRow(
                tile_index=int(tile.get("tile_index", 0)),
                selected_level=tile.get("selected_level"),
                x=tile.get("level_x"),
                y=tile.get("level_y"),
                width=tile.get("tile_w"),
                height=tile.get("tile_h"),
                eligible_tissue_pixels=tile.get("eligible_tissue_pixels") if (releasable or decisions) else None,
                fibrosis_pixels=tile.get("fibrosis_pixels") if fibrosis_allowed else None,
                collagen_pixels=tile.get("collagen_pixels") if collagen_allowed else None,
            )
        )
    return rows
