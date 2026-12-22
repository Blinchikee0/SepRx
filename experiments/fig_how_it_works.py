"""How one measurement works: the arrangement on the arm, the way of the light, its depth, and the curve of one test.

    python experiments/fig_how_it_works.py

(A) is cut out of the CAD model, (B) and (C) come from diffusion theory, (D) from the model of the small vessels.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import fig_sensor_placement as place  # noqa: E402
from seprx.physio.microvascular import MicrovascularParams, VOTProtocol, vot_curve  # noqa: E402
from seprx.physio.nirs import depth_profile, farrell_reflectance  # noqa: E402
from seprx.plotstyle import BAND, BLUE, INK, MUTED, ORANGE, pyplot, save  # noqa: E402

plt = pyplot()
MUA, MUSP = 0.2, 8.0


def pathlength(rho, h=1e-4):
    return -(np.log(farrell_reflectance(rho, MUA + h, MUSP)) - np.log(farrell_reflectance(rho, MUA - h, MUSP))) / (2 * h)


def arrangement(ax, rig):
    place.longitudinal(ax, rig)
    ax.text(150, -12, "muscle", fontsize=9.5, color=MUTED, ha="center", va="center")
    place.note(ax, "skin and fat", (199, 11), (198, -2.5))
    place.note(ax, "air hose", (146, 31), (127, 16.5))
    place.note(ax, "artery pressed shut by the cuff", (126, -35), (122, -20))
    place.note(ax, "light paths", (-32, -35), (-3.0, -7.0))
    place.note(ax, "temperature\nsensors", (-44, 29), (-44, 9.7))
    ax.text(-76, -12, "wrist side", fontsize=9.5, color=MUTED, ha="left", va="center")
    ax.text(207, -12, "elbow side", fontsize=9.5, color=MUTED, ha="right", va="center")
    ax.set(ylim=(-46, 42), xlim=(-80, 210), title="A. Cuff and sensor head on the forearm, section along the arm (mm)")


def light_path(ax, rig):
    place.tissue(ax, -26, 62, 28, wave=False)
    for k, s in place.head_section(rig):
        if k in ("Holder", "Cover", "Optode board", "U7A", "U7B", "Clear body"):
            place.fill(ax, s, place.LOOK.get(k, ("#ffffff", None)), z=3)
    place.led(ax)
    place.light(ax)
    place.note(ax, "LED", (-10, 29), (0, 5.5))
    place.note(ax, "near detector", (15, 29), (14.6, 4.6))
    place.note(ax, "far detector", (45, 29), (29.8, 4.6))
    ax.text(60, -2.6, "skin and fat", fontsize=9.5, color=MUTED, ha="right", va="center")
    ax.text(60, -13, "muscle", fontsize=9.5, color=MUTED, ha="right", va="center")
    ax.set(xlim=(-26, 62), ylim=(-28, 35), aspect="equal", anchor="S", xlabel="distance from the LED, mm", title="B. Where the detected light has been")
    ax.set_yticks([0, -5, -10, -15, -20], ["0", "5", "10", "15", "20"])
    ax.set_ylabel("depth, mm", y=14 / 63)
    ax.spines["left"].set_bounds(-28, 0)
    ax.set_xticks([0, 15, 30, 45])


def depth(ax):
    z, p15 = depth_profile(1.5, MUA, MUSP)
    _, p30 = depth_profile(3.0, MUA, MUSP)
    near, far = pathlength(1.5) * p15, pathlength(3.0) * p30
    step = (z[1] - z[0]) * 10
    ax.axhspan(0, 5, color=place.FAT_FILL, lw=0)
    for y, color, lw, name in ((near, BLUE, 1.6, "near detector"), (far, ORANGE, 1.6, "far detector"), (far - near, INK, 2.2, "difference")):
        ax.plot(y / step, z * 10, color=color, lw=lw, label=f"{name}, {y[z < 0.5].sum() / y.sum():.0%} from skin and fat")
    ax.text(0.03, 4.2, "skin and fat", fontsize=9.5, color=MUTED, va="center")
    ax.set(xlabel="light path per mm of depth, cm", ylabel="depth, mm", ylim=(22, 0), xlim=(0, None), title="C. The difference looks deeper")
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.legend(loc="lower right", fontsize=9.5)


def one_test(ax):
    pr, p = VOTProtocol(), MicrovascularParams()
    t = pr.time()
    s = 100 * vot_curve(t, p, pr.t_occ, pr.t_rel)
    ax.axvspan(pr.t_occ, pr.t_rel, color=BAND, lw=0)
    ax.plot(t, s, color=BLUE, lw=2)
    low, base = s[np.argmin(np.abs(t - pr.t_rel))], 100 * p.s_base
    tau = 1.0 / p.k_rec
    top = s.max()
    reach = low + (top - low) * (1 - np.exp(-1))
    at = t[np.argmax((t > pr.t_rel) & (s >= reach))]
    ax.text((pr.t_occ + pr.t_rel) / 2, 97, "cuff closed,\nsystolic\n+ 30 mmHg", ha="center", va="top", fontsize=9.5, color=MUTED, linespacing=1.05)
    for text, xy, to, ha in (("oxygen\nat rest", (8, 70), (30, base), "left"), ("the muscle\nuses up\nits oxygen", (8, 60), (88, s[np.argmin(np.abs(t - 88))]), "left"),
                             (f"recovery:\ntime constant {tau:.0f} s,\nfollowed by SepRx", (152, 68), (at, reach), "left"),
                             ("overshoot", (205, 92), (t[np.argmax(s)], top), "left")):
        place.note(ax, text, xy, to, ha=ha)
    ax.set(xlabel="time, s", ylabel="oxygen in the muscle, %", ylim=(55, 100), xlim=(0, t[-1]), title="D. One test")


def main():
    rig = place.Rig()
    fig = plt.figure(figsize=(11.2, 6.9))
    outer = fig.add_gridspec(2, 1, height_ratios=[88 * 11.2 / 290, 3.0], hspace=0.13, left=0, right=1, bottom=0, top=1)
    arrangement(fig.add_subplot(outer[0]), rig)
    low = outer[1].subgridspec(1, 3, width_ratios=[1.32, 1, 1.12], wspace=0.24)
    light_path(fig.add_subplot(low[0]), rig)
    depth(fig.add_subplot(low[1]))
    one_test(fig.add_subplot(low[2]))
    save(fig, ROOT / "docs" / "figures" / "how_it_works.png")
    print("docs/figures/how_it_works.png")


if __name__ == "__main__":
    main()
