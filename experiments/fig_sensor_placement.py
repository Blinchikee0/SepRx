"""Cuff and sensor head on the forearm as a technical drawing, cut out of the CAD model of the bench rig.

    python experiments/fig_sensor_placement.py

Housing, cuff, light source and detectors are sections of the solids in hardware/cad, so the drawing changes with the
model. Tissue layers, bones and vessels are schematic. All lengths are in mm, u runs along the arm from the light source
towards the elbow, h is the height above the skin.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "hardware" / "cad")]
import assembly  # noqa: E402
from assemblies import ARM_AT, OPT_AT  # noqa: E402
from manifold3d import CrossSection  # noqa: E402
from printed import OPT  # noqa: E402

from seprx.plotstyle import BLUE, INK, MUTED, ORANGE, pyplot, save  # noqa: E402

plt = pyplot()
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402

plt.rcParams["hatch.linewidth"] = 0.45
R_ARM, FAT, LED_Y = OPT["r_arm"], 5.0, OPT["led_y"]
SKIN = ARM_AT[2] + R_ARM
D15, D30 = (float(np.hypot(OPT[k], OPT["led_y"])) for k in ("pd1_x", "pd2_x"))
RED, ARTERY = "#b03030", "#9c2f2f"
FAT_FILL, MUSCLE_FILL = "#e6e6e4", "#f5f5f3"
LOOK = {"Holder": ("#ffffff", "////"), "Cover": ("#ffffff", "\\\\\\\\"), "Pod": ("#ffffff", "////"), "Cap": ("#ffffff", "\\\\\\\\"),
        "Optode board": ("#8d99a6", None), "Bladder": ("#cfd8e3", None), "Sleeve": ("#5b6673", None), "Velcro flap": ("#3b434d", None),
        "Hose stub": ("#ffffff", None), "Foam": ("#dcdcdc", "...."), "Strap": ("#3b434d", None), "Clear body": ("#d9e6f3", None), "PCB": ("#8d99a6", None)}
KEEP = {"Holder", "Cover", "Optode board", "U7A", "U7B", "U8", "Pod", "Cap", "Foam", "CUFF", "Strap", "U10A", "U10B"}


class Rig:
    """The parts on the arm. Bodies are moved so that x = u, y = across the arm, z = h."""

    def __init__(self, seg=96):
        scene = assembly.Scene(seg)
        self.bodies = []
        for name, _, group, it in scene.items:
            if not name.startswith("A") or group not in ("Optode head", "Temperature pod", "Arm, cuff and accessories") or it.des not in KEEP:
                continue
            for label, color, body in scene.placed(it):
                if color is not None and label not in ("Leads", "Photodiode 2.29 x 2.29"):
                    key = label if label in LOOK else it.des
                    self.bodies.append((key, body.translate((-OPT_AT[0], -ARM_AT[1], -SKIN))))

    def reach(self, key):
        """First and last point of a part along the arm."""
        boxes = [b.bounding_box() for k, b in self.bodies if k == key]
        return min(b[0] for b in boxes), max(b[3] for b in boxes)

    def along(self, y=0.0):
        """Section along the arm, a distance y beside the axis: (u, h)."""
        return [(k, b.translate((0, -y, 0)).rotate((-90, 0, 0)).slice(0.0)) for k, b in self.bodies]

    def across(self, u):
        """Section across the arm at u: (y, h)."""
        return [(k, b.translate((-u, 0, 0)).rotate((0, 0, -90)).rotate((-90, 0, 0)).slice(0.0)) for k, b in self.bodies]

    def above(self):
        """Outlines seen from above: (u, y)."""
        return [(k, b.project()) for k, b in self.bodies]


def fill(ax, section, look, z=3, lw=0.8, edge=INK, alpha=1.0):
    loops = [np.asarray(p) for p in section.to_polygons()]
    if not loops:
        return
    verts = np.vstack([np.vstack([p, p[:1]]) for p in loops])
    codes = np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY] for p in loops])
    face, hatch = look
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=face, edgecolor=edge, lw=lw, hatch=hatch, zorder=z, alpha=alpha))


def dim(ax, a, b, at, name, *, start, size=9.5, pad=0.9, shift=0.0, back="white"):
    """Horizontal dimension line. The extension lines begin at `start`, one height or one for each end."""
    s = start if isinstance(start, tuple) else (start, start)
    for u, h in zip((a, b), s):
        ax.plot([u, u], [h, at + (1.6 if at > h else -1.6)], color=INK, lw=0.45, zorder=6)
    ax.annotate("", (a, at), (b, at), zorder=8,
                arrowprops=dict(arrowstyle="<|-|>,head_length=0.35,head_width=0.11", color=INK, lw=0.6, shrinkA=0, shrinkB=0))
    ax.text((a + b) / 2 + shift, at + pad, f"{name}{b - a:.0f}", ha="center", va="bottom", fontsize=size, zorder=7, bbox=dict(fc=back, ec="none", pad=0.4))


def note(ax, text, at, to, ha="center", va="center", size=9.5, back="none"):
    """Label with a thin leader line that ends in a dot on the part."""
    ax.annotate(text, to, at, ha=ha, va=va, fontsize=size, zorder=9, linespacing=1.05, bbox=dict(fc=back, ec="none", pad=0.6),
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.5, shrinkA=1, shrinkB=0))
    ax.plot(*to, "o", ms=2.2, color=INK, zorder=9)


def led(ax, u=0.0, z=4):
    """5 mm LED in its hole, lens towards the skin."""
    t = np.linspace(np.pi, 2 * np.pi, 30)
    dome = np.column_stack([u + 2.5 * np.cos(t), 2.7 + 2.5 * np.sin(t)])
    body = np.vstack([[u - 2.5, 6.8], dome, [u + 2.5, 6.8], [u + 2.9, 6.8], [u + 2.9, 7.8], [u - 2.9, 7.8], [u - 2.9, 6.8]])
    ax.add_patch(Polygon(body, closed=True, facecolor="#f3d9d6", edgecolor=RED, lw=0.9, zorder=z))


def head_section(rig):
    """Stepped section: through one LED on the left of u = 7, through the detectors on the right."""
    left, right = (CrossSection.square((400, 200)).translate(p) for p in ((7 - 400, -100), (7, -100)))
    a, b = dict_of(rig.along(LED_Y)), dict_of(rig.along(0.0))
    return [(k, (a[k] ^ left) + (s ^ right) if k in ("Holder", "Cover") and k in a else s) for k, s in b.items()]


def dict_of(sections):
    out = {}
    for k, s in sections:
        out[k] = out[k] + s if k in out else s
    return out


def light(ax, depth=22.0, levels=(0.1, 0.3, 1.0), widths=(0.6, 0.9, 1.4), z=4):
    """Where the detected light has been (diffusion theory), relative to the middle of each path."""
    from seprx.physio.nirs import pmdf
    x, d = np.linspace(-0.9, 3.9, 320), np.linspace(0.005, depth / 10, 180)
    X, Z = np.meshgrid(x, d)
    for rho, color in ((D15 / 10, BLUE), (D30 / 10, ORANGE)):
        p = pmdf(np.stack([X, np.zeros_like(X), Z], -1), rho, 0.2, 8.0)
        ref = p[np.argmin(np.abs(d - rho / 4)), np.argmin(np.abs(x - rho / 2))]
        ax.contour(X * 10, -Z * 10, p / ref, levels=levels, colors=[color], linewidths=widths, zorder=z)


def tissue(ax, lo, hi, depth, wave=True):
    """Skin with fat, and muscle, down to a break line."""
    u = np.linspace(lo, hi, 400)
    bottom = -depth + (0.7 * np.sin(u / 3.2) if wave else 0 * u)
    ax.fill_between(u, bottom, -FAT, color=MUSCLE_FILL, lw=0, zorder=0)
    ax.fill_between(u, -FAT, 0, color=FAT_FILL, lw=0, zorder=0)
    ax.plot(u, bottom, color=MUTED, lw=0.6, zorder=1)
    ax.plot([lo, hi], [0, 0], color=INK, lw=1.0, zorder=2)
    ax.plot([lo, hi], [-FAT, -FAT], color=MUTED, lw=0.5, ls=(0, (6, 3)), zorder=1)


def artery(ax, lo, hi, a, b, depth=20.0, r=1.5):
    """Vessel that is pressed shut between a and b."""
    u = np.linspace(lo, hi, 700)
    ramp = 1 / (1 + np.exp(-(u - a) / 3.0)) - 1 / (1 + np.exp(-(u - b) / 3.0))
    half = r * (1 - 0.93 * ramp)
    ax.fill_between(u, -depth - half, -depth + half, color="#ecd2d0", lw=0, zorder=1)
    for s in (-1, 1):
        ax.plot(u, -depth + s * half, color=ARTERY, lw=0.9, zorder=2)


def longitudinal(ax, rig, lo=-78, hi=208, depth=27.0, dims=True):
    """Section A-A along the forearm with the cuff closed."""
    tissue(ax, lo, hi, depth)
    artery(ax, lo, hi, 80, 172)
    for k, s in head_section(rig):
        if k in LOOK:
            fill(ax, s, LOOK[k], z=3)
    led(ax)
    light(ax, depth=20, levels=(0.1, 1.0), widths=(0.7, 1.2))
    if dims:
        head, cuff, air = rig.reach("Cover"), rig.reach("Sleeve"), rig.reach("Bladder")
        dim(ax, 0, D15, -33.0, "", start=0.2, pad=0.6)
        dim(ax, 0, D30, -40.5, "", start=0.2, pad=0.6)
        dim(ax, head[1], air[0], 14, "", start=(9.0, 4.4))
        dim(ax, *air, 14, "bladder ", start=4.4, shift=-24)
        dim(ax, *cuff, 22, "cuff ", start=6.4)
        dim(ax, *head, 31, "sensor head ", start=22.0)
    ax.set(xlim=(lo - 3, hi + 3), aspect="equal")
    ax.axis("off")


def from_above(ax, rig, lo=-78, hi=208):
    ax.fill_between([lo, hi], -R_ARM, R_ARM, color=MUSCLE_FILL, lw=0, zorder=0)
    for side in (-1, 1):
        ax.plot([lo, hi], [side * R_ARM, side * R_ARM], color=INK, lw=1.0)
    y = np.linspace(-R_ARM, R_ARM, 80)
    for x in (lo, hi):
        ax.plot(x + 1.4 * np.sin(2 * np.pi * y / 90), y, color=MUTED, lw=0.7)
    seen = dict_of(rig.above())
    for k, face, z in (("Strap", "#ffffff", 2), ("Sleeve", "#ffffff", 2), ("Holder", "#ffffff", 3), ("Cover", "#eef0f2", 4), ("Pod", "#ffffff", 3), ("Cap", "#eef0f2", 4)):
        fill(ax, seen[k], (face, None), z=z)
    air = rig.reach("Bladder")
    ax.add_patch(Rectangle((air[0], -47.5), air[1] - air[0], 95, fill=False, ec=INK, lw=0.7, ls=(0, (5, 3)), zorder=5))
    for side in (-LED_Y, LED_Y):
        ax.add_patch(Circle((0, side), 2.6, fc="#f3d9d6", ec=RED, lw=0.9, zorder=6))
    for x, c in ((14.6, BLUE), (29.8, ORANGE)):
        ax.add_patch(Rectangle((x - 4.8, -3.3), 9.6, 6.6, fc="white", ec=c, lw=0.9, zorder=6))
        ax.add_patch(Rectangle((x - 1.15, -1.15), 2.3, 2.3, fc=c, ec=c, lw=0.5, zorder=7))
    ax.plot([lo - 4, hi + 4], [0, 0], color=MUTED, lw=0.6, ls=(0, (12, 3, 2, 3)), zorder=8)
    note(ax, "LEDs, 760 and 850 nm", (-42, 60), (0, 3.6))
    note(ax, "near detector", (7, 60), (14.6, 1.2))
    note(ax, "far detector", (53, 60), (29.8, 1.2))
    note(ax, "bladder inside the cuff", (126, 60), (120, 47.5))
    note(ax, "temperature sensors", (-46, -59), (-44, -9))
    note(ax, "straps", (4, -59), (4, -46.4))
    ax.text(lo + 7, 0, "wrist side", fontsize=9.5, color=MUTED, rotation=90, ha="center", va="center", bbox=dict(fc=MUSCLE_FILL, ec="none", pad=1), zorder=9)
    ax.text(hi - 10, 0, "elbow side", fontsize=9.5, color=MUTED, rotation=90, ha="center", va="center", bbox=dict(fc=MUSCLE_FILL, ec="none", pad=1), zorder=9)
    for x, ha in ((lo - 6, "right"), (hi + 6, "left")):
        ax.text(x, 0, "A", fontsize=11, weight="bold", ha=ha, va="center")
    for side in (-1, 1):
        ax.plot([29.8, 29.8], [side * 65, side * 74], color=INK, lw=1.3)
        ax.text(33, side * 69.5, "B", fontsize=11, weight="bold", ha="left", va="center")
    ax.set(xlim=(lo - 12, hi + 12), ylim=(-76, 76), aspect="equal")
    ax.set_title("View from above", x=0.03)
    ax.axis("off")


def crosswise(ax, rig):
    c = (0, -R_ARM)
    ax.add_patch(Circle(c, R_ARM, fc=FAT_FILL, ec=INK, lw=1.0, zorder=0))
    ax.add_patch(Circle(c, R_ARM - FAT, fc=MUSCLE_FILL, ec=MUTED, lw=0.5, ls=(0, (6, 3)), zorder=1))
    for x, y, r in ((-17, -57, 7.0), (17, -59, 6.5)):
        ax.add_patch(Circle((x, y), r, fc="white", ec=INK, lw=0.8, zorder=2))
        ax.add_patch(Circle((x, y), 0.45 * r, fc="#e9e9e9", ec=MUTED, lw=0.5, zorder=2))
    for x, y in ((-24, -30), (24, -30)):
        ax.add_patch(Circle((x, y), 1.6, fc="#ecd2d0", ec=ARTERY, lw=0.9, zorder=2))
    for k, s in dict_of(rig.across(29.8)).items():
        if k in LOOK and k not in ("Bladder", "Sleeve", "Velcro flap", "Hose stub"):
            fill(ax, s, LOOK[k], z=3)
    for side in (-1, 1):                 # the strap goes up through the slot and is folded back
        end = np.array([(19.7, -4.4), (19.7, 6.6), (27.5, 6.6), (27.5, 5.2), (21.3, 5.2), (21.3, -5.2)]) * (side, 1)
        ax.add_patch(Polygon(end, closed=True, fc=LOOK["Strap"][0], ec=INK, lw=0.6, zorder=4))
    ax.plot([0, 0], [-97, 29], color=MUTED, lw=0.6, ls=(0, (12, 3, 2, 3)), zorder=8)
    note(ax, "far detector", (42, 26), (2.5, 5.5))
    note(ax, "strap", (44, -82), (33.8, -76.8), ha="left")
    note(ax, "radius", (-17, -72.5), (-17, -62))
    note(ax, "ulna", (17, -72.5), (17, -63.6))
    ax.plot([-24, 0, 24], [-30, -40, -30], color=INK, lw=0.5, zorder=8)
    for x in (-24, 24):
        ax.plot(x, -30, "o", ms=2.2, color=INK, zorder=9)
    ax.text(0, -40, "arteries", fontsize=9.5, ha="center", va="center", zorder=9, bbox=dict(fc=MUSCLE_FILL, ec="none", pad=1))
    ax.text(0, -18, "muscle", fontsize=9.5, color=MUTED, ha="center", va="center", bbox=dict(fc=MUSCLE_FILL, ec="none", pad=1), zorder=9)
    dim(ax, -45, 45, -108, "arm model, diameter ", start=-45)
    dim(ax, -OPT["W"] / 2, OPT["W"] / 2, 34.5, "", start=21.5)
    ax.set(xlim=(-64, 64), ylim=(-150, 90), aspect="equal")
    ax.text(-60, 46, "Section B-B", fontsize=11.5)
    ax.axis("off")


def main():
    rig = Rig()
    fig = plt.figure(figsize=(11.2, 6.2))                    # all three views to one scale: 438 mm on 11.2 inches
    gs = fig.add_gridspec(2, 2, width_ratios=[310, 128], height_ratios=[152, 88], left=0, right=1, bottom=0, top=1, hspace=0.0, wspace=0.0)
    from_above(fig.add_subplot(gs[0, 0]), rig)
    ax = fig.add_subplot(gs[1, 0])
    longitudinal(ax, rig)
    ax.text(150, -12, "muscle", fontsize=9.5, color=MUTED, ha="center", va="center")
    note(ax, "skin and fat", (201, 11), (199, -2.5))
    note(ax, "air hose", (146, 31), (127, 16.5))
    note(ax, "artery pressed shut", (126, -35), (122, -20))
    note(ax, "light paths", (-32, -35), (-3.0, -7.0))
    ax.set(ylim=(-46, 42), xlim=(-90, 220))
    ax.set_title("Section A-A, cuff closed", x=0.03)
    side = fig.add_subplot(gs[:, 1])
    crosswise(side, rig)
    side.text(0, -126, "All lengths in mm. Housings, cuff and sensors are cut\nout of the CAD model. Tissue is schematic.", fontsize=9.5,
              color=MUTED, ha="center", va="top", linespacing=1.15)
    save(fig, ROOT / "docs" / "figures" / "sensor_placement.png")
    print("docs/figures/sensor_placement.png")


if __name__ == "__main__":
    main()
