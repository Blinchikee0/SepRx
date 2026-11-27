"""Experiment 14: does the personal VOT prior help the whole monitor, not just single fits?

Same virtual cohort and the same records for two monitors: the default one (population prior
for every test) and one that switches to a personal S_a / tau_h prior after 10 valid tests and
replays them. Compares k_rec error, alarm lead time, false alarms and the Bayes-factor test.

    python experiments/exp14_personal_prior_monitor.py [n_per_arm]
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.ews.tipping import bayes_factor_sqrt_vs_linear  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.pipeline.closed_loop import SepRxMonitor  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results"
ARMS = {"population_prior": {"personal_prior_after": 0}, "personal_prior": {"personal_prior_after": 10}}


def follow(pt, max_h=72.0):
    shock = pt.shock_time
    t_end = min(max_h, shock - 0.5) if np.isfinite(shock) else max_h
    recs = [(float(th), pt.vot_record(float(th))) for th in np.arange(0.0, t_end + 1e-9, 1.0)]
    out = {}
    for arm, kw in ARMS.items():
        mon = SepRxMonitor(check_consistency=False, **kw)
        for th, rec in recs:
            mon.ingest(th, rec)
        truth = {th: np.log(rec.meta["k_rec_true"]) for th, rec in recs}
        err = [np.log(k) - truth[t] for t, k in zip(mon.T, mon.K)]
        lbf = bayes_factor_sqrt_vs_linear(np.array(mon.T), np.array(mon.K), np.array(mon.S)) if len(mon.T) > 8 else np.nan
        out[arm] = {"alarm": mon.alarm_time, "lbf": float(lbf), "err": err}
    return shock, t_end, out


def main(n=40, seed=11):
    rng = np.random.default_rng(seed)
    rows = []
    t0 = time.time()
    for hyp, septic in (("dynamic", True), ("dynamic", False), ("level", True)):
        for _ in range(n):
            pt = random_patient(rng, septic=septic, hypothesis=hyp)
            shock, t_end, out = follow(pt)
            rows.append({"hyp": hyp, "septic": septic, "shock": shock, "hours": t_end, "arms": out})
        print(f"{hyp} septic={septic} done {time.time() - t0:.0f}s", flush=True)

    res = {"n_per_arm": n}
    for arm in ARMS:
        def pick(h, s):
            return [r for r in rows if r["hyp"] == h and r["septic"] == s]
        dyn_s, dyn_n, lev_s = pick("dynamic", True), pick("dynamic", False), pick("level", True)
        leads = np.array([r["shock"] - r["arms"][arm]["alarm"] for r in dyn_s if r["arms"][arm]["alarm"] is not None])
        err = np.concatenate([r["arms"][arm]["err"] for r in rows])
        pdays = sum(r["hours"] for r in dyn_n) / 24
        bf_d = np.array([r["arms"][arm]["lbf"] for r in dyn_s])
        bf_l = np.array([r["arms"][arm]["lbf"] for r in lev_s])
        bf_d, bf_l = bf_d[np.isfinite(bf_d)], bf_l[np.isfinite(bf_l)]
        res[arm] = {
            "rmse_logk": float(np.sqrt(np.mean(err**2))),
            "sensitivity": float(np.mean([r["arms"][arm]["alarm"] is not None and r["shock"] > r["arms"][arm]["alarm"]
                                          for r in dyn_s])),
            "lead_time_h_median": float(np.median(leads)) if leads.size else None,
            "false_alarm_stays": float(np.mean([r["arms"][arm]["alarm"] is not None for r in dyn_n])),
            "false_alarms_per_patient_day": float(sum(r["arms"][arm]["alarm"] is not None for r in dyn_n) / pdays),
            "logBF_dynamic_median": float(np.median(bf_d)),
            "logBF_level_median": float(np.median(bf_l)),
            "power_logBF>5": float(np.mean(bf_d > 5)),
            "false_positive_logBF>5": float(np.mean(bf_l > 5)),
        }
    json.dump(res, open(OUT / "exp14_personal_prior_monitor.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
