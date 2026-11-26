r"""VOT record, mechanistic fit, model-free features and quality control.

The fit uses the exact semi-analytic solution of the oxygen-balance model in
:mod:`seprx.physio.microvascular`.  Parameters are fitted in log-space

    theta = (log m, log q0, log h, log tau_h, S_a)

by trust-region least squares.  The covariance is the Gauss–Newton
approximation sigma^2 (J^T J)^{-1}, inflated by (1+rho)/(1-rho) where rho is the
lag-1 autocorrelation of residuals (effective-sample-size correction for
coloured noise).  The primary output is the recovery rate

    k_rec = q0 (1 + h),   SE(log k_rec) = sqrt(g^T C g),  g = (0, 1, h/(1+h), 0, 0)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from scipy.optimize import least_squares

from ..physio.microvascular import MicrovascularParams, vot_curve


@dataclass
class VOTRecord:
    t: np.ndarray                     # s
    sto2: np.ndarray                  # fraction 0..1
    t_occ: float                      # s, cuff reaches occlusion pressure
    t_rel: float                      # s, valve opens
    motion: Optional[np.ndarray] = None   # bool per sample (accelerometer flag)
    pressure: Optional[np.ndarray] = None  # mmHg cuff
    spo2: Optional[float] = None
    meta: Dict = field(default_factory=dict)


@dataclass
class VOTFit:
    k_rec: float = np.nan          # 1/s
    k_rec_se: float = np.nan
    tau_rec: float = np.nan        # s
    log_k_se: float = np.nan
    params: Dict[str, float] = field(default_factory=dict)
    features: Dict[str, float] = field(default_factory=dict)
    r2: float = np.nan
    resid_sd: float = np.nan
    ok: bool = False
    reasons: List[str] = field(default_factory=list)


def _ols_slope(t, y):
    if t.size < 3:
        return np.nan
    A = np.c_[np.ones_like(t), t]
    return float(np.linalg.lstsq(A, y, rcond=None)[0][1])


def model_free_features(rec: VOTRecord) -> Dict[str, float]:
    t, s = rec.t, rec.sto2
    base = (t >= rec.t_occ - 30) & (t < rec.t_occ)
    occ = (t >= rec.t_occ + 5) & (t < rec.t_rel)
    rec10 = (t >= rec.t_rel + 1) & (t < rec.t_rel + 11)
    post = t >= rec.t_rel
    s_base = float(np.median(s[base])) if base.any() else np.nan
    s_min = float(np.min(s[(t >= rec.t_occ) & (t < rec.t_rel + 3)]))
    s_peak = float(np.max(s[post])) if post.any() else np.nan
    mid = 0.5 * (s_min + s_base)
    above = np.flatnonzero(post & (s >= mid))
    t50 = float(t[above[0]] - rec.t_rel) if above.size else np.nan
    dt = np.median(np.diff(t))
    auc = float(np.sum(np.clip(s[post] - s_base, 0, None)) * dt)
    occ_a = (t >= rec.t_occ + 3) & (t < rec.t_occ + 0.5 * (rec.t_rel - rec.t_occ) + 1)
    occ_b = (t >= rec.t_occ + 0.5 * (rec.t_rel - rec.t_occ) + 1) & (t < rec.t_rel)
    sa_, sb_ = _ols_slope(t[occ_a], s[occ_a]), _ols_slope(t[occ_b], s[occ_b])
    decel = sb_ / sa_ if np.isfinite(sa_) and sa_ < 0 else np.nan
    return {
        "desat_deceleration": float(decel),
        "s_base": s_base,
        "s_min": s_min,
        "s_peak": s_peak,
        "desat_slope_pct_s": 100 * _ols_slope(t[occ], s[occ]),
        "resat_slope_pct_s": 100 * _ols_slope(t[rec10], s[rec10]),
        "baseline_slope_pct_s": 100 * _ols_slope(t[base], s[base]),
        "baseline_sd": float(np.std(s[base])) if base.any() else np.nan,
        "hyperemia_peak": s_peak - s_base,
        "t50_s": t50,
        "auc_hyperemia": auc,
    }


def _unpack(x):
    lm, lq, lh, lt, sa = x
    return MicrovascularParams(s_art=sa, m=np.exp(lm), q0=np.exp(lq), h=np.exp(lh), tau_h=np.exp(lt))


LOWER = np.array([np.log(1e-5), np.log(1e-4), np.log(1e-3), np.log(3.0), 0.85])
UPPER = np.array([np.log(5e-2), np.log(0.5), np.log(50.0), np.log(300.0), 1.0])


def fit_vot(rec: VOTRecord, s_art_fixed: Optional[float] = None) -> VOTFit:
    out = VOTFit()
    feats = model_free_features(rec)
    out.features = feats
    valid = np.ones_like(rec.t, dtype=bool) if rec.motion is None else ~np.asarray(rec.motion, bool)
    valid &= np.isfinite(rec.sto2)
    t, s = rec.t[valid], rec.sto2[valid]

    sa0 = s_art_fixed if s_art_fixed is not None else (rec.spo2 if rec.spo2 else 0.98)
    sb0 = feats["s_base"]
    m0 = max(-feats["desat_slope_pct_s"] / 100.0, 2e-4) if np.isfinite(feats["desat_slope_pct_s"]) else 2e-3
    q00 = m0 / max(sa0 - sb0, 0.03)
    k0 = np.log(2) / feats["t50_s"] if np.isfinite(feats["t50_s"]) and feats["t50_s"] > 0 else 5 * q00
    h0 = max(k0 / q00 - 1.0, 0.2)
    x0 = np.array([np.log(m0), np.log(q00), np.log(h0), np.log(30.0), np.clip(sa0, 0.86, 0.999)])
    x0 = np.clip(x0, LOWER + 1e-6, UPPER - 1e-6)
    lo, hi = LOWER.copy(), UPPER.copy()
    if s_art_fixed is not None:
        lo[4], hi[4] = s_art_fixed - 1e-6, s_art_fixed + 1e-6
        x0[4] = s_art_fixed

    def resid(x):
        return vot_curve(t, _unpack(x), rec.t_occ, rec.t_rel) - s

    try:
        res = least_squares(resid, x0, bounds=(lo, hi), method="trf", x_scale="jac")
    except Exception as exc:  # pragma: no cover
        out.reasons.append(f"fit failed: {exc}")
        return out

    p = _unpack(res.x)
    r = res.fun
    n, k = r.size, res.x.size - (1 if s_art_fixed is not None else 0)
    sigma2 = float(r @ r) / max(n - k, 1)
    rho = float(np.corrcoef(r[:-1], r[1:])[0, 1]) if n > 3 else 0.0
    rho = float(np.clip(rho, 0.0, 0.95))
    J = res.jac
    if s_art_fixed is not None:
        J = J[:, :4]
    C = sigma2 * np.linalg.pinv(J.T @ J) * (1 + rho) / (1 - rho)
    g = np.array([0.0, 1.0, p.h / (1 + p.h), 0.0, 0.0])[: C.shape[0]]
    var_logk = float(g @ C @ g)
    out.k_rec = p.k_rec
    out.log_k_se = float(np.sqrt(max(var_logk, 0.0)))
    out.k_rec_se = out.k_rec * out.log_k_se
    out.tau_rec = 1.0 / out.k_rec
    out.params = {"s_art": p.s_art, "m": p.m, "q0": p.q0, "h": p.h, "tau_h": p.tau_h, "s_base": p.s_base}
    ss_tot = float(np.sum((s - s.mean()) ** 2))
    out.r2 = 1.0 - float(r @ r) / ss_tot if ss_tot > 0 else np.nan
    out.resid_sd = float(np.sqrt(sigma2))
    out.ok, out.reasons = quality_check(rec, out)
    return out


def quality_check(rec: VOTRecord, fit: VOTFit,
                  min_desat_pct_s: float = 0.05, max_baseline_slope: float = 0.05, min_decel: float = 0.9,
                  min_r2: float = 0.90, max_resid_sd: float = 0.02, max_rel_se: float = 0.5):
    reasons = []
    f = fit.features
    if rec.motion is not None:
        m = np.asarray(rec.motion, bool)
        crit = (rec.t >= rec.t_occ - 30) & (rec.t < rec.t_rel + 60)
        if np.any(m & crit):
            reasons.append("motion during critical window")
    if not (f.get("desat_slope_pct_s", 0) < -min_desat_pct_s):
        reasons.append("insufficient desaturation (incomplete occlusion?)")
    # complete occlusion -> linear desaturation (q = 0); residual inflow -> exponential, decelerating
    if f.get("desat_deceleration", 1.0) < min_decel:
        reasons.append("decelerating desaturation (incomplete occlusion / residual inflow)")
    if abs(f.get("baseline_slope_pct_s", 0)) > max_baseline_slope:
        reasons.append("unstable baseline")
    sb = f.get("s_base", np.nan)
    if not (0.2 < sb < 0.98):
        reasons.append("baseline StO2 out of range (contact?)")
    if not (fit.r2 >= min_r2):
        reasons.append(f"poor model fit (R2={fit.r2:.2f})")
    if not (fit.resid_sd <= max_resid_sd):
        reasons.append("high residual noise")
    if not (fit.log_k_se <= max_rel_se):
        reasons.append("k_rec too uncertain")
    return len(reasons) == 0, reasons
