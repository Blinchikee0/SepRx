"""Explainer figure: the physics of one SepRx measurement (for docs and posters).

Panels: (1) photon 'banana' sensitivity for detectors at 15 and 30 mm (diffusion theory),
(2) partial path length vs depth and why the two-distance (SRS) difference suppresses skin/fat,
(3) annotated VOT curve (what is measured), (4) band layout on the forearm (where things go).

Run:  python experiments/fig_how_it_works.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.physio.microvascular import MicrovascularParams, VOTProtocol, vot_curve  # noqa: E402
from seprx.physio.nirs import depth_profile, farrell_reflectance, pmdf  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "figures"
MUA, MUSP = 0.2, 8.0


def pathlength(rho, h=1e-4):
    return -(np.log(farrell_reflectance(rho, MUA + h, MUSP)) - np.log(farrell_reflectance(rho, MUA - h, MUSP))) / (2 * h)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle

    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.32, wspace=0.18)

    # (1) banana
    ax = fig.add_subplot(gs[0, 0])
    x = np.linspace(-0.8, 3.8, 300)
    z = np.linspace(0.005, 2.2, 160)
    X, Z = np.meshgrid(x, z)
    pts = np.stack([X, np.zeros_like(X), Z], -1)
    for rho, color, lab in ((1.5, "#1f77b4", "15 mm"), (3.0, "#ff7f0e", "30 mm")):
        P = pmdf(pts, rho, MUA, MUSP)
        # reference = sensitivity at the banana midpoint (x = rho/2, depth = rho/4)
        iz = int(np.argmin(np.abs(z - rho / 4)))
        ix = int(np.argmin(np.abs(x - rho / 2)))
        ref = P[iz, ix]
        ax.contour(X * 10, Z * 10, P / ref, levels=[0.1, 0.3, 1.0], colors=[color], linewidths=[0.8, 1.3, 2.0])
        ax.plot([rho * 10], [0], "v", ms=11, color="k")
        ax.text(rho * 10, -1.4, f"D {lab}", ha="center", fontsize=9)
    ax.plot([0], [0], "v", ms=11, color="#c0392b")
    ax.text(0, -1.4, "LED", ha="center", fontsize=9, color="#c0392b")
    ax.axhspan(0, 5, color="#f9e79f", alpha=0.35)
    ax.text(36, 2.5, "skin + fat (~5 mm)", ha="right", fontsize=9)
    ax.text(36, 12, "muscle", ha="right", fontsize=9)
    ax.set(xlim=(-8, 38), ylim=(22, -2.5), xlabel="mm along the forearm", ylabel="depth (mm)",
           title="1. Where the light goes: sensitivity 'bananas' (diffusion theory)")

    # (2) depth profiles
    ax = fig.add_subplot(gs[0, 1])
    zz, p15 = depth_profile(1.5, MUA, MUSP)
    _, p30 = depth_profile(3.0, MUA, MUSP)
    L15, L30 = pathlength(1.5), pathlength(3.0)
    d = L30 * p30 - L15 * p15
    dz = (zz[1] - zz[0]) * 10
    ax.plot(L15 * p15 / dz, zz * 10, label=f"single detector 15 mm (skin+fat share {p15[zz < 0.5].sum():.0%})")
    ax.plot(L30 * p30 / dz, zz * 10, label=f"single detector 30 mm (share {p30[zz < 0.5].sum():.0%})")
    ax.plot(d / dz, zz * 10, "k", lw=2.2, label=f"SRS difference 30-15 mm (share {d[zz < 0.5].sum() / d.sum():.0%})")
    ax.axhspan(0, 5, color="#f9e79f", alpha=0.35)
    ax.invert_yaxis()
    ax.set(xlabel="partial path length per mm of depth (cm/mm)", ylabel="depth (mm)", ylim=(25, 0),
           title="2. Why two distances: the difference looks deeper")
    ax.legend(fontsize=8, loc="lower right")

    # (3) annotated VOT
    ax = fig.add_subplot(gs[1, 0])
    pr = VOTProtocol()
    p = MicrovascularParams()
    t = pr.time()
    s = vot_curve(t, p, pr.t_occ, pr.t_rel)
    ax.plot(t, 100 * s, lw=2.2, color="#2a6fdb")
    ax.axvspan(pr.t_occ, pr.t_rel, color="#fadbd8", alpha=0.6)
    ax.text(pr.t_occ + 30, 96, "cuff: SBP + 30 mmHg\n(60 s)", ha="center", fontsize=9)
    ax.annotate("baseline $S_b = S_a - m/q_0$", (30, 100 * p.s_base), (5, 66), fontsize=9,
                arrowprops=dict(arrowstyle="->"))
    ax.annotate("linear fall, slope $-m$\n(O$_2$ use; linearity = full occlusion)", (95, 100 * (p.s_base - p.m * 35)),
                (70, 55), fontsize=9, arrowprops=dict(arrowstyle="->"))
    i = np.argmax(t >= pr.t_rel + 8)
    ax.annotate(r"recovery rate $k_{rec}=q_0(1+h)$, $\tau_{rec}=1/k_{rec}$" + "\n(the number tracked hour by hour)",
                (t[i], 100 * s[i]), (150, 62), fontsize=9, arrowprops=dict(arrowstyle="->"))
    j = np.argmax(s)
    ax.annotate("reactive hyperemia\n(overshoot, decays with $\\tau_h$)", (t[j], 100 * s[j]), (185, 93), fontsize=9,
                arrowprops=dict(arrowstyle="->"))
    ax.set(xlabel="s", ylabel="StO$_2$ (%)", ylim=(50, 100), title="3. One VOT cycle: what is measured")

    # (4) band layout
    ax = fig.add_subplot(gs[1, 1])
    ax.add_patch(FancyBboxPatch((0, 0), 260, 70, boxstyle="round,pad=2,rounding_size=30", fc="#fdebd0", ec="#784212"))
    ax.text(250, 35, "wrist ->\n(distal)", ha="right", va="center", fontsize=9)
    ax.text(8, 35, "<- elbow\n(proximal)", ha="left", va="center", fontsize=9)
    ax.add_patch(Rectangle((60, -6), 100, 82, fc="#d6eaf8", ec="#1b4f72", alpha=0.9))
    ax.add_patch(Rectangle((65, -2), 60, 74, fc="#aed6f1", ec="#1b4f72"))
    ax.text(95, 35, "cuff bladder\n60 mm", ha="center", va="center", fontsize=9)
    ax.add_patch(Rectangle((128, 5), 30, 60, fc="#2c3e50", ec="k"))
    for yy, lab in ((15, "LED"), (30, "PD 15"), (45, "PD 30")):
        ax.plot(143, yy, "o", color="#f4d03f" if lab == "LED" else "#5dade2", ms=8)
        ax.text(162, yy, lab, va="center", fontsize=8)
    ax.text(143, 72, "optical head\n~20 mm distal\nto the bladder", ha="center", va="bottom", fontsize=8)
    ax.annotate("", (128, -14), (125, -14), arrowprops=dict(arrowstyle="-"))
    ax.text(110, -20, "band 100 mm", ha="center", fontsize=9)
    ax.set(xlim=(-10, 270), ylim=(-30, 100), aspect="equal", title="4. Where things go on the forearm (top view)")
    ax.axis("off")

    fig.suptitle("SepRx: how one measurement works", fontsize=16, weight="bold")
    fig.savefig(OUT / "how_it_works.png", dpi=120, bbox_inches="tight")
    print("written")


if __name__ == "__main__":
    main()
