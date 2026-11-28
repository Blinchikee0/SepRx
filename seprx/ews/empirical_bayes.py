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
from typing import List, Optional, Sequence

import numpy as np

from .cusum import BaselinePrior
from .tipping import TippingForecaster, TippingPrior, shape_regressor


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


def _wls_many(y, w, G):
    """Weighted fits y = a + b g for every row of G at once: (sse, a, b, var_a, var_b), one per row."""
    sw, sy = w.sum(), w @ y
    sg, sgg, sgy = G @ w, (G * G) @ w, G @ (w * y)
    det = sw * sgg - sg * sg
    ok = det > 1e-12 * np.maximum(sw * sgg, 1e-300)
    det = np.where(ok, det, np.nan)
    b = (sw * sgy - sg * sy) / det
    a = (sy - sg * b) / sw
    r = y[None, :] - a[:, None] - b[:, None] * G
    sse = np.where(ok, (r * r) @ w, np.inf)
    return sse, a, b, sgg / det, sw / det


# shape grid used by the v0.6 priors: onset-to-fold duration D (1e4 h = no plateau) and saturation S
# (0 = pure square-root law, -1 = straight decline, the H_level shape)
ONSET_GRID_H = (8.0, 12.0, 18.0, 27.0, 40.0, 60.0, 90.0, 1e4)
SAT_GRID_H = (0.0, 5.0, 10.0, 20.0, 40.0, 80.0, -1.0)
# prior mass kept on the straight-decline shapes when the training cohort comes from one hypothesis only (v0.6.0;
# exp. 22 shows the trade-off for 0.1-0.3). Since v0.6.1 the cohort mixes both hypotheses and the share is learned.
LINEAR_MASS = 0.2
# per-patient noise: the population sigma_phys counts as this many tests (TippingPrior.noise_n0)
NOISE_N0 = 10.0


def _structural_fit(series: Sequence[TrainSeries], base: TippingPrior, n_base: int, shifts: np.ndarray,
                    floor: float = 1e-4, lin_b_sd_floor: float = 0.003, onset_h: Sequence[float] = (),
                    sat_h: Sequence[float] = (), smooth: float = 0.5, linear_mass: Optional[float] = None
                    ) -> TippingPrior:
    """Steps 1-4: delay, (a, b) moments, sigma_phys, linear no-tip model (no tuning).

    With a shape grid (onset_h, sat_h) every septic series also picks its best (D, S) pair; the prior
    weights of the pairs are the pick counts plus `smooth`. linear_mass, if given, rescales the weights so that
    the straight-decline shapes (S < 0) hold that share of the prior.
    """
    sep = [s for s in series if np.isfinite(s.event) and s.t.size >= n_base + 4]
    sta = [s for s in series if not np.isfinite(s.event) and s.t.size >= n_base + 4]
    sp2 = base.sigma_phys**2
    pairs = [(d, s) for d in (tuple(onset_h) or (np.inf,)) for s in (tuple(sat_h) or (0.0,))]

    def fit_all(delta, sp2):
        coefs, covs, res2, meas, picks = [], [], [], [], []
        for s in sep:
            y, vm = _norm(s, n_base)
            w = 1.0 / (vm + sp2)
            tau = s.event - delta - s.t
            G = np.stack([shape_regressor(tau, d, sh) for d, sh in pairs])
            sse, a, b, va, vb = _wls_many(y, w, G)
            if not np.isfinite(sse).any():
                continue
            j = int(np.argmin(sse))
            coefs.append((a[j], b[j]))
            covs.append((va[j], vb[j]))
            res2.append((y - a[j] - b[j] * G[j]) ** 2)
            meas.append(vm)
            picks.append(j)
        return np.array(coefs), np.array(covs), np.concatenate(res2), np.concatenate(meas), np.array(picks)

    sse = [np.sum(r2 / (vm + sp2)) for _, _, r2, vm, _ in (fit_all(d, sp2) for d in shifts)]
    delta = float(shifts[int(np.argmin(sse))])
    for _ in range(3):                                  # sigma_phys <-> weights fixed point
        coefs, covs, r2, vm, picks = fit_all(delta, sp2)
        sp2 = max(np.mean(r2) - np.mean(vm), floor)
    a, b = coefs[:, 0], coefs[:, 1]
    va = max(np.var(a, ddof=1) - np.mean(covs[:, 0]), floor)
    vb = max(np.var(b, ddof=1) - np.mean(covs[:, 1]), floor)
    pr = replace(base, a_mean=float(a.mean()), a_sd=float(np.sqrt(va)), b_mean=float(b.mean()),
                 b_sd=float(np.sqrt(vb)), sigma_phys=float(np.sqrt(sp2)), shift_h=delta)
    if len(pairs) > 1:
        w = (np.bincount(picks, minlength=len(pairs)) + smooth).astype(float)
        lin = np.array([s_ < 0 for _, s_ in pairs])
        if linear_mass is not None and lin.any() and (~lin).any():
            w[lin] *= linear_mass / w[lin].sum()
            w[~lin] *= (1.0 - linear_mass) / w[~lin].sum()
        pr = replace(pr, onset_h=tuple(onset_h), sat_h=tuple(sat_h), shape_w=tuple((w / w.sum()).tolist()))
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
                      tune_p: bool = True, return_cv: bool = False, onset_h: Sequence[float] = (),
                      sat_h: Sequence[float] = (), linear_mass: Optional[float] = None):
    """Empirical-Bayes prior.  (p_no_tip, kappa) are chosen by K-fold CROSS-VALIDATED log score:
    the structural part is refitted on K-1 folds and scored on the held-out fold, so the tuning
    is never evaluated on the data that produced the estimates (in-sample tuning over-fits:
    it drove p_no_tip to the grid edge and produced over-confident intervals).

    onset_h and sat_h switch on the shape grid of the tipping model (see seprx.ews.tipping);
    ONSET_GRID_H and SAT_GRID_H are the grids used for the shipped priors."""
    shape = {"onset_h": onset_h, "sat_h": sat_h, "linear_mass": linear_mass}
    pr_all = _structural_fit(series, base, n_base, shifts, **shape)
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
        pr_f = _structural_fit(tr, base, n_base, shifts, **shape)
        for j, kap in enumerate(kappa_grid):
            scores[:, j] += log_score_grid(te, temper(pr_f, kap, 0.5), p_grid, horizon, n_base, step=3) / cv_folds
    i, j = np.unravel_index(int(np.argmax(scores)), scores.shape)
    pr = temper(pr_all, kappa_grid[j], p_grid[i])
    if return_cv:
        return pr, {"cv_log_score": scores.tolist(), "p_grid": list(p_grid), "kappa_grid": list(kappa_grid),
                    "best_p": p_grid[i], "best_kappa": kappa_grid[j]}
    return pr


