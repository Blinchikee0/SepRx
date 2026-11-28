"""Experiment 2: virtual Phase-3: alarm lead time, false alarms, and H_dyn vs H_level discrimination.

Cohort: septic patients (fold crossing within ~1-3 days) + stable patients, each followed for
up to 72 h with hourly VOT.  For every patient we record
  * alarm time (CUSUM on own baseline OR P(tipping < 12 h) >= 0.5) and lead time to shock,
  * false alarms in stable patients (per stay and per patient-day),
  * log Bayes factor sqrt-tipping vs linear-decline, under both hypotheses (power of the
    key scientific test the report proposes for Phase 3).

Run:  python experiments/exp02_lead_time_and_hypothesis.py [n_per_arm] [priors.json]

With a priors file (docs/results/eb_prior.json) the monitor uses those priors and alarm settings, including the
repeat test before an alarm, and the results go to exp02_<file stem>*.json.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.ews.tipping import bayes_factor_sqrt_vs_linear  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.pipeline.closed_loop import SepRxMonitor  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


def follow(pt, max_h=72.0, priors=None):
    if priors:
        from seprx.ews.empirical_bayes import monitor_kwargs
        mon = SepRxMonitor(check_consistency=False, **monitor_kwargs(priors))
    else:
        mon = SepRxMonitor(check_consistency=False)
    shock = pt.shock_time
    t_end = min(max_h, shock - 0.5) if np.isfinite(shock) else max_h
    for th in np.arange(0.0, t_end + 1e-9, 1.0):
        st = mon.ingest(float(th), pt.vot_record(float(th)))
        if st.request_probe and th + 0.25 < t_end:
            mon.ingest(float(th) + 0.25, pt.vot_record(float(th) + 0.25))
    lbf = bayes_factor_sqrt_vs_linear(np.array(mon.T), np.array(mon.K), np.array(mon.S)) if len(mon.T) > 8 else np.nan
    return mon, shock, t_end, lbf


def main(n=40, seed=11, priors=None):
    tag = "" if not priors else "_" + pathlib.Path(priors).stem
    rng = np.random.default_rng(seed)
    rows = []
    for hyp in ("dynamic", "level"):
        for septic in (True, False):
            if hyp == "level" and not septic:
                continue
            for i in range(n):
                pt = random_patient(rng, septic=septic, hypothesis=hyp)
                mon, shock, t_end, lbf = follow(pt, priors=priors)
                at = mon.alarm_time
                rows.append({"hyp": hyp, "septic": septic, "shock": shock, "alarm": at, "hours": t_end,
                             "lead": (shock - at) if (at is not None and np.isfinite(shock)) else None,
                             "logBF": lbf, "valid_frac": len(mon.T) / max(len(mon.history), 1)})
                print(f"{hyp:7s} septic={septic!s:5s} #{i:02d} shock={shock:6.1f} alarm={at} logBF={lbf:+.1f}")
    json.dump(rows, open(OUT / "results" / f"exp02{tag}.json", "w"), indent=1, default=float)

    def summary(sel):
        return [r for r in rows if sel(r)]
    dyn_s = summary(lambda r: r["hyp"] == "dynamic" and r["septic"])
    dyn_n = summary(lambda r: r["hyp"] == "dynamic" and not r["septic"])
    lev_s = summary(lambda r: r["hyp"] == "level" and r["septic"])
    leads = np.array([r["lead"] for r in dyn_s if r["lead"] is not None])
    sens = np.mean([r["lead"] is not None and r["lead"] > 0 for r in dyn_s])
    fa_stays = np.mean([r["alarm"] is not None for r in dyn_n])
    pdays = sum(r["hours"] for r in dyn_n) / 24
    fa_rate = sum(r["alarm"] is not None for r in dyn_n) / pdays
    bf_d = np.array([r["logBF"] for r in dyn_s if np.isfinite(r["logBF"])])
    bf_l = np.array([r["logBF"] for r in lev_s if np.isfinite(r["logBF"])])
    res = {
        "n_per_arm": n,
        "sensitivity_alarm_before_shock": float(sens),
        "lead_time_h_median": float(np.median(leads)) if leads.size else None,
        "lead_time_h_IQR": [float(np.percentile(leads, 25)), float(np.percentile(leads, 75))] if leads.size else None,
        "false_alarm_stays_fraction": float(fa_stays),
        "false_alarms_per_patient_day": float(fa_rate),
        "logBF_dynamic_median": float(np.median(bf_d)),
        "logBF_level_median": float(np.median(bf_l)),
        "power_logBF>1_under_dynamic": float(np.mean(bf_d > 1)),
        "false_positive_logBF>1_under_level": float(np.mean(bf_l > 1)),
        "valid_test_fraction": float(np.mean([r["valid_frac"] for r in rows])),
    }
    json.dump(res, open(OUT / "results" / f"exp02{tag}_summary.json", "w"), indent=1)
    print(json.dumps(res, indent=1))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    ax[0].hist(leads, bins=12, color="#2a6fdb")
    ax[0].set(xlabel="alarm lead time before shock (h)", ylabel="patients",
              title=f"Lead time (sens {sens:.0%}, FA {fa_rate:.2f}/patient-day)")
    bins = np.linspace(min(bf_d.min(), bf_l.min()), max(bf_d.max(), bf_l.max()), 20)
    ax[1].hist(bf_d, bins=bins, alpha=0.7, label="truth H_dyn (critical slowing)")
    ax[1].hist(bf_l, bins=bins, alpha=0.7, label="truth H_level (generic biomarker)")
    ax[1].axvline(0, color="k", lw=0.8)
    ax[1].set(xlabel="log Bayes factor  sqrt-law vs linear", title="Phase-3 hypothesis test (virtual)")
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "figures" / f"exp02_lead_time_hypothesis{tag}.png", dpi=130)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40, priors=sys.argv[2] if len(sys.argv) > 2 else None)
