r"""Synthetic deformability cytometry (ImmunoChip zone A).

Each leukocyte squeezing through a 15 µm constriction is summarised by
    size  d (µm), deformability index DI = long/short axis in the constriction,
    granularity g (internal texture), and its type (neutrophil / lymphocyte / monocyte).
Images are rendered as 24x24 px silhouettes: an ellipse (axes from d and DI)
with a type-specific nucleus (multi-lobed / round / kidney), blur and noise.

All distribution parameters below are *modelling assumptions* used to exercise
the ML pipeline; they must be replaced by measured distributions (Step 4 of the
roadmap: PDMS chip + healthy-donor and patient blood).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np
from scipy.ndimage import gaussian_filter

TYPES = ("neutrophil", "lymphocyte", "monocyte")
IMG = 24


@dataclass(frozen=True)
class CellPopulation:
    frac: tuple = (0.65, 0.25, 0.10)        # N, L, M
    size_mu: tuple = (10.5, 8.0, 13.0)      # µm
    size_sd: tuple = (0.8, 0.7, 1.2)
    di_mu: tuple = (1.45, 1.25, 1.55)       # deformability index in the constriction
    di_sd: tuple = (0.12, 0.08, 0.15)
    gran_mu: tuple = (0.6, 0.2, 0.4)


def population_for(activation: float, responsiveness: float, lymph_frac: float) -> CellPopulation:
    """activation ~ hyper-inflammation (MALS), responsiveness ~ monocyte function (HLA-DR)."""
    lf = float(np.clip(lymph_frac, 0.03, 0.45))
    mf = float(np.clip(0.06 + 0.06 * responsiveness, 0.03, 0.15))
    nf = 1.0 - lf - mf
    return CellPopulation(
        frac=(nf, lf, mf),
        size_mu=(10.5 + 0.8 * activation, 8.0, 13.0 + 0.6 * responsiveness),
        di_mu=(1.45 + 0.15 * activation, 1.25, 1.50 + 0.12 * responsiveness),
    )


def sample_cells(pop: CellPopulation, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
    ty = rng.choice(3, size=n, p=np.asarray(pop.frac) / np.sum(pop.frac))
    size = rng.normal(np.take(pop.size_mu, ty), np.take(pop.size_sd, ty))
    di = np.maximum(1.0, rng.normal(np.take(pop.di_mu, ty), np.take(pop.di_sd, ty)))
    gran = np.clip(rng.normal(np.take(pop.gran_mu, ty), 0.1), 0, 1)
    return {"type": ty, "size": size, "di": di, "gran": gran}


def render(cells: Dict[str, np.ndarray], rng: np.random.Generator, px_per_um: float = 1.2) -> np.ndarray:
    """Vectorised rendering -> float32 array (n, 1, 24, 24) in [0, 1]."""
    n = cells["size"].size
    yy, xx = np.mgrid[0:IMG, 0:IMG].astype(np.float32) - (IMG - 1) / 2
    a = 0.5 * cells["size"] * np.sqrt(cells["di"]) * px_per_um      # long semi-axis (flow direction)
    b = 0.5 * cells["size"] / np.sqrt(cells["di"]) * px_per_um
    ang = rng.normal(0, 0.08, n)
    c, s = np.cos(ang)[:, None, None], np.sin(ang)[:, None, None]
    X = c * xx + s * yy
    Y = -s * xx + c * yy
    body = ((X / a[:, None, None]) ** 2 + (Y / b[:, None, None]) ** 2) <= 1.0
    img = 0.12 + 0.38 * body
    ty = cells["type"]
    # nuclei
    nuc = np.zeros_like(body)
    for k, (dx, dy, r) in enumerate([(-0.45, 0.0, 0.28), (0.0, 0.15, 0.28), (0.45, -0.05, 0.28)]):
        m = ty == 0
        nuc[m] |= ((X[m] - dx * a[m, None, None]) ** 2 + (Y[m] - dy * b[m, None, None]) ** 2
                   <= (r * b[m, None, None] * 1.4) ** 2)
    m = ty == 1
    nuc[m] |= (X[m] / (0.8 * a[m, None, None])) ** 2 + (Y[m] / (0.8 * b[m, None, None])) ** 2 <= 1
    m = ty == 2
    nuc[m] |= (((X[m] + 0.2 * a[m, None, None]) / (0.55 * a[m, None, None])) ** 2
               + (Y[m] / (0.6 * b[m, None, None])) ** 2 <= 1) & ~(
        ((X[m] - 0.35 * a[m, None, None]) / (0.3 * a[m, None, None])) ** 2 + (Y[m] / (0.3 * b[m, None, None])) ** 2 <= 1)
    img = img + 0.4 * (nuc & body)
    tex = rng.random((n, IMG, IMG)).astype(np.float32) * cells["gran"][:, None, None] * 0.25
    img = img + tex * body
    img = gaussian_filter(img, sigma=(0, 0.8, 0.8))
    img = img + 0.03 * rng.standard_normal(img.shape)
    return np.clip(img, 0, 1).astype(np.float32)[:, None]


def handcrafted_features(cells: Dict[str, np.ndarray]) -> Dict[str, float]:
    """Label-free per-sample summary (what a classical pipeline extracts from zone A)."""
    size, di = cells["size"], cells["di"]
    q = lambda v, p: float(np.quantile(v, p))
    H, _, _ = np.histogram2d(size, di, bins=[[0, 9, 11, 13, 30], [1.0, 1.3, 1.45, 1.6, 5.0]])
    H = H / H.sum()
    out = {"size_mean": float(size.mean()), "size_sd": float(size.std()), "di_mean": float(di.mean()),
           "di_sd": float(di.std()), "di_q10": q(di, 0.1), "di_q90": q(di, 0.9),
           "size_q10": q(size, 0.1), "size_q90": q(size, 0.9)}
    out.update({f"h{i}{j}": float(H[i, j]) for i in range(4) for j in range(4)})
    return out
