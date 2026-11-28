"""Experiment 21: the monitor run in real time, test by test, with the v0.6 changes.

Every number is what the monitor showed at the moment of a test. Earlier pipeline experiments (exp10, exp18)
scored series that had already been refitted with the personal prior, so the forecasts at hours 8 and 9 had
seen a prior built from tests 1 to 10; here a refit never reaches back in time.

Cohorts: training seed 1001 (60 septic + 60 stable) and test seed 21 (30 + 30), the same virtual patients and
hourly records as exp10 and exp18. A repeat test, when the monitor asks for one, is taken 15 min after the
hourly test and drawn with its own random stream, so the hourly records stay identical across arms.

1. v0.6 priors: the shape-aware tipping model (onset plateau, saturating square-root law, a straight decline with
   20% of the prior, per-patient noise level) fitted by empirical Bayes on the training cohort.
2. Alarm settings (alarm_p, CUSUM false-alarm budget, repeat-test confirmation) chosen on the TRAINING cohort:
   the longest median lead time with at most 5 % false-alarm stays and sensitivity of at least 95 %.
3. Test cohort, once: v0.5 priors and settings vs v0.6, and the calibration schedules (personal prior after
   10 tests vs refreshed at 3, 6 and 10 tests), with recovery-rate error by test number.

    python experiments/exp21_realtime_pipeline.py [n_workers] [--test-only]

--test-only reuses the priors and the alarm settings stored by a previous full run.
"""
from __future__ import annotations

import dataclasses
import itertools
import json
import pathlib
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from seprx.conformal.regression import CQR  # noqa: E402
from seprx.ews.cusum import BaselineCUSUM, BaselinePrior  # noqa: E402
from seprx.ews.empirical_bayes import (LINEAR_MASS, NOISE_N0, ONSET_GRID_H, SAT_GRID_H,  # noqa: E402
                                       fit_baseline_prior, fit_tipping_prior, load_priors, simulate_training_series)
from seprx.ews.tipping import TippingForecaster, TippingPrior  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"
H = 12.0
REPEAT_DELAY_H = 0.25


def cohort(n, seed):
    rng = np.random.default_rng(seed)
    pts = []
    for septic in (True, False):
        for _ in range(n):
            pt = random_patient(rng, septic=septic)
            shock = pt.shock_time
            t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
            pts.append((septic, shock, t_end, pt))
    return pts


def _repeat_record(pt, th):
    """Repeat test 15 min after the hourly one, from its own random stream."""
    saved = pt.rng
    pt.rng = np.random.default_rng([pt.seed, int(round(4 * th)), 7])
    try:
        return pt.vot_record(th + REPEAT_DELAY_H)
    finally:
        pt.rng = saved


def _worker(args):
    """Run every monitor arm on one patient; fits and personal priors are shared between arms."""
    from seprx.pipeline import closed_loop
    from seprx.signal.vot import fit_vot, patient_prior
    septic, shock, t_end, pt, arms = args
    hours = np.arange(0.0, t_end + 1e-9, 1.0)
    recs = [pt.vot_record(float(th)) for th in hours]
    repeats, fits, priors = {}, {}, {}

    def fit(rec, prior):
        key = (id(rec), prior)
        if key not in fits:
            fits[key] = fit_vot(rec) if prior is None else fit_vot(rec, prior=prior)
        return fits[key]

    def pprior(records):
        key = tuple(id(r) for r in records)
        if key not in priors:
            priors[key] = patient_prior(records)
        return priors[key]

    closed_loop.patient_prior = pprior
    out = {}
    for name, kw in arms.items():
        mon = closed_loop.SepRxMonitor(check_consistency=False, **{k: (v() if callable(v) else v)
                                                                    for k, v in kw.items()})
        mon._fit = lambda rec, mon=mon: fit(rec, mon.prior)
        rows, n_tests = [], 0
        for th, rec in zip(hours, recs):
            st = mon.ingest(float(th), rec)
            n_tests += 1
            rows.append((float(th), st.p_tip.get(H, np.nan),
                         *(st.ttt_q if st.ttt_q is not None else (np.nan,) * 3),
                         st.fit.k_rec if st.valid else np.nan, rec.meta["k_rec_true"],
                         float(rec.meta["incomplete"] or bool(np.any(rec.motion)))))
            if st.request_probe and th + REPEAT_DELAY_H < t_end:
                if th not in repeats:
                    repeats[th] = _repeat_record(pt, float(th))
                mon.ingest(float(th) + REPEAT_DELAY_H, repeats[th])
                n_tests += 1
        out[name] = {"rows": np.array(rows), "alarm": mon.alarm_time, "n_tests": n_tests}
    return septic, shock, t_end, out


