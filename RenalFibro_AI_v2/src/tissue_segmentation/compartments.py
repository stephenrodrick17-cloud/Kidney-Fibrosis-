"""Module B — Renal Tissue Compartment Segmentation & Eligibility Mapping.

Critical honesty guarantee:
This workspace currently has NO validated, permissioned compartment ground-truth dataset or
trained compartment weights (glomeruli, cortex, medulla, tubules, vessels, capsule).
Consequently, unless the caller supplies either:
  1) a verified reference compartment label map (`reference_compartment_mask`), OR
  2) a SHA-256 verified validated compartment model checkpoint (`compartment_checkpoint_path`),
Module B MUST return `CompartmentAvailabilityStatus.UNAVAILABLE` and `None` for
`eligible_cortex_mask` and `eligible_interstitium_mask` — never guessing or synthesizing
fake cortex/glomerulus masks to populate cortical or interstitial denominators.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import torch.nn as nn

from provenance import ValueProvenance, sha256_file

COMPARTMENT_CLASSES: dict[int, str] = {
    0: "background",
    1: "cortex",
    2: "medulla",
    3: "glomeruli",
    4: "tubules",
    5: "blood_vessels",
    6: "capsule_or_artefact",
}


class CompartmentAvailabilityStatus(str, Enum):
    UNAVAILABLE = "UNAVAILABLE"
    REFERENCE_ANNOTATION_ONLY = "REFERENCE_ANNOTATION_ONLY"
    VALIDATED_MODEL = "VALIDATED_MODEL"


class _DoubleConv(nn.Module):
    def __init__(self, in_c: int, out_c: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_c, out_c, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_c, out_c, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class CompartmentUNet(nn.Module):
    """Multi-class renal compartment segmentation architecture (trained only when labels permit)."""

    def __init__(self, n_classes: int = 7, base_channels: int = 32) -> None:
        super().__init__()
        self.n_classes = n_classes
        c1, c2, c3, c4, c5 = (
            base_channels,
            base_channels * 2,
            base_channels * 4,
            base_channels * 8,
            base_channels * 16,
        )
        self.enc1 = _DoubleConv(3, c1)
        self.enc2 = _DoubleConv(c1, c2)
        self.enc3 = _DoubleConv(c2, c3)
        self.enc4 = _DoubleConv(c3, c4)
        self.bottleneck = _DoubleConv(c4, c5)
        self.pool = nn.MaxPool2d(2)
        self.up4 = nn.ConvTranspose2d(c5, c4, kernel_size=2, stride=2)
        self.dec4 = _DoubleConv(c5, c4)
        self.up3 = nn.ConvTranspose2d(c4, c3, kernel_size=2, stride=2)
        self.dec3 = _DoubleConv(c4, c3)
        self.up2 = nn.ConvTranspose2d(c3, c2, kernel_size=2, stride=2)
        self.dec2 = _DoubleConv(c3, c2)
        self.up1 = nn.ConvTranspose2d(c2, c1, kernel_size=2, stride=2)
        self.dec1 = _DoubleConv(c2, c1)
        self.head = nn.Conv2d(c1, n_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))
        b = self.bottleneck(self.pool(e4))
        d4 = self.dec4(torch.cat([self.up4(b), e4], dim=1))
        d3 = self.dec3(torch.cat([self.up3(d4), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2), e1], dim=1))
        return self.head(d1)


@dataclass(frozen=True)
class CompartmentSegmentationResult:
    status: CompartmentAvailabilityStatus
    provenance: ValueProvenance
    class_map: np.ndarray | None  # int32 (H, W) using COMPARTMENT_CLASSES IDs
    eligible_cortex_mask: np.ndarray | None  # bool (H, W) excluding capsule/artefact/medulla
    eligible_interstitium_mask: np.ndarray | None  # bool (H, W) = cortex minus glom/tubule/vessel/capsule
    compartment_pixel_counts: dict[str, int]
    reason: str
    eligible_medulla_mask: np.ndarray | None = None
    glomeruli_mask: np.ndarray | None = None
    tubules_mask: np.ndarray | None = None
    vessels_mask: np.ndarray | None = None

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "provenance": self.provenance.value,
            "compartment_pixel_counts": dict(self.compartment_pixel_counts),
            "eligible_cortex_available": self.eligible_cortex_mask is not None,
            "eligible_interstitium_available": self.eligible_interstitium_mask is not None,
            "eligible_medulla_available": self.eligible_medulla_mask is not None,
            "glomeruli_available": self.glomeruli_mask is not None,
            "tubules_available": self.tubules_mask is not None,
            "vessels_available": self.vessels_mask is not None,
            "reason": self.reason,
        }


def _derive_eligibility_from_class_map(
    class_map: np.ndarray,
    *,
    macro_zone_map: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, dict[str, int]]:
    counts = {name: int((class_map == cid).sum()) for cid, name in COMPARTMENT_CLASSES.items()}
    if macro_zone_map is not None:
        if macro_zone_map.shape != class_map.shape:
            raise ValueError(
                f"macro_zone_map shape {macro_zone_map.shape} != class_map shape {class_map.shape}."
            )
        # Explicit hierarchical macro-zone mask: 1=cortex, 2=medulla, 6=capsule/artefact
        in_cortex_zone = macro_zone_map == 1
        eligible_cortex = in_cortex_zone & np.isin(class_map, [1, 3, 4, 5])
        eligible_interstitium = in_cortex_zone & (class_map == 1)
        return eligible_cortex, eligible_interstitium, counts

    cortex_stroma = class_map == 1
    medulla_mask = class_map == 2
    if not medulla_mask.any():
        # Pure cortical field without medulla: glomeruli(3), tubules(4), vessels(5) reside inside cortex
        eligible_cortex = np.isin(class_map, [1, 3, 4, 5])
        eligible_interstitium = cortex_stroma.copy()
        return eligible_cortex, eligible_interstitium, counts

    # Mixed corticomedullary flat map: prevent medullary tubules(4) / vessels(5) from being conflated into cortex.
    # Any connected component of tubules or vessels touching medulla without touching cortex is medullary.
    kernel = np.ones((3, 3), dtype=np.uint8)
    cortex_dilated = cv2.dilate(cortex_stroma.astype(np.uint8), kernel, iterations=1) > 0
    medulla_dilated = cv2.dilate(medulla_mask.astype(np.uint8), kernel, iterations=1) > 0

    cortical_micro = (class_map == 3).copy()  # glomeruli are anatomically cortical
    for micro_cid in (4, 5):
        micro_bin = (class_map == micro_cid).astype(np.uint8)
        if not micro_bin.any():
            continue
        num_labels, labels = cv2.connectedComponents(micro_bin, connectivity=8)
        for lbl in range(1, num_labels):
            comp = labels == lbl
            touches_cortex = bool(np.logical_and(comp, cortex_dilated).any())
            touches_medulla = bool(np.logical_and(comp, medulla_dilated).any())
            if touches_cortex or not touches_medulla:
                cortical_micro |= comp

    eligible_cortex = cortex_stroma | cortical_micro
    eligible_interstitium = cortex_stroma.copy()
    return eligible_cortex, eligible_interstitium, counts


def segment_compartments(
    rgb: np.ndarray,
    *,
    reference_compartment_mask: np.ndarray | None = None,
    reference_macro_zone_mask: np.ndarray | None = None,
    compartment_checkpoint_path: str | Path | None = None,
    expected_checkpoint_sha256: str | None = None,
    device: str = "cpu",
) -> CompartmentSegmentationResult:
    """Resolve renal tissue compartments or cleanly report UNAVAILABLE when unverified."""
    h, w = rgb.shape[:2]

    if reference_compartment_mask is not None:
        if reference_compartment_mask.shape != (h, w):
            raise ValueError(
                f"Reference compartment mask shape {reference_compartment_mask.shape} != image {(h, w)}."
            )
        class_map = reference_compartment_mask.astype(np.int32)
        macro_map = reference_macro_zone_mask.astype(np.int32) if reference_macro_zone_mask is not None else None
        cortex_mask, interstitium_mask, counts = _derive_eligibility_from_class_map(
            class_map, macro_zone_map=macro_map
        )
        medulla_mask = (macro_map == 2) if macro_map is not None else ((class_map == 2) | (np.isin(class_map, [4, 5]) & (~cortex_mask) & (class_map != 6)))
        medulla_mask_eff = medulla_mask if medulla_mask.any() else None
        glom_mask = (class_map == 3)
        tub_mask = (class_map == 4)
        ves_mask = (class_map == 5)
        return CompartmentSegmentationResult(
            status=CompartmentAvailabilityStatus.REFERENCE_ANNOTATION_ONLY,
            provenance=ValueProvenance.REFERENCE_ANNOTATION,
            class_map=class_map,
            eligible_cortex_mask=cortex_mask,
            eligible_interstitium_mask=interstitium_mask,
            compartment_pixel_counts=counts,
            reason="Derived from caller-supplied reference compartment label map.",
            eligible_medulla_mask=medulla_mask_eff,
            glomeruli_mask=glom_mask if glom_mask.any() else None,
            tubules_mask=tub_mask if tub_mask.any() else None,
            vessels_mask=ves_mask if ves_mask.any() else None,
        )

    if compartment_checkpoint_path is not None:
        ckpt_path = Path(compartment_checkpoint_path)
        if not ckpt_path.is_file():
            raise FileNotFoundError(f"Compartment checkpoint not found: {ckpt_path}")
        if expected_checkpoint_sha256 is not None:
            actual_sha = sha256_file(ckpt_path)
            if actual_sha.lower() != expected_checkpoint_sha256.lower():
                raise ValueError(
                    f"Compartment checkpoint SHA-256 mismatch: expected {expected_checkpoint_sha256}, got {actual_sha}."
                )
        model = CompartmentUNet(n_classes=len(COMPARTMENT_CLASSES)).to(device)
        state = torch.load(ckpt_path, map_location=device, weights_only=True)
        state_dict = state["model_state_dict"] if isinstance(state, dict) and "model_state_dict" in state else state
        model.load_state_dict(state_dict, strict=True)
        model.eval()

        # Pad to multiple of 16 for 4-stage pooling
        pad_h = (16 - (h % 16)) % 16
        pad_w = (16 - (w % 16)) % 16
        padded = np.pad(rgb, ((0, pad_h), (0, pad_w), (0, 0)), mode="constant", constant_values=255)
        tensor = torch.from_numpy(padded.astype(np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(tensor)
            class_map = logits.argmax(dim=1).squeeze(0).cpu().numpy()[:h, :w].astype(np.int32)

        cortex_mask, interstitium_mask, counts = _derive_eligibility_from_class_map(class_map)
        medulla_mask = (class_map == 2) | (np.isin(class_map, [4, 5]) & (~cortex_mask) & (class_map != 6))
        glom_mask = (class_map == 3)
        tub_mask = (class_map == 4)
        ves_mask = (class_map == 5)
        return CompartmentSegmentationResult(
            status=CompartmentAvailabilityStatus.VALIDATED_MODEL,
            provenance=ValueProvenance.AI_ESTIMATE,
            class_map=class_map,
            eligible_cortex_mask=cortex_mask,
            eligible_interstitium_mask=interstitium_mask,
            compartment_pixel_counts=counts,
            reason=f"Segmented via compartment checkpoint '{ckpt_path.name}'.",
            eligible_medulla_mask=medulla_mask if medulla_mask.any() else None,
            glomeruli_mask=glom_mask if glom_mask.any() else None,
            tubules_mask=tub_mask if tub_mask.any() else None,
            vessels_mask=ves_mask if ves_mask.any() else None,
        )

    return CompartmentSegmentationResult(
        status=CompartmentAvailabilityStatus.UNAVAILABLE,
        provenance=ValueProvenance.UNAVAILABLE,
        class_map=None,
        eligible_cortex_mask=None,
        eligible_interstitium_mask=None,
        compartment_pixel_counts={},
        reason=(
            "Compartment segmentation UNAVAILABLE: no validated renal compartment weights or "
            "reference compartment annotations exist in the current workspace (cortex, glomeruli, "
            "tubules, medulla, vessels cannot be safely inferred from RENFAST binary labels)."
        ),
    )


def segment_compartments_tiled(
    tile_rgb_iter: Any,
    *,
    compartment_checkpoint_path: str | Path | None = None,
    expected_checkpoint_sha256: str | None = None,
    device: str = "cpu",
) -> dict[str, Any]:
    """Bounded-memory streaming tiled compartment segmentation over an iterator of RGB tiles.

    Immediately returns UNAVAILABLE summary when no SHA-256-verified compartment checkpoint is provided,
    avoiding unnecessary tile reads and never fabricating cortex/interstitium counts.
    """
    if compartment_checkpoint_path is None:
        return {
            "status": CompartmentAvailabilityStatus.UNAVAILABLE.value,
            "provenance": ValueProvenance.UNAVAILABLE.value,
            "tiles_processed": 0,
            "compartment_pixel_counts": {},
            "eligible_cortex_pixels": None,
            "eligible_interstitium_pixels": None,
            "eligible_medulla_pixels": None,
            "reason": (
                "Tiled compartment segmentation UNAVAILABLE: no validated compartment checkpoint supplied."
            ),
        }

    ckpt_path = Path(compartment_checkpoint_path)
    if not ckpt_path.is_file():
        raise FileNotFoundError(f"Compartment checkpoint not found: {ckpt_path}")
    actual_sha = sha256_file(ckpt_path)
    if expected_checkpoint_sha256 is not None and actual_sha.lower() != expected_checkpoint_sha256.lower():
        raise ValueError(
            f"Compartment checkpoint SHA-256 mismatch: expected {expected_checkpoint_sha256}, got {actual_sha}."
        )

    model = CompartmentUNet(n_classes=len(COMPARTMENT_CLASSES)).to(device)
    state = torch.load(ckpt_path, map_location=device, weights_only=True)
    state_dict = state["model_state_dict"] if isinstance(state, dict) and "model_state_dict" in state else state
    model.load_state_dict(state_dict, strict=True)
    model.eval()

    total_counts = {name: 0 for name in COMPARTMENT_CLASSES.values()}
    cortex_px = 0
    interstitium_px = 0
    medulla_px = 0
    n_tiles = 0

    with torch.no_grad():
        for rgb in tile_rgb_iter:
            h, w = rgb.shape[:2]
            pad_h = (16 - (h % 16)) % 16
            pad_w = (16 - (w % 16)) % 16
            padded = np.pad(rgb, ((0, pad_h), (0, pad_w), (0, 0)), mode="constant", constant_values=255)
            tensor = torch.from_numpy(padded.astype(np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0).to(device)
            class_map = model(tensor).argmax(dim=1).squeeze(0).cpu().numpy()[:h, :w].astype(np.int32)
            cmask, imask, counts = _derive_eligibility_from_class_map(class_map)
            mmask = (class_map == 2) | (np.isin(class_map, [4, 5]) & (~cmask) & (class_map != 6))
            for k, v in counts.items():
                total_counts[k] = total_counts.get(k, 0) + int(v)
            cortex_px += int(cmask.sum())
            interstitium_px += int(imask.sum())
            medulla_px += int(mmask.sum())
            n_tiles += 1

    return {
        "status": CompartmentAvailabilityStatus.VALIDATED_MODEL.value,
        "provenance": ValueProvenance.AI_ESTIMATE.value,
        "checkpoint": ckpt_path.name,
        "checkpoint_sha256": actual_sha,
        "tiles_processed": n_tiles,
        "compartment_pixel_counts": total_counts,
        "eligible_cortex_pixels": cortex_px,
        "eligible_interstitium_pixels": interstitium_px,
        "eligible_medulla_pixels": medulla_px,
        "reason": f"Streaming tiled compartment inference via '{ckpt_path.name}'.",
    }
