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
    e25 = load("exp25_passive_matched.json")
    abl = load("exp12c_xcorr_confound.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.3), gridspec_kw={"width_ratios": [1, 1.35]})

    vit = {"HR": "heart rate", "MAP": "blood pressure (MAP)", "Resp": "breathing rate", "O2Sat": "SpO2"}
    rows = [(f"{lab}, {kl}", e25["trend"]["6"][f"{v}_{k}"], BLUE)
            for v, lab in vit.items() for k, kl in (("var", "variance"), ("ar1", "autocorrelation"))]
    rows.append(("heart rate, mean level", e25["level"]["6"]["HR_level"], ORANGE))
    yy = np.arange(len(rows))[::-1]
    a.axvspan(0.45, 0.55, color=GREY, alpha=0.15, lw=0)
    a.axvline(0.5, color=GREY, ls="--", lw=1)
    for yi, (_, r, col) in zip(yy, rows):
        a.plot(r["ci90"], [yi, yi], color=col, lw=2)
        a.plot(r["auroc"], yi, "o", color=col, ms=6)
    a.set_yticks(yy, [lab for lab, _, _ in rows], fontsize=9)
    a.set_xlim(0.40, 0.65)
    a.set_xlabel(f"matched AUROC, 90% interval ({e25['n_cases']} cases, 20 controls each)")
    a.set_title("A. Trends 6 h before sepsis onset", loc="left", fontsize=11)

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
    b.set_title("B. The gain comes from charting habits", loc="left", fontsize=11)
    fig.suptitle("PhysioNet/CinC 2019 real ICU data", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "realdata_physionet.png", dpi=150)
    plt.close(fig)


def models():
    old = load("exp12_physionet2019.json")
    new = load("exp16_physionet_transfer.json")
    if not (old and new):
        return
    sc = [("within", "within\n(70/30 by patient)", "Q2_within"), ("A->B", "hospital A\nto B", "Q3_cross_site"),
          ("B->A", "hospital B\nto A", "Q3_cross_site")]

    def old_u(s, key, fs):
        return old[key][fs if s == "within" else f"{s} {fs}"]["utility"]

    bars = [("v0.3, clinical", [old_u(s, k, "clinical") for s, _, k in sc], "#b8c2cc"),
            ("v0.4, clinical", [new[f"{s} clinical"]["utility_prob"] for s, _, _ in sc], BLUE),
            ("v0.3, + CSD", [old_u(s, k, "clinical+CSD") for s, _, k in sc], "#e8c3a3"),
            ("v0.4, + CSD + charting", [new[f"{s} clinical+CSD+charting"]["utility_prob"] for s, _, _ in sc], ORANGE)]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = np.arange(len(sc))
    w = 0.2
    for j, (lab, vals, col) in enumerate(bars):
        xs = x + (j - 1.5) * w
        ax.bar(xs, vals, w * 0.92, color=col, label=lab)
        for xi, v in zip(xs, vals):
            ax.text(xi, v + 0.006, f"{v:.2f}", ha="center", fontsize=8.5)
    ax.set_xticks(x, [lab for _, lab, _ in sc])
    ax.set_ylabel("normalised Challenge utility (test)")
    ax.set_ylim(0, 0.55)
    ax.legend(frameon=False, ncol=4, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 1.13))
    fig.tight_layout()
    fig.savefig(FIG / "physionet_models.png", dpi=150)
    plt.close(fig)