def run(pts, arms, workers):
    jobs = [(s, sh, te, pt, arms) for s, sh, te, pt in pts]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_worker, jobs, chunksize=1))


def metrics(results, name, margin=None):
    from sklearn.metrics import roc_auc_score
    P, Y, iv, leads, fa, days, sens, tests_d = [], [], [], [], 0, 0.0, 0, []
    for pid, (septic, shock, t_end, out) in enumerate(results):
        r = out[name]
        rows = r["rows"]
        for th, p, lo, med, hi, *_ in rows:
            if np.isfinite(p) and th >= 8:
                P.append(p)
                Y.append(int(np.isfinite(shock) and shock - th <= H))
                if np.isfinite(shock) and shock - th <= 24:
                    iv.append((pid, lo, med, hi, shock - th))
        if septic:
            if r["alarm"] is not None and r["alarm"] < shock:
                sens += 1
                leads.append(shock - r["alarm"])
        else:
            fa += r["alarm"] is not None
            days += t_end / 24
        tests_d.append(r["n_tests"] / max((t_end + 1) / 24, 1e-9))
    P, Y, iv = np.clip(np.array(P), 1e-4, 1 - 1e-4), np.array(Y), np.array(iv)
    even = (iv[:, 0] % 2) == 0
    cov, width, margins = [], [], []
    for cal, tst in ((even, ~even), (~even, even)):
        q = CQR(alpha=0.2).fit(iv[cal, 4], iv[cal, 1], iv[cal, 3])
        margins.append(q.Q)
        lo, hi = q.interval(iv[tst, 1], iv[tst, 3])
        cov.append(np.mean((iv[tst, 4] >= lo) & (iv[tst, 4] <= hi)))
        width.append(np.median(hi - np.maximum(lo, 0)))
    n_sep = sum(1 for c in results if c[0])
    n_sta = len(results) - n_sep
    res = {"logloss": float(-np.mean(Y * np.log(P) + (1 - Y) * np.log(1 - P))),
           "brier": float(np.mean((P - Y) ** 2)), "auroc": float(roc_auc_score(Y, P)),
           "ttt_median_abs_err_h": float(np.median(np.abs(iv[:, 2] - iv[:, 4]))),
           "ttt_median_signed_err_h": float(np.median(iv[:, 2] - iv[:, 4])),
           "ttt_cqr_coverage": float(np.mean(cov)), "ttt_cqr_median_width_h": float(np.mean(width)),
           "ttt_cqr_margin_h": float(np.mean(margins)),
           "sensitivity": sens / n_sep, "lead_median_h": float(np.median(leads)) if leads else None,
           "false_alarm_stays": fa, "false_alarm_stay_rate": fa / max(n_sta, 1),
           "false_alarms_per_day": float(fa / max(days, 1e-9)),
           "tests_per_day": float(np.mean(tests_d))}
    if margin is not None:
        lo, hi = iv[:, 1] - margin, iv[:, 3] + margin
        res["ttt_coverage_with_train_margin"] = float(np.mean((iv[:, 4] >= lo) & (iv[:, 4] <= hi)))
        res["ttt_width_with_train_margin_h"] = float(np.median(hi - np.maximum(lo, 0)))
    return res


