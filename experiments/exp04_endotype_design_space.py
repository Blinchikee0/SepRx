"""Experiment 4 — ImmunoChip design space: what sensor and incubation time are actually needed?

Grid: aptamer affinity K_d in {1 nM, 100 pM, 10 pM, 1 pM} x incubation {30, 60, 120} min
      x functional mechanophenotyping (zone A re-measured after LPS) off/on.
Metrics on held-out synthetic patients: balanced accuracy, macro-AUROC, conformal coverage,
mean set size, and the DISCORDANT rate (set contains MALS and IMMUNOPARALYSIS).

Run:  python experiments/exp04_endotype_design_space.py
"""
from __future__ import annotations

import itertools
import json
import pathlib
import sys

import numpy as np
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.conformal.classification import class_coverage, coverage, mean_set_size  # noqa: E402
from seprx.endotype.classical import ClassicalEndotyper  # noqa: E402
from seprx.endotype.synth import AssayConfig, sample_cohort, to_matrix  # noqa: E402
from seprx.endotype.tnf import EABSensor  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


SUBSETS = {
    "ferritin+TNF": lambda k: k == "log_ferritin" or k.startswith("tnf_"),
    "+cells": lambda k: not k.startswith("delta_"),
    "+cells+mechanoLPS": lambda k: True,
}


def evaluate(cfg, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    X, y, keys = to_matrix(sample_cohort(n, rng, cfg))
    a, b = int(0.5 * n), int(0.75 * n)
    out = {}
    for name, sel in SUBSETS.items():
        idx = [i for i, k in enumerate(keys) if sel(k)]
        m = ClassicalEndotyper(alpha=0.1).fit(X[:a, idx], y[:a], X[a:b, idx], y[a:b])
        p = m.predict_proba(X[b:, idx])
        yt = y[b:]
        s = m.cp.predict_set(p)
        out[name] = {"bal_acc": float(balanced_accuracy_score(yt, p.argmax(1))),
                     "auroc": float(roc_auc_score(yt, p, multi_class="ovr")),
                     "coverage": coverage(s, yt), "min_class_cov": float(min(class_coverage(s, yt).values())),
                     "set_size": mean_set_size(s), "discordant": float(np.mean(s[:, 0] & s[:, 1]))}
    return out


def main():
    rows = []
    for kd, inc in itertools.product([1e-9, 1e-10, 1e-11, 1e-12], [30, 60, 120]):
        cfg = AssayConfig(incubation_min=inc, sensor=EABSensor(kd_molar=kd), n_cells=500, functional_mechano=True)
        for name, r in evaluate(cfg).items():
            r.update({"kd_M": kd, "incubation_min": inc, "features": name})
            rows.append(r)
            print(f"Kd={kd:.0e} inc={inc:3d} {name:18s} balAcc={r['bal_acc']:.3f} AUROC={r['auroc']:.3f} "
                  f"cov={r['coverage']:.3f} size={r['set_size']:.2f} discordant={r['discordant']:.3f}")
    json.dump(rows, open(OUT / "results" / "exp04.json", "w"), indent=1)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for feat, ls in (("ferritin+TNF", "-"), ("+cells+mechanoLPS", "--")):
        for inc, c in zip((30, 60, 120), ("#c0392b", "#e67e22", "#2a6fdb")):
            rr = [r for r in rows if r["incubation_min"] == inc and r["features"] == feat]
            kd = [r["kd_M"] for r in rr]
            ax[0].semilogx(kd, [r["auroc"] for r in rr], ls, color=c, marker="o", label=f"{inc} min, {feat}")
            ax[1].semilogx(kd, [r["discordant"] for r in rr], ls, color=c, marker="o")
    for a in ax:
        a.invert_xaxis()
        a.set_xlabel("aptamer K_d (M)  -> better affinity")
        a.grid(alpha=0.3)
    ax[0].set(ylabel="macro AUROC", title="Endotype discrimination vs sensor & incubation")
    ax[1].set(ylabel="DISCORDANT rate (MALS & IP in set)", title="Safety-relevant ambiguity")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "exp04_endotype_design_space.png", dpi=130)


if __name__ == "__main__":
    main()
