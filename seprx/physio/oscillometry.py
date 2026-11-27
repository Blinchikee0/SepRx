r"""Oscillometric blood pressure from the same cuff that performs the occlusion.

Why it matters for SEPSIS-λ: the protocol inflates to "SBP + 30 mmHg", so the
patch must know systolic pressure.  Every inflation therefore doubles as an
oscillometric BP measurement (an hourly cuff BP comes for free).

Simulator
    cuff pressure  P_c(t) = P0 + v t  (linear inflation)
    oscillations   a(P_c) * pulse(t),  with an asymmetric Gaussian envelope
        a(P) = a_max exp(-((P - MAP)/w)^2),  w = w_lo (P < MAP) or w_hi (P >= MAP)
    w_hi, w_lo are chosen so that a(SBP)/a_max = r_s and a(DBP)/a_max = r_d where
    the *true* subject-specific ratios scatter around the population values - this
    reproduces the known bias of fixed-ratio algorithms.

Estimator (fixed-ratio method)
    1. band-pass cuff signal (0.5-8 Hz) -> oscillations
    2. beat-wise peak-to-trough amplitude vs. mean cuff pressure
    3. least-squares fit of the asymmetric Gaussian envelope
    4. MAP = envelope maximum, SBP: a = 0.55 a_max (high side), DBP: a = 0.85 a_max (low side)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from scipy.optimize import least_squares
from scipy.signal import butter, filtfilt, find_peaks

RATIO_SBP = 0.55
RATIO_DBP = 0.85


@dataclass
class BPTruth:
    sbp: float = 120.0
    dbp: float = 75.0
    hr_bpm: float = 80.0
    r_s: float = RATIO_SBP
    r_d: float = RATIO_DBP
    a_max_mmHg: float = 3.0

    @property
    def map(self) -> float:
        return self.dbp + (self.sbp - self.dbp) / 3.0


def simulate_inflation(bp: BPTruth, rate_mmHg_s: float = 6.0, p_end: float = 200.0, fs: float = 100.0,
                       noise_mmHg: float = 0.08, rng: Optional[np.random.Generator] = None):
    """Return (t, cuff_pressure) for a linear inflation from 10 mmHg to p_end."""
    rng = np.random.default_rng() if rng is None else rng
    T = (p_end - 10.0) / rate_mmHg_s
    t = np.arange(0, T, 1.0 / fs)
    pc = 10.0 + rate_mmHg_s * t
    m = bp.map
    w_hi = (bp.sbp - m) / np.sqrt(-np.log(bp.r_s))
    w_lo = (m - bp.dbp) / np.sqrt(-np.log(bp.r_d))
    w = np.where(pc >= m, w_hi, w_lo)
    env = bp.a_max_mmHg * np.exp(-((pc - m) / w) ** 2)
    ph = 2 * np.pi * (bp.hr_bpm / 60.0) * t
    pulse = 0.6 * np.sin(ph) + 0.25 * np.sin(2 * ph - 0.6) + 0.1 * np.sin(3 * ph - 1.1)
    pulse /= np.ptp(pulse[: int(fs * 60 / bp.hr_bpm) + 1]) or 1.0
    return t, pc + env * pulse + noise_mmHg * rng.standard_normal(t.size)


@dataclass
class OscillometryResult:
    map: float
    sbp: float
    dbp: float
    a_max: float
    n_beats: int
    ok: bool


def _envelope(p, m, a, wlo, whi):
    w = np.where(p >= m, whi, wlo)
    return a * np.exp(-((p - m) / w) ** 2)


def estimate_bp(t: np.ndarray, cuff: np.ndarray, fs: Optional[float] = None,
                r_s: float = RATIO_SBP, r_d: float = RATIO_DBP) -> OscillometryResult:
    fs = fs or 1.0 / np.median(np.diff(t))
    b, a = butter(2, [0.5 / (fs / 2), min(8.0 / (fs / 2), 0.99)], btype="band")
    osc = filtfilt(b, a, cuff)
    bl, al = butter(2, 0.3 / (fs / 2))
    base = filtfilt(bl, al, cuff)
    pk, _ = find_peaks(osc, distance=int(0.33 * fs))
    amps, pres = [], []
    for i in range(1, pk.size):
        seg = osc[pk[i - 1]:pk[i] + 1]
        amps.append(osc[pk[i]] - seg.min())
        pres.append(base[pk[i]])
    amps, pres = np.asarray(amps), np.asarray(pres)
    if amps.size < 8:
        return OscillometryResult(np.nan, np.nan, np.nan, np.nan, int(amps.size), False)
    i0 = int(np.argmax(np.convolve(amps, np.ones(3) / 3, mode="same")))
    x0 = [pres[i0], amps[i0], 20.0, 30.0]
    res = least_squares(lambda x: _envelope(pres, *x) - amps, x0,
                        bounds=([20, 1e-3, 2, 2], [250, 50, 200, 200]), loss="soft_l1")
    m, amax, wlo, whi = res.x
    sbp = m + whi * np.sqrt(-np.log(r_s))
    dbp = m - wlo * np.sqrt(-np.log(r_d))
    ok = bool(res.success and pres.min() < dbp and pres.max() > sbp)
    return OscillometryResult(float(m), float(sbp), float(dbp), float(amax), int(amps.size), ok)


def occlusion_target(sbp_estimate: float, margin: float = 30.0, p_cap: float = 220.0) -> float:
    """Target cuff pressure for the occlusion phase (software cap, hardware trips higher)."""
    if not np.isfinite(sbp_estimate):
        return p_cap
    return float(min(sbp_estimate + margin, p_cap))
