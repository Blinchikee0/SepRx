r"""Fisher information for lambda: passive observation vs. active probing.

Model: OU process  dx = lambda x dt + sqrt(2D) dW,  observations y = x + eps,
eps ~ N(0, s2), sampling interval Delta.

PASSIVE (n stationary samples).  Whittle approximation of the Gaussian
likelihood with spectral density

    S(w) = q / (1 - 2 phi cos w + phi^2) + s2,     phi = e^{lambda Delta},
    q = (D/|lambda|)(1 - phi^2)

    I_ij = n/(4 pi) ∫_{-pi}^{pi} d_i log S(w) d_j log S(w) dw

with nuisance parameters (D, s2).  CRLB(lambda) = [I^{-1}]_{lambda lambda}.
Without observation noise this reduces to the classical AR(1) result
var(phi_hat) = (1 - phi^2)/n  ->  var(lambda_hat) = (1-phi^2)/(n phi^2 Delta^2),
whose *relative* error ~ sqrt(2 / (|lambda| T)) grows as lambda -> 0 for a fixed
window T = n Delta: passive estimation degrades exactly where it is needed.

ACTIVE (one deterministic perturbation of amplitude A, window W).  The
response is Gaussian with

    mu_k = A e^{lambda t_k},   Sigma = (D/|lambda|) phi^{|i-j|} + s2 I

    I_ij = d_i mu^T Sigma^{-1} d_j mu + 1/2 tr(Sigma^{-1} d_i Sigma Sigma^{-1} d_j Sigma)

over theta = (A, lambda, D, s2).  The first (mean) term scales with A^2 and is
under the experimenter's control; the second term is the passive information
contained in the same window.
"""
from __future__ import annotations

from typing import Dict

import numpy as np


def _logS(w, lam, D, s2, dt):
    phi = np.exp(lam * dt)
    q = (D / abs(lam)) * (1.0 - phi**2)
    return np.log(q / (1.0 - 2.0 * phi * np.cos(w) + phi**2) + s2)


def passive_fisher(lam: float, D: float, s2: float, dt: float, n: int, n_grid: int = 4096,
                   include_noise_param: bool = True) -> np.ndarray:
    """Whittle Fisher matrix over (lambda, D[, s2])."""
    w = (np.arange(n_grid) + 0.5) * np.pi / n_grid  # midpoint rule on (0, pi)
    theta = np.array([lam, D, s2], float)
    k = 3 if include_noise_param else 2
    grads = []
    for i in range(k):
        h = 1e-6 * max(abs(theta[i]), 1e-12)
        tp, tm = theta.copy(), theta.copy()
        tp[i] += h
        tm[i] -= h
        grads.append((_logS(w, *tp, dt) - _logS(w, *tm, dt)) / (2 * h))
    G = np.array(grads)                     # (k, n_grid)
    # (n / 4pi) ∫_{-pi}^{pi} = (n / 2pi) ∫_0^pi ; ∫_0^pi ~ (pi / n_grid) Σ
    return n / (2 * np.pi) * (np.pi / n_grid) * (G @ G.T)


def _active_mean_cov(theta, t, dt):
    A, lam, D, s2 = theta
    mu = A * np.exp(lam * t)
    phi = np.exp(lam * dt)
    idx = np.arange(t.size)
    Sig = (D / abs(lam)) * phi ** np.abs(idx[:, None] - idx[None, :]) + s2 * np.eye(t.size)
    return mu, Sig


def active_fisher(lam: float, A: float, D: float, s2: float, dt: float, window: float,
                  n_rep: int = 1) -> np.ndarray:
    """Exact Gaussian Fisher matrix over (A, lambda, D, s2) for n_rep independent probes."""
    t = np.arange(0.0, window, dt)
    theta = np.array([A, lam, D, s2], float)
    mu0, S0 = _active_mean_cov(theta, t, dt)
    Si = np.linalg.inv(S0)
    dmu, dS = [], []
    for i in range(4):
        h = 1e-6 * max(abs(theta[i]), 1e-12)
        tp, tm = theta.copy(), theta.copy()
        tp[i] += h
        tm[i] -= h
        mp, Sp = _active_mean_cov(tp, t, dt)
        mm, Sm = _active_mean_cov(tm, t, dt)
        dmu.append((mp - mm) / (2 * h))
        dS.append((Sp - Sm) / (2 * h))
    I = np.empty((4, 4))
    SidS = [Si @ d for d in dS]
    for i in range(4):
        for j in range(i, 4):
            I[i, j] = I[j, i] = dmu[i] @ Si @ dmu[j] + 0.5 * np.sum(SidS[i] * SidS[j].T)
    return n_rep * I


def crlb_lambda(I: np.ndarray, index: int) -> float:
    return float(np.linalg.inv(I)[index, index])


def compare(lam: float, D: float, s2: float, passive_dt: float, passive_T: float,
            active_A: float, active_dt: float, active_W: float) -> Dict[str, float]:
    """Relative CRLB standard deviation of lambda for both designs."""
    n = int(passive_T / passive_dt)
    Ip = passive_fisher(lam, D, s2, passive_dt, n)
    Ia = active_fisher(lam, active_A, D, s2, active_dt, active_W)
    sd_p = np.sqrt(crlb_lambda(Ip, 0))
    sd_a = np.sqrt(crlb_lambda(Ia, 1))
    return {"lambda": lam, "passive_rel_sd": sd_p / abs(lam), "active_rel_sd": sd_a / abs(lam),
            "ratio": sd_p / sd_a}


def ar1_crlb_closed_form(lam: float, dt: float, n: int) -> float:
    phi = np.exp(lam * dt)
    return (1 - phi**2) / (n * phi**2 * dt**2)
