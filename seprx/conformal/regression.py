r"""Conformal intervals for continuous outputs (e.g. time-to-shock).

Split conformal (absolute residual), normalised split conformal
(|y - yhat| / sigma_hat), and CQR (Romano, Patterson & Candès 2019):

    CQR score  E_i = max(q_lo(x_i) - y_i, y_i - q_hi(x_i))
    interval   [q_lo(x) - Q, q_hi(x) + Q],   Q = Quantile(E, ceil((n+1)(1-a))/n)

Used to *calibrate* the Bayesian credible intervals of the tipping forecaster on
held-out (simulated or Phase-3) patients: the posterior is a model, the conformal
layer makes the coverage claim model-free.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .classification import conformal_quantile


@dataclass
class SplitConformalRegressor:
    alpha: float = 0.1
    normalized: bool = False
    Q: float = np.nan

    def fit(self, y, yhat, sigma=None):
        r = np.abs(np.asarray(y) - np.asarray(yhat))
        if self.normalized:
            r = r / np.asarray(sigma)
        self.Q = conformal_quantile(r, self.alpha)
        return self

    def interval(self, yhat, sigma=None):
        w = self.Q * (np.asarray(sigma) if self.normalized else 1.0)
        return np.asarray(yhat) - w, np.asarray(yhat) + w


@dataclass
class CQR:
    alpha: float = 0.1
    Q: float = np.nan

    def fit(self, y, q_lo, q_hi):
        y, q_lo, q_hi = map(np.asarray, (y, q_lo, q_hi))
        self.Q = conformal_quantile(np.maximum(q_lo - y, y - q_hi), self.alpha)
        return self

    def interval(self, q_lo, q_hi):
        return np.asarray(q_lo) - self.Q, np.asarray(q_hi) + self.Q
