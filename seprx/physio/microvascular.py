r"""Mechanistic tissue-oxygen model of the vascular occlusion test (VOT).

Tissue saturation S(t) (what NIRS calls StO2) obeys a one-compartment
oxygen balance

    dS/dt = q(t) (S_a - S) - m

    S_a   arterial saturation (≈ SpO2)
    m     O2 extraction rate (fraction / s)  -> desaturation slope during occlusion
    q(t)  normalised perfusion (1/s)

Phases
    baseline   q = q0          ->  S_b = S_a - m / q0  (steady state)
    occlusion  q = 0           ->  S falls linearly with slope -m
    release    q = q0 (1 + h e^{-(t-t_r)/tau_h})   (reactive hyperemia)

After release the equation is linear with time-varying coefficient; with
Q(t) = ∫ q = q0 [ t + h tau_h (1 - e^{-t/tau_h}) ] the exact solution is

    S(t) = S_a - (S_a - S_0) e^{-Q(t)} - m e^{-Q(t)} ∫_0^t e^{Q(s)} ds .

The *recovery rate* k_rec = q0 (1 + h) (1/s) is the initial reoxygenation
rate constant; tau_rec = 1 / k_rec.  It is the quantity the SEPSIS-λ patch
tracks hour by hour.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class MicrovascularParams:
    s_art: float = 0.98     # arterial saturation
    m: float = 0.0025       # 1/s   (0.25 %/s desaturation)
    q0: float = 0.0125      # 1/s   -> S_b = 0.78
    h: float = 4.0          # hyperemic flow reserve (peak flow = (1+h) q0)
    tau_h: float = 30.0     # s, decay of reactive hyperemia

    @property
    def s_base(self) -> float:
        return self.s_art - self.m / self.q0

    @property
    def k_rec(self) -> float:
        return self.q0 * (1.0 + self.h)

    @property
    def tau_rec(self) -> float:
        return 1.0 / self.k_rec

    def with_(self, **kw) -> "MicrovascularParams":
        return replace(self, **kw)


@dataclass(frozen=True)
class VOTProtocol:
    baseline_s: float = 60.0
    occlusion_s: float = 60.0
    recovery_s: float = 120.0
    fs: float = 10.0            # Hz, StO2 output rate

    @property
    def duration(self) -> float:
        return self.baseline_s + self.occlusion_s + self.recovery_s

    @property
    def t_occ(self) -> float:
        return self.baseline_s

    @property
    def t_rel(self) -> float:
        return self.baseline_s + self.occlusion_s

    def time(self) -> np.ndarray:
        n = int(round(self.duration * self.fs))
        return np.arange(n) / self.fs


def _cumtrapz(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    out = np.zeros_like(y)
    if y.size > 1:
        out[1:] = np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(x))
    return out


def vot_curve(t: np.ndarray, p: MicrovascularParams, t_occ: float, t_rel: float,
              q_occ_frac: float = 0.0) -> np.ndarray:
    """Noise-free StO2 trajectory for a VOT with occlusion on [t_occ, t_rel).

    q_occ_frac > 0 models an *incomplete* occlusion (residual flow q_occ = frac * q0),
    e.g. a slipped cuff or interosseous inflow in a forearm cuff.
    """
    t = np.asarray(t, dtype=float)
    S = np.empty_like(t)
    sb = p.s_base
    pre = t < t_occ
    occ = (t >= t_occ) & (t < t_rel)
    post = t >= t_rel
    S[pre] = sb

    def occ_traj(dt):
        if q_occ_frac <= 0:
            return np.maximum(sb - p.m * dt, 0.0)
        qo = q_occ_frac * p.q0
        seq = p.s_art - p.m / qo
        return np.maximum(seq + (sb - seq) * np.exp(-qo * dt), 0.0)

    S[occ] = occ_traj(t[occ] - t_occ)
    s0 = float(occ_traj(np.array([t_rel - t_occ]))[0])
    if post.any():
        tr = t[post] - t_rel
        d = np.diff(tr)
        if tr.size > 2 and np.all(d > 0) and d.max() <= 0.25:
            # fast path (dense, sorted samples): integrate directly on the sample grid
            tg = tr if tr[0] == 0.0 else np.r_[0.0, tr]
            Sg = _post_release(tg, p, s0)
            S[post] = Sg if tr[0] == 0.0 else Sg[1:]
        else:
            # sparse / irregular sampling: fine grid + interpolation
            tg = np.linspace(0.0, max(tr.max(), 1e-6), max(400, 4 * tr.size))
            S[post] = np.interp(tr, tg, _post_release(tg, p, s0))
    return np.clip(S, 0.0, 1.0)


def _post_release(tg: np.ndarray, p: MicrovascularParams, s0: float) -> np.ndarray:
    """Exact solution after release on a grid starting at 0 (trapezoid for the one integral)."""
    Q = p.q0 * (tg + p.h * p.tau_h * (1.0 - np.exp(-tg / p.tau_h)))
    Qmax = Q[-1]                                  # Q is increasing
    # e^{-Q(t)} ∫ e^{Q(s)} ds computed stably as e^{Qmax-Q(t)} ∫ e^{Q(s)-Qmax} ds
    I = _cumtrapz(np.exp(Q - Qmax), tg)
    eQ = np.exp(-Q)
    return p.s_art - (p.s_art - s0) * eQ - p.m * I * np.exp(Qmax - Q)


def hypothesis_params(base: MicrovascularParams, reserve: float, hypothesis: str = "dynamic",
                      h_floor: float = 0.3, q0_floor_frac: float = 0.7) -> MicrovascularParams:
    """Map a systemic 'reserve' in [0, 1] onto microvascular parameters.

    reserve = |lambda_1(t)| / |lambda_1(0)|   under the 'dynamic' hypothesis (H_dyn)
    reserve = 1 - severity_level(t)            under the 'level'   hypothesis (H_level)

    Both lower hyperemic reserve h and (mildly) baseline perfusion q0.
    The *shape* of reserve(t) is what distinguishes the hypotheses: under H_dyn it
    follows sqrt(t_c - t) near the fold, under H_level it is linear in t.
    """
    r = float(np.clip(reserve, 0.0, 1.0))
    h = h_floor + (base.h - h_floor) * r
    q0 = base.q0 * (q0_floor_frac + (1.0 - q0_floor_frac) * r)
    _ = hypothesis  # semantic tag only; the mapping is identical, the input differs
    return base.with_(h=h, q0=q0)
