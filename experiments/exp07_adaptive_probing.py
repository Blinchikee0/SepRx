"""Experiment 7 — Bayesian adaptive probing vs. fixed hourly occlusions.

Question: can expected-information-gain scheduling cut the number of occlusions
(the main Phase-0 safety unknown) without losing alarm lead time?

Run:  python experiments/exp07_adaptive_probing.py [n_per_arm]
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.ews.adaptive import ProbeScheduler  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.pipeline.closed_loop import SepRxMonitor  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


def run(pt, adaptive: bool, max_h=72.0):
    mon = SepRxMonitor(check_consistency=False)
    sch = ProbeScheduler()
    shock = pt.shock_time
    t_end = min(max_h, shock - 0.5) if np.isfinite(shock) else max_h
    t_last, n_probe = None, 0
    for th in np.arange(0.0, t_end + 1e-9, 1.0):
        th = float(th)
        if adaptive and mon.alarm_time is None:
            d = sch.should_probe(mon.fc, mon.T, mon.K, mon.S, th, t_last)
            if not d["probe"]:
                continue
        mon.ingest(th, pt.vot_record(th))
        t_last, n_probe = th, n_probe + 1
    return {"probes": n_probe, "hours": t_end, "alarm": mon.alarm_time, "shock": shock,
            "lead": (shock - mon.alarm_time) if (mon.alarm_time is not None and np.isfinite(shock)) else None}


def main(n=20, seed=5):
    rng = np.random.default_rng(seed)
    rows = []
    for septic in (True, False):
        for i in range(n):
            pt_seed = int(rng.integers(0, 2**31 - 1))
            for adaptive in (False, True):
                pt = random_patient(np.random.default_rng(pt_seed), septic=septic)
                r = run(pt, adaptive)
                r.update({"septic": septic, "adaptive": adaptive, "patient": i})
                rows.append(r)
                print(f"septic={septic!s:5s} #{i:02d} adaptive={adaptive!s:5s} probes={r['probes']:3d}/{r['hours']:.0f}h "
                      f"alarm={r['alarm']} lead={r['lead']}")
    json.dump(rows, open(OUT / "results" / "exp07.json", "w"), indent=1, default=float)
    summ = {}
    for adaptive in (False, True):
        sel = [r for r in rows if r["adaptive"] == adaptive]
        s_sep = [r for r in sel if r["septic"]]
        s_st = [r for r in sel if not r["septic"]]
        leads = [r["lead"] for r in s_sep if r["lead"] is not None]
        summ["adaptive" if adaptive else "hourly"] = {
            "occlusions_per_day": float(24 * sum(r["probes"] for r in sel) / sum(r["hours"] for r in sel)),
            "occlusions_per_day_stable": float(24 * sum(r["probes"] for r in s_st) / sum(r["hours"] for r in s_st)),
            "sensitivity": float(np.mean([r["lead"] is not None and r["lead"] > 0 for r in s_sep])),
            "lead_median_h": float(np.median(leads)) if leads else None,
            "false_alarm_stays": float(np.mean([r["alarm"] is not None for r in s_st])),
        }
    json.dump(summ, open(OUT / "results" / "exp07_summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
