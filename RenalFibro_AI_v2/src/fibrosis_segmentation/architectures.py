"""Module C — Fibrosis segmentation architectures (baseline parity + modern comparators)."""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.models.segmentation import deeplabv3_resnet50


class DoubleConv(nn.Module):
    """Exact attribute-compatible DoubleConv matching frozen RENFAST checkpoint_best.pt."""

    def __init__(self, in_channels: int, out_channels: int, dropout_p: float = 0.0) -> None:
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
        )
        self.dropout = nn.Dropout2d(p=dropout_p) if dropout_p > 0.0 else None

    def forward(self, value: torch.Tensor) -> torch.Tensor:
        out = self.layers(value)
        if self.dropout is not None:
            out = self.dropout(out)
        return out


class UNetBaseline(nn.Module):
    """Exact 7,760,097-parameter 4-stage U-Net matching frozen RENFAST baseline weights."""

    def __init__(self, dropout_p: float = 0.0) -> None:
        super().__init__()
        self.encoder1 = DoubleConv(3, 32, dropout_p=0.0)
        self.encoder2 = DoubleConv(32, 64, dropout_p=0.0)
        self.encoder3 = DoubleConv(64, 128, dropout_p=dropout_p)
        self.encoder4 = DoubleConv(128, 256, dropout_p=dropout_p)
        self.bottleneck = DoubleConv(256, 512, dropout_p=dropout_p)
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.up4 = nn.ConvTranspose2d(512, 256, kernel_size=2, stride=2)
        self.decoder4 = DoubleConv(512, 256, dropout_p=dropout_p)
        self.up3 = nn.ConvTranspose2d(256, 128, kernel_size=2, stride=2)
        self.decoder3 = DoubleConv(256, 128, dropout_p=0.0)
        self.up2 = nn.ConvTranspose2d(128, 64, kernel_size=2, stride=2)
        self.decoder2 = DoubleConv(128, 64, dropout_p=0.0)
        self.up1 = nn.ConvTranspose2d(64, 32, kernel_size=2, stride=2)
        self.decoder1 = DoubleConv(64, 32, dropout_p=0.0)
        self.output = nn.Conv2d(32, 1, kernel_size=1)

    def forward(self, value: torch.Tensor) -> torch.Tensor:
        e1 = self.encoder1(value)
        e2 = self.encoder2(self.pool(e1))
        e3 = self.encoder3(self.pool(e2))
        e4 = self.encoder4(self.pool(e3))
        center = self.bottleneck(self.pool(e4))
        d4 = self.decoder4(torch.cat((self.up4(center), e4), dim=1))
        d3 = self.decoder3(torch.cat((self.up3(d4), e3), dim=1))
        d2 = self.decoder2(torch.cat((self.up2(d3), e2), dim=1))
        d1 = self.decoder1(torch.cat((self.up1(d2), e1), dim=1))
        return self.output(d1)


