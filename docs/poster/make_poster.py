"""A1 poster for science fairs, built from the repository's own figures and results.

    python docs/poster/make_poster.py      -> docs/poster/SepRx_poster.pdf (+ preview PNG)
Edit AUTHOR below (author, school, supervisor) before printing.
"""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIG = ROOT / "docs" / "figures"
RES = ROOT / "docs" / "results"
OUT = pathlib.Path(__file__).resolve().parent

AUTHOR = "Author: ____________   Supervisor: ____________   School: ____________"
BLUE, DARK, RED = "#1b4f72", "#1b2631", "#922b21"


def load(name):
    try:
        return json.load(open(RES / name, encoding="utf-8"))
    except Exception:
        return {}


def panel(fig, rect, title, color=BLUE):
    ax = fig.add_axes(rect)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.0,rounding_size=0.015",
                                transform=ax.transAxes, fc="#fbfcfc", ec=color, lw=2))
    ax.text(0.02, 0.985, title, transform=ax.transAxes, fontsize=24, weight="bold", color=color, va="top")
    return ax


def text(ax, x, y, s, size=16, **kw):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=size, va="top", color=DARK, wrap=True, **kw)


def image(fig, rect, path):
    if not pathlib.Path(path).exists():
        return
    ax = fig.add_axes(rect)
    ax.imshow(plt.imread(path))
    ax.axis("off")


def main():
    e2 = load("exp02_summary.json")
    e7 = load("exp07_summary.json")
    e9 = load("exp09.json")
    fig = plt.figure(figsize=(23.39, 33.11))     # A1 portrait
    fig.patch.set_facecolor("white")

    t = fig.add_axes([0.02, 0.935, 0.96, 0.06])
    t.axis("off")
    t.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", transform=t.transAxes,
                               fc=BLUE, ec=BLUE))
    t.text(0.5, 0.68, "SEPSIS-λ / SepRx: perturb the body and measure the response",
           ha="center", va="center", fontsize=44, color="white", weight="bold", transform=t.transAxes)
    t.text(0.5, 0.25, "Active resilience measurement to forecast septic shock, and a functional immune endotype at the bedside",
           ha="center", va="center", fontsize=22, color="white", transform=t.transAxes)
    fig.text(0.5, 0.925, AUTHOR, ha="center", fontsize=16, color=DARK)

    a = panel(fig, [0.02, 0.775, 0.47, 0.14], "1. Problem")
    text(a, 0.03, 0.80,
         "- 166 million sepsis cases and 21.4 million deaths a year (GBD 2021).\n"
         "- In septic shock each hour of delay adds about 1.8% absolute mortality.\n"
         "  Before shock, time is almost free, so knowing in advance is worth a lot.\n"
         "- 'Sepsis' covers different immune states (MALS, immunoparalysis).\n"
         "  Endotype-guided therapy works (ImmunoSep, JAMA), but the endotype\n"
         "  is measured only in large labs.", 17)

    a = panel(fig, [0.51, 0.775, 0.47, 0.14], "2. Hypothesis (falsifiable)")
    text(a, 0.03, 0.82, "Shock is a saddle-node bifurcation. Then the recovery rate after a\n"
                        "standard perturbation (60 s forearm occlusion, NIRS) falls as", 17)
    a.text(0.5, 0.42, r"$k_{rec}(t)=a+b\sqrt{(t_c-t)_+}\qquad(\lambda_1^2\propto t_c-t)$", transform=a.transAxes,
           ha="center", fontsize=30, color=RED)
    text(a, 0.03, 0.25, "Alternative H_level: 'just a biomarker' (linear decline). The Bayes factor between the two\n"
                        "is the scientific endpoint of the study plan.", 16)

    a = panel(fig, [0.02, 0.50, 0.96, 0.265], "3. How one measurement works")
    image(fig, [0.03, 0.505, 0.94, 0.23], FIG / "how_it_works.png")

    a = panel(fig, [0.02, 0.30, 0.47, 0.19], "4. Active vs passive (theory and Monte Carlo)")
    image(fig, [0.025, 0.335, 0.46, 0.13], FIG / "exp01_passive_vs_active.png")
    text(a, 0.03, 0.17, "With coloured noise, non-stationarity or drift, passive indicators are biased by ~100%,\n"
                        "the active probe by 14% at most. The gain is robustness, not precision.", 15)

    a = panel(fig, [0.51, 0.30, 0.47, 0.19], "5. Virtual Phase 3")
    image(fig, [0.515, 0.335, 0.46, 0.13], FIG / "exp02_lead_time_hypothesis.png")
    lead = e2.get("lead_time_h_median", float("nan"))
    fa = e2.get("false_alarms_per_patient_day", float("nan"))
    text(a, 0.03, 0.17, f"Median alarm lead time {lead:.1f} h; {fa:.3f} false alarms per patient-day.\n"
                        f"log BF: {e2.get('logBF_dynamic_median', float('nan')):+.1f} (H_dyn) vs "
                        f"{e2.get('logBF_level_median', float('nan')):+.1f} (H_level).", 15)

    a = panel(fig, [0.02, 0.10, 0.47, 0.19], "6. ImmunoChip: what the sensor needs")
    image(fig, [0.025, 0.135, 0.46, 0.13], FIG / "exp04_endotype_design_space.png")
    text(a, 0.03, 0.17, "TNF aptamer with K_d = 1 nM at 30 min: AUROC 0.80. Needed: K_d of 10 pM (30 min)\n"
                        "or 100 pM (60 min). A set with both MALS and immunoparalysis is flagged DISCORDANT.", 15)

    a = panel(fig, [0.51, 0.10, 0.47, 0.19], "7. Other results")
    ad, hr = e7.get("adaptive", {}), e7.get("hourly", {})
    text(a, 0.03, 0.86,
         "- Real ICU data (PhysioNet 2019, 40,336 patients): passive slowing down\n"
         "  trends do not predict sepsis 6 h ahead (matched AUROC 0.48-0.52).\n"
         "- Time-to-shock forecast (v0.6): error 8-10 h -> 3-4 h, false alarms 4/30 -> 0/30.\n"
         "- Personal prior from the 3rd test: recovery-rate error 3.6% -> 0.7%.\n"
         f"- Adaptive occlusions (Bayesian design): {ad.get('occlusions_per_day', float('nan')):.1f}/day"
         f" instead of {hr.get('occlusions_per_day', float('nan')):.0f}/day.\n"
         f"- Calibrated intervals: Bayes 80% covers {100 * e9.get('raw_bayes_coverage', float('nan')):.0f}%,"
         f" {100 * e9.get('cqr_coverage', float('nan')):.0f}% after conformal correction.\n"
         "- Skin tone: StO2 off by up to 4 points, k_rec by 2% or less.\n"
         "- Firmware: 22/22 scenarios on a simulated arm, 3 independent safety layers.", 17)

    a = panel(fig, [0.02, 0.012, 0.96, 0.08], "8. Conclusions and limitations", color=RED)
    text(a, 0.02, 0.62,
         "The project turns the critical slowing down hypothesis into a measurement that can be tested, and provides the tools: a bench rig,\n"
         "a forecast with calibrated uncertainty, and a validation plan. Apart from the PhysioNet analysis, all results are simulated.\n"
         "No clinical testing yet. Next: MIMIC-IV, the bench rig on volunteers, Phases 0-1 with a medical partner.", 15)

    fig.savefig(OUT / "SepRx_poster.pdf")
    fig.savefig(OUT / "SepRx_poster_preview.png", dpi=40)
    print("poster written")


if __name__ == "__main__":
    main()
