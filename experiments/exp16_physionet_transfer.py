"""Experiment 16: a better early-warning model on PhysioNet 2019 and a threshold that survives a
move to another hospital.

Changes against exp12:
  * early stopping on a validation split of whole patients. The built-in split is by row, so
    hours of the same patient sit on both sides, the validation loss keeps falling and the model
    runs to max_iter (600 rounds in exp12) and over-fits the training hospital;
  * charting-frequency features (number of real HR / MAP / Resp / SpO2 measurements in the last
    6/12/24 h). They are causal and predictive, just not physiological (see exp12c);
  * cross-fitting: the three out-of-fold models are averaged for the test prediction, so the
    threshold and the model come from the same fits;
  * two ways to carry the alert threshold to the test patients:
      prob   the probability that maximised out-of-fold utility (as in exp12),
      rate   the same alert rate: the threshold is the quantile of the test predictions that
             flags the same share of hours. It needs no test labels, only the predictions;
  * for reference only, the best threshold found with the test labels (not usable in practice).

    python experiments/exp16_physionet_transfer.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.data.sepsis_features import normalized_utility  # noqa: E402

CACHE = ROOT / "benchmarks" / ".cache"
OUT = ROOT / "docs" / "results"


def make_model(seed):
    return HistGradientBoostingClassifier(max_iter=2000, learning_rate=0.05, max_leaf_nodes=31,
                                          min_samples_leaf=200, l2_regularization=1.0, early_stopping=True,
                                          n_iter_no_change=40, random_state=seed)


def fit_grouped(X, y, pid, seed, val_frac=0.1):
    rng = np.random.default_rng(seed)
    up = np.unique(pid)
    val_p = rng.choice(up, size=max(1, int(val_frac * up.size)), replace=False)
    v = np.isin(pid, val_p)
    return make_model(seed).fit(X[~v], y[~v], X_val=X[v], y_val=y[v])


def best_threshold(y, p, pid):
    grid = np.quantile(p, np.linspace(0.80, 0.995, 40))
    u = [normalized_utility(y, p >= g, pid) for g in grid]
    i = int(np.argmax(u))
    return float(grid[i]), float(u[i])


def run(full, cols, rows_tr, rows_te, y, pid, seed=0, folds=3):
    Xtr = full[np.ix_(rows_tr, cols)]
    ytr, ptr = y[rows_tr], pid[rows_tr]
    oof = np.empty(len(ytr))
    models = []
    for a, b in GroupKFold(folds).split(Xtr, ytr, groups=ptr):
        m = fit_grouped(Xtr[a], ytr[a], ptr[a], seed)
        oof[b] = m.predict_proba(Xtr[b])[:, 1]
        models.append(m)
    del Xtr
    Xte = full[np.ix_(rows_te, cols)]
    yte, pte = y[rows_te], pid[rows_te]
    p = np.mean([m.predict_proba(Xte)[:, 1] for m in models], axis=0)
    del Xte
    thr, u_oof = best_threshold(ytr, oof, ptr)
    rate = float(np.mean(oof >= thr))
    thr_rate = float(np.quantile(p, 1.0 - rate))
    _, u_oracle = best_threshold(yte, p, pte)
    return {"auroc": float(roc_auc_score(yte, p)), "auprc": float(average_precision_score(yte, p)),
            "utility_prob": float(normalized_utility(yte, p >= thr, pte)),
            "utility_rate": float(normalized_utility(yte, p >= thr_rate, pte)),
            "utility_oracle": u_oracle, "oof_utility": u_oof, "oof_auroc": float(roc_auc_score(ytr, oof)),
            "alert_rate": rate, "n_iter": [int(m.n_iter_) for m in models]}


def main():
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    e = np.load(CACHE / "physionet2019_extra.npz")
    names = np.array(list(z["names"]))
    y, pid, site = z["y"].astype(np.int8), z["pid"], z["site"]
    full = np.hstack([z["X"], e["F"]]).astype(np.float32)
    del z, e
    n_x = names.size
    is_csd = np.r_[np.array([n.startswith("csd_") for n in names]), np.zeros(full.shape[1] - n_x, bool)]
    is_freq = np.r_[np.zeros(n_x, bool), np.ones(full.shape[1] - n_x, bool)]
    sets = {"clinical": np.flatnonzero(~is_csd & ~is_freq),
            "clinical+CSD+charting": np.arange(full.shape[1])}

    rng = np.random.default_rng(0)                  # same within-split as exp12
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    scenarios = {"within": (np.flatnonzero(~te), np.flatnonzero(te)),
                 "A->B": (np.flatnonzero(site == "A"), np.flatnonzero(site == "B")),
                 "B->A": (np.flatnonzero(site == "B"), np.flatnonzero(site == "A"))}
    out_f = OUT / "exp16_physionet_transfer.json"
    res = json.load(open(out_f)) if out_f.exists() else {}
    for sc, (rtr, rte) in scenarios.items():
        for fs, cols in sets.items():
            key = f"{sc} {fs}"
            if key in res:
                continue
            t0 = time.time()
            res[key] = run(full, cols, rtr, rte, y, pid)
            print(f"{key:30s} {res[key]}  ({time.time() - t0:.0f}s)", flush=True)
            json.dump(res, open(out_f, "w"), indent=1)


if __name__ == "__main__":
    main()