def krec_error_by_test(results, name, max_test=24):
    """Error of log k_rec shown in real time vs truth, by hourly test number, over the tests that passed QC.

    rmse: all of them; rmse_clean: leaving out tests with motion or an incomplete occlusion that QC let through;
    median_abs: median absolute error; escaped: number of such tests that passed QC.
    """
    err = [[] for _ in range(max_test)]
    dirty = [[] for _ in range(max_test)]
    for _, _, _, out in results:
        rows = out[name]["rows"]
        for i, row in enumerate(rows[:max_test]):
            if np.isfinite(row[5]):
                err[i].append(np.log(row[5] / row[6]))
                dirty[i].append(bool(row[7]))
    res = {"rmse": [], "rmse_clean": [], "median_abs": [], "escaped": []}
    for e, d in zip(err, dirty):
        e, d = np.array(e), np.array(d, bool)
        res["rmse"].append(float(np.sqrt(np.mean(e ** 2))) if e.size else None)
        res["rmse_clean"].append(float(np.sqrt(np.mean(e[~d] ** 2))) if (~d).any() else None)
        res["median_abs"].append(float(np.median(np.abs(e))) if e.size else None)
        res["escaped"].append(int(d.sum()))
    return res


def arm(tip, base, ppa, confirm=False, alarm_p=0.5, budget=0.2, margin=0.0):
    return {"forecaster": TippingForecaster(tip),
            "cusum": BaselineCUSUM(prior=base, budget=budget),
            "ttt_cqr_margin_h": margin, "personal_prior_after": ppa, "confirm_alarm": confirm,
            "alarm_p": alarm_p}


