r"""Bayesian adaptive probing: occlude only when the measurement is worth it.

Motivation: 24 occlusions/day for 7 days is the main safety unknown of the
patch (Phase 0).  Each occlusion is an *experiment*; optimal experimental design
says: run it when its expected information gain (EIG) about the clinically
relevant event is high.

Event of interest  E_H = {t_c <= t + H}  (tipping within horizon H).
With the forecaster's mixture predictive for a new normalised rate y at t_new,

    p(y) = sum_j w_j N(y; mu_j, v_j)        (j: t_c grid points + no-tip model)

the EIG about the binary event is

    EIG = H_b(P) - E_y[ H_b(P'(y)) ],   P'(y) = sum_{j in E_H} w_j N(y; mu_j, v_j) / p(y)

(H_b = binary entropy), estimated by Monte Carlo over y.  Policy:

    probe now  iff  P >= p_watch  or  EIG >= eig_min  or  hours since last probe >= max_gap
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .tipping import TippingForecaster


def _hb(p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(p * np.log(p) + (1 - p) * np.log(1 - p))


def expected_information_gain(fc: TippingForecaster, t_obs, k_obs, logk_se, t_now: float,
                              horizon_h: float = 12.0, n_mc: int = 256,
                              rng: Optional[np.random.Generator] = None, k_ref=None) -> dict:
    rng = np.random.default_rng(0) if rng is None else rng
    post, w, mu, v = fc.predictive_components(t_obs, k_obs, logk_se, t_now, t_now, k_ref=k_ref)
    in_event = np.r_[post.tc_grid <= t_now + horizon_h, False]
    P = float(w[in_event].sum())
    comp = rng.choice(w.size, size=n_mc, p=w / w.sum())
    y = mu[comp] + np.sqrt(v[comp]) * rng.standard_normal(n_mc)
    L = np.exp(-0.5 * (y[:, None] - mu[None, :]) ** 2 / v[None, :]) / np.sqrt(v[None, :])
    joint = L * w[None, :]
    Pp = joint[:, in_event].sum(1) / np.maximum(joint.sum(1), 1e-300)
    return {"P": P, "EIG": float(_hb(P) - np.mean(_hb(Pp))), "posterior": post}


@dataclass
class ProbeScheduler:
    p_watch: float = 0.10
    eig_min: float = 0.02
    max_gap_h: float = 4.0
    min_gap_h: float = 1.0
    horizon_h: float = 12.0
    warmup_probes: int = 4          # baseline: probe hourly until the reference is established

    def should_probe(self, fc: TippingForecaster, t_obs, k_obs, logk_se, t_now: float,
                     t_last: Optional[float]) -> dict:
        n = len(t_obs)
        if t_last is not None and t_now - t_last < self.min_gap_h - 1e-9:
            return {"probe": False, "why": "min gap"}
        if n < self.warmup_probes:
            return {"probe": True, "why": "baseline"}
        if t_last is not None and t_now - t_last >= self.max_gap_h - 1e-9:
            return {"probe": True, "why": "max gap"}
        r = expected_information_gain(fc, t_obs, k_obs, logk_se, t_now, self.horizon_h)
        if r["P"] >= self.p_watch:
            return {"probe": True, "why": f"risk {r['P']:.2f}", **r}
        if r["EIG"] >= self.eig_min:
            return {"probe": True, "why": f"EIG {r['EIG']:.3f}", **r}
        return {"probe": False, "why": f"low value (P={r['P']:.2f}, EIG={r['EIG']:.3f})", **r}
