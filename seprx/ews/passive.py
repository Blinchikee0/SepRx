r"""Passive early-warning indicators (critical slowing down from fluctuations).

For an Ornstein–Uhlenbeck process  dx = lambda x dt + sqrt(2D) dW  (lambda < 0)
sampled every Delta and observed with white noise  y_k = x_k + eps_k,  eps ~ N(0, s^2):

    gamma_x(0) = D/|lambda|,   gamma_x(k) = phi^k gamma_x(0),   phi = e^{lambda Delta}
    gamma_y(0) = D/|lambda| + s^2,   gamma_y(k>=1) = gamma_x(k)

Consequences (the precise version of the report's "D-confound" argument):
  * variance  D/|lambda| + s^2         confounds lambda with D and s^2
  * lag-1 ACF phi D/|lambda| / (D/|lambda| + s^2)
        -> without observation noise equals phi (D-free!)
        -> with observation noise depends on the SNR, i.e. on D
  * gamma(2)/gamma(1) = phi  exactly, for any D and s^2 — a noise-robust but
    high-variance estimator (implemented as `ar1_noise_robust`)
Remaining confounds that NO passive estimator removes: coloured/state-dependent
forcing, non-stationarity of lambda inside the window, and the window length
requirement T >> 1/|lambda| that grows precisely as lambda -> 0.
"""
from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize
from scipy.stats import kendalltau, skew


def causal_detrend(x: np.ndarray, bandwidth: float) -> Tuple[np.ndarray, np.ndarray]:
    """One-sided exponential-moving-average detrending (no look-ahead; use for any lead-time analysis).

    The symmetric Gaussian smoother below uses up to ~3 bandwidths of FUTURE data, which makes
    "how early is the warning" analyses optimistic.
    """
    from scipy.signal import lfilter
    x = np.asarray(x, float)
    alpha = 1.0 / bandwidth
    trend, _ = lfilter([alpha], [1.0, alpha - 1.0], x, zi=[(1.0 - alpha) * x[0]])
    return x - trend, trend


def gaussian_detrend(x: np.ndarray, bandwidth: float) -> Tuple[np.ndarray, np.ndarray]:
    trend = gaussian_filter1d(np.asarray(x, float), sigma=bandwidth, mode="nearest")
    return x - trend, trend


def acov(x: np.ndarray, lag: int) -> float:
    x = np.asarray(x, float) - np.mean(x)
    n = x.size
    return float(np.dot(x[: n - lag], x[lag:]) / n) if lag < n else np.nan


def ar1_ols(x: np.ndarray) -> float:
    x = np.asarray(x, float) - np.mean(x)
    return float(np.dot(x[1:], x[:-1]) / np.dot(x[:-1], x[:-1]))


def ar1_noise_robust(x: np.ndarray) -> float:
    """phi = gamma(2)/gamma(1): unbiased under white observation noise."""
    g1 = acov(x, 1)
    return acov(x, 2) / g1 if g1 > 0 else np.nan


def phi_to_lambda(phi: float, dt: float) -> float:
    return float(np.log(phi) / dt) if 0 < phi < 1 else (0.0 if phi >= 1 else np.nan)


def rolling_indicators(x: np.ndarray, window: int, step: int = 1) -> Dict[str, np.ndarray]:
    x = np.asarray(x, float)
    ends = np.arange(window, x.size + 1, step)
    st = window_stats(x, window)
    sel = ends - window
    W = np.lib.stride_tricks.sliding_window_view(x, window)[sel]
    out = {k: st[k][sel] for k in ("variance", "ar1", "ar1_robust")}
    out["skewness"] = skew(W, axis=1)
    out["end_index"] = ends - 1
    return out


