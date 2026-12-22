"""Figures for the Infomatrix documentation, poster and slides, drawn from docs/results/exp25 and exp26.

    python experiments/fig_infomatrix.py
"""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "docs" / "results", ROOT / "docs" / "figures" / "infomatrix"
BLUE, ORANGE, INK, MUTED, BAND = "#2a6db0", "#e07b28", "#222222", "#6b7280", "#e8eaed"
VITALS = {"HR": "Heart rate", "MAP": "Blood pressure (MAP)", "Resp": "Breathing rate", "O2Sat": "SpO2"}
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": MUTED, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.titlesize": 11.5, "axes.titlelocation": "left",
                     "legend.frameon": False, "savefig.dpi": 360})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def concept():
    """Drawing of the idea. Made-up curves, no data."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.7), gridspec_kw={"wspace": 0.22})
    rng, t = np.random.default_rng(4), np.arange(120)
    for phi, col, y0, lab in ((0.3, BLUE, 9.6, "resilient: small, short ups and downs"),
                              (0.93, ORANGE, 0, "close to collapse: larger and slower")):
        x = np.zeros(t.size)
        for i in range(1, t.size):
            x[i] = phi * x[i - 1] + 0.75 * rng.standard_normal()
        a.plot(t, x + y0, color=col, lw=2)
        a.text(0, y0 + (2.6 if y0 else 5.3), lab, fontsize=10)
    a.set(title="Passive: watch the normal ups and downs", xlabel="time", ylabel="vital sign", ylim=(-5, 14.5))
    t = np.linspace(-6, 10, 500)
    for k, col, lab, xy in ((1.6, BLUE, "resilient: fast recovery", (2.2, 96)), (0.28, ORANGE, "close to collapse: slow", (3.6, 62))):
        y = np.where(t < -4, 90, np.where(t < 0, 90 - 12.5 * (t + 4), 40 + 50 * (1 - np.exp(-k * np.clip(t, 0, None)))))
        b.plot(t, y, color=col, lw=2)
        b.text(*xy, lab, fontsize=10)
    b.axvspan(-4, 0, color=BAND, lw=0)
    b.text(-2, 104, "cuff closed", ha="center", fontsize=9.5, color=MUTED)
    b.set(title="Active: disturb and time the recovery", xlabel="time", ylabel="muscle oxygen", ylim=(30, 110))
    for ax in (a, b):
        ax.set_xticks([])
        ax.set_yticks([])
    save(fig, "concept")


def data_overview(e):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"wspace": 0.3})
    r = e["record_length"]
    edges = np.array(r["edges_h"])
    n_never, n_on = sum(r["never_septic_stays"]), sum(r["onset_of_sepsis"])
    a.stairs(100 * np.array(r["never_septic_stays"]) / n_never, edges, color=BLUE, lw=2,
             label=f"end of record, never septic (n = {n_never:,})")
    a.stairs(100 * np.array(r["onset_of_sepsis"]) / n_on, edges, color=ORANGE, lw=2,
             label=f"onset of sepsis (n = {n_on:,})")
    a.set(xlabel="hour of the record (last bin: 138 h or later)", ylabel="share of stays, %", xlim=(0, 144), ylim=(0, 34),
          title="A. Why cases need controls at the same hour")
    a.legend(fontsize=9, loc="upper right")
    lines(b, e["trajectories"], "heart_rate", "mean heart rate, beats/min", "B. Heart rate is higher before sepsis")
    save(fig, "data_overview")


def lines(ax, t, key, ylabel, title, legend=True):
    x = -np.array(t["hours_before_onset"])
    for g, col, lab in (("sepsis", ORANGE, "sepsis"), ("control", BLUE, "matched controls")):
        m, se = np.array(t[f"{key}_{g}"]).T
        ax.plot(x, m, color=col, lw=2, label=lab)
        ax.fill_between(x, m - 1.96 * se, m + 1.96 * se, color=col, alpha=0.18, lw=0)
    ax.axvline(-6, color=MUTED, lw=1, ls="--")
    ax.set(xlabel="hours before sepsis onset", ylabel=ylabel, title=title, xlim=(-48, 0))
    ax.set_xticks([-48, -36, -24, -12, 0], ["48", "36", "24", "12", "0"])
    if legend:
        ax.legend(fontsize=9, loc="upper left")


def slowing(e):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.8), gridspec_kw={"wspace": 0.3})
    t = e["trajectories"]
    lines(a, t, "hr_variance", "variance, (beats/min)²", "A. Variance of heart rate, 12 h window")
    lines(b, t, "hr_ar1", "lag-1 autocorrelation", "B. Autocorrelation of heart rate, 12 h window", legend=False)
    a.set_ylim(0, None)
    b.set_ylim(-0.2, 0.6)
    save(fig, "no_slowing")


def passive(e):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.3), gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.28})
    rows = [(f"{lab}, {kl}", e["trend"]["6"][f"{v}_{k}"], BLUE)
            for v, lab in VITALS.items() for k, kl in (("var", "variance"), ("ar1", "autocorr."))]
    rows.append(("Heart rate, mean level", e["level"]["6"]["HR_level"], ORANGE))
    y = np.arange(len(rows))[::-1].astype(float)
    y[-1] -= 0.4
    a.axvspan(0.45, 0.55, color=BAND, lw=0)
    a.axvline(0.5, color=MUTED, lw=1, ls="--")
    for yi, (_, r, col) in zip(y, rows):
        a.plot(r["ci90"], [yi, yi], color=col, lw=2, solid_capstyle="round")
        a.plot(r["auroc"], yi, "o", color=col, ms=7, mec="white", mew=1)
        a.text(0.655, yi, f"{r['auroc']:.2f}", va="center", ha="right", fontsize=9.5)
    a.set_yticks(y, [r[0] for r in rows])
    a.tick_params(axis="y", length=0)
    a.set(xlim=(0.42, 0.66), ylim=(y[-1] - 0.6, y[0] + 0.6), xlabel="matched AUROC with 90% interval",
          title=f"A. Trends 6 h before onset ({e['n_cases']} cases)")
    s = e["injected_slowing"]
    for k, col, lab in (("HR_ar1", BLUE, "autocorrelation"), ("HR_var", ORANGE, "variance")):
        x, p = zip(*[(r["strength"], 100 * r["power_holm8"]) for r in s if r["indicator"] == k])
        b.plot(x, p, "o-", color=col, lw=2, ms=7, mec="white", mew=1, clip_on=False)
        b.text(3.1, p[-1], lab, va="center", fontsize=10)
    b.axhline(80, color=MUTED, lw=1, ls="--")
    b.text(0, 82, "80% power", fontsize=9, color=MUTED)
    b.set(xlim=(-0.1, 3.0), ylim=(-3, 105), xlabel="strength of added slowing (patient SD)",
          ylabel="runs that detect it, %", title="B. Artificial slowing is detected")
    save(fig, "passive_test")


def literature(d):
    names = {"sepsis vs healthy volunteers": "Sepsis against healthy volunteers",
             "sepsis vs patients without infection": "Sepsis against patients without infection",
             "septic shock vs sepsis without shock": "Septic shock against sepsis without shock"}
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    y = 0.0
    ax.axvline(0, color=MUTED, lw=1, ls="--")
    for key, title in names.items():
        c = d["comparisons"][key]
        ax.text(-8.9, y, title, fontsize=11, fontweight="bold", va="center")
        y -= 1
        for r in c["groups"]:
            p, q = r["patients"], r["comparison"]
            name = r["study"].replace("Marin", "Marín")
            ax.text(-8.7, y, name, va="center", fontsize=10)
            ax.text(2.0, y, f"{p[0]:.1f} ± {p[1]:.1f} ({p[2]})   vs   {q[0]:.1f} ± {q[1]:.1f} ({q[2]})", va="center", fontsize=9.5)
            ax.plot(r["ci95"], [y, y], color=BLUE, lw=2, solid_capstyle="round")
            ax.plot(r["g"], y, "s", color=BLUE, ms=6 + 0.045 * (p[2] + q[2]), mec="white", mew=1)
            y -= 1
        g = c["pooled"]
        ax.text(-8.7, y, f"Pooled, {g['k']} studies", va="center", fontsize=10, style="italic")
        lo, hi = np.clip(g["ci95"], -4.3, 1.8)
        ax.fill([lo, g["g"], hi, g["g"]], [y, y + 0.3, y, y - 0.3], color=ORANGE, lw=0)
        ax.text(2.0, y, f"g = {g['g']:.2f} [{g['ci95'][0]:.2f}, {g['ci95'][1]:.2f}]", va="center", fontsize=9.5, style="italic")
        y -= 1.5
    ax.text(2.0, 0, "slope in %/s: mean ± SD (n)", fontsize=9.5, va="center", color=MUTED)
    ax.set(xlim=(-9, 6.3), ylim=(y + 0.6, 0.7))
    ax.set_xticks([-4, -3, -2, -1, 0, 1])
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_bounds(-4.3, 1.4)
    ax.set_xlabel("Hedges g with 95% interval; below 0 = slower recovery in the first group", fontsize=10.5)
    save(fig, "vot_literature")


def main():
    e = json.load(open(RES / "exp25_passive_matched.json"))
    d = json.load(open(RES / "exp26_vot_literature.json"))
    concept()
    data_overview(e)
    slowing(e)
    passive(e)
    literature(d)
    print("figures in", FIG)


if __name__ == "__main__":
    main()
