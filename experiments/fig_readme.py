"""Figures of the README and of docs/06: real data, models for early warning, forecast of the time to shock.

    python experiments/fig_readme.py
"""
from __future__ import annotations

import json
import pathlib
import pickle
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.plotstyle import BAND, BLUE, INK, MUTED, ORANGE, PALE, pyplot, save  # noqa: E402

RES, FIG, CACHE = ROOT / "docs" / "results", ROOT / "docs" / "figures", ROOT / "benchmarks" / ".cache"
plt = pyplot()


def load(name):
    with open(RES / name, encoding="utf-8") as f:
        return json.load(f)


def realdata():
    trend, gain = load("exp25_passive_matched.json"), load("exp12c_xcorr_confound.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.2, 3.7), gridspec_kw={"width_ratios": [1, 1.05], "wspace": 0.72})
    vitals = {"HR": "heart rate", "MAP": "blood pressure (MAP)", "Resp": "breathing rate", "O2Sat": "SpO2"}
    rows = [(f"{lab}, {kl}", trend["trend"]["6"][f"{v}_{k}"], BLUE)
            for v, lab in vitals.items() for k, kl in (("var", "variance"), ("ar1", "autocorrelation"))]
    rows.append(("heart rate, mean level", trend["level"]["6"]["HR_level"], ORANGE))
    a.axvspan(0.45, 0.55, color=BAND, lw=0)
    a.axvline(0.5, color=MUTED, ls="--", lw=0.9)
    for y, (_, r, color) in zip(range(len(rows), 0, -1), rows):
        a.plot(r["ci90"], [y, y], color=color, lw=1.8)
        a.plot(r["auroc"], y, "o", color=color, ms=6, mec="white", mew=0.8)
    a.set_yticks(range(len(rows), 0, -1), [name for name, _, _ in rows])
    a.set(xlim=(0.42, 0.63), xlabel=f"matched AUROC with 90% interval ({trend['n_cases']} cases)", title="A. Trends 6 h before sepsis")

    order = (("clinical", "vital signs and laboratory", PALE), ("+charting_freq", "and how often nurses measure", PALE),
             ("+xcorr_measured_only", "and HR-MAP correlation, measured hours", BLUE),
             ("+charting_freq+xcorr_measured_only", "and both, measured hours", BLUE),
             ("+xcorr_ffill", "and HR-MAP correlation, gaps filled", ORANGE), ("+charting_freq+xcorr_ffill", "and both, gaps filled", ORANGE))
    for y, (key, _, color) in zip(range(len(order), 0, -1), order):
        v = gain[key]["auprc"]
        b.barh(y, v, color=color, height=0.6)
        b.text(v + 0.004, y, f"{v:.3f}", va="center", fontsize=10)
    b.set_yticks(range(len(order), 0, -1), [name for _, name, _ in order])
    b.set(xlim=(0, 0.24), xlabel="AUPRC of the hourly warning (40,336 stays)", title="B. The gain comes from filled gaps")
    for ax in (a, b):
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    save(fig, FIG / "realdata_physionet.png")


def models():
    old, new = load("exp12_physionet2019.json"), load("exp16_physionet_transfer.json")
    where = (("within", "both hospitals,\nnew patients", "Q2_within"), ("A->B", "trained in A,\ntested in B", "Q3_cross_site"),
             ("B->A", "trained in B,\ntested in A", "Q3_cross_site"))

    def first(site, key, features):
        return old[key][features if site == "within" else f"{site} {features}"]["utility"]

    bars = (("first model, clinical values", [first(s, k, "clinical") for s, _, k in where], PALE),
            ("current model, clinical values", [new[f"{s} clinical"]["utility_prob"] for s, _, _ in where], BLUE),
            ("first model, with trends", [first(s, k, "clinical+CSD") for s, _, k in where], "#f0cba9"),
            ("current model, with trends and charting", [new[f"{s} clinical+CSD+charting"]["utility_prob"] for s, _, _ in where], ORANGE))
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    for j, (name, values, color) in enumerate(bars):
        x = np.arange(len(where)) + (j - 1.5) * 0.2
        ax.bar(x, values, 0.184, color=color, label=name)
        for xi, v in zip(x, values):
            ax.text(xi, v + 0.007, f"{v:.2f}", ha="center", fontsize=9.5)
    ax.set_xticks(range(len(where)), [name for _, name, _ in where])
    ax.tick_params(axis="x", length=0)
    ax.set(ylabel="utility of the PhysioNet challenge", ylim=(0, 0.5))
    ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, FIG / "physionet_models.png")


def forecaster():
    """Forecast of the time to shock with the earlier (v0.5) and the current priors, and the error of the rate."""
    cache = CACHE / "exp24_rows.pkl"
    if not cache.exists():
        print("skipped forecaster: run exp24 first")
        return
    with open(cache, "rb") as f:
        stays = pickle.load(f)["test_seed21"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.2, 3.8), gridspec_kw={"wspace": 0.2})
    edges = np.arange(0, 25, 3)
    for key, color, name in (("v0.5", MUTED, "earlier priors (v0.5)"), ("v0.6.1", BLUE, "current priors")):
        c = np.array([(shock - th, med) for septic, shock, rows in stays if septic for th, _, _, med, *_ in rows[key]
                      if np.isfinite(med) and th >= 8 and shock - th <= 24])
        bins = [c[(c[:, 0] > lo) & (c[:, 0] <= hi), 1] for lo, hi in zip(edges[:-1], edges[1:])]
        mid = [lo + 1.5 for lo, v in zip(edges, bins) if len(v) >= 5]
        low, med, high = np.array([np.percentile(v, (25, 50, 75)) for v in bins if len(v) >= 5]).T
        a.fill_between(mid, low, high, color=color, alpha=0.18, lw=0)
        a.plot(mid, med, "o-", ms=5, lw=1.8, color=color, label=f"{name}, median error {np.median(np.abs(c[:, 1] - c[:, 0])):.1f} h")
    a.plot([0, 24], [0, 24], color=INK, lw=1, ls="--")
    a.text(20.2, 17.6, "perfect", fontsize=10)
    a.set(xlabel="true time to shock, h", ylabel="forecast, h", xlim=(0, 24), ylim=(0, 42), title="A. Time to shock, 30 simulated septic patients")
    a.legend(loc="upper left")
    errors = load("exp21_realtime_pipeline.json")["krec_rmse_by_test"]
    for key, name, color in (("v0.6_population_prior", "prior of all patients", PALE), ("v0.6_schedule_10", "own prior after 10 tests", ORANGE),
                             ("v0.6", "own prior after 3, 6 and 10 tests", BLUE)):
        r = [np.nan if v is None else 100 * v for v in errors[key]["rmse"]]
        b.plot(range(1, len(r) + 1), r, "o-", ms=3.5, lw=1.6, color=color, label=name)
    b.set(xlabel="number of the test (one an hour)", ylabel="error of the recovery rate, %", ylim=(0, None), title="B. The device gets to know its patient")
    b.legend(loc="upper center")
    save(fig, FIG / "forecaster_v06.png")


if __name__ == "__main__":
    for draw in (realdata, models, forecaster):
        draw()
        print(draw.__name__)
