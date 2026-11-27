r"""Patient-own-baseline CUSUM alarm with an explicit false-alarm budget.

1. Baseline with hierarchical shrinkage.  Patient baseline log tau_rec
   beta ~ N(m_pop, s_pop^2); tests y_i | beta ~ N(beta, s_w^2).  After n baseline
   tests:  beta | y ~ N(m_n, v_n),  v_n = (1/s_pop^2 + n/s_w^2)^{-1},
   m_n = v_n (m_pop/s_pop^2 + sum(y)/s_w^2).  This is what prevents the
   "elderly diabetic with poor vessels rings all night" failure mode.

2. Standardised residual  z = (y - m_n) / sqrt(s_w^2 + v_n)  (predictive SD).

3. One-sided CUSUM for an upward shift delta (in SD units):
   S_t = max(0, S_{t-1} + z_t - k),  alarm when S_t > h,  k = delta/2.

4. Run-length distribution by the Brook & Evans (1972) Markov-chain method:
   discretise [0, h] into m states; R = transient transition matrix;
   ARL = e_0^T (I - R)^{-1} 1,   P(RL <= n) = 1 - e_0^T R^n 1.
   h is calibrated so that P(false alarm within a whole stay) <= budget.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np
from functools import lru_cache

from scipy.special import ndtr


@dataclass(frozen=True)
class BaselinePrior:
    m_pop: float = np.log(16.0)     # population mean of log tau_rec (s)
    s_pop: float = 0.35             # between-patient SD
    s_w: float = 0.12               # within-patient test-to-test SD


def baseline_posterior(y: np.ndarray, prior: BaselinePrior = BaselinePrior()) -> Tuple[float, float]:
    y = np.asarray(y, float)
    prec = 1.0 / prior.s_pop**2 + y.size / prior.s_w**2
    v = 1.0 / prec
    m = v * (prior.m_pop / prior.s_pop**2 + y.sum() / prior.s_w**2)
    return float(m), float(v)


def _transition(k: float, h: float, m: int, shift: float) -> np.ndarray:
    """Brook-Evans transient matrix, fully vectorised (one ndtr call on an m x m grid)."""
    w = 2.0 * h / (2 * m - 1)
    c = np.arange(m) * w
    base = (c - k + shift)[:, None]       # S_new = c_i + z - k, z ~ N(shift, 1)
    edges = ndtr(c[None, 1:] + w / 2 - base)
    R = np.empty((m, m))
    R[:, 0] = ndtr(w / 2 - base[:, 0])
    R[:, 1:] = edges - ndtr(c[None, 1:] - w / 2 - base)
    return R


def cusum_arl(k: float, h: float, shift: float = 0.0, m: int = 150) -> float:
    R = _transition(k, h, m, shift)
    return float(np.linalg.solve(np.eye(m) - R, np.ones(m))[0])


def cusum_false_alarm_prob(k: float, h: float, n: int, shift: float = 0.0, m: int = 150) -> float:
    R = _transition(k, h, m, shift)
    return float(1.0 - np.linalg.matrix_power(R, n)[0].sum())


@lru_cache(maxsize=64)
def calibrate_h(k: float, n_tests: int, budget: float, lo: float = 0.5, hi: float = 20.0) -> float:
    """Smallest h with P(false alarm within n_tests) <= budget (bisection to 1e-6, cached)."""
    while hi - lo > 1e-6:
        mid = 0.5 * (lo + hi)
        if cusum_false_alarm_prob(k, mid, n_tests) > budget:
            lo = mid
        else:
            hi = mid
    return hi


class CUSUM:
    def __init__(self, k: float = 0.5, h: float = 5.0):
        self.k, self.h, self.S, self.alarm_index = k, h, 0.0, None
        self.n = 0

    def update(self, z: float) -> bool:
        self.n += 1
        if not np.isfinite(z):
            return self.alarm_index is not None
        self.S = max(0.0, self.S + z - self.k)
        if self.S > self.h and self.alarm_index is None:
            self.alarm_index = self.n
        return self.alarm_index is not None

    def reset(self):
        self.S, self.alarm_index, self.n = 0.0, None, 0


class BaselineCUSUM:
    """Self-starting (prequential) CUSUM on log tau_rec against the patient's own baseline.

    Learning period (first `n_learn` valid tests): each test is standardised by the
    *predictive* distribution given all previous tests,

        z_n = (y_n - m_{n-1}) / sqrt(s_w^2 + v_{n-1}),

    which under the in-control hierarchical model are i.i.d. N(0,1) (Kalman
    innovations) - so the Brook-Evans calibration of h stays exact and the CUSUM
    runs from the 2nd test.  The baseline update is winsorised at |z| <= 2.5
    (robust to a single bad test).  After `n_learn` tests the baseline is frozen,
    so a slow septic drift cannot be absorbed into it; the residual correlation
    induced by freezing is v/(s_w^2+v) ~ 1/(n_learn+1).
    """

    def __init__(self, n_learn: int = 12, k: float = 0.5, h: Optional[float] = None,
                 stay_tests: int = 168, budget: float = 0.2, prior: BaselinePrior = BaselinePrior(),
                 winsor: float = 2.5):
        self.n_learn, self.prior, self.winsor = n_learn, prior, winsor
        h = calibrate_h(k, stay_tests, budget) if h is None else h
        self.cusum = CUSUM(k, h)
        self.m, self.v = prior.m_pop, prior.s_pop**2
        self.n = 0
        self.history: list = []

    def update(self, log_tau: float) -> dict:
        sd = np.sqrt(self.prior.s_w**2 + self.v)
        z = (log_tau - self.m) / sd
        learning = self.n < self.n_learn
        if self.n == 0:
            st_z = np.nan                    # first test only seeds the baseline
        else:
            st_z = float(z)
            self.cusum.update(st_z)
        if learning:                          # robust conjugate update
            y_eff = self.m + np.clip(z, -self.winsor, self.winsor) * sd
            prec = 1.0 / self.v + 1.0 / self.prior.s_w**2
            self.m = (self.m / self.v + y_eff / self.prior.s_w**2) / prec
            self.v = 1.0 / prec
        self.n += 1
        st = {"phase": "learning" if learning else "monitor", "z": st_z, "S": self.cusum.S,
              "alarm": self.cusum.alarm_index is not None, "baseline_log_tau": self.m}
        self.history.append(st)
        return st
