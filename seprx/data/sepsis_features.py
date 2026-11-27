r"""Causal hourly features for real ICU data (PhysioNet 2019) and the official Challenge utility.

Every feature at hour t uses only data up to t (no look-ahead):
    * last observed value of each vital / lab (forward fill) and hours since its last measurement
    * rolling mean / SD / OLS slope / min / max of vitals over 6 h and 12 h
    * critical-slowing-down (CSD) indicators of the Gaussian-detrended vitals over 12 h and 24 h:
      variance, lag-1 AR, noise-robust gamma(2)/gamma(1), HR–MAP cross-correlation,
      and their 12-h change ("trend")
    * demographics, hospital-admission offset, ICU length of stay

Utility: the normalised utility score of the PhysioNet/CinC Challenge 2019 (Reyna et al., CCM 2020):
reward for predictions 12 h..3 h around t_sepsis (max at -6 h), penalty -0.05 per false-positive hour,
penalty for late / missed predictions.  1 = perfect, 0 = never predicting sepsis.
"""
from __future__ import annotations

import warnings
from typing import Dict, List, Tuple

import numpy as np

from ..ews.passive import window_stats, window_xcorr

VITALS_CSD = ["HR", "MAP", "Resp", "O2Sat", "Temp", "SBP"]
VITALS_ALL = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp"]
LABS_MAIN = ["Lactate", "WBC", "Creatinine", "Platelets", "Bilirubin_total", "BUN", "HCO3", "pH", "FiO2",
             "Glucose", "Hgb", "PaCO2", "Potassium", "BaseExcess", "PTT", "Fibrinogen", "AST", "Calcium",
             "Chloride", "Magnesium", "Phosphate", "SaO2", "Hct", "Alkalinephos", "Bilirubin_direct", "TroponinI"]
DEMO = ["Age", "Gender", "HospAdmTime", "ICULOS"]


def _ffill(x: np.ndarray) -> np.ndarray:
    """Last observation carried forward (NaN before the first observation)."""
    ok = np.isfinite(x)
    idx = np.where(ok, np.arange(x.size), -1)
    np.maximum.accumulate(idx, out=idx)
    return np.where(idx >= 0, x[np.maximum(idx, 0)], np.nan)


def _hours_since(x: np.ndarray) -> np.ndarray:
    n = x.size
    last = np.where(np.isfinite(x), np.arange(n), -1)
    np.maximum.accumulate(last, out=last)
    h = np.arange(n) - last
    return np.where(last >= 0, h, np.nan).astype(float)


def _roll(x: np.ndarray, w: int, fn) -> np.ndarray:
    out = np.full(x.size, np.nan)
    if x.size >= 2:
        pad = np.r_[np.full(w - 1, np.nan), x]
        W = np.lib.stride_tricks.sliding_window_view(pad, w)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)     # all-NaN windows -> NaN (expected)
            out = fn(W)
    return out


def _nan_slope(W: np.ndarray) -> np.ndarray:
    t = np.arange(W.shape[1], dtype=float)[None, :]
    M = np.isfinite(W)
    n = M.sum(1)
    tm = np.where(M, t, 0).sum(1) / n
    ym = np.where(M, W, 0).sum(1) / n
    num = np.where(M, (t - tm[:, None]) * (W - ym[:, None]), 0).sum(1)
    den = np.where(M, (t - tm[:, None]) ** 2, 0).sum(1)
    s = num / den
    s[n < 3] = np.nan
    return s


def _csd(x: np.ndarray, w: int, bandwidth: float = 6.0) -> Dict[str, np.ndarray]:
    """CSD indicators of a forward-filled vital, causal (window ends at t)."""
    n = x.size
    res = {k: np.full(n, np.nan) for k in ("var", "ar1", "rob")}
    if np.isfinite(x).sum() < w // 2 or n < 3:
        return res, np.full(n + w - 1, np.nan)     # same padded length as the normal path
    # leading gap (before the first observation) is filled with the FIRST observed value, never with a
    # whole-stay statistic (np.nanmean would leak the future into the early hours)
    xf = np.where(np.isfinite(x), x, x[np.argmax(np.isfinite(x))])
    # causal detrending: one-sided exponential moving average (no look-ahead), via one IIR call
    from scipy.signal import lfilter
    alpha = 1.0 / bandwidth
    trend, _ = lfilter([alpha], [1.0, alpha - 1.0], xf, zi=[(1.0 - alpha) * xf[0]])
    r = xf - trend
    r[~np.isfinite(x)] = np.nan
    pad = np.r_[np.full(w - 1, np.nan), r]
    st = window_stats(pad, w, min_frac=0.5)
    res["var"], res["ar1"], res["rob"] = st["variance"], st["ar1"], st["ar1_robust"]
    return res, pad


