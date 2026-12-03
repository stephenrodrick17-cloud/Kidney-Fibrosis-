"""Stage V3-B — Hardware-Aware, Permission-Gated Renal Compartment Training Framework.

Designed specifically for 4 GB VRAM GPUs (verified RTX 3050 Laptop GPU):
- Supports U-Net (`compartment_unet`), Attention U-Net (`attention_unet`), U-Net++ (`unet_plus_plus`),
  DeepLabV3 (`deeplabv3`), and MONAI UNet (`monai_unet`, using installed MONAI 1.5.2).
- Supports mutually-exclusive multi-class (CrossEntropy + Soft Dice) AND overlapping multi-label
  hierarchical heads (BCEWithLogits + Soft Dice).
- Enforces `DatasetRegistry.assert_training_eligible()` and `verify_split_leakage(group_key='patient_id')`
  BEFORE any optimization step.
- Supports `torch.amp` FP16 mixed precision + gradient accumulation (`grad_accum_steps`).
- Computes per-class Dice, IoU, precision, recall, confusion matrix, patient-macro metrics,
  deterministic seeds, and SHA-256 checkpoint verification.

CRITICAL GOVERNANCE NOTE:
This module provides reusable training & evaluation infrastructure ONLY.
Do NOT train production/biological models until legally cleared, calibrated, multi-pathologist
adjudicated renal compartment datasets are registered and approved (Stage V3-E -> V3-F gate).
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

from dataset_registry import DatasetRegistry, verify_split_leakage
from fibrosis_segmentation.architectures import (
    AttentionUNet,
    DeepLabV3Wrapper,
    UNetPlusPlus,
    count_parameters,
)
from provenance import sha256_file
from tissue_segmentation.compartments import COMPARTMENT_CLASSES, CompartmentUNet


@dataclass(frozen=True)
class CompartmentTrainingConfig:
    dataset_id: str
    architecture: str = "attention_unet"  # compartment_unet, attention_unet, unet_plus_plus, deeplabv3, monai_unet
    n_classes: int = 7
    base_channels: int = 32
    multilabel: bool = False  # True for overlapping hierarchical micro-structure masks
    class_weights: tuple[float, ...] | None = None
    learning_rate: float = 5e-4
    weight_decay: float = 1e-4
    batch_size: int = 2  # 4 GB VRAM safe default for 512x512 tiles
    grad_accum_steps: int = 4  # effective batch size = 8
    use_amp: bool = True  # automatic FP16 on CUDA
    max_epochs: int = 30
    patience: int = 6
    seed: int = 20261119
    device: str = "cpu"
    group_key: str = "patient_id"
    allow_research_only_unlicensed: bool = False
    synthetic_smoke_test_only: bool = False  # Explicitly marks unit-test-only synthetic runs


def build_compartment_model(
    architecture: str,
    *,
    n_classes: int = 7,
    base_channels: int = 32,
) -> nn.Module:
    """Instantiate a candidate multi-class/multi-label renal compartment architecture."""
    key = architecture.strip().lower()
    if key in {"compartment_unet", "unet"}:
        return CompartmentUNet(n_classes=n_classes, base_channels=base_channels)
    if key in {"attention_unet", "att_unet"}:
        return AttentionUNet(base_channels=base_channels, n_classes=n_classes)
    if key in {"unet_plus_plus", "unet++"}:
        return UNetPlusPlus(base_channels=base_channels, n_classes=n_classes)
    if key in {"deeplabv3", "deeplabv3_plus"}:
        return DeepLabV3Wrapper(n_classes=n_classes, pretrained_backbone=False)
    if key in {"monai_unet", "monai"}:
        from monai.networks.nets import UNet as MonaiUNet

        return MonaiUNet(
            spatial_dims=2,
            in_channels=3,
            out_channels=n_classes,
            channels=(base_channels, base_channels * 2, base_channels * 4, base_channels * 8),
            strides=(2, 2, 2),
            num_res_units=2,
        )
    raise ValueError(f"Unsupported compartment architecture '{architecture}'.")


class MultiClassDiceCELoss(nn.Module):
    """Combined class-weighted Cross-Entropy + Multi-Class Soft Dice loss."""

    def __init__(self, n_classes: int, class_weights: Sequence[float] | None = None, smooth: float = 1e-5) -> None:
        super().__init__()
        self.n_classes = n_classes
        self.smooth = smooth
        weight_t = torch.tensor(class_weights, dtype=torch.float32) if class_weights is not None else None
        self.register_buffer("class_weights", weight_t)

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        ce = F.cross_entropy(logits, targets.long(), weight=self.class_weights)
        probs = torch.softmax(logits, dim=1)
        one_hot = F.one_hot(targets.long(), num_classes=self.n_classes).permute(0, 3, 1, 2).float()
        dims = (0, 2, 3)
        inter = (probs * one_hot).sum(dim=dims)
        denom = probs.sum(dim=dims) + one_hot.sum(dim=dims)
        dice_per_class = (2.0 * inter + self.smooth) / (denom + self.smooth)
        dice_loss = 1.0 - dice_per_class.mean()
        return 0.5 * ce + 0.5 * dice_loss


class MultiLabelBCEDiceLoss(nn.Module):
    """Combined BCEWithLogits + Multi-Label Soft Dice loss for overlapping biological structures."""

    def __init__(self, smooth: float = 1e-5) -> None:
        super().__init__()
        self.smooth = smooth

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce = F.binary_cross_entropy_with_logits(logits, targets.float())
        probs = torch.sigmoid(logits)
        dims = (0, 2, 3)
        inter = (probs * targets.float()).sum(dim=dims)
        denom = probs.sum(dim=dims) + targets.float().sum(dim=dims)
        dice = (2.0 * inter + self.smooth) / (denom + self.smooth)
        return 0.5 * bce + 0.5 * (1.0 - dice.mean())


def compute_multiclass_metrics(
    preds: np.ndarray,
    targets: np.ndarray,
    *,
    n_classes: int = 7,
    class_names: dict[int, str] | None = None,
    patient_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Compute per-class Dice, IoU, precision, recall, confusion matrix & patient-macro metrics."""
    names = class_names or {i: COMPARTMENT_CLASSES.get(i, f"class_{i}") for i in range(n_classes)}
    p_flat = preds.reshape(-1).astype(np.int64)
    t_flat = targets.reshape(-1).astype(np.int64)
    cm = np.zeros((n_classes, n_classes), dtype=np.int64)
    valid = (t_flat >= 0) & (t_flat < n_classes) & (p_flat >= 0) & (p_flat < n_classes)
    np.add.at(cm, (t_flat[valid], p_flat[valid]), 1)

    per_class: dict[str, dict[str, float | int | None]] = {}
    dices: list[float] = []
    ious: list[float] = []
    for c in range(n_classes):
        tp = int(cm[c, c])
        fp = int(cm[:, c].sum() - tp)
        fn = int(cm[c, :].sum() - tp)
        support = tp + fn
        if support == 0 and fp == 0:
            dice = iou = prec = rec = None
        else:
            dice = float((2.0 * tp) / (2.0 * tp + fp + fn)) if (2 * tp + fp + fn) > 0 else 0.0
            iou = float(tp / (tp + fp + fn)) if (tp + fp + fn) > 0 else 0.0
            prec = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
            rec = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
            dices.append(dice)
            ious.append(iou)
        per_class[names.get(c, f"class_{c}")] = {
            "support_pixels": support,
            "dice": round(dice, 4) if dice is not None else None,
            "iou": round(iou, 4) if iou is not None else None,
            "precision": round(prec, 4) if prec is not None else None,
            "recall": round(rec, 4) if rec is not None else None,
        }

    patient_macro_dice: float | None = None
    patient_macro_iou: float | None = None
    if patient_ids is not None and len(patient_ids) == preds.shape[0]:
        by_pat: dict[str, list[int]] = {}
        for idx, pid in enumerate(patient_ids):
            by_pat.setdefault(str(pid), []).append(idx)
        pat_dices: list[float] = []
        pat_ious: list[float] = []
        for idxs in by_pat.values():
            sub = compute_multiclass_metrics(
                preds[idxs], targets[idxs], n_classes=n_classes, class_names=names, patient_ids=None
            )
            if sub["macro_dice"] is not None:
                pat_dices.append(float(sub["macro_dice"]))
            if sub["macro_iou"] is not None:
                pat_ious.append(float(sub["macro_iou"]))
        patient_macro_dice = round(float(np.mean(pat_dices)), 4) if pat_dices else None
        patient_macro_iou = round(float(np.mean(pat_ious)), 4) if pat_ious else None

    return {
        "macro_dice": round(float(np.mean(dices)), 4) if dices else None,
        "macro_iou": round(float(np.mean(ious)), 4) if ious else None,
        "patient_macro_dice": patient_macro_dice,
        "patient_macro_iou": patient_macro_iou,
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
    }


