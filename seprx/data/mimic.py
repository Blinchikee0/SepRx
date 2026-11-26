r"""Step 1 of the roadmap: passive critical-slowing-down indicators before septic shock in MIMIC-IV.

Goal (from the concept): reproduce the retrospective finding that critical transitions are
visible tens of hours before septic shock, and measure *how much* passive observation gives —
the baseline that the active patch must beat.

Data access: MIMIC-IV requires PhysioNet credentialing (CITI course + data use agreement).
Nothing from MIMIC is, or may be, committed to this repository.

Inputs (CSV or CSV.GZ, standard MIMIC-IV v2/v3 layouts):
    icu/icustays            stay_id, subject_id, hadm_id, intime, outtime
    icu/chartevents         stay_id, charttime, itemid, valuenum        (large: read in chunks)
    derived sepsis3         stay_id, sofa_time / suspected_infection_time, sepsis3 (bool)
    derived vasoactive      stay_id, starttime, (norepinephrine|epinephrine|...|vasopressin)
    lactate                 stay_id or hadm_id, charttime, valuenum (lab itemid 50813)
The derived tables are those of the MIT-LCP mimic-code repository
(BigQuery: physionet-data.mimiciv_derived.sepsis3, .vasoactive_agent).

Shock onset (Sepsis-3 operationalisation): first vasopressor start in a Sepsis-3 stay with a
lactate > 2 mmol/L within ±6 h.  Controls: Sepsis-3 stays without vasopressors; aligned at a
pseudo-onset drawn from the shock-onset distribution (matched in time since admission).

Indicators per vital (hourly medians, Gaussian detrending): rolling variance, lag-1
autocorrelation, gamma(2)/gamma(1) (observation-noise robust), cross-correlation HR–MAP;
trend strength = Kendall tau of each indicator over the last `trend_h` hours.  Evaluation:
AUROC (shock vs control) of each trend statistic as a function of lead time before onset.

    python -m seprx.data.mimic --icu <mimic>/icu --derived <dir> --out results/        (real data)
    python -m seprx.data.mimic --synthetic 120 --out results/                           (pipeline check)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Dict, Iterable, Optional

import numpy as np

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None

from ..ews.passive import acov, ar1_noise_robust, ar1_ols, gaussian_detrend

ITEMIDS: Dict[str, Iterable[int]] = {
    "hr": (220045,),
    "map": (220052, 220181, 225312),     # arterial line mean, NIBP mean, ART BP mean
    "rr": (220210, 224690),
    "spo2": (220277,),
    "temp": (223762,),                   # Celsius
}
PLAUSIBLE = {"hr": (20, 250), "map": (20, 200), "rr": (3, 70), "spo2": (50, 100), "temp": (30, 43)}
VASOPRESSORS = ("norepinephrine", "epinephrine", "phenylephrine", "vasopressin", "dopamine")


def _need_pandas():
    if pd is None:
        raise ImportError("pandas is required: python -m pip install pandas")


# --------------------------------------------------------------------------- loading
def load_chartevents(path: str, stay_ids: Optional[set] = None, chunksize: int = 2_000_000) -> "pd.DataFrame":
    """Stream chartevents and keep only the vital-sign itemids (and optionally a stay subset)."""
    _need_pandas()
    keep = {i: k for k, ids in ITEMIDS.items() for i in ids}
    parts = []
    for ch in pd.read_csv(path, usecols=["stay_id", "charttime", "itemid", "valuenum"], chunksize=chunksize,
                          parse_dates=["charttime"]):
        ch = ch[ch["itemid"].isin(keep.keys())]
        if stay_ids is not None:
            ch = ch[ch["stay_id"].isin(stay_ids)]
        ch = ch.dropna(subset=["valuenum"])
        ch["var"] = ch["itemid"].map(keep)
        parts.append(ch[["stay_id", "charttime", "var", "valuenum"]])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["stay_id", "charttime", "var", "valuenum"])


def hourly_vitals(long: "pd.DataFrame", stays: "pd.DataFrame") -> Dict[int, "pd.DataFrame"]:
    """stay_id -> DataFrame indexed by integer hour since ICU admission, columns = vitals (hourly median)."""
    _need_pandas()
    intime = stays.set_index("stay_id")["intime"]
    out = {}
    for sid, g in long.groupby("stay_id"):
        if sid not in intime.index:
            continue
        g = g.copy()
        lo_hi = g["var"].map(PLAUSIBLE)
        ok = [lo <= v <= hi for v, (lo, hi) in zip(g["valuenum"], lo_hi)]
        g = g[np.asarray(ok, bool)]
        g["h"] = ((g["charttime"] - intime[sid]).dt.total_seconds() // 3600).astype(int)
        w = g.pivot_table(index="h", columns="var", values="valuenum", aggfunc="median")
        w = w.reindex(range(int(w.index.min()), int(w.index.max()) + 1)) if len(w) else w
        out[int(sid)] = w.ffill(limit=2)
    return out


def shock_onsets(sepsis3: "pd.DataFrame", vaso: "pd.DataFrame", lactate: "pd.DataFrame",
                 stays: "pd.DataFrame", lactate_window_h: float = 6.0) -> "pd.Series":
    """Hours since ICU admission of septic-shock onset for Sepsis-3 stays (NaN if none)."""
    _need_pandas()
    s3 = set(sepsis3.loc[sepsis3.get("sepsis3", True).astype(bool), "stay_id"])
    v = vaso[vaso["stay_id"].isin(s3)].copy()
    cols = [c for c in VASOPRESSORS if c in v.columns]
    if cols:
        v = v[v[cols].notna().any(axis=1)]
    first_vaso = v.groupby("stay_id")["starttime"].min()
    intime = stays.set_index("stay_id")["intime"]
    lac = lactate[lactate["valuenum"] > 2.0]
    onset = {}
    for sid, t0 in first_vaso.items():
        l = lac[lac["stay_id"] == sid]["charttime"]
        if ((l - t0).abs() <= pd.Timedelta(hours=lactate_window_h)).any():
            onset[int(sid)] = (t0 - intime[sid]).total_seconds() / 3600.0
    return pd.Series(onset, dtype=float)


# --------------------------------------------------------------------------- indicators
def _xcorr(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5:
        return np.nan
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def indicator_series(df: "pd.DataFrame", window_h: int = 12, bandwidth_h: float = 6.0) -> "pd.DataFrame":
    """Rolling indicators (hourly) on Gaussian-detrended vitals."""
    _need_pandas()
    res = {}
    det = {}
    for v in ("hr", "map", "rr", "spo2"):
        if v not in df:
            continue
        x = df[v].interpolate(limit=3).to_numpy(float)
        if np.isfinite(x).sum() < window_h + 2:
            continue
        xf = np.where(np.isfinite(x), x, np.nanmean(x))
        r, _ = gaussian_detrend(xf, bandwidth_h)
        r[~np.isfinite(x)] = np.nan
        det[v] = r
    idx = df.index.to_numpy()
    for v, r in det.items():
        var, ar1, rob = (np.full(len(r), np.nan) for _ in range(3))
        for i in range(window_h, len(r) + 1):
            w = r[i - window_h:i]
            w = w[np.isfinite(w)]
            if w.size >= window_h * 0.75:
                var[i - 1], ar1[i - 1], rob[i - 1] = np.var(w), ar1_ols(w), ar1_noise_robust(w)
        res[f"{v}_var"], res[f"{v}_ar1"], res[f"{v}_ar1rob"] = var, ar1, rob
    if "hr" in det and "map" in det:
        xc = np.full(len(idx), np.nan)
        for i in range(window_h, len(idx) + 1):
            xc[i - 1] = _xcorr(det["hr"][i - window_h:i], det["map"][i - window_h:i])
        res["hr_map_xcorr"] = xc
    return pd.DataFrame(res, index=idx)


def trend_features(ind: "pd.DataFrame", t_ref: float, lead_h: float, trend_h: int = 24) -> Dict[str, float]:
    """Kendall tau of each indicator over [t_ref - lead - trend_h, t_ref - lead]."""
    from scipy.stats import kendalltau
    hi = t_ref - lead_h
    seg = ind[(ind.index > hi - trend_h) & (ind.index <= hi)]
    out = {}
    for c in seg.columns:
        y = seg[c].to_numpy(float)
        ok = np.isfinite(y)
        out[c] = float(kendalltau(np.arange(ok.sum()), y[ok]).statistic) if ok.sum() >= 6 else np.nan
    return out


def run_study(vitals: Dict[int, "pd.DataFrame"], onset: "pd.Series", leads=(0, 6, 12, 24, 36),
              trend_h: int = 24, window_h: int = 12, rng: Optional[np.random.Generator] = None) -> "pd.DataFrame":
    _need_pandas()
    rng = np.random.default_rng(0) if rng is None else rng
    shock_ids = [s for s in onset.index if s in vitals]
    pool = np.array([onset[s] for s in shock_ids], float)
    rows = []
    for sid, df in vitals.items():
        is_shock = sid in onset.index and np.isfinite(onset.get(sid, np.nan))
        if is_shock:
            t_ref = float(onset[sid])
        else:
            if pool.size == 0:
                continue
            t_ref = float(rng.choice(pool))
            if t_ref > df.index.max():
                t_ref = float(df.index.max())
        ind = indicator_series(df, window_h)
        for L in leads:
            if t_ref - L - trend_h - window_h < df.index.min():
                continue
            f = trend_features(ind, t_ref, L, trend_h)
            rows.append({"stay_id": sid, "shock": int(is_shock), "lead_h": L, **f})
    return pd.DataFrame(rows)


def evaluate(study: "pd.DataFrame") -> "pd.DataFrame":
    from sklearn.metrics import roc_auc_score
    feats = [c for c in study.columns if c not in ("stay_id", "shock", "lead_h")]
    rows = []
    for L, g in study.groupby("lead_h"):
        for c in feats:
            ok = g[c].notna()
            y = g.loc[ok, "shock"]
            if y.nunique() < 2 or ok.sum() < 20:
                continue
            rows.append({"lead_h": L, "indicator": c, "auroc": float(roc_auc_score(y, g.loc[ok, c])),
                         "n_shock": int(y.sum()), "n_ctrl": int((1 - y).sum())})
    return pd.DataFrame(rows).sort_values(["lead_h", "auroc"], ascending=[True, False])


# --------------------------------------------------------------------------- synthetic stand-in
def synthetic_mimic(n: int = 120, frac_shock: float = 0.4, seed: int = 0):
    """MIMIC-shaped tables generated from the fold model (pipeline check, NOT evidence).

    Vitals are noisy read-outs of the systemic state x:  MAP = 70 + 18 x, HR = 105 - 22 x, RR, SpO2.
    Observation noise and *coloured, time-varying* nursing-care disturbances are added on purpose —
    the confounds that make passive indicators hard.
    """
    _need_pandas()
    from ..physio.systemic import SystemicModel, fold_time, linear_mu, transition_time

    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2150-01-01")
    stays, long_rows, s3, vaso, lac = [], [], [], [], []
    model = SystemicModel(s=1.2, sigma_x=0.06, sigma_y=0.04)
    for sid in range(1, n + 1):
        shock = rng.random() < frac_shock
        intime = t0 + pd.Timedelta(hours=int(rng.integers(0, 10000)))
        T = float(rng.uniform(72, 140))
        drift = float(rng.uniform(0.006, 0.012)) if shock else 0.0
        mu = linear_mu(float(rng.uniform(-0.05, 0.1)), drift, float(rng.uniform(4, 20)))
        t, Z = model.simulate(mu, T, dt=1.0 / 12.0, rng=rng)
        ts = transition_time(t, Z)
        if shock and not np.isfinite(ts):
            shock = False
        stays.append({"stay_id": sid, "intime": intime, "outtime": intime + pd.Timedelta(hours=T)})
        s3.append({"stay_id": sid, "sepsis3": True})
        care = np.cumsum(rng.standard_normal(t.size)) * 0.02
        care -= np.convolve(care, np.ones(48) / 48, mode="same")
        x = Z[:, 0]
        vit = {"map": 70 + 18 * x + 3.0 * care + 2.5 * rng.standard_normal(t.size),
               "hr": 105 - 22 * x - 4.0 * care + 3.0 * rng.standard_normal(t.size),
               "rr": 20 - 4 * x + 1.5 * rng.standard_normal(t.size),
               "spo2": np.clip(96 + 1.5 * x + 1.0 * rng.standard_normal(t.size), 70, 100)}
        keep = np.arange(0, t.size, 3)                        # charting every 15 min
        if shock:
            keep = keep[t[keep] < ts + 6]
        for k in keep:
            ct = intime + pd.Timedelta(hours=float(t[k]))
            for v, arr in vit.items():
                long_rows.append((sid, ct, v, float(arr[k])))
        if shock:
            st = intime + pd.Timedelta(hours=float(ts))
            vaso.append({"stay_id": sid, "starttime": st, "norepinephrine": 0.1})
            lac.append({"stay_id": sid, "charttime": st + pd.Timedelta(hours=1), "valuenum": 4.0})
    long = pd.DataFrame(long_rows, columns=["stay_id", "charttime", "var", "valuenum"])
    return (pd.DataFrame(stays), long, pd.DataFrame(s3),
            pd.DataFrame(vaso, columns=["stay_id", "starttime", "norepinephrine"]),
            pd.DataFrame(lac, columns=["stay_id", "charttime", "valuenum"]))


# --------------------------------------------------------------------------- CLI
def _read(path):
    _need_pandas()
    return pd.read_csv(path, parse_dates=[c for c in ("intime", "outtime", "starttime", "charttime")
                                          if c in pd.read_csv(path, nrows=0).columns])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="seprx.data.mimic")
    ap.add_argument("--icu", help="folder with icustays.csv.gz and chartevents.csv.gz")
    ap.add_argument("--derived", help="folder with sepsis3.csv, vasoactive_agent.csv, lactate.csv")
    ap.add_argument("--synthetic", type=int, default=0, help="run on N synthetic stays instead")
    ap.add_argument("--out", default="mimic_results")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.synthetic:
        stays, long, s3, vaso, lac = synthetic_mimic(a.synthetic)
    else:
        icu, der = pathlib.Path(a.icu), pathlib.Path(a.derived)
        stays = _read(icu / "icustays.csv.gz")
        s3 = _read(der / "sepsis3.csv")
        long = load_chartevents(str(icu / "chartevents.csv.gz"), set(s3["stay_id"]))
        vaso = _read(der / "vasoactive_agent.csv")
        lac = _read(der / "lactate.csv")
    onset = shock_onsets(s3, vaso, lac, stays)
    vit = hourly_vitals(long, stays)
    study = run_study(vit, onset)
    res = evaluate(study)
    study.to_csv(out / "study_features.csv", index=False)
    res.to_csv(out / "auroc_by_lead.csv", index=False)
    summary = {"n_stays": len(vit), "n_shock": int(len(onset)),
               "best_by_lead": {str(int(L)): g.iloc[0][["indicator", "auroc"]].to_dict() for L, g in res.groupby("lead_h")}}
    json.dump(summary, open(out / "summary.json", "w"), indent=1, default=float)
    print(json.dumps(summary, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
