r"""Bootstrap particle filter (sequential importance resampling).

    x_k ~ p(x_k | x_{k-1}, u_k)   (transition, e.g. Euler-Maruyama step of the learned SDE)
    w_k ∝ w_{k-1} p(y_k | x_k)
    resample (systematic) when ESS = 1 / sum w^2 < ess_frac * N

Returns filtered means/covariances and the log marginal likelihood estimate
log p(y_{1:K}) = sum_k log( sum_i w_{k-1}^i p(y_k | x_k^i) ).
"""
from __future__ import annotations

from typing import Callable, Optional

import numpy as np


def systematic_resample(w: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n = w.size
    pos = (rng.random() + np.arange(n)) / n
    return np.minimum(np.searchsorted(np.cumsum(w), pos), n - 1)


def particle_filter(y: np.ndarray, x0_sampler: Callable[[int, np.random.Generator], np.ndarray],
                    transition: Callable[[np.ndarray, int, np.random.Generator], np.ndarray],
                    loglik: Callable[[np.ndarray, np.ndarray], np.ndarray],
                    n_particles: int = 512, ess_frac: float = 0.5,
                    rng: Optional[np.random.Generator] = None) -> dict:
    rng = np.random.default_rng() if rng is None else rng
    X = x0_sampler(n_particles, rng)
    logw = np.full(n_particles, -np.log(n_particles))
    K = len(y)
    means = np.empty((K, X.shape[1]))
    covs = np.empty((K, X.shape[1], X.shape[1]))
    ess = np.empty(K)
    log_ml = 0.0
    for k in range(K):
        if k > 0:
            X = transition(X, k, rng)
        ll = np.nan_to_num(loglik(X, y[k]), nan=-np.inf)
        a = logw + ll
        m = a.max()
        inc = m + np.log(np.exp(a - m).sum())
        log_ml += inc
        logw = a - inc
        w = np.exp(logw)
        means[k] = w @ X
        d = X - means[k]
        covs[k] = (d * w[:, None]).T @ d
        ess[k] = 1.0 / np.sum(w**2)
        if ess[k] < ess_frac * n_particles:
            idx = systematic_resample(w, rng)
            X = X[idx]
            logw = np.full(n_particles, -np.log(n_particles))
    return {"mean": means, "cov": covs, "ess": ess, "log_marginal": float(log_ml), "particles": X,
            "weights": np.exp(logw)}
