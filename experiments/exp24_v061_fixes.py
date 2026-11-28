"""Experiment 24 (v0.6.1): three fixes for the weak points of v0.6, with the rules written down before the run.

1. Mixed training cohort. The priors are fitted on 60 septic H_dyn + 30 septic H_level + 60 stable patients (two to
   one: the working hypothesis keeps the larger share, the alternative a third). The share of the straight-decline
   shape is then learned from the data instead of being set by hand to 20%.
2. Separate calibration cohort for the time-to-shock interval: 80 H_dyn + 40 H_level septic patients (seeds 1003,
   1004). In v0.6 the conformal margin came from the training patients, to whom the priors had been fitted, and the
   80% interval covered only 74% of the test cases.
3. Stricter alarm rule, fixed before the run: among the settings with at most 2 false-alarm stays in the 60 stable
   training stays (3.3%) and at least 95% sensitivity, the one with the longest median lead time; ties go to fewer
   tests a day. Grid: P(shock in 12 h) threshold 0.5 / 0.7 / 0.9, CUSUM budget 0.05 / 0.02 / 0.01, repeat test
   off / on.

Evaluation in real time (as in exp. 21) on three cohorts:
  the test cohort of exp. 10/18/21 (seed 21, 30 septic + 30 stable, H_dyn),
  a fresh cohort not used before (seed 31, 30 septic + 60 stable, H_dyn),
  an H_level cohort (seed 41, 30 septic).
Arms: v0.5, v0.6.0 (as shipped before this experiment, docs/results/eb_prior_v060.json) and v0.6.1.

    python experiments/exp24_v061_fixes.py [n_workers]
"""
from __future__ import annotations

import dataclasses
import itertools
import json
import pathlib
import pickle
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp21_realtime_pipeline import arm, metrics, run  # noqa: E402
from seprx.conformal.regression import CQR  # noqa: E402
from seprx.ews.cusum import BaselineCUSUM  # noqa: E402
from seprx.ews.empirical_bayes import (NOISE_N0, ONSET_GRID_H, SAT_GRID_H, fit_baseline_prior,  # noqa: E402
                                       fit_tipping_prior, load_priors, simulate_training_series)
from seprx.ews.tipping import TippingForecaster, TippingPrior  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"
SCHEDULE = (3, 6, 10)


def cohort(n_septic, n_stable, seed, hypothesis="dynamic"):
    rng = np.random.default_rng(seed)
    pts = []
    for septic, n in ((True, n_septic), (False, n_stable)):
        for _ in range(n):
            pt = random_patient(rng, septic=septic, hypothesis=hypothesis)
            shock = pt.shock_time
            t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
            pts.append((septic, shock, t_end, pt))
    return pts


def cached(name, fn):
    f = CACHE / f"{name}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    obj = fn()
    CACHE.mkdir(parents=True, exist_ok=True)
    pickle.dump(obj, open(f, "wb"))
    return obj


def conformal_margin(results, name, alpha=0.2):
    """CQR margin for the 80% time-to-shock interval from every scored row of a calibration cohort."""
    truth, lo, hi = [], [], []
    for _, shock, _, out in results:
        for th, _, q_lo, _, q_hi, *_ in out[name]["rows"]:
            if np.isfinite(q_lo) and th >= 8 and np.isfinite(shock) and shock - th <= 24:
                truth.append(shock - th)
                lo.append(q_lo)
                hi.append(q_hi)
    return float(CQR(alpha=alpha).fit(np.array(truth), np.array(lo), np.array(hi)).Q), len(truth)