def log_score_grid(series: Sequence[TrainSeries], prior: TippingPrior, p_grid: Sequence[float],
                   horizon: float = 12.0, n_base: int = 4, start: int = 8, step: int = 2) -> np.ndarray:
    """Mean log score of P(event within horizon) for every p_no_tip in p_grid (one likelihood pass)."""
    fc = TippingForecaster(prior, n_baseline=n_base)
    tot, n = np.zeros(len(p_grid)), 0
    for s in series:
        for i in range(max(start, n_base + 2), s.t.size, step):
            p = fc.p_tip_within_many(s.t[:i], s.k[:i], s.se[:i], float(s.t[i - 1]), horizon, p_grid)
            p = np.clip(p, 1e-4, 1 - 1e-4)
            y = np.isfinite(s.event) and (s.event - s.t[i - 1] <= horizon)
            tot += np.log(p if y else 1 - p)
            n += 1
    return tot / max(n, 1)


def log_score(series: Sequence[TrainSeries], prior: TippingPrior, horizon: float = 12.0, n_base: int = 4,
              start: int = 8, step: int = 2) -> float:
    return float(log_score_grid(series, prior, [prior.p_no_tip], horizon, n_base, start, step)[0])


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


def _train_series_one(args) -> TrainSeries:
    from ..signal.vot import fit_series
    pt, max_h, personal_prior_after = args
    ev = pt.shock_time
    t_end = min(max_h, ev - 0.5) if np.isfinite(ev) else max_h
    hours = np.arange(0.0, t_end + 1e-9, 1.0)
    fits = fit_series([pt.vot_record(float(th)) for th in hours], personal_prior_after)
    T, K, S = [], [], []
    for th, f in zip(hours, fits):
        if f.ok:
            T.append(th), K.append(f.k_rec), S.append(f.log_k_se)
    return TrainSeries(np.array(T), np.array(K), np.array(S), float(ev) if np.isfinite(ev) else np.inf)


def simulate_training_series(n_septic: int, n_stable: int, seed: int = 0, max_h: float = 72.0,
                             hypothesis: str = "dynamic", personal_prior_after: int = 0,
                             workers: int = 1) -> List[TrainSeries]:
    """Training cohort from the simulator (replace by Phase-1/3 data in practice).

    personal_prior_after > 0 fits each patient's series as the monitor does with that setting. With workers > 1
    the patients are fitted in parallel processes; the result is the same as with one.
    """
    from ..physio.patient import random_patient

    rng = np.random.default_rng(seed)
    jobs = [(random_patient(rng, septic=septic, hypothesis=hypothesis), max_h, personal_prior_after)
            for septic, n in ((True, n_septic), (False, n_stable)) for _ in range(n)]
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(workers) as ex:
            return list(ex.map(_train_series_one, jobs, chunksize=1))
    return [_train_series_one(j) for j in jobs]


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
    mon = dict(d.get("monitor", {}))
    cusum_kw = {"budget": float(mon.pop("cusum_budget"))} if "cusum_budget" in mon else {}
    kw = {"forecaster": TippingForecaster(TippingPrior(**d["tipping_prior"])),
          "cusum": BaselineCUSUM(prior=BaselinePrior(**d["baseline_prior"]), **cusum_kw)}
    if "timing_prior" in d:
        kw["timing_forecaster"] = TippingForecaster(TippingPrior(**d["timing_prior"]))
    if "ttt_cqr_margin_h" in d:
        kw["ttt_cqr_margin_h"] = float(d["ttt_cqr_margin_h"])
    if "personal_prior_after" in d:
        p = d["personal_prior_after"]
        kw["personal_prior_after"] = tuple(int(x) for x in p) if isinstance(p, (list, tuple)) else int(p)
    if "personal_prior_after" in mon:
        p = mon.pop("personal_prior_after")
        kw["personal_prior_after"] = tuple(int(x) for x in p) if isinstance(p, (list, tuple)) else int(p)
    kw.update(mon)          # alarm_p, alarm_H, confirm_alarm, confirm_timeout_h
    return kw
