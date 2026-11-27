"""Experiment 10 — empirical-Bayes calibration of the forecaster and the CUSUM baseline.

1. Train: simulate a cohort with known outcomes (seed 1001), fit all VOT tests, estimate the priors
   (seprx.ews.empirical_bayes); (p_no_tip, prior temperature) chosen by 3-fold cross-validated log score.
2. Test: an independent cohort (seed 21, same as benchmarks/bench.py).  The SAME fitted tests are
   fed to monitors with different priors, so the comparison isolates the effect of the priors.
3. Intervals for the time to shock are conformalised by cross-conformal CQR over test patients
   (margin from even-indexed patients applied to odd ones and vice versa), so the interval WIDTH
   can be compared at equal guaranteed coverage.

Run:  python experiments/exp10_empirical_bayes.py [n_train_per_arm] [n_test_per_arm]
"""
from __future__ import annotations

import dataclasses
import json
import pathlib
import pickle
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.conformal.regression import CQR  # noqa: E402
from seprx.ews.cusum import BaselineCUSUM, BaselinePrior  # noqa: E402
from seprx.ews.empirical_bayes import (fit_baseline_prior, fit_tipping_prior, save_priors,  # noqa: E402
                                       simulate_training_series)
from seprx.ews.tipping import TippingForecaster, TippingPrior  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.pipeline.closed_loop import SepRxMonitor  # noqa: E402
from seprx.signal.vot import fit_vot  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"


def cached(name, fn):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{name}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    obj = fn()
    pickle.dump(obj, open(f, "wb"))
    return obj


def fitted_test_cohort(n, seed=21):
    rng = np.random.default_rng(seed)
    cohort = []
    for septic in (True, False):
        for _ in range(n):
            pt = random_patient(rng, septic=septic)
            shock = pt.shock_time
            t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
            fits = [(float(th), fit_vot(pt.vot_record(float(th)))) for th in np.arange(0.0, t_end + 1e-9, 1.0)]
            cohort.append((septic, shock, t_end, fits))
    return cohort


def evaluate(cohort, tip: TippingPrior, base: BaselinePrior, H=12.0, timing: TippingPrior = None):
    from sklearn.metrics import roc_auc_score
    P, Y, iv, leads, fa, days, sens = [], [], [], [], 0, 0.0, 0
    for pid, (septic, shock, t_end, fits) in enumerate(cohort):
        mon = SepRxMonitor(forecaster=TippingForecaster(tip), cusum=BaselineCUSUM(prior=base),
                           check_consistency=False, ttt_cqr_margin_h=0.0,
                           timing_forecaster=None if timing is None else TippingForecaster(timing))
        for th, f in fits:
            st = mon.ingest_fit(th, f)
            if st.p_tip and th >= 8:
                P.append(st.p_tip[H])
                Y.append(int(np.isfinite(shock) and shock - th <= H))
                if np.isfinite(shock) and shock - th <= 24:
                    iv.append((pid, st.ttt_q[0], st.ttt_q[1], st.ttt_q[2], shock - th))
        if septic:
            if mon.alarm_time is not None and mon.alarm_time < shock:
                sens += 1
                leads.append(shock - mon.alarm_time)
        else:
            fa += mon.alarm_time is not None
            days += t_end / 24
    P, Y, iv = np.clip(np.array(P), 1e-4, 1 - 1e-4), np.array(Y), np.array(iv)
    # cross-conformal CQR over patients (80 % nominal)
    even = (iv[:, 0] % 2) == 0
    cov, width, margins = [], [], []
    for cal, tst in ((even, ~even), (~even, even)):
        q = CQR(alpha=0.2).fit(iv[cal, 4], iv[cal, 1], iv[cal, 3])
        margins.append(q.Q)
        lo, hi = q.interval(iv[tst, 1], iv[tst, 3])
        cov.append(np.mean((iv[tst, 4] >= lo) & (iv[tst, 4] <= hi)))
        width.append(np.median(hi - np.maximum(lo, 0)))
    n_sep = sum(1 for c in cohort if c[0])
    return {"brier": float(np.mean((P - Y) ** 2)),
            "logloss": float(-np.mean(Y * np.log(P) + (1 - Y) * np.log(1 - P))),
            "auroc": float(roc_auc_score(Y, P)),
            "ttt_median_abs_err_h": float(np.median(np.abs(iv[:, 2] - iv[:, 4]))),
            "ttt_interval_coverage_raw": float(np.mean((iv[:, 4] >= iv[:, 1]) & (iv[:, 4] <= iv[:, 3]))),
            "ttt_cqr_coverage": float(np.mean(cov)), "ttt_cqr_median_width_h": float(np.mean(width)),
            "ttt_cqr_margin_h": float(np.mean(margins)),
            "sensitivity": sens / n_sep, "lead_median_h": float(np.median(leads)) if leads else None,
            "false_alarms_per_day": float(fa / max(days, 1e-9))}


def main(n_train=60, n_test=30):
    t0 = time.time()
    train = cached(f"train_{n_train}", lambda: simulate_training_series(n_train, n_train, seed=1001))
    test = cached(f"test_{n_test}", lambda: fitted_test_cohort(n_test))
    print(f"cohorts ready in {time.time() - t0:.0f}s")
    t0 = time.time()
    tip, cv = fit_tipping_prior(train, return_cv=True)
    base = fit_baseline_prior(train)
    print(f"priors fitted in {time.time() - t0:.0f}s: best p_no_tip={cv['best_p']}, kappa={cv['best_kappa']}")
    untempered = fit_tipping_prior(train, tune_p=False)
    res = {"tipping_prior": dataclasses.asdict(tip), "baseline_prior": dataclasses.asdict(base), "cv": cv,
           "n_train_per_arm": n_train, "n_test_per_arm": n_test,
           "default": evaluate(test, TippingPrior(), BaselinePrior()),
           "empirical_bayes": evaluate(test, tip, base),
           "eb_untuned_in_sample_style": evaluate(test, dataclasses.replace(untempered, p_no_tip=0.05), base),
           "eb_combined": evaluate(test, tip, base, timing=dataclasses.replace(untempered, p_no_tip=tip.p_no_tip)),
           "eb_forecaster_only": evaluate(test, tip, BaselinePrior()),
           "eb_cusum_only": evaluate(test, TippingPrior(), base)}
    json.dump(res, open(OUT / "exp10.json", "w"), indent=1, default=float)
    save_priors(OUT / "eb_prior.json", tip, base)
    d = json.load(open(OUT / "eb_prior.json"))
    d["timing_prior"] = dataclasses.asdict(dataclasses.replace(untempered, p_no_tip=tip.p_no_tip))
    d["ttt_cqr_margin_h"] = res["eb_combined"]["ttt_cqr_margin_h"]
    json.dump(d, open(OUT / "eb_prior.json", "w"), indent=1)
    keys = ("default", "empirical_bayes", "eb_untuned_in_sample_style", "eb_combined", "eb_forecaster_only",
            "eb_cusum_only")
    print(json.dumps({k: res[k] for k in keys}, indent=1, default=float))
    print(json.dumps(res["tipping_prior"], indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]) if a else 60, int(a[1]) if len(a) > 1 else 30)
