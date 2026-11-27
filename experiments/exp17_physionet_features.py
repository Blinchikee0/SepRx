"""Experiment 17: clinical feature engineering and model tuning for the PhysioNet 2019 early warning model.

New causal per-stay features on top of exp16: shock index, pulse pressure, BUN/creatinine, worst value so
far (running max or min since admission), deviation from the stay's own running mean, change of each lab
since its first value, and SIRS, qSOFA-like and partial SOFA counts.

Model selection uses only out-of-fold utility on the training patients of the within-hospital split.
The chosen configuration is then scored once on the held-out patients and on the two cross-hospital
transfers.

    python experiments/exp17_physionet_features.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd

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

CONFIGS = {
    "v04": dict(features="base", lr=0.05, leaves=31, min_leaf=200, l2=1.0, pos_weight=1.0),
    "eng": dict(features="eng", lr=0.05, leaves=31, min_leaf=200, l2=1.0, pos_weight=1.0),
    "eng_deeper": dict(features="eng", lr=0.03, leaves=63, min_leaf=100, l2=1.0, pos_weight=1.0),
    "eng_weighted": dict(features="eng", lr=0.05, leaves=31, min_leaf=200, l2=1.0, pos_weight=3.0),
}


def engineered(X, names, pid):
    col = {n: X[:, i].astype(np.float64) for i, n in enumerate(names)}
    codes = pd.factorize(pid)[0]
    out, out_names = [], []

    def add(a, n):
        out.append(np.asarray(a, np.float32))
        out_names.append(n)

    with np.errstate(divide="ignore", invalid="ignore"):
        add(col["HR"] / col["SBP"], "eng_shock_index")
        add(col["HR"] / col["MAP"], "eng_shock_index_map")
        add(col["SBP"] - col["DBP"], "eng_pulse_pressure")
        add(col["BUN"] / col["Creatinine"], "eng_bun_creat")
    df = pd.DataFrame({k: col[k] for k in ("HR", "Resp", "Temp", "MAP", "SBP", "O2Sat", "Lactate", "WBC", "BUN",
                                           "Creatinine", "Bilirubin_total", "Platelets", "HCO3", "pH")})
    g = df.groupby(codes, sort=False)
    for v in ("HR", "Resp", "Temp", "Lactate", "WBC", "BUN", "Creatinine", "Bilirubin_total"):
        add(g[v].cummax().to_numpy(), f"eng_{v}_max_so_far")
    for v in ("MAP", "SBP", "O2Sat", "Temp", "Platelets", "HCO3", "pH"):
        add(g[v].cummin().to_numpy(), f"eng_{v}_min_so_far")
    for v in ("HR", "Resp", "Temp", "MAP", "O2Sat"):
        s = df[v]
        num = s.fillna(0.0).groupby(codes, sort=False).cumsum()
        den = s.notna().astype(float).groupby(codes, sort=False).cumsum()
        add((s - num / den.replace(0, np.nan)).to_numpy(), f"eng_{v}_dev_from_own_mean")
    for v in ("Lactate", "WBC", "Creatinine", "Platelets", "Bilirubin_total", "BUN"):
        first = df[v].groupby(codes, sort=False).transform(lambda s: s.bfill().iloc[0] if s.notna().any() else np.nan)
        seen = df[v].notna().astype(int).groupby(codes, sort=False).cumsum() > 0
        add(np.where(seen, df[v] - first, np.nan), f"eng_{v}_change_since_first")
    with np.errstate(invalid="ignore"):
        sirs = ((col["HR"] > 90).astype(float) + ((col["Temp"] > 38) | (col["Temp"] < 36)).astype(float)
                + (col["Resp"] > 20).astype(float) + ((col["WBC"] > 12) | (col["WBC"] < 4)).astype(float))
        qsofa = (col["Resp"] >= 22).astype(float) + (col["SBP"] <= 100).astype(float)
        sofa = ((col["Platelets"] < 150).astype(float) + (col["Bilirubin_total"] > 1.2).astype(float)
                + (col["Creatinine"] > 1.2).astype(float) + (col["MAP"] < 70).astype(float)
                + (col["Lactate"] > 2).astype(float))
    add(sirs, "eng_sirs")
    add(qsofa, "eng_qsofa_like")
    add(sofa, "eng_sofa_partial")
    s = pd.Series(sofa)
    add((s - s.groupby(codes, sort=False).cummin()).to_numpy(), "eng_sofa_rise_from_best")
    return np.column_stack(out), out_names


def make_model(cfg, seed):
    return HistGradientBoostingClassifier(max_iter=3000, learning_rate=cfg["lr"], max_leaf_nodes=cfg["leaves"],
                                          min_samples_leaf=cfg["min_leaf"], l2_regularization=cfg["l2"],
                                          early_stopping=True, n_iter_no_change=40, random_state=seed)


def fit_grouped(X, y, pid, cfg, seed, val_frac=0.1):
    rng = np.random.default_rng(seed)
    up = np.unique(pid)
    v = np.isin(pid, rng.choice(up, size=max(1, int(val_frac * up.size)), replace=False))
    w = np.where(y[~v] == 1, cfg["pos_weight"], 1.0)
    wv = np.where(y[v] == 1, cfg["pos_weight"], 1.0)
    return make_model(cfg, seed).fit(X[~v], y[~v], sample_weight=w, X_val=X[v], y_val=y[v], sample_weight_val=wv)


def crossfit(X, y, pid, cfg, seed=0, folds=3):
    oof = np.empty(len(y))
    models = []
    for a, b in GroupKFold(folds).split(X, y, groups=pid):
        m = fit_grouped(X[a], y[a], pid[a], cfg, seed)
        oof[b] = m.predict_proba(X[b])[:, 1]
        models.append(m)
    return oof, models


def score(models, Xte, yte, pte, oof, ytr, ptr):
    p = np.mean([m.predict_proba(Xte)[:, 1] for m in models], axis=0)
    thr, u_oof = best_threshold(ytr, oof, ptr)
    _, u_or = best_threshold(yte, p, pte)
    return {"auroc": float(roc_auc_score(yte, p)), "auprc": float(average_precision_score(yte, p)),
            "utility": float(normalized_utility(yte, p >= thr, pte)), "utility_oracle": u_or, "oof_utility": u_oof,
            "n_iter": [int(m.n_iter_) for m in models]}


def main():
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    names = list(z["names"])
    y, pid, site = z["y"].astype(np.int8), z["pid"], z["site"]
    ef = CACHE / "physionet2019_eng.npz"
    if ef.exists():
        e = np.load(ef, allow_pickle=True)
        E, enames = e["E"], list(e["names"])
    else:
        t0 = time.time()
        E, enames = engineered(z["X"], names, pid)
        np.savez_compressed(ef, E=E, names=np.array(enames, dtype=object))
        print(f"engineered {E.shape} in {time.time() - t0:.0f}s", flush=True)
    F = np.load(CACHE / "physionet2019_extra.npz")["F"]
    base = np.hstack([z["X"], F]).astype(np.float32)
    del z, F
    feats = {"base": lambda rows: base[rows], "eng": lambda rows: np.hstack([base[rows], E[rows]])}

    rng = np.random.default_rng(0)
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    rtr, rte = np.flatnonzero(~te), np.flatnonzero(te)

    out_f = OUT / "exp17_physionet_features.json"
    res = json.load(open(out_f)) if out_f.exists() else {"selection_oof_utility": {}, "final": {}}
    for name, cfg in CONFIGS.items():
        if name in res["selection_oof_utility"]:
            continue
        t0 = time.time()
        Xtr = feats[cfg["features"]](rtr)
        oof, _ = crossfit(Xtr, y[rtr], pid[rtr], cfg)
        _, u = best_threshold(y[rtr], oof, pid[rtr])
        res["selection_oof_utility"][name] = {"oof_utility": u, "oof_auroc": float(roc_auc_score(y[rtr], oof))}
        del Xtr
        print(f"select {name:14s} OOF utility {u:.4f}  ({time.time() - t0:.0f}s)", flush=True)
        json.dump(res, open(out_f, "w"), indent=1)

    best = max(res["selection_oof_utility"], key=lambda k: res["selection_oof_utility"][k]["oof_utility"])
    res["chosen"] = best
    cfg = CONFIGS[best]
    scen = {"within": (rtr, rte), "A->B": (np.flatnonzero(site == "A"), np.flatnonzero(site == "B")),
            "B->A": (np.flatnonzero(site == "B"), np.flatnonzero(site == "A"))}
    for sc, (a, b) in scen.items():
        if sc in res["final"]:
            continue
        t0 = time.time()
        Xa = feats[cfg["features"]](a)
        oof, models = crossfit(Xa, y[a], pid[a], cfg)
        del Xa
        Xb = feats[cfg["features"]](b)
        res["final"][sc] = score(models, Xb, y[b], pid[b], oof, y[a], pid[a])
        del Xb
        print(f"final {best} {sc:7s} {res['final'][sc]}  ({time.time() - t0:.0f}s)", flush=True)
        json.dump(res, open(out_f, "w"), indent=1)


if __name__ == "__main__":
    main()