def window_stats(x: np.ndarray, window: int, min_frac: float = 0.75) -> Dict[str, np.ndarray]:
    """Vectorised, NaN-aware statistics for EVERY full window of a 1-D series.

    For window values x_1..x_w (missing values masked, lags respect time):
        variance  = mean(xc^2)
        ar1       = sum xc_t xc_{t-1} / sum xc_{t-1}^2                (= ar1_ols without gaps)
        ar1_robust= gamma(2)/gamma(1)                                (= ar1_noise_robust)
    Windows with fewer than `min_frac` finite values are NaN.  Output index i = window
    ending at sample i + window - 1.
    """
    x = np.asarray(x, float)
    W = np.lib.stride_tricks.sliding_window_view(x, window)
    M = np.isfinite(W)
    cnt = M.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(M, W, 0.0).sum(1) / cnt
        xc = np.where(M, W - mean[:, None], 0.0)
        var = (xc * xc).sum(1) / cnt
        g1 = (xc[:, 1:] * xc[:, :-1]).sum(1)
        g2 = (xc[:, 2:] * xc[:, :-2]).sum(1)
        ar1 = g1 / (xc[:, :-1] ** 2).sum(1)
        rob = np.where(g1 > 0, g2 / g1, np.nan)
    bad = cnt < max(3, int(np.ceil(min_frac * window)))
    for a in (var, ar1, rob):
        a[bad] = np.nan
    return {"variance": var, "ar1": ar1, "ar1_robust": rob, "count": cnt}


def window_xcorr(a: np.ndarray, b: np.ndarray, window: int, min_n: int = 5) -> np.ndarray:
    """Vectorised Pearson correlation of two series in every full window (pairwise-complete)."""
    A = np.lib.stride_tricks.sliding_window_view(np.asarray(a, float), window)
    B = np.lib.stride_tricks.sliding_window_view(np.asarray(b, float), window)
    M = np.isfinite(A) & np.isfinite(B)
    n = M.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ma = np.where(M, A, 0).sum(1) / n
        mb = np.where(M, B, 0).sum(1) / n
        da = np.where(M, A - ma[:, None], 0)
        db = np.where(M, B - mb[:, None], 0)
        r = (da * db).sum(1) / np.sqrt((da * da).sum(1) * (db * db).sum(1))
    r[n < min_n] = np.nan
    return r


def kendall_trend(y: np.ndarray) -> Tuple[float, float]:
    y = np.asarray(y, float)
    ok = np.isfinite(y)
    res = kendalltau(np.arange(y.size)[ok], y[ok])
    return float(res.statistic), float(res.pvalue)


# ----------------------------------------------------------------- exact MLE
def ou_kalman_negloglik(theta: np.ndarray, y: np.ndarray, dt: float) -> float:
    """theta = (log|lambda|, log D, log s2). Exact Gaussian likelihood via scalar Kalman filter."""
    lam = -np.exp(theta[0])
    D, s2 = np.exp(theta[1]), np.exp(theta[2])
    phi = np.exp(lam * dt)
    v_stat = D / abs(lam)
    q = v_stat * (1 - phi**2)
    m, P = 0.0, v_stat
    nll = 0.0
    for yk in y:
        S = P + s2
        e = yk - m
        nll += 0.5 * (np.log(2 * np.pi * S) + e * e / S)
        K = P / S
        m, P = m + K * e, (1 - K) * P
        m, P = phi * m, phi * phi * P + q
    return float(nll)


def ou_mle(y: np.ndarray, dt: float, lam0: float | None = None) -> Dict[str, float]:
    """Maximum-likelihood (lambda, D, s2) for OU + white observation noise."""
    y = np.asarray(y, float) - np.mean(y)
    v = np.var(y)
    phi0 = np.clip(ar1_ols(y), 0.05, 0.999)
    lam_init = lam0 if lam0 is not None else np.log(phi0) / dt
    x0 = np.array([np.log(abs(lam_init)), np.log(0.8 * v * abs(lam_init)), np.log(0.2 * v + 1e-12)])
    res = minimize(ou_kalman_negloglik, x0, args=(y, dt), method="Nelder-Mead",
                   options={"xatol": 1e-6, "fatol": 1e-6, "maxiter": 4000})
    return {"lambda": -float(np.exp(res.x[0])), "D": float(np.exp(res.x[1])),
            "s2": float(np.exp(res.x[2])), "nll": float(res.fun), "success": bool(res.success)}
