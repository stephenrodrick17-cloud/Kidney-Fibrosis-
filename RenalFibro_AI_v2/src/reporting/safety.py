"""Defensive redaction for rejected histology measurements in reports and persistence."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


_UNAVAILABLE_VALUE = {"value": None, "provenance": "UNAVAILABLE"}


def _redact_denominator(denominator: dict[str, Any]) -> None:
    denominator["available"] = False
    for key in (
        "fibrosis_positive_pixels",
        "fibrosis_area_um2",
        "fibrosis_area_mm2",
        "fibrosis_area_uncertainty_mm2",
        "collagen_positive_pixels",
        "collagen_area_um2",
        "collagen_area_mm2",
    ):
        if key in denominator:
            denominator[key] = None
    for key in ("fibrosis_area_percent", "collagen_area_percent"):
        if key in denominator:
            current = denominator[key]
            provenance = (
                current.get("provenance", "UNAVAILABLE")
                if isinstance(current, dict)
                else "UNAVAILABLE"
            )
            denominator[key] = {**_UNAVAILABLE_VALUE, "provenance": provenance}


def _redact_reliability_components(components: dict[str, Any]) -> None:
    denominator = components.get("tissue_denominator")
    if not isinstance(denominator, dict):
        return
    value = denominator.get("value")
    if isinstance(value, dict) and "fibrosis_positive_pixels" in value:
        value["fibrosis_positive_pixels"] = None


def redact_rejected_pipeline_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a copy without rejected aggregate measurements or tile-level counts."""
    safe_payload = deepcopy(payload)
    renalguard = safe_payload.get("renalguard")
    if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
        from renalguard.adapter import sanitize_renalguard_payload

        return sanitize_renalguard_payload(safe_payload)

    reliability = safe_payload.get("reliability") or {}
    if reliability.get("decision_status") != "REJECTED":
        return safe_payload

    safe_payload["measurements"] = None
    fibrosis = safe_payload.get("fibrosis")
    if isinstance(fibrosis, dict):
        fibrosis["mean_probability"] = None

    collagen = safe_payload.get("collagen")
    if isinstance(collagen, dict):
        for key in (
            "stained_area_fraction_eligible_tissue",
            "classical_area_fraction_eligible_tissue",
            "mean_collagen_od_in_positive",
            "p90_collagen_od_in_tissue",
            "od_histogram_counts",
            "max_collagen_od_in_tissue",
        ):
            if key in collagen:
                collagen[key] = None

    components = reliability.get("components")
    if isinstance(components, dict):
        _redact_reliability_components(components)

    resolution = safe_payload.get("resolution_metadata") or {}
    manifest = resolution.get("tile_manifest")
    if isinstance(manifest, list):
        resolution["tile_manifest"] = [
            {
                key: value
                for key, value in tile.items()
                if key not in {"eligible_tissue_pixels", "fibrosis_pixels", "collagen_pixels"}
            }
            if isinstance(tile, dict)
            else tile
            for tile in manifest
        ]

    comparison = safe_payload.get("report_comparison")
    if isinstance(comparison, dict):
        for row in comparison.get("rows") or []:
            if isinstance(row, dict):
                row["image_derived_value"] = None

    return safe_payload


