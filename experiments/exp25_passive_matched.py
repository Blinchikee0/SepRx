"""Experiment 25: do hourly vital signs slow down before sepsis? Matched case-control test on real ICU data.

Follows docs/infomatrix/analysis_plan.md. Each sepsis case is compared with 20 never-septic stays from the same
hospital, read at the same hour of the record. Late cases, many of which have no such controls, are also compared
with themselves 36 h earlier. Replaces the first look in experiment 12 (Q1), where controls with short stays were read
at discharge.

    python experiments/exp25_passive_matched.py            (about a minute)

Needs data/physionet2019/physionet2019.parquet, see seprx/data/physionet2019.py.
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
from seprx.stats.matched import holm, matched_auroc, paired_auroc, shuffled_scores, tost  # noqa: E402

OUT = ROOT / "docs" / "results"
LOCAL = ROOT / "data" / "physionet2019"
VITALS = {"HR": "heart rate", "MAP": "mean arterial pressure", "Resp": "breathing rate", "O2Sat": "SpO2"}
PRIMARY = [f"{v}_{k}" for v in VITALS for k in ("var", "ar1")]
HISTORY = 96          # hours kept before the reference hour
LEADS = (0, 6, 12)
MARGIN = 0.05
N_CONTROLS = 20
EARLIER = 36          # shift of the earlier window in the within-patient test


def eligible(df, on, min_hour=42):
    last = df.groupby("pid")["hour"].max()
    return on[(on >= min_hour) & (on <= last.reindex(on.index) + 6)], last


def match(df, on, rng):
    """Matched sets as (case, [controls], hour, hospital). A control may serve several cases."""
    cases, last = eligible(df, on)
    site = df.groupby("pid")["site"].first()
    never = last[~last.index.isin(on.index)]
    sets = []
    for s in ("A", "B"):
        pool = never[site.reindex(never.index) == s].sort_values(ascending=False)
        pids, hours = pool.index.to_numpy(), pool.to_numpy()
        for pid, t in cases[site.reindex(cases.index) == s].items():
            n_ok = int(np.searchsorted(-hours, -t, side="right"))
            if n_ok >= N_CONTROLS:
                sets.append((pid, list(pids[rng.choice(n_ok, size=N_CONTROLS, replace=False)]), int(t), s))
    return sets


def history_cube(df, members, hours):
    """(n, HISTORY + 1, 4) array: the hours [t - HISTORY, t] of each stay, NaN where nothing was charted."""
    cube = np.full((len(members), HISTORY + 1, len(VITALS)), np.nan)
    stays = {p: g for p, g in df[df.pid.isin(set(members))].groupby("pid")[["hour", *VITALS]]}
    for i, (p, t) in enumerate(zip(members, hours)):
        a = stays[p].to_numpy(float)
        j = a[:, 0].astype(int) - (t - HISTORY)
        ok = (j >= 0) & (j <= HISTORY)
        cube[i, j[ok]] = a[ok, 1:]
    return cube


def ffill(x, limit=3):
    out = x.copy()
    for _ in range(limit):
        prev = np.concatenate([np.full_like(out[:, :1], np.nan), out[:, :-1]], axis=1)
        out = np.where(np.isfinite(out), out, prev)
    return out


def detrend(x, bandwidth):
    """Causal exponential average along axis 1. Gaps keep the last trend and stay gaps in the residual."""
    a, trend, out = 1.0 / bandwidth, np.full_like(x[:, 0], np.nan), np.full_like(x, np.nan)
    for t in range(x.shape[1]):
        seen = np.isfinite(x[:, t])
        trend = np.where(seen, np.where(np.isfinite(trend), (1 - a) * trend + a * x[:, t], x[:, t]), trend)
        out[:, t] = x[:, t] - trend
    return out


def rolling(r, window, min_frac=0.75):
    """Variance and lag-1 autocorrelation in every window, shape (n, hours - window + 1)."""
    W = np.lib.stride_tricks.sliding_window_view(r, window, axis=1)
    M = np.isfinite(W)
    n = M.sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        xc = np.where(M, W - (np.where(M, W, 0).sum(-1) / n)[..., None], 0)
        var = (xc**2).sum(-1) / n
        ar1 = (xc[..., 1:] * xc[..., :-1]).sum(-1) / (xc[..., :-1] ** 2).sum(-1)
    bad = n < np.ceil(min_frac * window)
    var[bad], ar1[bad] = np.nan, np.nan
    return var, ar1


def kendall(Y, min_n=6):
    """Kendall tau (tau-b) of every row against time, missing values left out."""
    i, j = np.triu_indices(Y.shape[1], 1)
    d = np.sign(Y[:, j] - Y[:, i])
    ok = np.isfinite(d)
    num, pairs, untied = np.where(ok, d, 0).sum(1), ok.sum(1), (ok & (d != 0)).sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        tau = num / np.sqrt(pairs * untied.astype(float))
    tau[(np.isfinite(Y).sum(1) < min_n) | (untied == 0)] = np.nan
    return tau


def trends(cube, lead, window=12, trend_h=24, bandwidth=6, only=None):
    """Trend of every indicator over the trend_h hours that end lead hours before the reference hour."""
    end = HISTORY + 1 - lead
    start = max(0, end - trend_h - window - 12)
    out = {}
    for k, v in enumerate(VITALS):
        if only and v not in only:
            continue
        r = detrend(ffill(cube[:, start:end, k]), bandwidth)
        var, ar1 = rolling(r, window)
        out[f"{v}_var"], out[f"{v}_ar1"] = kendall(var[:, -trend_h:]), kendall(ar1[:, -trend_h:])
    return out


def levels(cube, lead):
    end = HISTORY + 1 - lead
    with np.errstate(invalid="ignore"):
        x = cube[:, end - 6:end]
        n = np.isfinite(x).sum(1)
        m = np.where(n > 0, np.nansum(x, axis=1) / np.maximum(n, 1), np.nan)
    return {f"{v}_level": m[:, k] for k, v in enumerate(VITALS)}


def summarise(values, set_id, is_case, person, rows=None):
    rows = np.ones(set_id.size, bool) if rows is None else rows
    ids = np.unique(set_id[rows], return_inverse=True)[1]
    return {k: matched_auroc(x[rows], ids, is_case[rows], person[rows]) for k, x in values.items()}


def inject(cube, strength, rng, vital=0):
    """Add an AR(1) disturbance whose autocorrelation rises from 0.2 to 0.9 over the last 30 h before the 6 h lead.

    strength = SD of the disturbance at the end, in units of the stay's own hour-to-hour SD.
    """
    n, T = cube.shape[:2]
    phi = np.interp(np.arange(T), [T - 1 - 6 - 30, T - 1 - 6], [0.2, 0.9])
    x = np.zeros((n, T))
    eps = rng.standard_normal((n, T))
    for t in range(1, T):
        x[:, t] = phi[t] * x[:, t - 1] + eps[:, t]
    x *= np.sqrt(1 - 0.9**2)
    r = detrend(ffill(cube[..., vital]), 6)
    sd = np.nanstd(r, axis=1)
    out = cube.copy()
    out[..., vital] += strength * np.where(np.isfinite(sd), sd, 0)[:, None] * x
    return out


def sensitivity(cube, set_id, is_case, person, rng, strengths=(0, 0.5, 1, 1.5, 2, 3), n_rep=20):
    """Power to detect injected slowing. A random control of each set plays the case, so no sepsis is involved."""
    c, sid, who = cube[~is_case], set_id[~is_case], person[~is_case]
    plain = trends(c, 6, only=("HR",))
    rows = {(a, k): [] for a in strengths for k in ("HR_var", "HR_ar1")}
    for _ in range(n_rep):
        order = np.lexsort((rng.random(sid.size), sid))
        fake = np.zeros(sid.size, bool)
        fake[order[np.unique(sid[order], return_index=True)[1]]] = True
        for a in strengths:
            t = trends(inject(c[fake], a, rng), 6, only=("HR",))
            for k in ("HR_var", "HR_ar1"):
                x = plain[k].copy()
                x[fake] = t[k]
                rows[a, k].append(matched_auroc(x, sid, fake, who))
    out = []
    for (a, k), r in rows.items():
        est, p = np.array([q["auroc"] for q in r]), np.array([q["p"] for q in r])
        out.append({"strength": a, "indicator": k, "auroc": float(est.mean()), "sd": float(est.std()),
                    "power_holm8": float(np.mean((p * 8 < 0.05) & (est > 0.5)))})
    return out


def within_patient(df, on):
    """Late cases: trend before onset against the trend EARLIER hours before it, in the same patient."""
    cases, _ = eligible(df, on, 42 + EARLIER)
    cube = history_cube(df, list(cases.index), cases.astype(int).to_list())
    late, early = trends(cube, 6), trends(cube, 6 + EARLIER)
    return {"n_cases": int(len(cases)), **{k: paired_auroc(late[k], early[k]) for k in PRIMARY}}


def trajectories(cube, is_case, hours=48):
    """Group means with standard errors of heart rate and its two indicators, hour by hour before the reference."""
    r = detrend(ffill(cube[..., 0]), 6)
    var, ar1 = rolling(r, 12)
    out = {"hours_before_onset": list(range(hours, -1, -1))}
    for name, x in (("heart_rate", cube[..., 0]), ("hr_variance", var), ("hr_ar1", ar1)):
        for lab, g in (("sepsis", is_case), ("control", ~is_case)):
            v = x[g][:, -(hours + 1):]
            n = np.isfinite(v).sum(0)
            out[f"{name}_{lab}"] = [[round(float(m), 4), round(float(s), 4)]
                                    for m, s in zip(np.nanmean(v, 0), np.nanstd(v, 0) / np.sqrt(n))]
    return out


def main():
    t0 = time.time()
    rng = np.random.default_rng(25)
    df = load(str(LOCAL / "physionet2019.parquet"))
    on = onsets(df)
    sets = match(df, on, rng)
    members, hours, set_id, is_case, site = [], [], [], [], []
    for k, (case, ctrl, t, s) in enumerate(sets):
        for p in [case] + ctrl:
            members.append(p)
            hours.append(t)
            set_id.append(k)
            is_case.append(p == case)
        site.append(s)
    set_id, is_case, site = np.array(set_id), np.array(is_case), np.array(site)
    person = np.unique(members, return_inverse=True)[1]
    cube = history_cube(df, members, hours)
    seen_hours = slice(HISTORY + 1 - 6 - 36, HISTORY + 1 - 6)
    res = {"n_eligible_cases": int(len(eligible(df, on)[0])), "n_cases": len(sets), "controls_per_case": N_CONTROLS,
           "n_control_stays": int(np.unique(person[~is_case]).size),
           "cases_by_hospital": {s: int((site == s).sum()) for s in "AB"},
           "onset_hour_range": [min(s[2] for s in sets), max(s[2] for s in sets)],
           "hours_with_a_value": {v: {"cases": float(np.isfinite(cube[is_case, seen_hours, k]).mean()),
                                      "controls": float(np.isfinite(cube[~is_case, seen_hours, k]).mean())}
                                  for k, v in enumerate(VITALS)}}
    print(f"{res['n_cases']} cases, {res['n_control_stays']} control stays, {time.time() - t0:.0f}s", flush=True)

    res["trend"], res["level"] = {}, {}
    table = {}
    for lead in LEADS:
        tr = trends(cube, lead)
        table[lead] = tr
        res["trend"][str(lead)] = summarise(tr, set_id, is_case, person)
        res["level"][str(lead)] = summarise(levels(cube, lead), set_id, is_case, person)
    prim = res["trend"]["6"]
    adj = holm([prim[k]["p"] for k in PRIMARY])
    for k, p in zip(PRIMARY, adj):
        prim[k]["p_holm"] = float(p)
        prim[k].update(tost(prim[k]["auroc"], prim[k]["se"], 0.5 - MARGIN, 0.5 + MARGIN))
    res["by_hospital"] = {s: summarise(table[6], set_id, is_case, person, site[set_id] == s) for s in "AB"}

    # up to hour 58 both hospitals have many controls; later ones come from a few unusually long stays of hospital B
    hour = np.array(hours)
    res["by_onset_hour"] = {name: {"n_cases": int((is_case & rows).sum()), **summarise(table[6], set_id, is_case, person, rows)}
                            for name, rows in (("up to 58", hour <= 58), ("after 58", hour > 58))}

    res["trajectories"] = trajectories(cube, is_case)
    never = df[~df.pid.isin(on.index)].groupby("pid")["hour"].max()
    edges = np.arange(0, 145, 6)
    res["record_length"] = {"edges_h": edges.tolist(),
                            "never_septic_stays": np.histogram(np.minimum(never, 143), edges)[0].tolist(),
                            "onset_of_sepsis": np.histogram(np.minimum(on, 143), edges)[0].tolist()}

    null = []
    for _ in range(200):
        null.append([shuffled_scores(table[6][k], set_id, is_case, rng).mean() for k in PRIMARY])
    null = np.array(null)
    res["shuffled_labels"] = {"mean": float(null.mean()), "sd": float(null.std()),
                              "largest_of_8_p95": float(np.quantile(np.abs(null - 0.5).max(1), 0.95))}

    res["variants"] = []
    for w in (8, 12, 16):
        for th in (12, 24):
            for bw in (6, 12):
                r = summarise(trends(cube, 6, w, th, bw), set_id, is_case, person)
                res["variants"].append({"window_h": w, "trend_h": th, "detrend_h": bw,
                                        **{k: r[k]["auroc"] for k in PRIMARY}})
    res["within_patient"] = within_patient(df, on)
    print(f"main analysis done, {time.time() - t0:.0f}s", flush=True)

    res["injected_slowing"] = sensitivity(cube, set_id, is_case, person, rng)
    lo, hi = 0.5 - MARGIN, 0.5 + MARGIN
    equivalent = all(lo < prim[k]["ci90"][0] and prim[k]["ci90"][1] < hi for k in PRIMARY)
    disproved = any(prim[k]["auroc"] >= hi and prim[k]["p_holm"] < 0.05 for k in PRIMARY)
    seen = [r["strength"] for r in res["injected_slowing"] if r["power_holm8"] >= 0.8]
    res["smallest_detected_strength"] = float(min(seen)) if seen else None
    res["verdict"] = ("disproved" if disproved else "confirmed" if equivalent and seen else "undecided")
    json.dump(res, open(OUT / "exp25_passive_matched.json", "w"), indent=1)

    import pandas as pd
    per = pd.DataFrame({"set": set_id, "sepsis": is_case.astype(int), "hospital": site[set_id], "hour": hours,
                        **{f"trend_{k}": np.round(v, 4) for k, v in table[6].items()},
                        **{k: np.round(v, 2) for k, v in levels(cube, 6).items()}})
    per.to_csv(LOCAL / "exp25_matched_sets.csv", index=False)

    for k in PRIMARY:
        r = prim[k]
        print(f"{k:10s} AUROC {r['auroc']:.3f} 90% CI {r['ci90'][0]:.3f}-{r['ci90'][1]:.3f} p_holm {r['p_holm']:.2f} "
              f"n={r['n_sets']}  A {res['by_hospital']['A'][k]['auroc']:.3f}  B {res['by_hospital']['B'][k]['auroc']:.3f}")
    for k, r in res["level"]["6"].items():
        print(f"{k:12s} AUROC {r['auroc']:.3f} 95% CI {r['ci95'][0]:.3f}-{r['ci95'][1]:.3f}")
    for r in res["injected_slowing"]:
        print(r)
    print("late cases against themselves:", {k: r if k == "n_cases" else [round(r["auroc"], 3), round(r["p"], 3)]
                                            for k, r in res["within_patient"].items()})
    for name, r in res["by_onset_hour"].items():
        print(f"onset {name} h, {r['n_cases']} cases:",
              ", ".join(f"{k} {r[k]['auroc']:.3f} [{r[k]['ci90'][0]:.3f}, {r[k]['ci90'][1]:.3f}]" for k in PRIMARY))
    v = np.array([[r[k] for k in PRIMARY] for r in res["variants"]])
    print(f"variants: {v.min():.3f}-{v.max():.3f}; shuffled {res['shuffled_labels']}")
    print(f"verdict: {res['verdict']}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
