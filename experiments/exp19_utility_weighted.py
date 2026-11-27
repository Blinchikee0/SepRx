"""Experiment 19: train the PhysioNet model on what the utility actually rewards.

The Challenge label is 1 from 6 h before onset to the end of the stay, but the utility only counts hours up to
3 h after onset and starts rewarding alerts 12 h before it. Training on the plain label spends most of the
positive weight on late, easy hours that do not change the score. Here every training hour gets

    target 1, weight U(alert) - U(no alert)   if that difference is positive (useful to alert),
    target 0, weight U(no alert) - U(alert)   otherwise,

with U from the official utility, and hours after onset + 3 h get weight 0. This is plain cost-sensitive
learning; the labels of the test patients are only used for scoring.

Selection on out-of-fold utility of the within-hospital training patients, then one final evaluation.

    python experiments/exp19_utility_weighted.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp16_physionet_transfer import best_threshold  # noqa: E402
from seprx.data.sepsis_features import normalized_utility  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

CACHE = ROOT / "benchmarks" / ".cache"
OUT = ROOT / "docs" / "results"


def utility_targets(y, pid, dt_early=-12, dt_optimal=-6, dt_late=3.0, u_fp=-0.05, max_u_tp=1.0, min_u_fn=-2.0):
    """Per-hour target and weight from the official utility (same conventions as normalized_utility)."""
    y = np.asarray(y, bool)
    start = np.r_[True, pid[1:] != pid[:-1]]
    sid = np.cumsum(start) - 1
    first = np.flatnonzero(start)
    t = np.arange(y.size) - first[sid]
    has = np.zeros(first.size, bool)
    np.logical_or.at(has, sid, y)
    first_lab = np.full(first.size, np.inf)
    np.minimum.at(first_lab, sid[y], t[y].astype(float))
    t_s = np.where(has, first_lab - dt_optimal, np.inf)[sid]
    septic = has[sid]
    m1, b1 = max_u_tp / (dt_optimal - dt_early), -max_u_tp / (dt_optimal - dt_early) * dt_early
    m2 = -max_u_tp / (dt_late - dt_optimal)
    b2 = -m2 * dt_late
    m3 = min_u_fn / (dt_late - dt_optimal)
    b3 = -m3 * dt_optimal
    dt = np.where(septic, t - np.where(septic, t_s, 0), 0.0)
    early = dt <= dt_optimal
    u_alert = np.where(septic, np.where(early, np.maximum(m1 * dt + b1, u_fp), m2 * dt + b2), u_fp)
    u_quiet = np.where(septic, np.where(early, 0.0, m3 * dt + b3), 0.0)
    gain = u_alert - u_quiet
    counted = ~septic | (t <= t_s + dt_late)
    return (gain > 0).astype(np.int8), np.where(counted, np.abs(gain), 0.0)


def make_model(seed, lr=0.05):
    return HistGradientBoostingClassifier(max_iter=3000, learning_rate=lr, max_leaf_nodes=31, min_samples_leaf=200,
                                          l2_regularization=1.0, early_stopping=True, n_iter_no_change=40,
                                          random_state=seed)


def fit_grouped(X, y, w, pid, seed, val_frac=0.1):
    rng = np.random.default_rng(seed)
    up = np.unique(pid)
    v = np.isin(pid, rng.choice(up, size=max(1, int(val_frac * up.size)), replace=False))
    keep, keep_v = ~v & (w > 0), v & (w > 0)
    return make_model(seed).fit(X[keep], y[keep], sample_weight=w[keep], X_val=X[keep_v], y_val=y[keep_v],
                                sample_weight_val=w[keep_v])


def crossfit(X, ylab, pid, mode, seeds=(0,), folds=3):
    if mode == "label":
        yt, w = ylab.astype(np.int8), np.ones(len(ylab))
    else:
        yt, w = utility_targets(ylab, pid)
        if mode == "utility_sqrt":
            w = np.sqrt(w)
    oof = np.zeros(len(ylab))
    models = []
    for seed in seeds:
        for a, b in GroupKFold(folds).split(X, ylab, groups=pid):
            m = fit_grouped(X[a], yt[a], w[a], pid[a], seed)
            oof[b] += m.predict_proba(X[b])[:, 1] / len(seeds)
            models.append(m)
    return oof, models


def main():
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    F = np.load(CACHE / "physionet2019_extra.npz")["F"]
    X = np.hstack([z["X"], F]).astype(np.float32)
    y, pid, site = z["y"].astype(np.int8), z["pid"], z["site"]
    del z, F
    rng = np.random.default_rng(0)
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    rtr, rte = np.flatnonzero(~te), np.flatnonzero(te)

    out_f = OUT / "exp19_utility_weighted.json"
    res = json.load(open(out_f)) if out_f.exists() else {"selection_oof_utility": {}, "final": {}}
    for mode in ("label", "utility", "utility_sqrt"):
        if mode in res["selection_oof_utility"]:
            continue
        t0 = time.time()
        oof, _ = crossfit(X[rtr], y[rtr], pid[rtr], mode)
        _, u = best_threshold(y[rtr], oof, pid[rtr])
        res["selection_oof_utility"][mode] = u
        print(f"select {mode:13s} OOF utility {u:.4f}  ({time.time() - t0:.0f}s)", flush=True)
        json.dump(res, open(out_f, "w"), indent=1)
    best = max(res["selection_oof_utility"], key=res["selection_oof_utility"].get)
    res["chosen"] = best
    seeds = (0, 1, 2)
    res["seeds"] = list(seeds)
    scen = {"within": (rtr, rte), "A->B": (np.flatnonzero(site == "A"), np.flatnonzero(site == "B")),
            "B->A": (np.flatnonzero(site == "B"), np.flatnonzero(site == "A"))}
    for sc, (a, b) in scen.items():
        if sc in res["final"]:
            continue
        t0 = time.time()
        oof, models = crossfit(X[a], y[a], pid[a], best, seeds=seeds)
        Xb = X[b]
        p = np.mean([m.predict_proba(Xb)[:, 1] for m in models], axis=0)
        thr, u_oof = best_threshold(y[a], oof, pid[a])
        _, u_or = best_threshold(y[b], p, pid[b])
        res["final"][sc] = {"auroc": float(roc_auc_score(y[b], p)), "auprc": float(average_precision_score(y[b], p)),
                            "utility": float(normalized_utility(y[b], p >= thr, pid[b])), "utility_oracle": u_or,
                            "oof_utility": u_oof, "n_models": len(models)}
        print(f"final {best} {sc:7s} {res['final'][sc]}  ({time.time() - t0:.0f}s)", flush=True)
        json.dump(res, open(out_f, "w"), indent=1)


if __name__ == "__main__":
    main()
