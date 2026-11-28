"""Command line:  python -m seprx demo [--seed N] [--hypothesis dynamic|level] [--stable] [--out fig.png]"""
from __future__ import annotations

import argparse
import sys

import numpy as np


def run_demo(seed: int = 3, hypothesis: str = "dynamic", stable: bool = False, out: str | None = None,
             max_h: float = 72.0, quiet: bool = False, priors: str | None = None):
    from .endotype.synth import AssayConfig, sample_patient
    from .physio.patient import VirtualPatient
    from .pipeline.closed_loop import ImmunoChipAnalyzer, SepRxMonitor, doctor_screen_text

    pt = VirtualPatient(mu0=0.0, drift_per_h=0.0 if stable else 0.02, onset_h=6.0, hypothesis=hypothesis, seed=seed)
    shock = pt.shock_time
    if priors:
        from .ews.empirical_bayes import monitor_kwargs
        mon = SepRxMonitor(**monitor_kwargs(priors))
    else:
        mon = SepRxMonitor()
    t_end = min(max_h, shock - 0.5) if np.isfinite(shock) else max_h
    for th in np.arange(0.0, t_end + 1e-9, 1.0):
        st = mon.ingest(float(th), pt.vot_record(float(th)))
        if st.request_probe and th + 0.25 < t_end:          # repeat test before an alarm is raised
            mon.ingest(float(th) + 0.25, pt.vot_record(float(th) + 0.25))
    rep = None
    if mon.alarm_time is not None:
        chip = ImmunoChipAnalyzer().train_synthetic(n=1200, seed=seed)
        sample = sample_patient(np.random.default_rng(seed + 100), AssayConfig(n_cells=800))
        rep = chip.analyze(sample)
    text = doctor_screen_text(mon, rep)
    if not quiet:
        print(text)
        print(f"[simulation truth] fold at {pt.t_fold:.1f} h, observed shock at {shock:.1f} h"
              + (f", alarm lead time {shock - mon.alarm_time:.1f} h" if mon.alarm_time is not None and np.isfinite(shock) else ""))
    if out:
        plot_screen(mon, pt, rep, out)
    return mon, pt, rep


def plot_screen(mon, pt, rep, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8), gridspec_kw={"width_ratios": [1.3, 1.3, 1]})
    H = mon.history
    tv = [s.t_h for s in H if s.valid]
    taus = [1 / s.fit.k_rec for s in H if s.valid]
    ti = [s.t_h for s in H if not s.valid]
    ax[0].plot(tv, taus, "o-", ms=3, color="#2a6fdb", label="valid test")
    if ti:
        ax[0].plot(ti, np.full(len(ti), np.nanmin(taus) if taus else 0), "x", color="#c0392b", label="rejected (QC)")
    if mon.alarm_time is not None:
        ax[0].axvline(mon.alarm_time, color="#e67e22", ls="--", label="alarm -> blood draw")
    if np.isfinite(pt.shock_time):
        ax[0].axvline(pt.shock_time, color="k", ls=":", label="shock (truth)")
    ax[0].set(xlabel="hours", ylabel="tau_rec (s)", title="Recovery time constant (patch)")
    ax[0].legend(fontsize=7)
    th = [s.t_h for s in H if s.p_tip]
    for Hh, c in zip(mon.horizons, ("#c0392b", "#e67e22", "#7f8c8d")):
        ax[1].plot(th, [s.p_tip[Hh] for s in H if s.p_tip], color=c, label=f"P(tip < {Hh:g} h)")
    ax[1].set(xlabel="hours", ylabel="probability", ylim=(0, 1), title="Bayesian sqrt-law forecaster")
    ax[1].legend(fontsize=7)
    if rep is not None:
        names = ["MALS", "Immuno-\nparalysis", "Inter-\nmediate"]
        cols = ["#2a6fdb" if n.replace("\n", "").replace("-", "").upper().startswith(s[:4]) else "#bdc3c7"
                for n, s in zip(names, ["MALS", "IMMU", "INTE"])]
        insets = [i for i, n in enumerate(["MALS", "IMMUNOPARALYSIS", "INTERMEDIATE"]) if n in rep.conformal_set]
        cols = ["#2a6fdb" if i in insets else "#bdc3c7" for i in range(3)]
        ax[2].bar(names, rep.probs, color=cols)
        ax[2].set(ylim=(0, 1), title="ImmunoChip endotype (blue = in 90% set)")
    else:
        ax[2].text(0.5, 0.5, "no alarm -> no blood draw", ha="center", va="center")
        ax[2].axis("off")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="seprx")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="closed-loop demo on a virtual patient")
    d.add_argument("--seed", type=int, default=3)
    d.add_argument("--hypothesis", choices=["dynamic", "level"], default="dynamic")
    d.add_argument("--stable", action="store_true", help="non-progressing patient (false-alarm check)")
    d.add_argument("--out", default=None)
    d.add_argument("--priors", default=None,
                   help="empirical-Bayes priors JSON (docs/results/eb_prior.json, written by experiment 21)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if a.cmd == "demo":
        run_demo(a.seed, a.hypothesis, a.stable, a.out, priors=a.priors)
    return 0


if __name__ == "__main__":
    sys.exit(main())
