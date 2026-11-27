"""Probability calibration helpers (temperature scaling, Guo et al. 2017) and expected calibration error."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def _softmax_log(logp: np.ndarray, T: float) -> np.ndarray:
    z = logp / T
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def fit_temperature(probs: np.ndarray, y: np.ndarray) -> float:
    """Single temperature T minimising the NLL of p^(1/T) (renormalised) on a calibration set."""
    logp = np.log(np.clip(probs, 1e-12, 1.0))

    def nll(logT):
        p = _softmax_log(logp, np.exp(logT))
        return -np.mean(np.log(np.clip(p[np.arange(y.size), y], 1e-12, 1.0)))

    return float(np.exp(minimize_scalar(nll, bounds=(-3, 3), method="bounded").x))


def apply_temperature(probs: np.ndarray, T: float) -> np.ndarray:
    return _softmax_log(np.log(np.clip(probs, 1e-12, 1.0)), T)


def ece(probs: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    conf = probs.max(1)
    hit = probs.argmax(1) == y
    edges = np.linspace(0, 1, bins + 1)
    out = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            out += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return float(out)


class TemperatureConformal:
    """Temperature scaling, then class-conditional LAC. Use it for models with an overconfident softmax."""

    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha
        self.T = 1.0

    def fit(self, p_cal: np.ndarray, y_cal: np.ndarray) -> "TemperatureConformal":
        from .classification import SplitConformalClassifier
        self.T = fit_temperature(p_cal, y_cal)
        self.cp = SplitConformalClassifier(alpha=self.alpha, score="lac", mondrian="class")
        self.cp.fit(apply_temperature(p_cal, self.T), y_cal)
        return self

    def calibrate(self, probs: np.ndarray) -> np.ndarray:
        return apply_temperature(probs, self.T)

    def predict_set(self, probs: np.ndarray) -> np.ndarray:
        return self.cp.predict_set(self.calibrate(probs))