def _set_deterministic(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class CompartmentTrainer:
    """Permission-gated, patient-split-verified, 4 GB VRAM-safe renal compartment trainer."""

    def __init__(self, config: CompartmentTrainingConfig, registry: DatasetRegistry | None = None) -> None:
        self.config = config
        self.registry = registry or DatasetRegistry()

    def train(
        self,
        *,
        train_images: np.ndarray,  # (N, H, W, 3)
        train_masks: np.ndarray,   # (N, H, W) int OR (N, C, H, W) float if multilabel=True
        val_images: np.ndarray,
        val_masks: np.ndarray,
        split_metadata: dict[str, list[dict[str, Any]]],
        output_dir: str | Path,
        val_patient_ids: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        # Gate 1: Dataset permission, annotation tier, stain & calibration gate
        rec = self.registry.assert_training_eligible(
            self.config.dataset_id,
            allow_research_only_unlicensed=self.config.allow_research_only_unlicensed,
        )

        # Gate 2: Zero patient / slide / hash leakage across splits
        leakage = verify_split_leakage(split_metadata, group_key=self.config.group_key)
        if not leakage["leakage_free"]:
            raise ValueError(f"Compartment training aborted due to split leakage: {leakage}")

        _set_deterministic(self.config.seed)
        device = torch.device(self.config.device)
        amp_enabled = bool(self.config.use_amp and device.type == "cuda")

        x_tr = torch.from_numpy(train_images.astype(np.float32) / (255.0 if train_images.max() > 1.0 else 1.0)).permute(0, 3, 1, 2)
        x_val = torch.from_numpy(val_images.astype(np.float32) / (255.0 if val_images.max() > 1.0 else 1.0)).permute(0, 3, 1, 2)
        if self.config.multilabel:
            y_tr = torch.from_numpy(train_masks.astype(np.float32))
            y_val = torch.from_numpy(val_masks.astype(np.float32))
            loss_fn: nn.Module = MultiLabelBCEDiceLoss().to(device)
        else:
            y_tr = torch.from_numpy(train_masks.astype(np.int64))
            y_val = torch.from_numpy(val_masks.astype(np.int64))
            loss_fn = MultiClassDiceCELoss(self.config.n_classes, self.config.class_weights).to(device)

        train_loader = DataLoader(TensorDataset(x_tr, y_tr), batch_size=self.config.batch_size, shuffle=True)
        val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=self.config.batch_size, shuffle=False)

        model = build_compartment_model(
            self.config.architecture,
            n_classes=self.config.n_classes,
            base_channels=self.config.base_channels,
        ).to(device)
        total_params, trainable_params = count_parameters(model)

        optimizer = torch.optim.AdamW(
            model.parameters(),
            lr=self.config.learning_rate,
            weight_decay=self.config.weight_decay,
        )
        scaler = torch.amp.GradScaler("cuda", enabled=amp_enabled)

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        ckpt_path = out_path / f"compartment_{self.config.architecture}_best.pt"

        best_score = -1.0
        best_epoch = 0
        no_improve = 0
        best_metrics: dict[str, Any] = {}
        history: list[dict[str, Any]] = []
        accum = max(1, int(self.config.grad_accum_steps))

        for epoch in range(1, self.config.max_epochs + 1):
            model.train()
            optimizer.zero_grad(set_to_none=True)
            tr_losses: list[float] = []
            for step, (xb, yb) in enumerate(train_loader, start=1):
                xb, yb = xb.to(device), yb.to(device)
                with torch.amp.autocast(device_type=device.type, enabled=amp_enabled):
                    logits = model(xb)
                    loss = loss_fn(logits, yb) / accum
                scaler.scale(loss).backward()
                tr_losses.append(float(loss.item() * accum))
                if step % accum == 0 or step == len(train_loader):
                    scaler.step(optimizer)
                    scaler.update()
                    optimizer.zero_grad(set_to_none=True)

            model.eval()
            val_preds: list[np.ndarray] = []
            val_tgts: list[np.ndarray] = []
            with torch.no_grad():
                for xb, yb in val_loader:
                    xb = xb.to(device)
                    logits = model(xb)
                    if self.config.multilabel:
                        preds_np = (torch.sigmoid(logits) >= 0.5).cpu().numpy().astype(np.int64)
                    else:
                        preds_np = logits.argmax(dim=1).cpu().numpy().astype(np.int64)
                    val_preds.append(preds_np)
                    val_tgts.append(yb.cpu().numpy().astype(np.int64))

            preds_all = np.concatenate(val_preds, axis=0)
            tgts_all = np.concatenate(val_tgts, axis=0)

            if self.config.multilabel:
                inter = np.logical_and(preds_all > 0, tgts_all > 0).sum(axis=(0, 2, 3))
                denom = (preds_all > 0).sum(axis=(0, 2, 3)) + (tgts_all > 0).sum(axis=(0, 2, 3))
                c_dices = [float((2.0 * i) / d) if d > 0 else 1.0 for i, d in zip(inter, denom)]
                val_metrics = {
                    "macro_dice": round(float(np.mean(c_dices)), 4),
                    "per_channel_dice": [round(x, 4) for x in c_dices],
                }
                score = float(val_metrics["macro_dice"])
            else:
                val_metrics = compute_multiclass_metrics(
                    preds_all,
                    tgts_all,
                    n_classes=self.config.n_classes,
                    patient_ids=val_patient_ids,
                )
                score = float(val_metrics["patient_macro_dice"] or val_metrics["macro_dice"] or 0.0)

            history.append({"epoch": epoch, "train_loss": round(float(np.mean(tr_losses)), 5), "val_score": score})

            if score > best_score:
                best_score = score
                best_epoch = epoch
                best_metrics = val_metrics
                no_improve = 0
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "architecture": self.config.architecture,
                        "n_classes": self.config.n_classes,
                        "base_channels": self.config.base_channels,
                        "multilabel": self.config.multilabel,
                        "best_epoch": best_epoch,
                        "best_val_score": best_score,
                        "seed": self.config.seed,
                        "dataset_id": rec.dataset_id,
                        "synthetic_smoke_test_only": self.config.synthetic_smoke_test_only,
                    },
                    ckpt_path,
                )
            else:
                no_improve += 1
                if no_improve >= self.config.patience:
                    break

        summary = {
            "status": "completed_synthetic_smoke_test" if self.config.synthetic_smoke_test_only else "completed",
            "biologically_validated": False,
            "config": asdict(self.config),
            "dataset_id": rec.dataset_id,
            "leakage_report": leakage,
            "total_params": total_params,
            "trainable_params": trainable_params,
            "best_epoch": best_epoch,
            "best_val_score": best_score,
            "best_metrics": best_metrics,
            "checkpoint_path": str(ckpt_path),
            "checkpoint_sha256": sha256_file(ckpt_path),
            "history": history,
        }
        (out_path / "compartment_training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        return summary
