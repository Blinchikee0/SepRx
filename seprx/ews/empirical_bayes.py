r"""Empirical-Bayes calibration of the tipping forecaster and the CUSUM baseline.

The hand-set priors in :class:`seprx.ews.tipping.TippingPrior` and
:class:`seprx.ews.cusum.BaselinePrior` are replaced by values estimated from a training
cohort with known outcomes (Phase-1/3 data in reality; the simulator here):

1. Fold -> event delay  delta  (profile likelihood).  For each septic series i with event time e_i
   put t_c = e_i - delta and fit r = a_i + b_i sqrt((t_c - t)_+) by weighted least squares; delta*
   minimises the pooled weighted residual sum of squares.
2. Population prior of (a, b): method of moments corrected for estimation noise
       mean = avg(a_i),   var = max(var(a_i) - avg(se(a_i)^2), floor)
3. sigma_phys: pooled residual variance minus the measurement part avg((r SE(log k))^2).
4. "No-tipping" linear model: same method on non-septic series.
5. p_no_tip: chosen on a grid to maximise the log score of P(event within H) evaluated hourly.
6. CUSUM baseline: m_pop, s_pop from patient means of log tau at baseline; s_w from the pooled
   within-patient SD of stable patients.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import List, Sequence

import numpy as np

from .cusum import BaselinePrior
from .tipping import TippingForecaster, TippingPrior


@dataclass
class TrainSeries:
    t: np.ndarray          # hours of valid tests
    k: np.ndarray          # recovery rate (1/s)
    se: np.ndarray         # SE(log k)
    event: float           # observed shock time (inf if none)


def _wls(X, y, w):
    Xw = X * w[:, None]
    A = X.T @ Xw
    beta = np.linalg.solve(A, Xw.T @ y)
    cov = np.linalg.inv(A)
    return beta, cov


def _norm(s: TrainSeries, n_base: int):
    y = s.k / np.mean(s.k[:n_base])
    vm = (y * s.se) ** 2
    return y, vm


def _structural_fit(series: Sequence[TrainSeries], base: TippingPrior, n_base: int, shifts: np.ndarray,
                    floor: float = 1e-4, lin_b_sd_floor: float = 0.003) -> TippingPrior:
    """Steps 1-4: delay, (a, b) moments, sigma_phys, linear no-tip model (no tuning)."""
    sep = [s for s in series if np.isfinite(s.event) and s.t.size >= n_base + 4]
    sta = [s for s in series if not np.isfinite(s.event) and s.t.size >= n_base + 4]
    sp2 = base.sigma_phys**2

    def fit_all(delta, sp2):
        coefs, covs, res2, meas = [], [], [], []
        for s in sep:
            y, vm = _norm(s, n_base)
            g = np.sqrt(np.clip(s.event - delta - s.t, 0, None))
            if np.ptp(g) < 1e-6:
                continue
            X = np.c_[np.ones_like(g), g]
            beta, cov = _wls(X, y, 1.0 / (vm + sp2))
            coefs.append(beta)
            covs.append(cov)
            res2.append((y - X @ beta) ** 2)
            meas.append(vm)
        return np.array(coefs), np.array(covs), np.concatenate(res2), np.concatenate(meas)

    sse = [np.sum(r2 / (vm + sp2)) for _, _, r2, vm in (fit_all(d, sp2) for d in shifts)]
    delta = float(shifts[int(np.argmin(sse))])
    for _ in range(3):                                  # sigma_phys <-> weights fixed point
        coefs, covs, r2, vm = fit_all(delta, sp2)
        sp2 = max(np.mean(r2) - np.mean(vm), floor)
    a, b = coefs[:, 0], coefs[:, 1]
    va = max(np.var(a, ddof=1) - np.mean(covs[:, 0, 0]), floor)
    vb = max(np.var(b, ddof=1) - np.mean(covs[:, 1, 1]), floor)
    pr = replace(base, a_mean=float(a.mean()), a_sd=float(np.sqrt(va)), b_mean=float(b.mean()),
                 b_sd=float(np.sqrt(vb)), sigma_phys=float(np.sqrt(sp2)), shift_h=delta)
    if sta:
        lc, lcov = [], []
        for s in sta:
            y, vm = _norm(s, n_base)
            X = np.c_[np.ones_like(s.t), s.t - s.t[-1]]
            beta, cov = _wls(X, y, 1.0 / (vm + sp2))
            lc.append(beta)
            lcov.append(cov)
        lc, lcov = np.array(lc), np.array(lcov)
        pr = replace(pr, lin_a_mean=float(lc[:, 0].mean()),
                     lin_a_sd=float(np.sqrt(max(np.var(lc[:, 0], ddof=1) - lcov[:, 0, 0].mean(), floor))),
                     lin_b_mean=float(lc[:, 1].mean()),
                     lin_b_sd=float(max(np.sqrt(max(np.var(lc[:, 1], ddof=1) - lcov[:, 1, 1].mean(), 0.0)),
                                        lin_b_sd_floor)))
    return pr


def temper(pr: TippingPrior, kappa: float, p_no_tip: float) -> TippingPrior:
    """Inflate all prior SDs by kappa (guards against over-confidence from model misfit)."""
    return replace(pr, a_sd=pr.a_sd * kappa, b_sd=pr.b_sd * kappa, lin_a_sd=pr.lin_a_sd * kappa,
                   lin_b_sd=pr.lin_b_sd * kappa, p_no_tip=float(p_no_tip))


def fit_tipping_prior(series: Sequence[TrainSeries], base: TippingPrior = TippingPrior(), n_base: int = 4,
                      shifts: np.ndarray = np.arange(-2.0, 8.01, 0.25), horizon: float = 12.0,
                      p_grid: Sequence[float] = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8),
                      kappa_grid: Sequence[float] = (1.0, 1.5, 2.0, 3.0, 5.0), cv_folds: int = 3,
                      tune_p: bool = True, return_cv: bool = False):
    """Empirical-Bayes prior.  (p_no_tip, kappa) are chosen by K-fold CROSS-VALIDATED log score:
    the structural part is refitted on K-1 folds and scored on the held-out fold, so the tuning
    is never evaluated on the data that produced the estimates (in-sample tuning over-fits:
    it drove p_no_tip to the grid edge and produced over-confident intervals)."""
    pr_all = _structural_fit(series, base, n_base, shifts)
    if not tune_p:
        return (pr_all, {}) if return_cv else pr_all
    series = list(series)
    sep_idx = [i for i, s in enumerate(series) if np.isfinite(s.event)]
    sta_idx = [i for i, s in enumerate(series) if not np.isfinite(s.event)]
    fold = np.empty(len(series), int)
    for grp in (sep_idx, sta_idx):                     # stratified round-robin folds
        for j, i in enumerate(grp):
            fold[i] = j % cv_folds
    scores = np.zeros((len(p_grid), len(kappa_grid)))
    for f in range(cv_folds):
        tr = [s for s, k in zip(series, fold) if k != f]
        te = [s for s, k in zip(series, fold) if k == f]
        pr_f = _structural_fit(tr, base, n_base, shifts)
        for i, p in enumerate(p_grid):
            for j, kap in enumerate(kappa_grid):
                scores[i, j] += log_score(te, temper(pr_f, kap, p), horizon, n_base, step=3) / cv_folds
    i, j = np.unravel_index(int(np.argmax(scores)), scores.shape)
    pr = temper(pr_all, kappa_grid[j], p_grid[i])
    if return_cv:
        return pr, {"cv_log_score": scores.tolist(), "p_grid": list(p_grid), "kappa_grid": list(kappa_grid),
                    "best_p": p_grid[i], "best_kappa": kappa_grid[j]}
    return pr


def log_score(series: Sequence[TrainSeries], prior: TippingPrior, horizon: float = 12.0, n_base: int = 4,
              start: int = 8, step: int = 2) -> float:
    fc = TippingForecaster(prior, n_baseline=n_base)
    tot, n = 0.0, 0
    for s in series:
        for i in range(max(start, n_base + 2), s.t.size, step):
            post = fc.posterior(s.t[:i], s.k[:i], s.se[:i], float(s.t[i - 1]))
            p = np.clip(post.p_tip_within(horizon), 1e-4, 1 - 1e-4)
            y = np.isfinite(s.event) and (s.event - s.t[i - 1] <= horizon)
            tot += np.log(p if y else 1 - p)
            n += 1
    return tot / max(n, 1)


def fit_baseline_prior(series: Sequence[TrainSeries], n_base: int = 12, floor: float = 0.02) -> BaselinePrior:
    """CUSUM baseline prior from log tau = -log k during each patient's first n_base tests."""
    means, within = [], []
    for s in series:
        y = -np.log(s.k[:n_base])
        if y.size >= 3:
            means.append(y.mean())
            within.append(np.var(y, ddof=1))
    sw2 = max(float(np.mean(within)), floor**2)
    s_pop2 = max(float(np.var(means, ddof=1)) - sw2 / n_base, floor**2)
    return BaselinePrior(m_pop=float(np.mean(means)), s_pop=float(np.sqrt(s_pop2)), s_w=float(np.sqrt(sw2)))