def calibration():
    e5 = load("exp05.json")
    e13 = load("exp13_vot_uncertainty.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.0))

    three = load("exp05_three_seeds.json")
    keys = [("deep_raw_aps", "deep,\nraw softmax"), ("deep_temperature_lac", "deep,\ntemperature"),
            ("wide_deep_temperature_lac", "wide and deep,\ntemperature"), ("classical_no_cells", "classical\nferritin + TNF")]
    x = np.arange(len(keys))
    if three:
        size = [three[k]["set_size"][0] for k, _ in keys]
        disc = [100 * three[k]["discordant"][0] for k, _ in keys]
        acc = [three[k]["bal_acc"] for k, _ in keys]
    else:
        size = [e5[k]["set_size"] for k, _ in keys]
        disc = [100 * e5[k]["discordant"] for k, _ in keys]
        acc = None
    a.bar(x - 0.18, size, 0.36, color=BLUE, label="mean set size")
    a2 = a.twinx()
    a2.bar(x + 0.18, disc, 0.36, color=RED, label="discordant sets, %")
    a2.spines["top"].set_visible(False)
    for i, (xi, s, d) in enumerate(zip(x, size, disc)):
        a.text(xi - 0.18, s + 0.02, f"{s:.2f}", ha="center", fontsize=9)
        a2.text(xi + 0.18, d + 0.3, f"{d:.1f}%", ha="center", fontsize=9, color=RED)
        if acc:
            a.text(xi, 1.72, f"accuracy {acc[i][0]:.2f}\n± {acc[i][1]:.2f}", ha="center", fontsize=8)
    a.set_xticks(x, [lab for _, lab in keys], fontsize=8.5)
    a.set_ylim(0, 1.95)
    a2.set_ylim(0, 22)
    a.set_ylabel("mean conformal set size")
    a2.set_ylabel("MALS + immunoparalysis in one set, %", color=RED)
    a.set_title("A. Endotype sets at 90% coverage (3 seeds)", loc="left", fontsize=11)

    if e13:
        arms = [(e13["A_single_record"]["laplace"], "population prior,\nsingle test", GREY),
                (e13["B_personal_prior"]["population_prior"], "population prior,\nlater tests", "#b8c2cc"),
                (e13["B_personal_prior"]["personal_prior"], "personal prior\n(own first 10 tests)", GREEN)]
        x = np.arange(len(arms))
        for j, (s, _lab, col) in enumerate(arms):
            b.bar(j, s["cov95"], 0.6, color=col)
            b.text(j, s["cov95"] + 0.01, f"{s['cov95']:.2f}\nerror {100 * s['rmse_logk']:.1f}%", ha="center",
                   fontsize=9, va="bottom")
        b.axhline(0.95, color="k", ls="--", lw=1)
        b.text(-0.42, 0.955, "nominal 95%", fontsize=9, va="bottom", ha="left")
        b.set_xticks(x, [lab for _, lab, _ in arms], fontsize=9)
        b.set_ylim(0.5, 1.12)
        b.set_ylabel("coverage of true k_rec by the 95% interval")
        b.set_title("B. Recovery-rate fit: interval coverage and error", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "calibration_v03.png", dpi=150)
    plt.close(fig)


def forecaster():
    """Time-to-shock forecast of the v0.5 and current monitors in real time (exp. 24, else 21), k_rec error by test."""
    import pickle
    e21 = load("exp21_realtime_pipeline.json")
    c24 = ROOT / "benchmarks" / ".cache" / "exp24_rows.pkl"
    c21 = ROOT / "benchmarks" / ".cache" / "exp21_test_rows.pkl"
    if c24.exists():
        data, key = pickle.load(open(c24, "rb"))["test_seed21"], "v0.6.1"
    elif c21.exists():
        data, key = pickle.load(open(c21, "rb")), "v0.6"
    else:
        return
    if not e21:
        return
    curves = {"v0.5": [], "v0.6": []}
    for septic, shock, rows in data:
        if not septic:
            continue
        for tag in curves:
            for th, _, _, med, *_ in rows["v0.5" if tag == "v0.5" else key]:
                if np.isfinite(med) and th >= 8 and shock - th <= 24:
                    curves[tag].append((shock - th, med))
    curves = {k: np.array(v) for k, v in curves.items()}
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.3))
    edges = np.arange(0, 25, 3)
    for tag, col in (("v0.5", GREY), ("v0.6", BLUE)):
        c = curves[tag]
        mids, med, lo, hi = [], [], [], []
        for l, h in zip(edges[:-1], edges[1:]):
            m = (c[:, 0] > l) & (c[:, 0] <= h)
            if m.sum() >= 5:
                mids.append(0.5 * (l + h))
                med.append(np.median(c[m, 1]))
                lo.append(np.percentile(c[m, 1], 25))
                hi.append(np.percentile(c[m, 1], 75))
        err = np.median(np.abs(c[:, 1] - c[:, 0]))
        a.plot(mids, med, "o-", color=col, label=f"{tag if tag == 'v0.5' else key} priors (median error {err:.1f} h)")
        a.fill_between(mids, lo, hi, color=col, alpha=0.2, lw=0)
    a.plot([0, 24], [0, 24], color="k", lw=1, ls="--")
    a.text(17.5, 19.5, "perfect", fontsize=9, rotation=31)
    a.set_xlabel("true time to shock (h)")
    a.set_ylabel("forecast median time to shock (h)")
    a.set_xlim(0, 24)
    a.set_ylim(0, 40)
    a.legend(frameon=False, fontsize=9, loc="upper left")
    a.set_title("A. Time-to-shock forecast, 30 septic test patients", loc="left", fontsize=11)

    names = [("v0.6_population_prior", "population prior only", GREY),
             ("v0.6_schedule_10", "personal prior after 10 tests (v0.5)", ORANGE),
             ("v0.6", "personal prior at 3, 6 and 10 tests (v0.6)", BLUE)]
    for key, lab, col in names:
        r = e21["krec_rmse_by_test"].get(key, {}).get("rmse")
        if r:
            x = np.arange(1, len(r) + 1)
            b.plot(x, 100 * np.array([v if v is not None else np.nan for v in r]), "o-", ms=3.5, color=col, label=lab)
    b.set_xlabel("test number (hourly)")
    b.set_ylabel("RMSE of k_rec shown in real time, %")
    b.set_ylim(0, None)
    b.legend(frameon=False, fontsize=9)
    b.set_title("B. Recovery-rate error as the patient's own tests come in", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "forecaster_v06.png", dpi=150)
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
    models()
    calibration()
    forecaster()
    gallery()
    print("figures written")
