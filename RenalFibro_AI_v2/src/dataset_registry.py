"""Formal Dataset Registry & Eligibility / Leakage Guard (Section 15)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any

import numpy as np


class AnnotationTier(IntEnum):
    PATHOLOGIST_ANNOTATED = 1
    EXPERT_ADJUDICATED = 2
    RESEARCHER_ANNOTATED = 3
    DATASET_UNCERTAIN_PROVENANCE = 4
    AUTOMATED_PSEUDO_LABEL = 5
    SYNTHETIC_SIMULATED = 6


@dataclass(frozen=True)
class DatasetRecord:
    dataset_id: str
    dataset_name: str
    source: str
    doi_or_accession: str
    download_date: str
    version: str
    licence: str
    commercial_use_permitted: bool
    patent_reuse_permitted: bool
    image_format: str
    stain: str
    stain_confirmed: bool
    n_images: int
    n_patients: int | None
    patient_ids_verified: bool
    n_slides: int | None
    annotation_source: str
    annotation_tier: int
    annotation_type: str
    pixel_spacing_um: str
    pixel_spacing_verified: bool
    scanner_info: str
    inclusion_exclusion_notes: str
    eligibility_class: str  # A, B, C, D, E, F
    locked_test_set: bool = False

    def is_training_eligible(self, *, allow_research_only_unlicensed: bool = False) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        if not allow_research_only_unlicensed:
            if not self.commercial_use_permitted or not self.patent_reuse_permitted:
                reasons.append(f"Licence/permission unresolved or disallowed ({self.licence}).")
        if self.annotation_tier > AnnotationTier.RESEARCHER_ANNOTATED:
            reasons.append(f"Annotation tier {self.annotation_tier} lacks verified expert/researcher provenance.")
        if not self.stain_confirmed:
            reasons.append(f"Stain '{self.stain}' protocol is unconfirmed.")
        if not self.pixel_spacing_verified:
            reasons.append("Physical pixel spacing is missing/unverified.")
        if self.eligibility_class in ("D", "E", "F"):
            reasons.append(f"Eligibility class {self.eligibility_class} is blocked/unsuitable for training.")
        return len(reasons) == 0, reasons


class DatasetRegistry:
    def __init__(self, registry_path: str | Path | None = None) -> None:
        if registry_path is None:
            registry_path = Path(__file__).resolve().parents[1] / "data" / "dataset_registry" / "registry.json"
        self.path = Path(registry_path)
        self._records: dict[str, DatasetRecord] = {}
        if self.path.is_file():
            self.load()

    def load(self) -> None:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self._records = {item["dataset_id"]: DatasetRecord(**item) for item in raw.get("datasets", [])}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"datasets": [asdict(r) for r in self._records.values()]}
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def register(self, record: DatasetRecord) -> None:
        self._records[record.dataset_id] = record

    def get(self, dataset_id: str) -> DatasetRecord:
        if dataset_id not in self._records:
            raise KeyError(f"Unknown dataset_id: {dataset_id}")
        return self._records[dataset_id]

    def list_all(self) -> list[DatasetRecord]:
        return list(self._records.values())

    def assert_training_eligible(self, dataset_id: str, *, allow_research_only_unlicensed: bool = False) -> DatasetRecord:
        rec = self.get(dataset_id)
        ok, reasons = rec.is_training_eligible(allow_research_only_unlicensed=allow_research_only_unlicensed)
        if not ok:
            raise PermissionError(f"Dataset '{dataset_id}' refused for training: " + " | ".join(reasons))
        return rec


def verify_split_leakage(
    splits: dict[str, list[dict[str, Any]]],
    *,
    group_key: str = "patient_id",
) -> dict[str, Any]:
    """Verify zero duplicate-hash, image-hash, slide, or patient/family leakage across splits."""
    split_names = list(splits.keys())
    seen_hashes: dict[str, str] = {}
    seen_groups: dict[str, str] = {}
    seen_slides: dict[str, str] = {}
    hash_leaks: list[tuple[str, str, str]] = []
    group_leaks: list[tuple[str, str, str]] = []
    slide_leaks: list[tuple[str, str, str]] = []
    within_dups: list[tuple[str, str]] = []

    for sp_name in split_names:
        local_hashes: set[str] = set()
        for item in splits[sp_name]:
            ihash = item.get("image_sha256")
            if ihash:
                if ihash in local_hashes:
                    within_dups.append((sp_name, ihash))
                local_hashes.add(ihash)
                if ihash in seen_hashes and seen_hashes[ihash] != sp_name:
                    hash_leaks.append((ihash, seen_hashes[ihash], sp_name))
                seen_hashes[ihash] = sp_name

            grp = item.get(group_key)
            if grp:
                if grp in seen_groups and seen_groups[grp] != sp_name:
                    group_leaks.append((str(grp), seen_groups[grp], sp_name))
                seen_groups[grp] = sp_name

            sld = item.get("slide_id")
            if sld:
                if sld in seen_slides and seen_slides[sld] != sp_name:
                    slide_leaks.append((str(sld), seen_slides[sld], sp_name))
                seen_slides[sld] = sp_name

    clean = not (hash_leaks or group_leaks or slide_leaks or within_dups)
    return {
        "leakage_free": clean,
        "within_split_duplicates": within_dups,
        "cross_split_hash_leaks": hash_leaks,
        "cross_split_group_leaks": group_leaks,
        "cross_split_slide_leaks": slide_leaks,
    }


def make_group_splits(
    records: list[dict[str, Any]],
    *,
    group_key: str = "patient_id",
    train_frac: float = 0.7,
    val_frac: float = 0.15,
    seed: int = 20261119,
) -> dict[str, list[dict[str, Any]]]:
    """Create leakage-free group-separated train/val/locked_test splits."""
    groups = sorted({str(r[group_key]) for r in records})
    if len(groups) < 3:
        raise ValueError(f"At least 3 distinct '{group_key}' groups are required for train/val/test.")
    rng = np.random.default_rng(seed)
    perm = list(rng.permutation(groups))
    n_train = max(1, int(round(train_frac * len(perm))))
    n_val = max(1, int(round(val_frac * len(perm))))
    if n_train + n_val >= len(perm):
        n_train = max(1, len(perm) - 2)
        n_val = 1
    train_g = set(perm[:n_train])
    val_g = set(perm[n_train : n_train + n_val])
    test_g = set(perm[n_train + n_val :])
    return {
        "train": [r for r in records if str(r[group_key]) in train_g],
        "val": [r for r in records if str(r[group_key]) in val_g],
        "locked_test": [r for r in records if str(r[group_key]) in test_g],
    }
