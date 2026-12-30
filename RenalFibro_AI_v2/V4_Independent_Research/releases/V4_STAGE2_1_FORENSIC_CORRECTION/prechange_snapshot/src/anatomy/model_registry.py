"""RenalFibro-AI V4.0 — Anatomical Compartment Identification Framework.

Model registry, cryptographic weight validation, and licensing governance gate.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .availability import AnatomyAvailabilityStatus, SemanticClass


@dataclass(frozen=True)
class AnatomicalModelRecord:
    """Formal metadata registry record for an anatomical segmentation model checkpoint."""

    model_id: str
    architecture: str
    target_class: SemanticClass
    repository_url: str
    publication_doi: str
    code_licence: str
    weight_licence: str
    training_dataset: str
    training_annotation_provenance: str
    commercial_use_permitted: bool
    redistribution_permitted: bool
    fine_tuning_permitted: bool
    supported_stains: list[str]
    supported_tissue: str
    expected_mpp_range: tuple[float, float]
    expected_input_channels: int
    output_classes: list[str]
    validation_status: str  # UNTESTED, EXPERIMENTAL, BENCHMARKED, BLOCKED_NO_WEIGHTS

    # Optional local checkpoint attributes
    weight_path: Path | None = None
    expected_sha256: str | None = None
    notes: str = ""

    def verify_weights(self) -> tuple[bool, str]:
        """Verify presence and bit-for-bit SHA-256 integrity of the checkpoint weights."""
        if self.weight_path is None:
            return False, "Weight path is not configured (None)."
        
        p = Path(self.weight_path)
        if not p.is_file():
            return False, f"Checkpoint file does not exist on disk: {p}"
        
        if not self.expected_sha256:
            return False, "No authoritative expected SHA-256 hash registered."

        h = hashlib.sha256()
        with open(p, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        calc = h.hexdigest().lower()
        exp = self.expected_sha256.lower()

        if calc != exp:
            return False, f"Checksum mismatch: actual {calc} != expected {exp}"
        return True, "Weights present and verified bit-identical."

    def check_operational_readiness(self, *, require_commercial: bool = False) -> tuple[AnatomyAvailabilityStatus, str]:
        """Determine whether this model can legally and technically be deployed for inference."""
        # 1. Weight presence check
        ok, msg = self.verify_weights()
        if not ok:
            return AnatomyAvailabilityStatus.UNAVAILABLE, f"Missing or corrupted weights: {msg}"

        # 2. Licensing gate check
        if require_commercial and not self.commercial_use_permitted:
            return (
                AnatomyAvailabilityStatus.BLOCKED_BY_LICENCE,
                f"Commercial use prohibited or unresolved under license '{self.weight_licence}'.",
            )

        if self.validation_status == "BLOCKED_NO_WEIGHTS":
            return AnatomyAvailabilityStatus.UNAVAILABLE, "Model record has no trained weights."

        if self.validation_status == "EXPERIMENTAL":
            return AnatomyAvailabilityStatus.EXPERIMENTAL, "Model is flagged as experimental."

        return AnatomyAvailabilityStatus.AVAILABLE, "Model is validated and operationally ready."

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["target_class"] = self.target_class.value
        d["weight_path"] = str(self.weight_path) if self.weight_path else None
        return d


class AnatomicalModelRegistry:
    """Registry managing models, licensing permissions, and checkpoint verification."""

    def __init__(self) -> None:
        self._registry: dict[str, AnatomicalModelRecord] = {}

    def register(self, record: AnatomicalModelRecord) -> None:
        """Register a new model record."""
        self._registry[record.model_id] = record

    def get(self, model_id: str) -> AnatomicalModelRecord:
        """Retrieve model record by identifier."""
        if model_id not in self._registry:
            raise KeyError(f"Unknown anatomical model '{model_id}' in registry.")
        return self._registry[model_id]

    def list_models(self, target_class: SemanticClass | None = None) -> list[AnatomicalModelRecord]:
        """List registered models, optionally filtered by target semantic class."""
        records = list(self._registry.values())
        if target_class is not None:
            records = [r for r in records if r.target_class == target_class]
        return records

    def export_summary_rows(self) -> list[dict[str, Any]]:
        """Export tabular summary for documentation and auditing."""
        rows = []
        for r in self._registry.values():
            avail_status, avail_reason = r.check_operational_readiness()
            rows.append({
                "model_id": r.model_id,
                "target_class": r.target_class.value,
                "architecture": r.architecture,
                "weight_path_exists": r.weight_path.is_file() if r.weight_path else False,
                "expected_sha256": r.expected_sha256 or "NONE",
                "code_licence": r.code_licence,
                "weight_licence": r.weight_licence,
                "commercial_permitted": r.commercial_use_permitted,
                "validation_status": r.validation_status,
                "operational_availability": avail_status.value,
                "operational_reason": avail_reason,
            })
        return rows


def get_default_v4_anatomical_registry() -> AnatomicalModelRegistry:
    """Instantiate the default V4 model registry containing documented candidate models."""
    reg = AnatomicalModelRegistry()

    # Candidate 1: HuBMAP Glomerulus Model Candidate (Targeted for Stage 2 investigation)
    reg.register(AnatomicalModelRecord(
        model_id="hubmap_glomerulus_candidate_v1",
        architecture="DeepLabV3Plus_ResNet50",
        target_class=SemanticClass.GLOMERULUS,
        repository_url="https://github.com/hubmapconsortium",
        publication_doi="10.1038/s41587-021-01060-y",
        code_licence="Apache-2.0",
        weight_licence="UNRESOLVED (Candidate external weight; not downloaded)",
        training_dataset="HuBMAP Kidney PAS Dataset",
        training_annotation_provenance="Pathologist-adjudicated FTU glomerulus annotations",
        commercial_use_permitted=False,
        redistribution_permitted=False,
        fine_tuning_permitted=True,
        supported_stains=["pas"],
        supported_tissue="kidney_cortex",
        expected_mpp_range=(0.25, 0.50),
        expected_input_channels=3,
        output_classes=["background", "glomerulus"],
        validation_status="BLOCKED_NO_WEIGHTS",
        weight_path=None,
        expected_sha256=None,
        notes="Candidate architecture for PAS glomerulus segmentation; weights not yet acquired.",
    ))

    # Candidate 2: Tubular Segmentation Candidate (UNAVAILABLE)
    reg.register(AnatomicalModelRecord(
        model_id="tubule_unet_candidate_v1",
        architecture="UNetBaseline",
        target_class=SemanticClass.TUBULE,
        repository_url="INTERNAL_WORKSPACE_SCAFFOLD",
        publication_doi="NOT_PUBLISHED",
        code_licence="PROPRIETARY_RESEARCH",
        weight_licence="NONE",
        training_dataset="NONE",
        training_annotation_provenance="NONE",
        commercial_use_permitted=False,
        redistribution_permitted=False,
        fine_tuning_permitted=False,
        supported_stains=["pas", "massons_trichrome"],
        supported_tissue="kidney_cortex",
        expected_mpp_range=(0.25, 4.1),
        expected_input_channels=3,
        output_classes=["background", "tubule"],
        validation_status="BLOCKED_NO_WEIGHTS",
        weight_path=None,
        expected_sha256=None,
        notes="Scaffold only; no trained weights or training annotations exist.",
    ))

    # Candidate 3: Vascular Segmentation Candidate (UNAVAILABLE)
    reg.register(AnatomicalModelRecord(
        model_id="vessel_unet_candidate_v1",
        architecture="UNetBaseline",
        target_class=SemanticClass.VESSEL,
        repository_url="INTERNAL_WORKSPACE_SCAFFOLD",
        publication_doi="NOT_PUBLISHED",
        code_licence="PROPRIETARY_RESEARCH",
        weight_licence="NONE",
        training_dataset="NONE",
        training_annotation_provenance="NONE",
        commercial_use_permitted=False,
        redistribution_permitted=False,
        fine_tuning_permitted=False,
        supported_stains=["pas", "massons_trichrome"],
        supported_tissue="kidney_cortex",
        expected_mpp_range=(0.25, 4.1),
        expected_input_channels=3,
        output_classes=["background", "vessel"],
        validation_status="BLOCKED_NO_WEIGHTS",
        weight_path=None,
        expected_sha256=None,
        notes="Scaffold only; no trained weights or training annotations exist.",
    ))

    return reg
