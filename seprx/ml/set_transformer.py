r"""Set Transformer (Lee et al., ICML 2019) - permutation-invariant aggregation of cells.

    MAB(X, Y) = LN(H + rFF(H)),   H = LN(X + MultiheadAttn(X, Y, Y))
    SAB(X)    = MAB(X, X)                                   O(n^2)
    ISAB(X)   = MAB(X, MAB(I, X)),  I: m learned inducing points   O(n m)
    PMA_k(X)  = MAB(S, rFF(X)),     S: k learned seed vectors     -> pooled set embedding

Why: the order in which ~10^4 leukocytes pass the constriction carries no
information, so the sample representation must be invariant to permutations;
attention lets the model weigh rare sub-populations (e.g. activated monocytes)
instead of averaging them away as a mean-pool would.
"""
from __future__ import annotations

import torch
from torch import nn


class MAB(nn.Module):
    def __init__(self, dim_q: int, dim_k: int, dim: int, heads: int = 4, ln: bool = True):
        super().__init__()
        self.q = nn.Linear(dim_q, dim)
        self.k = nn.Linear(dim_k, dim)
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(dim, dim), nn.ReLU(), nn.Linear(dim, dim))
        self.ln1 = nn.LayerNorm(dim) if ln else nn.Identity()
        self.ln2 = nn.LayerNorm(dim) if ln else nn.Identity()

    def forward(self, X, Y, key_padding_mask=None):
        Q, K = self.q(X), self.k(Y)
        H = self.ln1(Q + self.attn(Q, K, K, key_padding_mask=key_padding_mask, need_weights=False)[0])
        return self.ln2(H + self.ff(H))


class SAB(nn.Module):
    def __init__(self, dim_in, dim, heads=4):
        super().__init__()
        self.mab = MAB(dim_in, dim_in, dim, heads)

    def forward(self, X):
        return self.mab(X, X)


class ISAB(nn.Module):
    def __init__(self, dim_in, dim, heads=4, num_inds=16):
        super().__init__()
        self.I = nn.Parameter(torch.randn(1, num_inds, dim) * 0.1)
        self.mab0 = MAB(dim, dim_in, dim, heads)
        self.mab1 = MAB(dim_in, dim, dim, heads)

    def forward(self, X):
        H = self.mab0(self.I.expand(X.shape[0], -1, -1), X)
        return self.mab1(X, H)


class PMA(nn.Module):
    def __init__(self, dim, heads=4, num_seeds=1):
        super().__init__()
        self.S = nn.Parameter(torch.randn(1, num_seeds, dim) * 0.1)
        self.mab = MAB(dim, dim, dim, heads)

    def forward(self, X):
        return self.mab(self.S.expand(X.shape[0], -1, -1), X)


class SetEncoder(nn.Module):
    def __init__(self, dim_in: int, dim: int = 64, heads: int = 4, num_inds: int = 16, layers: int = 2):
        super().__init__()
        blocks = [ISAB(dim_in, dim, heads, num_inds)] + [ISAB(dim, dim, heads, num_inds) for _ in range(layers - 1)]
        self.enc = nn.Sequential(*blocks)
        self.pool = PMA(dim, heads, 1)

    def forward(self, X):
        return self.pool(self.enc(X)).squeeze(1)