class _BNConvBlock(nn.Module):
    def __init__(self, in_c: int, out_c: int) -> None:
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_c, out_c, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_c, out_c, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class _AttentionGate(nn.Module):
    def __init__(self, f_g: int, f_l: int, f_int: int) -> None:
        super().__init__()
        self.w_g = nn.Sequential(nn.Conv2d(f_g, f_int, kernel_size=1, bias=False), nn.BatchNorm2d(f_int))
        self.w_x = nn.Sequential(nn.Conv2d(f_l, f_int, kernel_size=1, bias=False), nn.BatchNorm2d(f_int))
        self.psi = nn.Sequential(nn.Conv2d(f_int, 1, kernel_size=1, bias=True), nn.Sigmoid())
        self.relu = nn.ReLU(inplace=True)

    def forward(self, g: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        alpha = self.psi(self.relu(self.w_g(g) + self.w_x(x)))
        return x * alpha


class AttentionUNet(nn.Module):
    """Attention U-Net highlighting fine interstitial collagen septa."""

    def __init__(self, base_channels: int = 32, n_classes: int = 1) -> None:
        super().__init__()
        c1, c2, c3, c4, c5 = (
            base_channels,
            base_channels * 2,
            base_channels * 4,
            base_channels * 8,
            base_channels * 16,
        )
        self.pool = nn.MaxPool2d(2)
        self.enc1 = _BNConvBlock(3, c1)
        self.enc2 = _BNConvBlock(c1, c2)
        self.enc3 = _BNConvBlock(c2, c3)
        self.enc4 = _BNConvBlock(c3, c4)
        self.center = _BNConvBlock(c4, c5)

        self.up4 = nn.ConvTranspose2d(c5, c4, 2, stride=2)
        self.att4 = _AttentionGate(c4, c4, c3)
        self.dec4 = _BNConvBlock(c5, c4)

        self.up3 = nn.ConvTranspose2d(c4, c3, 2, stride=2)
        self.att3 = _AttentionGate(c3, c3, c2)
        self.dec3 = _BNConvBlock(c4, c3)

        self.up2 = nn.ConvTranspose2d(c3, c2, 2, stride=2)
        self.att2 = _AttentionGate(c2, c2, c1)
        self.dec2 = _BNConvBlock(c3, c2)

        self.up1 = nn.ConvTranspose2d(c2, c1, 2, stride=2)
        self.att1 = _AttentionGate(c1, c1, max(8, c1 // 2))
        self.dec1 = _BNConvBlock(c2, c1)

        self.out_conv = nn.Conv2d(c1, n_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))
        b = self.center(self.pool(e4))

        g4 = self.up4(b)
        d4 = self.dec4(torch.cat([g4, self.att4(g4, e4)], dim=1))
        g3 = self.up3(d4)
        d3 = self.dec3(torch.cat([g3, self.att3(g3, e3)], dim=1))
        g2 = self.up2(d3)
        d2 = self.dec2(torch.cat([g2, self.att2(g2, e2)], dim=1))
        g1 = self.up1(d2)
        d1 = self.dec1(torch.cat([g1, self.att1(g1, e1)], dim=1))
        return self.out_conv(d1)


class UNetPlusPlus(nn.Module):
    """Nested dense skip-connection UNet++ (Zhou et al.) for irregular fibrotic septa."""

    def __init__(self, base_channels: int = 32, n_classes: int = 1) -> None:
        super().__init__()
        nb = [base_channels, base_channels * 2, base_channels * 4, base_channels * 8]
        self.pool = nn.MaxPool2d(2, 2)
        self.x0_0 = _BNConvBlock(3, nb[0])
        self.x1_0 = _BNConvBlock(nb[0], nb[1])
        self.x2_0 = _BNConvBlock(nb[1], nb[2])
        self.x3_0 = _BNConvBlock(nb[2], nb[3])

        self.x0_1 = _BNConvBlock(nb[0] + nb[1], nb[0])
        self.x1_1 = _BNConvBlock(nb[1] + nb[2], nb[1])
        self.x2_1 = _BNConvBlock(nb[2] + nb[3], nb[2])

        self.x0_2 = _BNConvBlock(nb[0] * 2 + nb[1], nb[0])
        self.x1_2 = _BNConvBlock(nb[1] * 2 + nb[2], nb[1])

        self.x0_3 = _BNConvBlock(nb[0] * 3 + nb[1], nb[0])
        self.final = nn.Conv2d(nb[0], n_classes, kernel_size=1)

    @staticmethod
    def _up(src: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        return F.interpolate(src, size=ref.shape[-2:], mode="bilinear", align_corners=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x0_0 = self.x0_0(x)
        x1_0 = self.x1_0(self.pool(x0_0))
        x0_1 = self.x0_1(torch.cat([x0_0, self._up(x1_0, x0_0)], dim=1))

        x2_0 = self.x2_0(self.pool(x1_0))
        x1_1 = self.x1_1(torch.cat([x1_0, self._up(x2_0, x1_0)], dim=1))
        x0_2 = self.x0_2(torch.cat([x0_0, x0_1, self._up(x1_1, x0_0)], dim=1))

        x3_0 = self.x3_0(self.pool(x2_0))
        x2_1 = self.x2_1(torch.cat([x2_0, self._up(x3_0, x2_0)], dim=1))
        x1_2 = self.x1_2(torch.cat([x1_0, x1_1, self._up(x2_1, x1_0)], dim=1))
        x0_3 = self.x0_3(torch.cat([x0_0, x0_1, x0_2, self._up(x1_2, x0_0)], dim=1))
        return self.final(x0_3)


class DeepLabV3Wrapper(nn.Module):
    """DeepLabV3-ResNet50 wrapper outputting raw `(B, C, H, W)` tensor directly (offline-safe)."""

    def __init__(self, n_classes: int = 1, pretrained_backbone: bool = False) -> None:
        super().__init__()
        self.model = deeplabv3_resnet50(
            weights=None,
            weights_backbone=None if not pretrained_backbone else "DEFAULT",
            num_classes=n_classes,
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # DeepLab uses BatchNorm in ASPP which errors on 1x1 spatial feature maps when batch_size==1 during training;
        # callers in eval or batch_size >= 2 run cleanly.
        return self.model(x)["out"]


def count_parameters(model: nn.Module) -> tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return int(total), int(trainable)


def build_fibrosis_model(architecture: str, **kwargs: object) -> nn.Module:
    key = architecture.strip().lower()
    if key in {"unet_baseline", "unet"}:
        return UNetBaseline(dropout_p=float(kwargs.get("dropout_p", 0.0)))
    if key in {"attention_unet", "att_unet"}:
        return AttentionUNet(
            base_channels=int(kwargs.get("base_channels", 32)),
            n_classes=int(kwargs.get("n_classes", 1)),
        )
    if key in {"unet_plus_plus", "unet++"}:
        return UNetPlusPlus(
            base_channels=int(kwargs.get("base_channels", 32)),
            n_classes=int(kwargs.get("n_classes", 1)),
        )
    if key in {"deeplabv3_plus", "deeplabv3"}:
        return DeepLabV3Wrapper(
            n_classes=int(kwargs.get("n_classes", 1)),
            pretrained_backbone=bool(kwargs.get("pretrained_backbone", False)),
        )
    raise ValueError(f"Unsupported architecture '{architecture}'.")
