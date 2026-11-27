"""Experiment 12b — is the CSD gain on real data significant, and which CSD features carry it?

Reuses the cached feature table of experiment 12 and the SAME within-site patient split.
  * patient-level bootstrap (300x) of the test-set difference clinical+CSD minus clinical:
    AUROC, AUPRC and normalised utility (thresholds fixed from training predictions)
  * ablation: clinical + ONE CSD sub-group at a time
  * permutation importance: AUPRC drop when ALL CSD columns are jointly permuted across test rows

Run:  python experiments/exp12b_csd_significance.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.data.sepsis_features import normalized_utility  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"


def model(seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=200,
                                          l2_regularization=1.0, early_stopping=True, validation_fraction=0.1,
                                          random_state=seed)


def threshold(p, y, pid):
    grid = np.quantile(p, np.linspace(0.80, 0.995, 40))
    return float(grid[int(np.argmax([normalized_utility(y, p >= g, pid) for g in grid]))])


def main(n_boot=300):
    from sklearn.metrics import average_precision_score, roc_auc_score
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    X, y, pid, names = z["X"], z["y"], z["pid"], np.array(list(z["names"]))
    rng = np.random.default_rng(0)                      # identical split to experiment 12
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    is_csd = np.array([n.startswith("csd_") for n in names])
    groups = {
        "variance": is_csd & np.array(["_var" in n for n in names]) & ~np.array([n.endswith("_d12") for n in names]),
        "ar1": is_csd & np.array(["_ar1" in n for n in names]) & ~np.array([n.endswith("_d12") for n in names]),
        "ar1_robust": is_csd & np.array(["_rob" in n for n in names]) & ~np.array([n.endswith("_d12") for n in names]),
        "hr_map_xcorr": is_csd & np.array(["xcorr" in n for n in names]),
        "12h_changes": is_csd & np.array([n.endswith("_d12") for n in names]),
    }
    res = {"n_test_patients": len(test_p)}

    def fit_pred(cols):
        m = model().fit(X[~te][:, cols], y[~te])
        ptr = m.predict_proba(X[~te][:, cols])[:, 1]
        return m, m.predict_proba(X[te][:, cols])[:, 1], threshold(ptr, y[~te], pid[~te])

    t0 = time.time()
    m_c, p_c, thr_c = fit_pred(~is_csd)
    m_f, p_f, thr_f = fit_pred(np.ones_like(is_csd))
    print(f"base models {time.time() - t0:.0f}s", flush=True)
    yt, pt = y[te], pid[te]

    # patient-level bootstrap of the differences
    tp = np.unique(pt)
    idx_of = {p: np.flatnonzero(pt == p) for p in tp}
    d = {"auroc": [], "auprc": [], "utility": []}
    for b in range(n_boot):
        pick = rng.choice(tp, size=tp.size, replace=True)
        ii = np.concatenate([idx_of[p] for p in pick])
        # bootstrap ids must stay unique per draw for the utility (stays are contiguous blocks)
        bid = np.concatenate([np.full(idx_of[p].size, k) for k, p in enumerate(pick)])
        yy = yt[ii]
        if yy.sum() == 0:
            continue
        d["auroc"].append(roc_auc_score(yy, p_f[ii]) - roc_auc_score(yy, p_c[ii]))
        d["auprc"].append(average_precision_score(yy, p_f[ii]) - average_precision_score(yy, p_c[ii]))
        d["utility"].append(normalized_utility(yy, p_f[ii] >= thr_f, bid) - normalized_utility(yy, p_c[ii] >= thr_c, bid))
        if (b + 1) % 50 == 0:
            print(f"bootstrap {b + 1}/{n_boot}", flush=True)
    res["bootstrap_diff_full_minus_clinical"] = {
        k: {"mean": float(np.mean(v)), "ci95": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
            "p_le_0": float(np.mean(np.array(v) <= 0))} for k, v in d.items()}
    print(json.dumps(res["bootstrap_diff_full_minus_clinical"], indent=1), flush=True)

    # permutation importance of the whole CSD block in the full model
    Xp = X[te].copy()
    perm = rng.permutation(Xp.shape[0])
    Xp[:, is_csd] = Xp[perm][:, is_csd]
    p_perm = m_f.predict_proba(Xp)[:, 1]
    res["permutation_csd_block"] = {"auprc_full": float(average_precision_score(yt, p_f)),
                                    "auprc_csd_permuted": float(average_precision_score(yt, p_perm)),
                                    "auroc_full": float(roc_auc_score(yt, p_f)),
                                    "auroc_csd_permuted": float(roc_auc_score(yt, p_perm))}
    print(res["permutation_csd_block"], flush=True)

    # ablation: clinical + one CSD sub-group
    res["ablation_clinical_plus"] = {}
    base_auprc = float(average_precision_score(yt, p_c))
    for g, mask in groups.items():
        t0 = time.time()
        _, p_g, thr_g = fit_pred(~is_csd | mask)
        r = {"n_features": int(mask.sum()), "auroc": float(roc_auc_score(yt, p_g)),
             "auprc": float(average_precision_score(yt, p_g)), "delta_auprc": float(average_precision_score(yt, p_g)) - base_auprc,
             "utility": float(normalized_utility(yt, p_g >= thr_g, pt))}
        res["ablation_clinical_plus"][g] = r
        print(g, r, f"{time.time() - t0:.0f}s", flush=True)
    json.dump(res, open(OUT / "exp12b_csd_significance.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