def simulate_training_series(n_septic: int, n_stable: int, seed: int = 0, max_h: float = 72.0,
                             hypothesis: str = "dynamic", personal_prior_after: int = 0) -> List[TrainSeries]:
    """Training cohort from the simulator (replace by Phase-1/3 data in practice).

    personal_prior_after > 0 fits each patient's series as the monitor does with that setting.
    """
    from ..physio.patient import random_patient
    from ..signal.vot import fit_series

    rng = np.random.default_rng(seed)
    out = []
    for septic, n in ((True, n_septic), (False, n_stable)):
        for _ in range(n):
            pt = random_patient(rng, septic=septic, hypothesis=hypothesis)
            ev = pt.shock_time
            t_end = min(max_h, ev - 0.5) if np.isfinite(ev) else max_h
            hours = np.arange(0.0, t_end + 1e-9, 1.0)
            fits = fit_series([pt.vot_record(float(th)) for th in hours], personal_prior_after)
            T, K, S = [], [], []
            for th, f in zip(hours, fits):
                if f.ok:
                    T.append(th), K.append(f.k_rec), S.append(f.log_k_se)
            out.append(TrainSeries(np.array(T), np.array(K), np.array(S), float(ev) if np.isfinite(ev) else np.inf))
    return out


def save_priors(path, tip: TippingPrior, base: BaselinePrior) -> None:
    import dataclasses
    import json
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"tipping_prior": dataclasses.asdict(tip), "baseline_prior": dataclasses.asdict(base)}, f, indent=1)


def load_priors(path):
    """(TippingPrior, BaselinePrior) from a JSON written by experiments/exp10_empirical_bayes.py.

    These priors are calibrated on the cohort they were fitted to (the simulator here); refit them
    on real Phase-1/3 data before using the forecaster on patients.
    """
    import json
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return TippingPrior(**d["tipping_prior"]), BaselinePrior(**d["baseline_prior"])


def monitor_kwargs(path) -> dict:
    """Keyword arguments for SepRxMonitor from an empirical-Bayes JSON (incl. the timing model)."""
    import json
    from .cusum import BaselineCUSUM
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    kw = {"forecaster": TippingForecaster(TippingPrior(**d["tipping_prior"])),
          "cusum": BaselineCUSUM(prior=BaselinePrior(**d["baseline_prior"]))}
    if "timing_prior" in d:
        kw["timing_forecaster"] = TippingForecaster(TippingPrior(**d["timing_prior"]))
    if "ttt_cqr_margin_h" in d:
        kw["ttt_cqr_margin_h"] = float(d["ttt_cqr_margin_h"])
    if "personal_prior_after" in d:
        kw["personal_prior_after"] = int(d["personal_prior_after"])
    return kw