def redact_unqualified_v3_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a V3 report payload with non-qualified histology aggregates withheld."""
    safe_payload = deepcopy(payload)
    section7 = safe_payload.get("section_7_reliability_and_provenance") or {}
    renalguard = section7.get("renalguard")
    if isinstance(renalguard, dict) and renalguard.get("enabled") is True:
        from renalguard.adapter import sanitize_renalguard_payload

        section2 = safe_payload.get("section_2_fibrosis_quantification") or {}
        section3 = safe_payload.get("section_3_collagen_staining") or {}
        section4 = safe_payload.get("section_4_renal_compartment_analysis") or {}
        safe_metrics = sanitize_renalguard_payload(
            {
                "renalguard": renalguard,
                "measurements": {"denominators": deepcopy(section2.get("denominators") or {})},
                "reliability": {"components": deepcopy(section7.get("reliability_components") or {})},
            }
        )
        decisions = {
            item["measurement_id"]: item
            for item in safe_metrics["renalguard"]["decisions"]
        }

        def suppressed(metric_id: str) -> bool:
            return decisions.get(metric_id, {}).get("status") == "SUPPRESSED" or metric_id not in decisions

        def withhold_tracked(metric_id: str) -> dict[str, Any]:
            decision = decisions.get(metric_id, {})
            return {
                "value": None,
                "unit": "%",
                "provenance": "UNAVAILABLE",
                "source": "renalguard",
                "notes": " ".join(str(reason) for reason in decision.get("reasons", [])),
            }

        section2["denominators"] = safe_metrics["measurements"]["denominators"]
        if suppressed("fibrosis_tissue_percent"):
            section2["fibrosis_positive_pixels_eligible_tissue"] = None
        if suppressed("fibrosis_whole_image_percent"):
            section2["whole_image_fibrosis_pct"] = withhold_tracked("fibrosis_whole_image_percent")
        if suppressed("fibrosis_tissue_percent"):
            section2["eligible_tissue_fibrosis_pct"] = withhold_tracked("fibrosis_tissue_percent")
        if suppressed("fibrosis_tissue_area_mm2") or suppressed("fibrosis_tissue_percent"):
            for key in ("fibrosis_area_um2", "fibrosis_area_mm2", "fibrosis_area_uncertainty_mm2"):
                section2[key] = None
        fibrosis_releasable = any(
            decision.get("status") != "SUPPRESSED"
            for key, decision in decisions.items()
            if key.startswith("fibrosis_")
        )
        section2["available"] = bool(fibrosis_releasable)

        if suppressed("collagen_whole_image_percent"):
            section3["collagen_pct_whole_image"] = withhold_tracked("collagen_whole_image_percent")
        if suppressed("collagen_tissue_percent"):
            section3["collagen_pct_eligible_tissue"] = withhold_tracked("collagen_tissue_percent")
        if suppressed("collagen_tissue_area_mm2") or suppressed("collagen_tissue_percent"):
            section3["collagen_area_um2"] = None
            section3["collagen_area_mm2"] = None
        collagen_releasable = any(
            decision.get("status") != "SUPPRESSED"
            for key, decision in decisions.items()
            if key.startswith("collagen_")
        )
        section3["available"] = bool(collagen_releasable)

        compartments = section4.get("compartments") or {}
        for compartment_name, denominator_name in (
            ("cortex", "eligible_cortex"),
            ("interstitium", "eligible_interstitium"),
        ):
            sanitized = section2["denominators"].get(denominator_name)
            if sanitized is not None:
                compartments[compartment_name] = sanitized

        if suppressed("fibrosis_tissue_percent") or suppressed("collagen_tissue_percent"):
            agreement = section2.get("ai_vs_collagen_disagreement")
            if isinstance(agreement, dict):
                for key in (
                    "dice",
                    "iou",
                    "disagreement_pp",
                    "fibrosis_only_fraction_of_tissue",
                    "collagen_only_fraction_of_tissue",
                    "ai_outside_eligible_pixels",
                    "collagen_outside_eligible_pixels",
                ):
                    if key in agreement:
                        agreement[key] = None
                agreement["available"] = False
        section7["reliability_components"] = safe_metrics["reliability"]["components"]
        section7["renalguard"] = safe_metrics["renalguard"]
        safe_payload["section_7_reliability_and_provenance"] = section7
        safe_payload["section_2_fibrosis_quantification"] = section2
        safe_payload["section_3_collagen_staining"] = section3
        safe_payload["section_4_renal_compartment_analysis"] = section4
        safe_payload["renalguard"] = safe_metrics["renalguard"]
        return safe_payload

    if section7.get("measurement_decision") == "QUALIFIED":
        return safe_payload
    if section7.get("measurement_decision") not in {"REJECTED", "UNAVAILABLE"}:
        section7["measurement_decision"] = "UNAVAILABLE"

    section2 = safe_payload.get("section_2_fibrosis_quantification") or {}
    section2["available"] = False
    for key in (
        "fibrosis_positive_pixels_eligible_tissue",
        "fibrosis_area_um2",
        "fibrosis_area_mm2",
        "fibrosis_area_uncertainty_mm2",
    ):
        if key in section2:
            section2[key] = None
    for key in ("whole_image_fibrosis_pct", "eligible_tissue_fibrosis_pct"):
        if key in section2:
            section2[key] = deepcopy(_UNAVAILABLE_VALUE)
    for denominator in (section2.get("denominators") or {}).values():
        if isinstance(denominator, dict):
            _redact_denominator(denominator)

    section3 = safe_payload.get("section_3_collagen_staining") or {}
    for key in ("collagen_area_um2", "collagen_area_mm2"):
        if key in section3:
            section3[key] = None
    for key in ("collagen_pct_whole_image", "collagen_pct_eligible_tissue"):
        if key in section3:
            section3[key] = deepcopy(_UNAVAILABLE_VALUE)

    section4 = safe_payload.get("section_4_renal_compartment_analysis") or {}
    for compartment in (section4.get("compartments") or {}).values():
        if isinstance(compartment, dict):
            _redact_denominator(compartment)

    components = section7.get("reliability_components")
    if isinstance(components, dict):
        _redact_reliability_components(components)
    return safe_payload
