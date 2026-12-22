r"""VOT record, mechanistic fit, model-free features and quality control.

The fit uses the exact semi-analytic solution of the oxygen-balance model in
:mod:`seprx.physio.microvascular`.  Parameters are fitted in log-space

    theta = (log m, log q0, log h, log tau_h, S_a)

by trust-region least squares.  The covariance is the Gauss-Newton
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
    seen = np.isfinite(rec.sto2)          # a frame the ADC missed is a gap, not a number
    t, s = rec.t[seen], rec.sto2[seen]
    base = (t >= rec.t_occ - 30) & (t < rec.t_occ)
    occ = (t >= rec.t_occ + 5) & (t < rec.t_rel)
    rec10 = (t >= rec.t_rel + 1) & (t < rec.t_rel + 11)
    post = t >= rec.t_rel
    s_base = float(np.median(s[base])) if base.any() else np.nan
    low = (t >= rec.t_occ) & (t < rec.t_rel + 3)
    s_min = float(np.min(s[low])) if low.any() else np.nan
    s_peak = float(np.max(s[post])) if post.any() else np.nan
    mid = 0.5 * (s_min + s_base)
    above = np.flatnonzero(post & (s >= mid))
    t50 = float(t[above[0]] - rec.t_rel) if above.size else np.nan
    dt = np.median(np.diff(t)) if t.size > 1 else np.nan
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


@dataclass(frozen=True)
class VOTFitPrior:
    """Weak population priors for the weakly identified directions of the fit (MAP + Laplace).

    (S_a, q0, h) trade off along a likelihood ridge; without regularisation the least-squares
    optimum wanders along it with the noise and the Gauss-Newton SE is far too small there.
    The priors act only on S_a (in the *observed* StO2 scale) and on the hyperemia decay tau_h;
    the recovery rate itself (q0, h) is left free.
    """
    s_art: tuple = (0.95, 0.03)
    log_tau_h: tuple = (float(np.log(30.0)), 0.7)


DEFAULT_PRIOR = VOTFitPrior()

# extra starting points (log tau_h, factor on h, shrink of S_a - s_base or None) tried when multistart is on
EXTRA_STARTS = ((float(np.log(60.0)), 2.0, None),)


def fit_vot(rec: VOTRecord, s_art_fixed: Optional[float] = None,
            prior: Optional[VOTFitPrior] = DEFAULT_PRIOR, multistart: bool = True,
            se: str = "laplace", n_boot: int = 30) -> VOTFit:
    """Fit one VOT record. multistart also starts from a long hyperaemia (EXTRA_STARTS) and keeps the lower cost."""
    out = VOTFit()
    feats = model_free_features(rec)
    out.features = feats
    if not np.isfinite([feats["s_base"], feats["s_min"], feats["s_peak"]]).all():
        out.reasons = ["no signal before, during or after the occlusion"]
        return out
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

    starts = [x0]
    if multistart:
        # second basin of the fit surface: a long hyperaemia with a larger reserve. It wins when the observed StO2
        # scale is compressed (dark skin), where the default start converges to a 30% low k_rec (exp. 23)
        for log_tau_h, h_factor, sa in EXTRA_STARTS:
            xs = x0.copy()
            xs[2] += np.log(h_factor)
            xs[3] = log_tau_h
            if sa is not None and s_art_fixed is None:
                xs[4] = sb0 + sa * (xs[4] - sb0)
            starts.append(np.clip(xs, lo + 1e-7, hi - 1e-7))

    def solve(fun, starts_):
        best = None
        for xs in starts_:
            try:
                r_ = least_squares(fun, xs, bounds=(lo, hi), method="trf", x_scale="jac")
            except Exception as exc:  # pragma: no cover
                out.reasons.append(f"fit failed: {exc}")
                continue
            if best is None or r_.cost < best.cost - 1e-12:
                best = r_
        return best

    n = t.size
    if prior is None:
        res = solve(resid, starts)
        if res is None:  # pragma: no cover
            return out
        r = res.fun
    else:
        # noise level from the flat baseline, so the MAP fit needs only one pass
        bmask = (t >= rec.t_occ - 45) & (t < rec.t_occ - 1)
        bs = s[bmask] - np.mean(s[bmask]) if bmask.sum() > 20 else s - np.median(s)
        rho0 = float(np.clip(np.corrcoef(bs[:-1], bs[1:])[0, 1], 0.0, 0.95)) if bs.size > 3 else 0.0
        s_pilot = float(np.sqrt(np.var(bs) * (1 + rho0) / (1 - rho0))) or 1e-3
        idx, mu, sd = [3], [prior.log_tau_h[0]], [prior.log_tau_h[1]]
        if s_art_fixed is None:
            idx, mu, sd = idx + [4], mu + [prior.s_art[0]], sd + [prior.s_art[1]]
        idx, mu, sd = np.array(idx), np.array(mu), np.array(sd)

        def resid_map(x):
            # MAP: minimise SSR + s_eff^2 sum(((x - mu)/sd)^2)  (Laplace / Gauss-Newton posterior)
            return np.r_[resid(x), s_pilot * (x[idx] - mu) / sd]

        res = solve(resid_map, starts)
        if res is None:  # pragma: no cover
            return out
        r = res.fun[:n]
    k = res.x.size - (1 if s_art_fixed is not None else 0)
    sigma2 = float(r @ r) / max(n - k, 1)
    rho = float(np.corrcoef(r[:-1], r[1:])[0, 1]) if n > 3 else 0.0
    rho = float(np.clip(rho, 0.0, 0.95))
    s_eff = np.sqrt(sigma2 * (1 + rho) / (1 - rho))      # noise per effective sample
    if prior is not None:
        res.jac[n:] *= s_eff / s_pilot                    # re-scale prior rows to the final noise estimate

    p = _unpack(res.x)
    J = res.jac
    if s_art_fixed is not None:
        J = J[:, :4]
    C = s_eff**2 * np.linalg.pinv(J.T @ J)
    g = np.array([0.0, 1.0, p.h / (1 + p.h), 0.0, 0.0])[: C.shape[0]]
    var_logk = float(g @ C @ g)
    out.k_rec = p.k_rec
    out.log_k_se = float(np.sqrt(max(var_logk, 0.0)))
    if se == "bootstrap":
        # parametric bootstrap with AR(1) residuals; unlike Laplace it sees the curved ridge
        from scipy.signal import lfilter
        rng = np.random.default_rng(abs(hash((round(out.k_rec, 9), n))) % (2**32))
        mfit = vot_curve(t, p, rec.t_occ, rec.t_rel)
        sd = float(np.std(r))
        logk = []
        for _ in range(n_boot):
            w = rng.standard_normal(t.size)
            w[0] /= np.sqrt(1 - rho**2)
            e = lfilter([sd * np.sqrt(1 - rho**2)], [1.0, -rho], w)
            sim = VOTRecord(t=t, sto2=mfit + e, t_occ=rec.t_occ, t_rel=rec.t_rel, spo2=rec.spo2)
            logk.append(np.log(fit_vot(sim, s_art_fixed=s_art_fixed, prior=prior).k_rec))
        out.log_k_se = max(out.log_k_se, float(np.std(logk, ddof=1)))
    out.k_rec_se = out.k_rec * out.log_k_se
    out.tau_rec = 1.0 / out.k_rec
    out.params = {"s_art": p.s_art, "m": p.m, "q0": p.q0, "h": p.h, "tau_h": p.tau_h, "s_base": p.s_base}
    ss_tot = float(np.sum((s - s.mean()) ** 2))
    out.r2 = 1.0 - float(r @ r) / ss_tot if ss_tot > 0 else np.nan
    out.resid_sd = float(np.sqrt(sigma2))
    out.ok, out.reasons = quality_check(rec, out)
    return out


def _noise_scale(rec: VOTRecord, t, s):
    bmask = (t >= rec.t_occ - 45) & (t < rec.t_occ - 1)
    bs = s[bmask] - np.mean(s[bmask]) if bmask.sum() > 20 else s - np.median(s)
    rho = float(np.clip(np.corrcoef(bs[:-1], bs[1:])[0, 1], 0.0, 0.95)) if bs.size > 3 else 0.0
    return float(np.sqrt(np.var(bs) * (1 + rho) / (1 - rho))) or 1e-3


def patient_prior(records: List[VOTRecord], base: VOTFitPrior = DEFAULT_PRIOR,
                  min_sd: tuple = (0.003, 0.07), inflate: float = 1.5, multistart: bool = True) -> VOTFitPrior:
    """Personal prior for S_a and tau_h from a joint fit of the patient's own tests.

    S_a and tau_h are shared across the records, m, q0 and h are free per record. With ten or so
    tests the shared shape is pinned down by the data, so later single-test fits no longer slide
    along the (S_a, q0, h) ridge towards the population prior. The returned sd is the joint SE
    times `inflate`, floored at `min_sd`, to leave room for slow drift.
    """
    fits, data = [], []
    for rec in records:
        f = fit_vot(rec, prior=base, multistart=multistart)
        if not f.ok:
            continue
        valid = np.isfinite(rec.sto2) & (~np.asarray(rec.motion, bool) if rec.motion is not None else True)
        t, s = rec.t[valid], rec.sto2[valid]
        fits.append(f)
        data.append((rec, t, s, _noise_scale(rec, t, s)))
    if len(data) < 3:
        return base
    nrec = len(data)
    x0 = [np.median([np.log(f.params["tau_h"]) for f in fits]), np.median([f.params["s_art"] for f in fits])]
    for f in fits:
        x0 += [np.log(f.params["m"]), np.log(f.params["q0"]), np.log(f.params["h"])]
    x0 = np.array(x0)
    lo = np.r_[LOWER[3], LOWER[4], np.tile(LOWER[:3], nrec)]
    hi = np.r_[UPPER[3], UPPER[4], np.tile(UPPER[:3], nrec)]
    x0 = np.clip(x0, lo + 1e-6, hi - 1e-6)
    sizes = [d[1].size for d in data]

    def resid(x):
        out = []
        for i, (rec, t, s, sc) in enumerate(data):
            xi = np.r_[x[2 + 3 * i: 5 + 3 * i], x[0], x[1]]
            out.append((vot_curve(t, _unpack(xi), rec.t_occ, rec.t_rel) - s) / sc)
        out.append([(x[0] - base.log_tau_h[0]) / base.log_tau_h[1], (x[1] - base.s_art[0]) / base.s_art[1]])
        return np.concatenate(out)

    from scipy.sparse import lil_matrix
    sp = lil_matrix((sum(sizes) + 2, x0.size), dtype=int)
    row = 0
    for i, m in enumerate(sizes):
        sp[row:row + m, [0, 1, 2 + 3 * i, 3 + 3 * i, 4 + 3 * i]] = 1
        row += m
    sp[row, 0] = sp[row + 1, 1] = 1
    res = least_squares(resid, x0, bounds=(lo, hi), method="trf", x_scale="jac", jac_sparsity=sp)
    J = res.jac.toarray() if hasattr(res.jac, "toarray") else res.jac
    dof = max(res.fun.size - x0.size, 1)
    scale = max(float(res.fun @ res.fun) / dof, 1.0)
    C = scale * np.linalg.pinv(J.T @ J)
    se_lt, se_sa = np.sqrt(max(C[0, 0], 0.0)), np.sqrt(max(C[1, 1], 0.0))
    return VOTFitPrior(s_art=(float(res.x[1]), float(max(inflate * se_sa, min_sd[0]))),
                       log_tau_h=(float(res.x[0]), float(max(inflate * se_lt, min_sd[1]))))


def fit_series(records: List[VOTRecord], personal_prior_after: int = 10, se: str = "laplace") -> List[VOTFit]:
    """Fit one patient's tests in time order, the way the monitor does.

    Tests are fitted with the population prior until `personal_prior_after` of them pass QC. Then a
    personal prior is built from those tests and every test, earlier ones included, is fitted with it.
    With personal_prior_after=0 every test keeps the population prior.
    """
    fits = [fit_vot(r, se=se) for r in records]
    if personal_prior_after <= 0:
        return fits
    ok = np.flatnonzero([f.ok for f in fits])
    if ok.size < personal_prior_after:
        return fits
    first = ok[personal_prior_after - 1] + 1
    pp = patient_prior(records[:first])
    return [fit_vot(r, se=se, prior=pp) for r in records]


def quality_check(rec: VOTRecord, fit: VOTFit,
                  min_desat_pct_s: float = 0.05, max_baseline_slope: float = 0.05, min_decel: float = 0.9,
                  min_r2: float = 0.90, max_resid_sd: float = 0.02, max_rel_se: float = 0.5, max_missing: float = 0.1):
    reasons = []
    f = fit.features
    crit = (rec.t >= rec.t_occ - 30) & (rec.t < rec.t_rel + 60)
    if rec.motion is not None and np.any(np.asarray(rec.motion, bool) & crit):
        reasons.append("motion during critical window")
    if crit.any() and np.mean(~np.isfinite(rec.sto2[crit])) > max_missing:
        reasons.append("too many missing samples")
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
