"""Experiment 12c — is the HR–MAP cross-correlation gain physiology or charting frequency?

In exp 12b almost the whole CSD gain came from the HR–MAP cross-correlation, computed on FORWARD-
FILLED series.  Where MAP is not re-measured for hours the filled series is flat, so the feature can
encode HOW OFTEN vitals are charted (informative missingness), not cardiovascular coupling.
Controls (same patient split as exp 12b, causal features only):
  F  charting-frequency features: number of actual HR / MAP / Resp / O2Sat measurements in the last 6/12/24 h
  R  'physiological' correlation: residuals only at hours where BOTH HR and MAP were actually measured
Models: clinical | +xcorr(ffill) | +F | +F +xcorr(ffill) | +R | +F +R

Run:  python experiments/exp12c_xcorr_confound.py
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
from exp12b_csd_significance import model, threshold  # noqa: E402
from seprx.data.physionet2019 import load  # noqa: E402
from seprx.data.sepsis_features import normalized_utility  # noqa: E402
from seprx.ews.passive import causal_detrend, window_xcorr  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"


def extra_features(df, pid_order):
    """Charting counts and measured-only HR–MAP correlation, rows aligned with the feature table."""
    out = {}
    g_all = {p: g for p, g in df.groupby("pid", sort=False)}
    cols_f, cols_r = [], []
    for p in dict.fromkeys(pid_order):            # unique, in table order
        g = g_all[p].sort_values("hour")
        n = len(g)
        feats = []
        for v in ("HR", "MAP", "Resp", "O2Sat"):
            m = np.isfinite(g[v].to_numpy(float)).astype(float)
            c = np.r_[0.0, np.cumsum(m)]
            for w in (6, 12, 24):
                lo = np.maximum(np.arange(1, n + 1) - w, 0)
                feats.append(c[1:] - c[lo])
        cols_f.append(np.column_stack(feats))
        rs = []
        for v in ("HR", "MAP"):
            x = g[v].to_numpy(float)
            ok = np.isfinite(x)
            if not ok.any():
                rs.append(np.full(n, np.nan))
                continue
            ff = np.where(ok, x, np.nan)
            idx = np.where(ok, np.arange(n), -1)
            np.maximum.accumulate(idx, out=idx)
            ffv = np.where(idx >= 0, x[np.maximum(idx, 0)], x[np.argmax(ok)])
            r, _ = causal_detrend(ffv, 6.0)
            r[~ok] = np.nan                       # residual ONLY where actually measured
            rs.append(r)
        xr = []
        for w in (12, 24):
            a = np.r_[np.full(w - 1, np.nan), rs[0]]
            b = np.r_[np.full(w - 1, np.nan), rs[1]]
            xr.append(window_xcorr(a, b, w, min_n=6))
        cols_r.append(np.column_stack(xr))
    F = np.vstack(cols_f).astype(np.float32)
    R = np.vstack(cols_r).astype(np.float32)
    return F, R


def main():
    from sklearn.metrics import average_precision_score, roc_auc_score
    z = np.load(CACHE / "physionet2019_features.npz", allow_pickle=True)
    X, y, pid, names = z["X"], z["y"], z["pid"], np.array(list(z["names"]))
    t0 = time.time()
    ef = CACHE / "physionet2019_extra.npz"
    if ef.exists():
        e = np.load(ef)
        F, R = e["F"], e["R"]
    else:
        F, R = extra_features(load(str(ROOT / "data" / "physionet2019" / "physionet2019.parquet")), pid)
        np.savez_compressed(ef, F=F, R=R)
    assert F.shape[0] == X.shape[0]
    print(f"extra features {F.shape}, {R.shape} in {time.time() - t0:.0f}s", flush=True)
    rng = np.random.default_rng(0)                  # same split as exp 12b
    up = np.unique(pid)
    test_p = set(rng.choice(up, size=int(0.3 * up.size), replace=False))
    te = np.array([p in test_p for p in pid])
    is_csd = np.array([n.startswith("csd_") for n in names])
    xc = np.array(["xcorr" in n for n in names])
    # matrices are built ONE AT A TIME (building all six up front needs ~7 GB and was killed)
    variants = {
        "clinical": lambda: X[:, ~is_csd],
        "+xcorr_ffill": lambda: np.hstack([X[:, ~is_csd], X[:, xc]]),
        "+charting_freq": lambda: np.hstack([X[:, ~is_csd], F]),
        "+charting_freq+xcorr_ffill": lambda: np.hstack([X[:, ~is_csd], F, X[:, xc]]),
        "+xcorr_measured_only": lambda: np.hstack([X[:, ~is_csd], R]),
        "+charting_freq+xcorr_measured_only": lambda: np.hstack([X[:, ~is_csd], F, R]),
    }
    out_f = OUT / "exp12c_xcorr_confound.json"
    res = json.load(open(out_f)) if out_f.exists() else {}
    for k, build in variants.items():
        if k in res:
            continue
        t0 = time.time()
        M = build()
        m = model().fit(M[~te], y[~te])
        ptr = m.predict_proba(M[~te])[:, 1]
        pte = m.predict_proba(M[te])[:, 1]
        del M
        thr = threshold(ptr, y[~te], pid[~te])
        res[k] = {"auroc": float(roc_auc_score(y[te], pte)), "auprc": float(average_precision_score(y[te], pte)),
                  "utility": float(normalized_utility(y[te], pte >= thr, pid[te]))}
        print(k, res[k], f"{time.time() - t0:.0f}s", flush=True)
        json.dump(res, open(out_f, "w"), indent=1)


if __name__ == "__main__":
    main()
