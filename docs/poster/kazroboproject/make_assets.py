"""Pictures for the KazRoboProject-2026 poster: part renders and charts with Russian and Kazakh labels.

Run from the repository root:  python docs/poster/kazroboproject/make_assets.py
Output goes to docs/poster/kazroboproject/assets/gen/.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
HERE = pathlib.Path(__file__).resolve().parent
GEN = HERE / "assets" / "gen"
GEN.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "hardware" / "cad"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

NAVY, TEAL, ROSE, AMBER, GREY = "#1F3A63", "#0E8C96", "#C2415D", "#B7791F", "#64748B"
for f in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf"):
    p = pathlib.Path("C:/Windows/Fonts") / f
    if p.exists():
        font_manager.fontManager.addfont(str(p))
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 19, "axes.edgecolor": "#94A3B8",
                     "axes.labelcolor": "#1F2937", "xtick.color": "#334155", "ytick.color": "#334155",
                     "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "path"})

TXT = {
    "ru": {
        "cycle_y": "StO₂ в мышце, %", "cycle_x": "время, с",
        "rest": "покой\n60 с", "occl": "пережатие\n60 с", "rec": "восстановление\n120 с",
        "slope": "падение = расход\nкислорода", "krec": "скорость\nвосстановления $k_{rec}$",
        "sbp_x": "истинное САД, мм рт. ст.", "sbp_y": "САД, найденное прибором",
        "sbp_ideal": "идеально", "sbp_pts": "прошивка на симуляторе",
        "vp_x": "часы наблюдения", "vp_y": "время восстановления, с",
        "vp_ok": "тест", "vp_alarm": "тревога", "vp_shock": "шок",
    },
    "kk": {
        "cycle_y": "Бұлшықеттегі StO₂, %", "cycle_x": "уақыт, с",
        "rest": "тыныштық\n60 с", "occl": "қысу\n60 с", "rec": "қалпына келу\n120 с",
        "slope": "құлдырау = оттегі\nшығыны", "krec": "қалпына келу\nжылдамдығы $k_{rec}$",
        "sbp_x": "шын САҚ, мм сын. бағ.", "sbp_y": "құрылғы тапқан САҚ",
        "sbp_ideal": "идеал", "sbp_pts": "симулятордағы микробағдарлама",
        "vp_x": "бақылау сағаттары", "vp_y": "қалпына келу уақыты, с",
        "vp_ok": "сынақ", "vp_alarm": "дабыл", "vp_shock": "шок",
    },
}


def renders():
    from build import shaded
    import seprx_cad as cad
    from PIL import Image

    for name, color in (("bench_box_base", (0.30, 0.45, 0.66)), ("bench_box_lid", (0.30, 0.45, 0.66)),
                        ("optode_holder", (0.22, 0.25, 0.30)), ("patch_base", (0.05, 0.55, 0.59)),
                        ("cartridge", (0.85, 0.55, 0.20))):
        m, _ = cad.PARTS[name]()
        img = shaded(m, size=1500, color=color)
        Image.fromarray(img).save(GEN / f"r_{name}.png")
        print("render", name)


def cycle_chart(lang):
    t = TXT[lang]
    tt = np.linspace(0, 240, 1200)
    s = np.full_like(tt, 74.0)
    occ = (tt >= 60) & (tt < 120)
    s[occ] = 74.0 - 0.30 * (tt[occ] - 60)
    r = tt >= 120
    x = tt[r] - 120
    s[r] = 74.0 + (56.0 - 74.0) * np.exp(-x / 9.0) + 9.0 * (1 - np.exp(-x / 9.0)) * np.exp(-x / 40.0)
    fig, ax = plt.subplots(figsize=(7.4, 4.1))
    ax.axvspan(60, 120, color="#FDE2E7", lw=0)
    ax.plot(tt, s, color=NAVY, lw=3.2)
    ax.text(30, 50.5, t["rest"], ha="center", va="bottom", color=GREY, fontsize=18)
    ax.text(90, 50.5, t["occl"], ha="center", va="bottom", color=ROSE, fontsize=18, weight="bold")
    ax.text(180, 50.5, t["rec"], ha="center", va="bottom", color=TEAL, fontsize=18)
    ax.annotate(t["slope"], xy=(92, 64.5), xytext=(3, 62.5), fontsize=15, color="#334155",
                arrowprops=dict(arrowstyle="-|>", color="#334155", lw=1.4))
    ax.annotate(t["krec"], xy=(128, 73.5), xytext=(160, 79.5), fontsize=17, color=TEAL, weight="bold",
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.6))
    ax.set(xlim=(0, 240), ylim=(49, 86), xlabel=t["cycle_x"], ylabel=t["cycle_y"], xticks=[0, 60, 120, 180, 240])
    fig.tight_layout()
    fig.savefig(GEN / f"cycle_{lang}.svg", transparent=True)
    plt.close(fig)


def sbp_chart(lang):
    t = TXT[lang]
    true = np.array([95, 110, 130, 150, 170, 185])
    est = np.array([90.9, 109.5, 128.3, 147.3, 166.8, 184.4])
    fig, ax = plt.subplots(figsize=(7.0, 3.9))
    ax.plot([85, 195], [85, 195], color="#94A3B8", lw=2, ls="--")
    ax.text(100, 118, t["sbp_ideal"], rotation=33, color="#64748B", fontsize=17)
    ax.plot(true, est, "o", ms=15, color=TEAL, mec="white", mew=2)
    for a, b in zip(true, est):
        ax.text(a + 3, b - 7, f"{b - a:+.1f}".replace(".", ","), fontsize=17, color="#334155")
    ax.set(xlim=(85, 195), ylim=(80, 200), xlabel=t["sbp_x"], ylabel=t["sbp_y"])
    fig.tight_layout()
    fig.savefig(GEN / f"sbp_{lang}.svg", transparent=True)
    plt.close(fig)


def virtual_patient(lang, seed=3):
    from seprx.cli import run_demo

    t = TXT[lang]
    mon, pt, _ = run_demo(seed=seed, quiet=True)
    H = mon.history
    tv = np.array([s.t_h for s in H if s.valid])
    tau = np.array([1 / s.fit.k_rec for s in H if s.valid])
    fig, ax = plt.subplots(figsize=(7.0, 3.9))
    ax.plot(tv, tau, "o-", ms=8, lw=2.6, color=NAVY, label=t["vp_ok"])
    ymax = tau.max() * 1.32
    if mon.alarm_time is not None:
        ax.axvline(mon.alarm_time, color=AMBER, lw=3, label=t["vp_alarm"])
    if np.isfinite(pt.shock_time):
        ax.axvline(pt.shock_time, color=ROSE, lw=3, ls=":", label=t["vp_shock"])
    if mon.alarm_time is not None and np.isfinite(pt.shock_time):
        lead = pt.shock_time - mon.alarm_time
        y = tau.max() * 1.1
        ax.annotate("", xy=(pt.shock_time, y), xytext=(mon.alarm_time, y),
                    arrowprops=dict(arrowstyle="<->", color="#334155", lw=1.6))
        unit = "ч" if lang == "ru" else "сағ"
        ax.text(0.5 * (mon.alarm_time + pt.shock_time), y * 1.03, f"{lead:.1f} {unit}".replace(".", ","),
                ha="center", va="bottom", fontsize=19, weight="bold", color="#334155")
    ax.set(xlabel=t["vp_x"], ylabel=t["vp_y"], ylim=(tau.min() * 0.9, ymax))
    ax.legend(frameon=False, loc="upper left", fontsize=17)
    fig.tight_layout()
    fig.savefig(GEN / f"vp_{lang}.svg", transparent=True)
    plt.close(fig)
    return mon.alarm_time, pt.shock_time


if __name__ == "__main__":
    if "--no-render" not in sys.argv:
        renders()
    for lang in ("ru", "kk"):
        cycle_chart(lang)
        sbp_chart(lang)
        print(lang, "virtual patient alarm/shock:", virtual_patient(lang))