def main(workers=8, test_only=False):
    tip5, base5 = load_priors(ROOT / "docs" / "results" / "eb_prior_v05.json")
    timing5 = TippingPrior(**json.load(open(ROOT / "docs" / "results" / "eb_prior_v05.json"))["timing_prior"])
    if test_only:
        prev = json.load(open(OUT / "exp21_realtime_pipeline.json"))
        tip6, base6 = TippingPrior(**prev["v0.6_tipping_prior"]), BaselinePrior(**prev["v0.6_baseline_prior"])
        cv, table, pk = prev["cv"], prev["alarm_grid_training"], prev["picked"]
        pick, p_pick, b_pick, c_pick = pk["name"], pk["alarm_p"], pk["cusum_budget"], pk["confirm_alarm"]
        margin6 = pk["ttt_cqr_margin_h"]
    else:
        t0 = time.time()
        f = CACHE / "exp21_train_60_pp10.pkl"
        if f.exists():
            train_series = pickle.load(open(f, "rb"))
        else:
            train_series = simulate_training_series(60, 60, seed=1001, personal_prior_after=10, workers=workers)
            CACHE.mkdir(parents=True, exist_ok=True)
            pickle.dump(train_series, open(f, "wb"))
        print(f"training series ready in {time.time() - t0:.0f}s", flush=True)
        t0 = time.time()
        base6 = fit_baseline_prior(train_series)
        tip6, cv = fit_tipping_prior(train_series, base=TippingPrior(noise_n0=NOISE_N0), return_cv=True,
                                     onset_h=ONSET_GRID_H, sat_h=SAT_GRID_H, linear_mass=LINEAR_MASS)
        print(f"v0.6 priors fitted in {time.time() - t0:.0f}s (p_no_tip {cv['best_p']}, kappa {cv['best_kappa']})",
              flush=True)

        # 2. alarm settings on the training cohort
        train_pts = cohort(60, 1001)
        grid = list(itertools.product((0.3, 0.5, 0.7), (0.2, 0.1, 0.05), (False, True)))
        arms_tr = {f"p{p}_b{b}_c{int(c)}": arm(tip6, base6, (3, 6, 10), c, p, b) for p, b, c in grid}
        t0 = time.time()
        res_tr = run(train_pts, arms_tr, workers)
        print(f"training cohort: {len(arms_tr)} arms in {time.time() - t0:.0f}s", flush=True)
        table = {k: metrics(res_tr, k) for k in arms_tr}
        ok = {k: m for k, m in table.items() if m["false_alarm_stay_rate"] <= 0.05 and m["sensitivity"] >= 0.95}
        pick = max(ok, key=lambda k: (ok[k]["lead_median_h"], -ok[k]["tests_per_day"])) if ok else "p0.5_b0.2_c0"
        p_pick, b_pick, c_pick = [g for g, k in zip(grid, arms_tr) if k == pick][0]
        margin6 = table[pick]["ttt_cqr_margin_h"]
        print("picked on training cohort:", pick, json.dumps(table[pick]), flush=True)

    # 3. test cohort, once
    test_pts = cohort(30, 21)
    v05 = {"forecaster": TippingForecaster(tip5), "timing_forecaster": TippingForecaster(timing5),
           "cusum": BaselineCUSUM(prior=base5), "ttt_cqr_margin_h": 0.0, "personal_prior_after": 10}
    arms_te = {"v0.5": v05,
               "v0.6_priors_only": arm(tip6, base6, 10),
               "v0.6_schedule_10": arm(tip6, base6, 10, c_pick, p_pick, b_pick),
               "v0.6": arm(tip6, base6, (3, 6, 10), c_pick, p_pick, b_pick),
               "v0.6_schedule_3": arm(tip6, base6, 3, c_pick, p_pick, b_pick),
               "v0.6_population_prior": arm(tip6, base6, 0, c_pick, p_pick, b_pick),
               "v0.6_no_confirmation": arm(tip6, base6, (3, 6, 10), False, p_pick, b_pick),
               "v0.6_with_confirmation": arm(tip6, base6, (3, 6, 10), True, p_pick, b_pick),
               "v0.6_budget_0.2": arm(tip6, base6, (3, 6, 10), False, p_pick, 0.2),
               "v0.6_budget_0.2_confirmation": arm(tip6, base6, (3, 6, 10), True, p_pick, 0.2)}
    t0 = time.time()
    res_te = run(test_pts, arms_te, workers)
    print(f"test cohort: {len(arms_te)} arms in {time.time() - t0:.0f}s", flush=True)
    res = {"v0.6_tipping_prior": dataclasses.asdict(tip6), "v0.6_baseline_prior": dataclasses.asdict(base6),
           "cv": cv, "alarm_grid_training": table, "picked": {"name": pick, "alarm_p": p_pick, "cusum_budget": b_pick,
                                                              "confirm_alarm": c_pick, "ttt_cqr_margin_h": margin6},
           "test": {k: metrics(res_te, k, margin=None if k == "v0.5" else margin6) for k in arms_te},
           "krec_rmse_by_test": {k: krec_error_by_test(res_te, k) for k in
                                 ("v0.6_population_prior", "v0.6_schedule_10", "v0.6", "v0.6_schedule_3")}}
    json.dump(res, open(OUT / "exp21_realtime_pipeline.json", "w"), indent=1, default=float)
    # per-test rows of the two headline arms, for the README figure (benchmarks/.cache is not committed)
    keep = [(s, sh, {k: out[k]["rows"] for k in ("v0.5", "v0.6")}) for s, sh, _, out in res_te]
    pickle.dump(keep, open(CACHE / "exp21_test_rows.pkl", "wb"))
    for k, m in res["test"].items():
        print(f"{k:24s} " + json.dumps({a: (round(b, 3) if isinstance(b, float) else b) for a, b in m.items()}))
    for k, v in res["krec_rmse_by_test"].items():
        print(k, {m: [round(100 * x, 1) if isinstance(x, float) else x for x in s[:12]] for m, s in v.items()})

    d = {"tipping_prior": dataclasses.asdict(tip6), "baseline_prior": dataclasses.asdict(base6),
         "ttt_cqr_margin_h": margin6, "personal_prior_after": [3, 6, 10],
         "monitor": {"alarm_p": p_pick, "cusum_budget": b_pick, "confirm_alarm": bool(c_pick)}}
    json.dump(d, open(OUT / "eb_prior.json", "w"), indent=1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(int(args[0]) if args else 8, test_only="--test-only" in sys.argv)
