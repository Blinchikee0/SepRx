"""Figures of experiments 1, 2, 4 and 6, drawn from the stored numbers in docs/results.

    python experiments/fig_results.py

The experiments call the same functions after a run, so a figure always shows the file next to it.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.plotstyle import BLUE, INK, MUTED, ORANGE, PALE, pyplot, save  # noqa: E402

RES, FIG = ROOT / "docs" / "results", ROOT / "docs" / "figures"
plt = pyplot()


def load(name):
    with open(RES / name, encoding="utf-8") as f:
        return json.load(f)


def passive_vs_active(name="exp01.json"):
    data = load(name)
    fig, ax = plt.subplots(1, 3, figsize=(11.2, 3.5), gridspec_kw={"width_ratios": [1, 1, 1.05], "wspace": 0.34})
    lines = (("passive_1h", PALE, "watching for 1 hour"), ("passive_6h", BLUE, "watching for 6 hours"), ("active_1probe", ORANGE, "one push of 2 minutes"))
    for a, regime, title in zip(ax, ("fixed_variance", "fixed_D"), ("A. Swings of constant size", "B. Noise of constant strength")):
        rows = sorted((r for r in data["crlb"] if r["regime"] == regime), key=lambda r: -abs(r["lambda"]))
        x = [1 / abs(r["lambda"]) for r in rows]
        for key, color, label in lines:
            a.loglog(x, [100 * r[key] for r in rows], "o-", ms=4, lw=1.6, color=color, label=label)
        a.set_xticks([20, 50, 100, 200], ["20", "50", "100", "200"])
        a.set_yticks([3, 10, 30], ["3", "10", "30"])
        a.minorticks_off()
        a.set(ylim=(2.8, 60), xlabel="recovery time, s", ylabel="smallest possible error of the rate, %", title=title)
    ax[0].legend(loc="upper left", fontsize=9.5)
    b, a = data["robustness"], ax[2]
    names = {"ideal": "nothing wrong", "nonstationary_D": "noise gets\nstronger", "coloured": "noise with\na memory", "drift": "rate drifts"}
    methods = (("passive_AR1_OLS", PALE, "watching, autocorrelation"), ("passive_gamma2/gamma1", BLUE, "watching, covariance ratio"), ("active_fit", ORANGE, "push and fit"))
    for i, s in enumerate(names):
        a.axhline(i, color="#e5e7eb", lw=0.8, zorder=0)
        for m, color, label in methods:
            a.plot(max(100 * abs(b[s][m]["rel_bias"]), 0.1), i, "o", ms=7, color=color, label=label if i == 0 else None)
    a.set_xscale("log")
    a.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
    a.minorticks_off()
    a.set_yticks(range(len(names)), list(names.values()))
    a.set(ylim=(len(names) - 0.5, -1.75), xlim=(0.07, 900), xlabel="bias of the rate, %", title="C. When the record is spoiled")
    a.legend(loc="upper left", fontsize=9.5, borderpad=0, labelspacing=0.25, handletextpad=0.2)
    a.spines["left"].set_visible(False)
    a.tick_params(axis="y", length=0)
    save(fig, FIG / "exp01_passive_vs_active.png")


def trial(name="exp02.json", out="exp02_lead_time_hypothesis.png"):
    rows = load(name)
    septic = [r for r in rows if r["septic"] and r["hyp"] == "dynamic"]
    leads = np.array([r["lead"] for r in septic if r["lead"] is not None])
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.3), gridspec_kw={"wspace": 0.22})
    a.hist(leads, bins=np.arange(0, 32, 2), color=BLUE, edgecolor="white", lw=0.8)
    a.axvline(np.median(leads), color=INK, lw=1, ls="--")
    a.text(np.median(leads) + 0.5, 1.0, f"median {np.median(leads):.1f} h", transform=a.get_xaxis_transform(), va="top", fontsize=10)
    a.set(xlabel="hours from the alarm to shock", ylabel="simulated patients", title=f"A. Alarm in {len(leads)} of {len(septic)} septic patients")
    bf = {h: np.array([r["logBF"] for r in rows if r["septic"] and r["hyp"] == h and np.isfinite(r["logBF"])]) for h in ("dynamic", "level")}
    bins = np.arange(-16, 48, 4)
    b.hist(bf["level"], bins=bins, color=ORANGE, alpha=0.75, edgecolor="white", lw=0.8, label="recovery only gets worse")
    b.hist(bf["dynamic"], bins=bins, color=BLUE, alpha=0.75, edgecolor="white", lw=0.8, label="slowing before a tipping point")
    b.axvline(5, ymax=0.76, color=INK, lw=1, ls="--")
    b.text(5.8, 0.71, "threshold", transform=b.get_xaxis_transform(), fontsize=10)
    b.set_ylim(0, 1.35 * b.get_ylim()[1])
    b.set(xlabel="log Bayes factor, square root against straight line", ylabel="simulated patients", title="B. Which kind of decline was simulated?")
    b.legend(loc="upper right", fontsize=9.5)
    save(fig, FIG / out)


def tnf_sensor(name="exp04.json"):
    rows = load(name)
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.3), sharey=True, gridspec_kw={"wspace": 0.1})
    for a, features, title in ((ax[0], "ferritin+TNF", "A. Ferritin and TNF"), (ax[1], "+cells+mechanoLPS", "B. The same with cell measurements")):
        for minutes, color in ((30, "#9fc3e6"), (60, "#4f8fcb"), (120, "#17406d")):
            sel = sorted((r for r in rows if r["incubation_min"] == minutes and r["features"] == features), key=lambda r: -r["kd_M"])
            a.semilogx([1e12 * r["kd_M"] for r in sel], [r["auroc"] for r in sel], "o-", ms=5, lw=1.8, color=color, label=f"{minutes} min")
        a.set_xticks([1000, 100, 10, 1], ["1000", "100", "10", "1"])
        a.minorticks_off()
        a.invert_xaxis()
        a.grid(axis="y", color="#e5e7eb", lw=0.7)
        a.set_axisbelow(True)
        a.set(xlabel="$K_d$ of the TNF aptamer, pM (better to the right)", title=title)
    ax[0].set(ylabel="AUROC of the endotype", ylim=(0.78, 1.0))
    ax[0].legend(loc="lower right", title="incubation", alignment="left")
    save(fig, FIG / "exp04_endotype_design_space.png")


def neural_sde(name="exp06.json"):
    r = load(name)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.3), gridspec_kw={"wspace": 0.28})
    loss = np.array(r["elbo_curve"])
    a.plot(np.arange(1, loss.size + 1), loss, color=BLUE, lw=1.6)
    a.set_yscale("symlog", linthresh=100)
    a.set_yticks([1e4, 1e3, 1e2, 0, -1e2], ["10 000", "1 000", "100", "0", "\u2212100"])
    a.minorticks_off()
    a.set(xlabel="pass through the training data", ylabel="loss (negative ELBO)", title="A. Training without labels")
    k, lam = 100 * np.array(r["k_rec_true"]), -100 * np.array(r["lambda1_per_s"])
    b.plot(k, lam, "o", ms=5, color=BLUE, mec="white", mew=0.5)
    b.axhline(0, color=MUTED, lw=0.7)
    b.text(0.97, 0.08, f"rank correlation {r['spearman_release']:.2f}", transform=b.transAxes, ha="right", fontsize=10)
    b.set(xlabel="true recovery rate, % per second", ylabel="rate read from the model, % per second", title="B. After release of the cuff")
    save(fig, FIG / "exp06_latent_sde.png")


if __name__ == "__main__":
    for draw in (passive_vs_active, trial, tnf_sensor, neural_sde):
        draw()
        print(draw.__name__)
