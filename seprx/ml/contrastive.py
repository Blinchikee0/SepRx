r"""Self-supervised cell encoder (SimCLR, Chen et al. 2020).

No per-cell labels exist (and never will): the encoder is trained so that two
augmented views of the same cell are close and views of different cells are far:

    NT-Xent:  l_i = -log  exp(sim(z_i, z_j)/tau) / sum_{k != i} exp(sim(z_i, z_k)/tau)

Augmentations encode physical invariances of the measurement: flips (the
constriction is symmetric), sub-pixel shifts (cell position in the ROI),
brightness/contrast (illumination drift), sensor noise.
"""
from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn


class CellEncoder(nn.Module):
    def __init__(self, emb: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1, 16, 3, padding=1), nn.BatchNorm2d(16), nn.ReLU(),
            nn.Conv2d(16, 32, 3, stride=2, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Linear(64, emb))
        self.emb = emb

    def forward(self, x):
        return self.net(x)


def augment(x: torch.Tensor) -> torch.Tensor:
    B = x.shape[0]
    flip_h = torch.rand(B, 1, 1, 1) < 0.5
    flip_v = torch.rand(B, 1, 1, 1) < 0.5
    x = torch.where(flip_h, x.flip(-1), x)
    x = torch.where(flip_v, x.flip(-2), x)
    sx, sy = [int(v) for v in torch.randint(-2, 3, (2,))]
    x = torch.roll(x, shifts=(sy, sx), dims=(-2, -1))
    gain = 1 + 0.15 * torch.randn(B, 1, 1, 1)
    bias = 0.05 * torch.randn(B, 1, 1, 1)
    x = x * gain + bias + 0.03 * torch.randn_like(x)
    return x.clamp(0, 1)


def nt_xent(z1: torch.Tensor, z2: torch.Tensor, tau: float = 0.2) -> torch.Tensor:
    z = F.normalize(torch.cat([z1, z2]), dim=1)
    n = z1.shape[0]
    sim = z @ z.T / tau
    sim.fill_diagonal_(float("-inf"))
    target = torch.cat([torch.arange(n, 2 * n), torch.arange(0, n)])
    return F.cross_entropy(sim, target)


class SimCLR(nn.Module):
    def __init__(self, encoder: CellEncoder, proj_dim: int = 32):
        super().__init__()
        self.encoder = encoder
        self.proj = nn.Sequential(nn.Linear(encoder.emb, 64), nn.ReLU(), nn.Linear(64, proj_dim))

    def loss(self, x):
        return nt_xent(self.proj(self.encoder(augment(x))), self.proj(self.encoder(augment(x))))


def pretrain_simclr(encoder: CellEncoder, images: torch.Tensor, epochs: int = 5, batch: int = 256,
                    lr: float = 1e-3, seed: int = 0, verbose: bool = False):
    torch.manual_seed(seed)
    model = SimCLR(encoder)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    hist = []
    for ep in range(epochs):
        perm = torch.randperm(images.shape[0])
        tot, nb = 0.0, 0
        for i in range(0, images.shape[0] - batch + 1, batch):
            loss = model.loss(images[perm[i:i + batch]])
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += float(loss.detach())
            nb += 1
        hist.append(tot / max(nb, 1))
        if verbose:
            print(f"simclr epoch {ep}: {hist[-1]:.3f}")
    return hist
