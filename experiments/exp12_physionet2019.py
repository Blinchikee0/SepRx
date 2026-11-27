"""Experiment 12: REAL ICU data (PhysioNet/CinC 2019, 40,336 stays, 2 hospitals).

Questions
  Q1 (roadmap Step 1): do passive critical-slowing indicators of the vitals change before sepsis onset?
      Kendall-tau trends of rolling indicators over 24 h before (onset - lead) vs. matched controls.
  Q2: does CSD information add predictive value to a strong early-warning model?
      HistGradientBoosting on causal hourly features: clinical only vs clinical + CSD vs CSD-only.
  Q3 (portability claim of the concept): train on hospital A, test on hospital B (and B -> A).
Metrics: AUROC, AUPRC (hour level, label = Challenge SepsisLabel), official normalised utility
(threshold chosen on the TRAINING patients, then applied to test patients).

Prerequisite (open data, CC BY 4.0):
    python -m seprx.data.physionet2019 download --dest data/physionet2019
    python -m seprx.data.physionet2019 build    --dest data/physionet2019
Run:  python experiments/exp12_physionet2019.py
Cite: Reyna MA et al., Crit Care Med 48(2):210-217 (2020); PhysioNet doi:10.13026/v64v-d857.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.data.physionet2019 import load, onsets  # noqa: E402
from seprx.data.sepsis_features import build_feature_table, normalized_utility  # noqa: E402

DATA = ROOT / "data" / "physionet2019"
OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"


def features(df):
    f = CACHE / "physionet2019_features.npz"
    if f.exists():
        z = np.load(f, allow_pickle=True)
        return z["X"], z["y"], z["pid"], z["site"], z["hour"], list(z["names"])
    t0 = time.time()
    X, y, pid, site, hour, names = build_feature_table(df)
    print(f"features {X.shape} in {time.time() - t0:.0f}s", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, X=X, y=y, pid=pid, site=site, hour=hour, names=np.array(names, dtype=object))
    return X, y, pid, site, hour, names


# Q1: passive CSD trends
def q1_passive(df, rng):
    from seprx.data.mimic import evaluate, run_study
    on = onsets(df)
    los = df.groupby("pid")["hour"].max()
    keep_sep = on[(on >= 36) & (on <= los.reindex(on.index) + 6)].index
    ctrl = los[(~los.index.isin(on.index)) & (los >= 36)].index
    ctrl = rng.choice(np.array(ctrl), size=min(len(ctrl), 4 * len(keep_sep)), replace=False)
    sel = set(keep_sep) | set(ctrl)
    vit = {}
    ren = {"HR": "hr", "MAP": "map", "Resp": "rr", "O2Sat": "spo2"}
    for pid, g in df[df.pid.isin(sel)].groupby("pid"):
        w = g.set_index("hour")[list(ren)].rename(columns=ren)
        vit[pid] = w
    onset = on.loc[keep_sep].astype(float)
    study = run_study(vit, onset, leads=(0, 6, 12, 24), trend_h=24, window_h=12, rng=rng)
    res = evaluate(study)
    return {"n_sepsis": int(len(keep_sep)), "n_controls": int(len(ctrl)), "auroc_by_lead": res.to_dict("records")}


# Q2/Q3: early-warning models
def make_model(seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=600, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=200,
                                          l2_regularization=1.0, early_stopping=True, validation_fraction=0.1,
                                          n_iter_no_change=25, random_state=seed)


def fit_eval(Xtr, ytr, ptr, Xte, yte, pte, seed=0, folds=3):
    from sklearn.metrics import average_precision_score, roc_auc_score
    from sklearn.model_selection import GroupKFold
    m = make_model(seed).fit(Xtr, ytr)
    pte_ = m.predict_proba(Xte)[:, 1]
    # threshold from out-of-fold predictions; in-sample ones gave train utility 0.72 vs 0.38 on test
    oof = np.empty(len(ytr))
    for a, b in GroupKFold(folds).split(Xtr, ytr, groups=ptr):
        oof[b] = make_model(seed).fit(Xtr[a], ytr[a]).predict_proba(Xtr[b])[:, 1]
    grid = np.quantile(oof, np.linspace(0.80, 0.995, 40))
    utr = [normalized_utility(ytr, oof >= g, ptr) for g in grid]
    thr = float(grid[int(np.argmax(utr))])
    return {"auroc": float(roc_auc_score(yte, pte_)), "auprc": float(average_precision_score(yte, pte_)),
            "utility": float(normalized_utility(yte, pte_ >= thr, pte)), "threshold": thr,
            "oof_utility": float(max(utr)), "oof_auroc": float(roc_auc_score(ytr, oof)), "n_iter": int(m.n_iter_)}


def main():
    rng = np.random.default_rng(0)
    df = load(str(DATA / "physionet2019.parquet"))
    print(f"{df.pid.nunique()} stays, {len(df)} hours, sepsis stays: {df.groupby('pid').SepsisLabel.max().sum()}",
          flush=True)
    res = {"n_stays": int(df.pid.nunique()), "n_hours": int(len(df)),
           "n_sepsis_stays": int(df.groupby("pid").SepsisLabel.max().sum())}
    t0 = time.time()
    q1f = CACHE / "exp12_q1.json"
    if q1f.exists():
        res["Q1_passive_csd"] = json.load(open(q1f))
    else:
        res["Q1_passive_csd"] = q1_passive(df, rng)
        CACHE.mkdir(parents=True, exist_ok=True)
        json.dump(res["Q1_passive_csd"], open(q1f, "w"), default=float)
    print(f"Q1 done in {time.time() - t0:.0f}s", flush=True)
    json.dump(res, open(OUT / "exp12_physionet2019.json", "w"), indent=1, default=float)

    X, y, pid, site, hour, names = features(df)
    names = np.array(names)
    is_csd = np.array([n.startswith("csd_") for n in names])
    demo = np.isin(names, ["Age", "Gender", "HospAdmTime", "ICULOS"])
    sets = {"clinical": ~is_csd, "clinical+CSD": np.ones_like(is_csd), "CSD+demographics": is_csd | demo}
    # within-site: patient-grouped 70/30 split over both hospitals
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    res["Q2_within"] = {}
    for k, cols in sets.items():
        t0 = time.time()
        r = fit_eval(X[~te][:, cols], y[~te], pid[~te], X[te][:, cols], y[te], pid[te])
        res["Q2_within"][k] = r
        print(f"within {k:18s} {r}  ({time.time() - t0:.0f}s)", flush=True)
    res["Q3_cross_site"] = {}
    for a, b in (("A", "B"), ("B", "A")):
        tr, tt = site == a, site == b
        for k in ("clinical", "clinical+CSD", "CSD+demographics"):
            cols = sets[k]
            t0 = time.time()
            r = fit_eval(X[tr][:, cols], y[tr], pid[tr], X[tt][:, cols], y[tt], pid[tt])
            res["Q3_cross_site"][f"{a}->{b} {k}"] = r
            print(f"{a}->{b} {k:18s} {r}  ({time.time() - t0:.0f}s)", flush=True)
    json.dump(res, open(OUT / "exp12_physionet2019.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