def main(workers=11):
    t0 = time.time()
    dyn = pickle.load(open(CACHE / "exp21_train_60_pp10.pkl", "rb"))
    lev = cached("exp24_train_level_30", lambda: simulate_training_series(
        30, 0, seed=1002, hypothesis="level", personal_prior_after=10, workers=workers))
    series = list(dyn) + list(lev)
    base = fit_baseline_prior(series)
    tip, cv = fit_tipping_prior(series, base=TippingPrior(noise_n0=NOISE_N0), return_cv=True,
                                onset_h=ONSET_GRID_H, sat_h=SAT_GRID_H)
    w = np.array(tip.shape_w).reshape(len(tip.onset_h), len(tip.sat_h))
    lin_share = float(w[:, np.array(tip.sat_h) < 0].sum())
    print(f"priors fitted in {time.time() - t0:.0f}s: p_no_tip {cv['best_p']}, kappa {cv['best_kappa']}, "
          f"straight-decline share {lin_share:.3f}", flush=True)

    # 3. alarm rule on the training patients
    train_pts = cohort(60, 60, 1001) + cohort(30, 0, 1002, "level")
    grid = list(itertools.product((0.5, 0.7, 0.9), (0.05, 0.02, 0.01), (False, True)))
    arms_tr = {f"p{p}_b{b}_c{int(c)}": arm(tip, base, SCHEDULE, c, p, b) for p, b, c in grid}
    t0 = time.time()
    res_tr = run(train_pts, arms_tr, workers)
    table = {k: metrics(res_tr, k) for k in arms_tr}
    ok = {k: m for k, m in table.items() if m["false_alarm_stays"] <= 2 and m["sensitivity"] >= 0.95}
    if ok:
        pick = max(ok, key=lambda k: (ok[k]["lead_median_h"], -ok[k]["tests_per_day"]))
    else:
        pick = min(table, key=lambda k: (table[k]["false_alarm_stays"], -table[k]["lead_median_h"]))
    p_pick, b_pick, c_pick = [g for g, k in zip(grid, arms_tr) if k == pick][0]
    print(f"training grid in {time.time() - t0:.0f}s, picked {pick}: " + json.dumps(
        {k: round(v, 3) if isinstance(v, float) else v for k, v in table[pick].items()}), flush=True)

    # 2. conformal margin on a separate calibration cohort
    shipped = arm(tip, base, SCHEDULE, c_pick, p_pick, b_pick)
    cal_pts = cohort(80, 0, 1003) + cohort(40, 0, 1004, "level")
    t0 = time.time()
    margin, n_rows = conformal_margin(run(cal_pts, {"v0.6.1": shipped}, workers), "v0.6.1")
    print(f"calibration margin {margin:.2f} h from {n_rows} rows in {time.time() - t0:.0f}s", flush=True)

    # evaluation
    tip5, base5 = load_priors(OUT / "eb_prior_v05.json")
    timing5 = TippingPrior(**json.load(open(OUT / "eb_prior_v05.json"))["timing_prior"])
    old = json.load(open(OUT / "eb_prior_v060.json"))
    tip60, base60 = load_priors(OUT / "eb_prior_v060.json")
    m60 = old["monitor"]
    arms = {"v0.5": {"forecaster": TippingForecaster(tip5), "timing_forecaster": TippingForecaster(timing5),
                     "cusum": BaselineCUSUM(prior=base5), "ttt_cqr_margin_h": 0.0, "personal_prior_after": 10},
            "v0.6.0": arm(tip60, base60, SCHEDULE, m60["confirm_alarm"], m60["alarm_p"], m60["cusum_budget"]),
            "v0.6.1": shipped,
            f"v0.6.1_repeat_test_{'off' if c_pick else 'on'}": arm(tip, base, SCHEDULE, not c_pick, p_pick, b_pick)}
    margins = {"v0.5": None, "v0.6.0": old["ttt_cqr_margin_h"]}
    cohorts = {"test_seed21": cohort(30, 30, 21), "fresh_seed31": cohort(30, 60, 31),
               "level_seed41": cohort(30, 0, 41, "level")}
    res = {"v0.6.1_tipping_prior": dataclasses.asdict(tip), "v0.6.1_baseline_prior": dataclasses.asdict(base),
           "cv": cv, "straight_decline_share": lin_share, "alarm_grid_training": table,
           "picked": {"name": pick, "alarm_p": p_pick, "cusum_budget": b_pick, "confirm_alarm": c_pick},
           "calibration": {"margin_h": margin, "rows": n_rows}, "eval": {}}
    rows_keep = {}
    for cname, pts in cohorts.items():
        t0 = time.time()
        out = run(pts, arms, workers)
        res["eval"][cname] = {}
        for k in arms:
            m = metrics(out, k, margin=margins.get(k, margin))
            if "ttt_coverage_with_train_margin" in m:
                m["ttt_coverage_shipped_margin"] = m.pop("ttt_coverage_with_train_margin")
                m["ttt_width_shipped_margin_h"] = m.pop("ttt_width_with_train_margin_h")
            res["eval"][cname][k] = m
            print(f"{cname:13s} {k:24s} " + json.dumps({a: (round(b, 3) if isinstance(b, float) else b)
                                                        for a, b in m.items()}), flush=True)
        rows_keep[cname] = [(s, sh, {k: o[k]["rows"] for k in ("v0.5", "v0.6.0", "v0.6.1")}) for s, sh, _, o in out]
        print(f"{cname} in {time.time() - t0:.0f}s", flush=True)
    json.dump(res, open(OUT / "exp24_v061_fixes.json", "w"), indent=1, default=float)
    pickle.dump(rows_keep, open(CACHE / "exp24_rows.pkl", "wb"))
    d = {"tipping_prior": dataclasses.asdict(tip), "baseline_prior": dataclasses.asdict(base),
         "ttt_cqr_margin_h": margin, "personal_prior_after": list(SCHEDULE),
         "monitor": {"alarm_p": p_pick, "cusum_budget": b_pick, "confirm_alarm": bool(c_pick)}}
    json.dump(d, open(OUT / "eb_prior.json", "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 11)
