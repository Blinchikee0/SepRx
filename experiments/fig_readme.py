"""Figures used in the README: real-data result, calibration fixes, hardware gallery.

    python experiments/fig_readme.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "docs" / "results"
FIG = ROOT / "docs" / "figures"
sys.path.insert(0, str(ROOT / "hardware" / "cad"))

BLUE, ORANGE, GREY, RED, GREEN = "#2a6db0", "#e07b28", "#8a949e", "#b03a2e", "#2e8b57"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def load(name):
    p = RES / name
    return json.load(open(p, encoding="utf-8")) if p.exists() else None


def realdata():
    q1 = load("exp12_physionet2019.json")
    q1 = (q1 or {}).get("Q1_passive_csd") or json.load(open(ROOT / "benchmarks" / ".cache" / "exp12_q1.json"))
    abl = load("exp12c_xcorr_confound.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.3), gridspec_kw={"width_ratios": [1, 1.35]})

    rows = [r for r in q1["auroc_by_lead"] if r["lead_h"] in (0, 6, 12)]
    leads = sorted({r["lead_h"] for r in rows})
    rng = np.random.default_rng(0)
    for i, L in enumerate(leads):
        v = [r["auroc"] for r in rows if r["lead_h"] == L]
        a.scatter(i + rng.uniform(-0.12, 0.12, len(v)), v, s=22, color=BLUE, alpha=0.75)
    a.axhline(0.5, color=GREY, ls="--", lw=1)
    a.text(len(leads) - 0.55, 0.503, "chance", color=GREY, fontsize=9)
    a.set_xticks(range(len(leads)), [f"{L} h" for L in leads])
    a.set_xlim(-0.5, len(leads) - 0.3)
    a.set_ylim(0.40, 0.70)
    a.set_xlabel("lead time before sepsis onset")
    a.set_ylabel("AUROC (sepsis vs control)")
    a.set_title("A. Passive slowing-down trends, every indicator", loc="left", fontsize=11)

    order = [("clinical", "clinical features only"),
             ("+charting_freq", "+ charting frequency"),
             ("+xcorr_measured_only", "+ HR-MAP correlation, measured hours"),
             ("+charting_freq+xcorr_measured_only", "+ frequency + correlation, measured"),
             ("+xcorr_ffill", "+ HR-MAP correlation, forward-filled"),
             ("+charting_freq+xcorr_ffill", "+ frequency + correlation, forward-filled")]
    vals = [abl[k]["auprc"] for k, _ in order]
    cols = [GREY, GREY, BLUE, BLUE, ORANGE, ORANGE]
    y = np.arange(len(order))[::-1]
    b.barh(y, vals, color=cols, height=0.62)
    for yi, v in zip(y, vals):
        b.text(v + 0.003, yi, f"{v:.3f}", va="center", fontsize=9)
    b.set_yticks(y, [lab for _, lab in order], fontsize=9)
    b.set_xlim(0, 0.24)
    b.set_xlabel("AUPRC, hour-level early warning (40,336 stays)")
    b.set_title("B. The big gain comes from charting, not physiology", loc="left", fontsize=11)
    fig.suptitle("PhysioNet/CinC 2019 real ICU data", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "realdata_physionet.png", dpi=150)
    plt.close(fig)


def calibration():
    e5 = load("exp05.json")
    e13 = load("exp13_vot_uncertainty.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.0))

    keys = [("deep_raw_aps", "deep, raw softmax"), ("deep_temperature_lac", "deep, temperature scaled"),
            ("classical_all_features", "classical")]
    x = np.arange(len(keys))
    size = [e5[k]["set_size"] for k, _ in keys]
    disc = [100 * e5[k]["discordant"] for k, _ in keys]
    a.bar(x - 0.18, size, 0.36, color=BLUE, label="mean set size")
    a2 = a.twinx()
    a2.bar(x + 0.18, disc, 0.36, color=RED, label="discordant sets, %")
    a2.spines["top"].set_visible(False)
    for xi, s, d in zip(x, size, disc):
        a.text(xi - 0.18, s + 0.02, f"{s:.2f}", ha="center", fontsize=9)
        a2.text(xi + 0.18, d + 0.3, f"{d:.1f}%", ha="center", fontsize=9, color=RED)
    a.set_xticks(x, [lab for _, lab in keys])
    a.set_ylim(0, 1.8)
    a2.set_ylim(0, 16)
    a.set_ylabel("mean conformal set size")
    a2.set_ylabel("MALS + immunoparalysis in one set, %", color=RED)
    a.set_title("A. Endotype sets at 90% coverage", loc="left", fontsize=11)

    if e13:
        labels, nominal = ["68% interval", "95% interval"], [0.68, 0.95]
        lap = [e13["laplace"]["cov68"], e13["laplace"]["cov95"]]
        bt = [e13["bootstrap"]["cov68"], e13["bootstrap"]["cov95"]]
        x = np.arange(2)
        b.bar(x - 0.18, lap, 0.36, color=GREY, label="Laplace SE")
        b.bar(x + 0.18, bt, 0.36, color=GREEN, label="bootstrap SE")
        for xi, n in zip(x, nominal):
            b.hlines(n, xi - 0.4, xi + 0.4, color="k", ls="--", lw=1)
        for xi, l_, t_ in zip(x, lap, bt):
            b.text(xi - 0.18, l_ + 0.01, f"{l_:.2f}", ha="center", fontsize=9)
            b.text(xi + 0.18, t_ + 0.01, f"{t_:.2f}", ha="center", fontsize=9)
        b.set_xticks(x, labels)
        b.set_ylim(0.4, 1.05)
        b.set_ylabel("actual coverage of true k_rec")
        b.legend(frameon=False, loc="upper left", fontsize=9)
        b.set_title(f"B. VOT fit intervals (n = {e13['laplace']['n']}, dashed = nominal)", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "calibration_v03.png", dpi=150)
    plt.close(fig)


def gallery():
    import seprx_cad as cad
    from build import shaded
    parts = [("optode_holder", "NIRS optode holder"), ("bench_box_base", "bench controller box"),
             ("bench_box_lid", "box lid with STOP button"), ("patch_base", "wearable patch v1"),
             ("cartridge", "ImmunoChip cartridge (ID-1)"), ("reader_dock", "reader dock")]
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.2))
    for ax, (name, label) in zip(axs.ravel(), parts):
        m, _ = cad.PARTS[name]()
        ax.imshow(shaded(m, size=700))
        ax.set_title(label, fontsize=11)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "hardware_gallery.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    realdata()
    calibration()
    gallery()
    print("figures written")
