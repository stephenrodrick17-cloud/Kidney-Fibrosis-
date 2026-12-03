"""Reproducible, permission-gated and leakage-guarded training framework (Module C)."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from dataset_registry import DatasetRegistry, verify_split_leakage
from fibrosis_segmentation.architectures import build_fibrosis_model, count_parameters
from fibrosis_segmentation.losses import get_loss_fn
from fibrosis_segmentation.metrics import compute_binary_segmentation_metrics
from provenance import sha256_file


@dataclass(frozen=True)
class TrainingConfig:
    dataset_id: str
    architecture: str = "unet_baseline"
    loss_name: str = "bce_dice"
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    batch_size: int = 2
    max_epochs: int = 5
    patience: int = 3
    seed: int = 20261119
    device: str = "cpu"
    threshold: float = 0.5
    group_key: str = "patient_id"
    allow_research_only_unlicensed: bool = False


def _set_deterministic(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class FibrosisTrainer:
    """Enforces DatasetRegistry eligibility + split leakage checks BEFORE fitting any model."""

    def __init__(self, config: TrainingConfig, registry: DatasetRegistry | None = None) -> None:
        self.config = config
        self.registry = registry or DatasetRegistry()

    def train(
        self,
        *,
        train_images: np.ndarray,
        train_masks: np.ndarray,
        val_images: np.ndarray,
        val_masks: np.ndarray,
        split_metadata: dict[str, list[dict[str, Any]]],
        output_dir: str | Path,
    ) -> dict[str, Any]:
        """Run gated training on float/uint8 RGB `(N, H, W, 3)` + binary `(N, H, W)` tensors."""
        # Gate 1: Dataset permission, annotation tier, stain & calibration gate
        rec = self.registry.assert_training_eligible(
            self.config.dataset_id,
            allow_research_only_unlicensed=self.config.allow_research_only_unlicensed,
        )

        # Gate 2: Zero patient / slide leakage across splits
        leakage_report = verify_split_leakage(split_metadata, group_key=self.config.group_key)
        if not leakage_report["leakage_free"]:
            raise ValueError(
                f"Training aborted due to split leakage on '{self.config.group_key}': {leakage_report}"
            )

        _set_deterministic(self.config.seed)
        device = torch.device(self.config.device)

        x_tr = torch.from_numpy(train_images.astype(np.float32) / (255.0 if train_images.max() > 1.0 else 1.0)).permute(
            0, 3, 1, 2
        )
        y_tr = torch.from_numpy((train_masks > 0).astype(np.float32)).unsqueeze(1)
        x_val = torch.from_numpy(val_images.astype(np.float32) / (255.0 if val_images.max() > 1.0 else 1.0)).permute(
            0, 3, 1, 2
        )
        y_val = torch.from_numpy((val_masks > 0).astype(np.float32)).unsqueeze(1)

        train_loader = DataLoader(TensorDataset(x_tr, y_tr), batch_size=self.config.batch_size, shuffle=True)
        val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=self.config.batch_size, shuffle=False)

        model = build_fibrosis_model(self.config.architecture).to(device)
        total_params, trainable_params = count_parameters(model)
        loss_fn = get_loss_fn(self.config.loss_name)
        optimizer = torch.optim.AdamW(
            model.parameters(),
            lr=self.config.learning_rate,
            weight_decay=self.config.weight_decay,
        )

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        ckpt_path = out_path / "checkpoint_best.pt"

        best_dice = -1.0
        best_epoch = 0
        no_improve = 0
        history: list[dict[str, float]] = []

        for epoch in range(1, self.config.max_epochs + 1):
            model.train()
            tr_losses: list[float] = []
            for xb, yb in train_loader:
                xb, yb = xb.to(device), yb.to(device)
                optimizer.zero_grad(set_to_none=True)
                logits = model(xb)
                loss = loss_fn(logits, yb)
                loss.backward()
                optimizer.step()
                tr_losses.append(float(loss.item()))

            model.eval()
            val_dices: list[float] = []
            with torch.no_grad():
                for xb, yb in val_loader:
                    xb = xb.to(device)
                    probs = torch.sigmoid(model(xb)).squeeze(1).cpu().numpy()
                    gt = yb.squeeze(1).cpu().numpy() > 0.5
                    for i in range(probs.shape[0]):
                        m = compute_binary_segmentation_metrics(probs[i] >= self.config.threshold, gt[i])
                        val_dices.append(m.dice)

            mean_loss = float(np.mean(tr_losses)) if tr_losses else 0.0
            mean_val_dice = float(np.mean(val_dices)) if val_dices else 0.0
            history.append({"epoch": epoch, "train_loss": mean_loss, "val_dice": mean_val_dice})

            if mean_val_dice > best_dice:
                best_dice = mean_val_dice
                best_epoch = epoch
                no_improve = 0
                torch.save(
                    {
                        "model_state": model.state_dict(),
                        "architecture": self.config.architecture,
                        "loss_name": self.config.loss_name,
                        "best_epoch": best_epoch,
                        "validation_dice": best_dice,
                        "threshold": self.config.threshold,
                        "seed": self.config.seed,
                        "dataset_id": rec.dataset_id,
                    },
                    ckpt_path,
                )
            else:
                no_improve += 1
                if no_improve >= self.config.patience:
                    break

        summary = {
            "status": "completed",
            "config": asdict(self.config),
            "dataset_id": rec.dataset_id,
            "leakage_report": leakage_report,
            "total_params": total_params,
            "trainable_params": trainable_params,
            "best_epoch": best_epoch,
            "best_val_dice": best_dice,
            "checkpoint_path": str(ckpt_path),
            "checkpoint_sha256": sha256_file(ckpt_path),
            "history": history,
        }
        (out_path / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        return summary