def patient_features(df) -> Tuple[np.ndarray, List[str]]:
    """Feature matrix (hours x features) for one stay (DataFrame sorted by hour)."""
    cols, names = [], []
    n = len(df)
    ff = {}
    for v in VITALS_ALL + LABS_MAIN:
        x = df[v].to_numpy(float) if v in df else np.full(n, np.nan)
        ff[v] = _ffill(x)
        cols.append(ff[v])
        names.append(v)
        if v in LABS_MAIN:
            cols.append(_hours_since(x))
            names.append(f"{v}_hsince")
    for v in VITALS_ALL:
        x = ff[v]
        for w in (6, 12):
            cols += [_roll(x, w, lambda W: np.nanmean(W, 1)), _roll(x, w, lambda W: np.nanstd(W, 1)),
                     _roll(x, w, _nan_slope), _roll(x, w, lambda W: np.nanmin(W, 1)),
                     _roll(x, w, lambda W: np.nanmax(W, 1))]
            names += [f"{v}_mean{w}", f"{v}_sd{w}", f"{v}_slope{w}", f"{v}_min{w}", f"{v}_max{w}"]
    pads = {}
    for v in VITALS_CSD:
        for w in (12, 24):
            st, pad = _csd(ff[v], w)
            pads[(v, w)] = pad
            for k in ("var", "ar1", "rob"):
                a = st[k]
                cols.append(a)
                names.append(f"csd_{v}_{k}{w}")
                lag = np.r_[np.full(12, np.nan), a[:-12]] if n > 12 else np.full(n, np.nan)
                cols.append(a - lag)
                names.append(f"csd_{v}_{k}{w}_d12")
    for w in (12, 24):
        a, b = pads[("HR", w)], pads[("MAP", w)]
        xc = window_xcorr(a, b, w) if a.size >= w else np.full(n, np.nan)
        cols.append(xc[-n:] if xc.size >= n else np.full(n, np.nan))
        names.append(f"csd_HR_MAP_xcorr{w}")
    for v in DEMO:
        cols.append(df[v].to_numpy(float) if v in df else np.full(n, np.nan))
        names.append(v)
    return np.column_stack(cols).astype(np.float32), names


def build_feature_table(data, max_patients: int = None):
    """All stays -> X (rows=hours), y (SepsisLabel), pid, site, hour, names."""
    Xs, ys, pids, sites, hours = [], [], [], [], []
    names = None
    for i, (pid, g) in enumerate(data.groupby("pid", sort=False)):
        if max_patients and i >= max_patients:
            break
        g = g.sort_values("hour")
        X, names = patient_features(g)
        Xs.append(X)
        ys.append(g["SepsisLabel"].to_numpy(np.int8))
        pids.append(np.full(len(g), pid, dtype=object))
        sites.append(g["site"].to_numpy())
        hours.append(g["hour"].to_numpy())
    return (np.vstack(Xs), np.concatenate(ys), np.concatenate(pids), np.concatenate(sites),
            np.concatenate(hours), names)


# --------------------------------------------------------------------------- official utility
def patient_utility(labels: np.ndarray, pred: np.ndarray, dt_early=-12, dt_optimal=-6, dt_late=3.0,
                    max_u_tp=1.0, min_u_fn=-2.0, u_fp=-0.05, u_tn=0.0) -> float:
    """PhysioNet/CinC 2019 utility of one stay (port of compute_prediction_utility)."""
    labels = np.asarray(labels, bool)
    pred = np.asarray(pred, bool)
    if labels.any():
        septic, t_s = True, float(np.argmax(labels) - dt_optimal)
    else:
        septic, t_s = False, np.inf
    m1 = max_u_tp / (dt_optimal - dt_early)
    b1 = -m1 * dt_early
    m2 = -max_u_tp / (dt_late - dt_optimal)
    b2 = -m2 * dt_late
    m3 = min_u_fn / (dt_late - dt_optimal)
    b3 = -m3 * dt_optimal
    u = 0.0
    for t in range(labels.size):
        if t > t_s + dt_late:
            continue
        if septic and pred[t]:
            u += max(m1 * (t - t_s) + b1, u_fp) if t <= t_s + dt_optimal else m2 * (t - t_s) + b2
        elif (not septic) and pred[t]:
            u += u_fp
        elif septic and not pred[t]:
            u += 0.0 if t <= t_s + dt_optimal else m3 * (t - t_s) + b3
        else:
            u += u_tn
    return u


def normalized_utility(y: np.ndarray, pred: np.ndarray, pid: np.ndarray, dt_early=-12, dt_optimal=-6,
                       dt_late=3.0, max_u_tp=1.0, min_u_fn=-2.0, u_fp=-0.05, u_tn=0.0) -> float:
    """(observed - inaction) / (best - inaction) over all stays — vectorised over every hour.

    Rows of one stay must be contiguous and in time order (as produced by build_feature_table).
    Identical to summing patient_utility per stay (checked in tests).
    """
    y = np.asarray(y, bool)
    pred = np.asarray(pred, bool)
    pid = np.asarray(pid)
    start = np.r_[True, pid[1:] != pid[:-1]]
    sid = np.cumsum(start) - 1
    first = np.flatnonzero(start)
    t = np.arange(y.size) - first[sid]                       # hour index within the stay
    has = np.zeros(first.size, bool)
    np.logical_or.at(has, sid, y)
    first_lab = np.full(first.size, np.inf)
    np.minimum.at(first_lab, sid[y], t[y].astype(float))
    t_s = np.where(has, first_lab - dt_optimal, np.inf)[sid]
    septic = has[sid]
    m1 = max_u_tp / (dt_optimal - dt_early)
    b1 = -m1 * dt_early
    m2 = -max_u_tp / (dt_late - dt_optimal)
    b2 = -m2 * dt_late
    m3 = min_u_fn / (dt_late - dt_optimal)
    b3 = -m3 * dt_optimal
    dt = np.where(septic, t - np.where(septic, t_s, 0), 0.0)
    valid = t <= t_s + dt_late
    early = dt <= dt_optimal
    tp = np.where(early, np.maximum(m1 * dt + b1, u_fp), m2 * dt + b2)
    fn = np.where(early, 0.0, m3 * dt + b3)

    def total(p):
        u = np.where(septic, np.where(p, tp, fn), np.where(p, u_fp, u_tn))
        return float(u[valid].sum())

    best = septic & (dt >= dt_early) & (dt <= dt_late)
    obs, opt, inact = total(pred), total(best), total(np.zeros_like(pred))
    return (obs - inact) / (opt - inact)
