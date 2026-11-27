"""Deep endotype model: cell images -> CNN embeddings -> Set Transformer -> + TNF kinetics + ferritin -> 3 logits.

With wide=True the logits also get a linear term on the extra (ferritin, TNF) features, which can be started
from a fitted logistic regression (init_wide). The deep branch then learns a correction on top of a strong
linear model instead of having to rediscover it from a few hundred patients.
"""
from __future__ import annotations

from typing import List

import numpy as np
import torch
from torch import nn

from .contrastive import CellEncoder
from .set_transformer import SetEncoder


class EndotypeNet(nn.Module):
    def __init__(self, encoder: CellEncoder, extra_dim: int, n_classes: int = 3, dim: int = 64,
                 heads: int = 4, num_inds: int = 16, freeze_encoder: bool = False, wide: bool = False):
        super().__init__()
        self.encoder = encoder
        if freeze_encoder:
            for p in self.encoder.parameters():
                p.requires_grad_(False)
        self.set_enc = SetEncoder(encoder.emb, dim, heads, num_inds, layers=1)
        self.head = nn.Sequential(nn.Linear(dim + extra_dim, 64), nn.ReLU(), nn.Dropout(0.1), nn.Linear(64, n_classes))
        self.wide = nn.Linear(extra_dim, n_classes) if wide else None
        if wide:
            nn.init.zeros_(self.head[-1].weight)
            nn.init.zeros_(self.head[-1].bias)

    def init_wide(self, coef: np.ndarray, intercept: np.ndarray) -> None:
        """Copy a multinomial logistic regression fitted on the same (standardised) extra features."""
        with torch.no_grad():
            self.wide.weight.copy_(torch.as_tensor(coef, dtype=torch.float32))
            self.wide.bias.copy_(torch.as_tensor(intercept, dtype=torch.float32))

    def forward(self, imgs: torch.Tensor, extra: torch.Tensor) -> torch.Tensor:
        B, N = imgs.shape[:2]
        e = self.encoder(imgs.reshape(B * N, *imgs.shape[2:])).reshape(B, N, -1)
        out = self.head(torch.cat([self.set_enc(e), extra], -1))
        return out if self.wide is None else out + self.wide(extra)


def train_endotype_net(net: EndotypeNet, imgs: np.ndarray, extra: np.ndarray, y: np.ndarray, epochs: int = 20,
                       batch: int = 16, lr: float = 1e-3, seed: int = 0, class_weight: bool = True,
                       verbose: bool = False) -> List[float]:
    torch.manual_seed(seed)
    X = torch.as_tensor(imgs)
    E = torch.as_tensor(extra, dtype=torch.float32)
    Y = torch.as_tensor(y, dtype=torch.long)
    w = None
    if class_weight:
        cnt = np.bincount(y, minlength=3).astype(float)
        w = torch.as_tensor(cnt.sum() / (3 * np.maximum(cnt, 1)), dtype=torch.float32)
    lossf = nn.CrossEntropyLoss(weight=w)
    opt = torch.optim.Adam([p for p in net.parameters() if p.requires_grad], lr=lr, weight_decay=1e-4)
    hist = []
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(X.shape[0])
        tot = 0.0
        for i in range(0, X.shape[0], batch):
            idx = perm[i:i + batch]
            loss = lossf(net(X[idx], E[idx]), Y[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += float(loss.detach()) * idx.numel()
        hist.append(tot / X.shape[0])
        if verbose:
            print(f"endotype epoch {ep}: {hist[-1]:.3f}")
    return hist


@torch.no_grad()
def predict_proba(net: EndotypeNet, imgs: np.ndarray, extra: np.ndarray, batch: int = 32) -> np.ndarray:
    net.eval()
    out = []
    for i in range(0, imgs.shape[0], batch):
        out.append(torch.softmax(net(torch.as_tensor(imgs[i:i + batch]),
                                     torch.as_tensor(extra[i:i + batch], dtype=torch.float32)), -1).numpy())
    return np.concatenate(out)
