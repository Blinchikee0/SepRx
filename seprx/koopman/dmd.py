r"""Dynamic mode decomposition - the transparent, linear 'Koopman' cross-check.

Exact DMD (Tu et al. 2014).  Snapshots X = [x_0..x_{m-1}], X' = [x_1..x_m].
    X = U S V^*,  rank-r truncation,  A_tilde = U_r^* X' V_r S_r^{-1}
    A_tilde W = W Lambda,  Phi = X' V_r S_r^{-1} W,   omega = log(Lambda) / dt

Hankel (time-delay) DMD embeds a scalar signal x into delay coordinates  - 
equivalent to Prony / matrix-pencil estimation of exponential decay rates,
which is exactly what a VOT recovery is.

DMD with control (Proctor, Brunton & Kutz 2016).  X' = A X + B U.
    Omega = [X; U] = U_t S_t V_t^*  (rank p),  X' = U_h S_h V_h^* (rank r)
    A_tilde = U_h^* X' V_t S_t^{-1} U_t1^* U_h,   B_tilde = U_h^* X' V_t S_t^{-1} U_t2^*

Rank selection: optimal hard threshold of Gavish & Donoho (2014) for unknown
noise,  tau = omega(beta) * median(s),  omega(beta) ~ 0.56 b^3 - 0.95 b^2 + 1.82 b + 1.43.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np


def hankel(x: np.ndarray, delays: int) -> np.ndarray:
    x = np.atleast_2d(np.asarray(x, float))
    if x.shape[0] > x.shape[1]:
        x = x.T
    n, T = x.shape
    cols = T - delays + 1
    return np.vstack([x[:, i:i + cols] for i in range(delays)])


def svht_rank(s: np.ndarray, shape) -> int:
    m, n = sorted(shape)
    if m < 6:   # threshold theory is asymptotic; for tiny state dims keep numerically non-zero modes
        return max(1, int(np.sum(s > 1e-9 * s[0])))
    beta = m / n
    omega = 0.56 * beta**3 - 0.95 * beta**2 + 1.82 * beta + 1.43
    tau = omega * np.median(s)
    return max(1, int(np.sum(s > tau)))


@dataclass
class DMDResult:
    eigs: np.ndarray          # discrete-time
    omega: np.ndarray         # continuous-time (1/time unit of dt)
    modes: np.ndarray
    amplitudes: np.ndarray
    rank: int
    A_tilde: np.ndarray
    B_tilde: Optional[np.ndarray] = None

    def leading_rate(self, min_rel_amp: float = 0.05, exclude_zero: float = 1e-6) -> float:
        """Slowest decaying (max real part) mode among those with non-negligible amplitude."""
        amp = np.abs(self.amplitudes) * np.linalg.norm(self.modes, axis=0)
        keep = amp >= min_rel_amp * amp.max()
        keep &= np.abs(self.omega) > exclude_zero
        if not keep.any():
            keep = np.ones_like(keep)
        return float(np.max(self.omega[keep].real))


def dmd(X: np.ndarray, dt: float, rank: Optional[int] = None) -> DMDResult:
    X0, X1 = X[:, :-1], X[:, 1:]
    U, s, Vh = np.linalg.svd(X0, full_matrices=False)
    r = rank or svht_rank(s, X0.shape)
    r = min(r, s.size)
    Ur, sr, Vr = U[:, :r], s[:r], Vh[:r].conj().T
    At = Ur.conj().T @ X1 @ Vr / sr
    lam, W = np.linalg.eig(At)
    Phi = X1 @ Vr / sr @ W
    b = np.linalg.lstsq(Phi, X0[:, 0], rcond=None)[0]
    return DMDResult(lam, np.log(lam.astype(complex)) / dt, Phi, b, r, At)


def hankel_dmd(x: np.ndarray, dt: float, delays: int = 10, rank: Optional[int] = None) -> DMDResult:
    return dmd(hankel(x, delays), dt, rank)


def dmdc(X: np.ndarray, U: np.ndarray, dt: float, p: Optional[int] = None, r: Optional[int] = None) -> DMDResult:
    U = np.atleast_2d(U)
    X0, X1, U0 = X[:, :-1], X[:, 1:], U[:, : X.shape[1] - 1]
    Om = np.vstack([X0, U0])
    Ut, st, Vth = np.linalg.svd(Om, full_matrices=False)
    p = min(p or svht_rank(st, Om.shape) + U0.shape[0], st.size)
    Ut, st, Vt = Ut[:, :p], st[:p], Vth[:p].conj().T
    Uh, sh, _ = np.linalg.svd(X1, full_matrices=False)
    r = min(r or svht_rank(sh, X1.shape), sh.size, p)
    Uh = Uh[:, :r]
    n = X0.shape[0]
    Ut1, Ut2 = Ut[:n], Ut[n:]
    core = X1 @ Vt / st
    At = Uh.conj().T @ core @ Ut1.conj().T @ Uh
    Bt = Uh.conj().T @ core @ Ut2.conj().T
    lam, W = np.linalg.eig(At)
    Phi = core @ Ut1.conj().T @ Uh @ W
    b = np.linalg.lstsq(Phi, X0[:, 0], rcond=None)[0]
    return DMDResult(lam, np.log(lam.astype(complex)) / dt, Phi, b, r, At, Bt)


def recovery_rate_dmd(t: np.ndarray, s: np.ndarray, t_rel: float, baseline: float,
                      window_s: float = 60.0, delays: Sequence[int] = (6, 8, 10, 12, 15),
                      decim: int = 5) -> dict:
    """DMD estimate of the dominant recovery rate after cuff release, with a delay-ensemble spread.

    The signal is baseline-subtracted and decimated so that Hankel-DMD sees a decaying
    deviation; the returned rate is the *magnitude* of the slowest stable mode (1/s).
    """
    sel = (t >= t_rel + 1.0) & (t < t_rel + window_s)
    x = (s[sel] - baseline)[::decim]
    dt = float(np.median(np.diff(t))) * decim
    rates = []
    for d in delays:
        if x.size - d < 4:
            continue
        res = hankel_dmd(x, dt, delays=d)
        om = res.omega
        stable = om[(om.real < -1e-4)]
        if stable.size:
            amp = np.abs(res.amplitudes)[(om.real < -1e-4)]
            rates.append(float(-stable.real[np.argmax(amp)]))
    rates = np.array(rates)
    if rates.size == 0:
        return {"rate": np.nan, "rate_sd": np.nan}
    return {"rate": float(np.median(rates)), "rate_sd": float(np.std(rates) + 1e-6), "all": rates}


def recovery_rate_dmd_batch(t: np.ndarray, Y: np.ndarray, t_rel: float, baselines: np.ndarray,
                            window_s: float = 60.0, delays: Sequence[int] = (6, 8, 10, 12, 15),
                            decim: int = 5) -> np.ndarray:
    """Hankel-DMD recovery rate for B series at once (batched SVD / eig / pinv).

    Row 0 defines the truncation rank (SVHT) for every delay and that SAME rank is used for all
    rows - i.e. one fixed estimator, which is what a parametric-bootstrap comparison requires.
    Returns rates (B,), the median over the delay ensemble (NaN where no stable mode exists).
    """
    from numpy.lib.stride_tricks import sliding_window_view

    Y = np.atleast_2d(np.asarray(Y, float))
    sel = (t >= t_rel + 1.0) & (t < t_rel + window_s)
    X = (Y[:, sel] - np.asarray(baselines, float)[:, None])[:, ::decim]
    dt = float(np.median(np.diff(t))) * decim
    B, n = X.shape
    out = np.full((B, len(delays)), np.nan)
    for j, d in enumerate(delays):
        if n - d + 1 < 5:
            continue
        H = sliding_window_view(X, d, axis=1).transpose(0, 2, 1)      # (B, d, cols)
        X0, X1 = H[:, :, :-1], H[:, :, 1:]
        U, s, Vh = np.linalg.svd(X0, full_matrices=False)
        r = min(svht_rank(s[0], X0.shape[1:]), s.shape[1])
        Ur, sr, Vr = U[:, :, :r], s[:, :r], np.conj(np.swapaxes(Vh[:, :r, :], 1, 2))
        sr = np.maximum(sr, 1e-300)
        X1V = X1 @ Vr / sr[:, None, :]                                 # (B, d, r)
        At = np.conj(np.swapaxes(Ur, 1, 2)) @ X1V                      # (B, r, r)
        lam, Wm = np.linalg.eig(At)
        Phi = X1V @ Wm                                                 # (B, d, r)
        b = (np.linalg.pinv(Phi) @ X0[:, :, :1].astype(complex))[:, :, 0]
        om = np.log(lam.astype(complex)) / dt
        stable = om.real < -1e-4
        amp = np.where(stable, np.abs(b), -np.inf)
        k = np.argmax(amp, axis=1)
        has = stable.any(axis=1)
        out[has, j] = -om.real[np.arange(B), k][has]
    with np.errstate(all="ignore"):
        return np.nanmedian(np.where(np.isfinite(out), out, np.nan), axis=1) if np.isfinite(out).any() \
            else np.full(B, np.nan)
