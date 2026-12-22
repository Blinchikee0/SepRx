"""Statistics for matched case-control sets (one case, a few controls each)."""
from __future__ import annotations

import numpy as np
from scipy.stats import norm


def matched_scores(x, set_id, is_case) -> np.ndarray:
    """Per set, the share of controls with a smaller value than the case (ties count one half).

    NaN when the case or all of its controls have no value. The mean over sets is the matched AUROC.
    """
    x, set_id, is_case = np.asarray(x, float), np.asarray(set_id), np.asarray(is_case, bool)
    n = int(set_id.max()) + 1
    case = np.full(n, np.nan)
    case[set_id[is_case]] = x[is_case]
    c, s = x[~is_case], set_id[~is_case]
    ref = case[s]
    ok = np.isfinite(c) & np.isfinite(ref)
    win = (c[ok] < ref[ok]) + 0.5 * (c[ok] == ref[ok])
    cnt = np.bincount(s[ok], minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cnt > 0, np.bincount(s[ok], weights=win, minlength=n) / cnt, np.nan)


def _summary(m: float, se: float, n: int) -> dict:
    z90, z95 = norm.ppf(0.95), norm.ppf(0.975)
    return {"auroc": m, "se": se, "ci90": [m - z90 * se, m + z90 * se], "ci95": [m - z95 * se, m + z95 * se],
            "p": float(2 * norm.sf(abs(m - 0.5) / se)) if se > 0 else 1.0, "n_sets": int(n)}


def matched_auroc(x, set_id, is_case, person=None) -> dict:
    """Matched AUROC with normal intervals.

    person identifies the people. When a control serves several cases, the variance is clustered both by case and
    by control (Cameron, Gelbach and Miller 2011); without shared controls it is the usual variance over sets.
    """
    x, set_id, is_case = np.asarray(x, float), np.asarray(set_id), np.asarray(is_case, bool)
    person = np.arange(x.size) if person is None else np.unique(np.asarray(person), return_inverse=True)[1]
    n = int(set_id.max()) + 1
    case = np.full(n, np.nan)
    case[set_id[is_case]] = x[is_case]
    c, s, who = x[~is_case], set_id[~is_case], person[~is_case]
    ref = case[s]
    ok = np.isfinite(c) & np.isfinite(ref)
    c, s, who, ref = c[ok], s[ok], who[ok], ref[ok]
    win = (c < ref) + 0.5 * (c == ref)
    per_set = np.bincount(s, minlength=n)
    used = int((per_set > 0).sum())
    w = 1.0 / (per_set[s] * used)
    m = float(np.sum(w * win))
    e = w * (win - m)
    v_case = np.sum(np.bincount(s, weights=e) ** 2) * used / (used - 1)
    v_ctrl = np.sum(np.bincount(who, weights=e) ** 2)
    var = v_case + max(0.0, v_ctrl - np.sum(e**2))
    return _summary(m, float(np.sqrt(var)), used)


def paired_auroc(late, early) -> dict:
    """Share of people whose second value is larger than their first one (ties count one half)."""
    late, early = np.asarray(late, float), np.asarray(early, float)
    ok = np.isfinite(late) & np.isfinite(early)
    s = (late[ok] > early[ok]) + 0.5 * (late[ok] == early[ok])
    return _summary(float(s.mean()), float(s.std(ddof=1) / np.sqrt(s.size)), s.size)


def shuffled_scores(x, set_id, is_case, rng) -> np.ndarray:
    """matched_scores after moving the case label to a random member of each set."""
    set_id = np.asarray(set_id)
    order = np.lexsort((rng.random(set_id.size), set_id))
    fake = np.zeros(set_id.size, bool)
    fake[order[np.unique(set_id[order], return_index=True)[1]]] = True
    s = matched_scores(x, set_id, fake)
    return s[np.isfinite(s)]


def tost(est: float, se: float, lo: float, hi: float) -> dict:
    """Two one-sided tests: a small p_equiv means the estimate lies inside (lo, hi)."""
    return {"p_equiv": float(max(norm.sf((est - lo) / se), norm.sf((hi - est) / se)))}


def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.maximum.accumulate(p[order] * (p.size - np.arange(p.size)))
    out = np.empty_like(p)
    out[order] = np.minimum(adj, 1.0)
    return out


def wan_mean_sd(q1: float, med: float, q3: float, n: int) -> tuple:
    """Mean and SD from quartiles (Wan et al., BMC Med Res Methodol 2014, scenario C3)."""
    return (q1 + med + q3) / 3, (q3 - q1) / (2 * norm.ppf((0.75 * n - 0.125) / (n + 0.25)))


def hedges_g(m1, s1, n1, m2, s2, n2) -> tuple:
    """Standardised mean difference (group 1 minus group 2) with the small-sample correction, and its variance."""
    df = n1 + n2 - 2
    sp = np.sqrt(((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / df)
    j = 1 - 3 / (4 * df - 1)
    g = j * (m1 - m2) / sp
    return float(g), float((n1 + n2) / (n1 * n2) + g**2 / (2 * (n1 + n2)))


def random_effects(y, v) -> dict:
    """DerSimonian-Laird pooling with the Hartung-Knapp confidence interval."""
    from scipy.stats import t as tdist
    y, v = np.asarray(y, float), np.asarray(v, float)
    k = y.size
    w = 1 / v
    q = float(np.sum(w * (y - np.sum(w * y) / w.sum()) ** 2))
    tau2 = max(0.0, (q - (k - 1)) / (w.sum() - np.sum(w**2) / w.sum())) if k > 1 else 0.0
    ws = 1 / (v + tau2)
    mu = float(np.sum(ws * y) / ws.sum())
    if k > 1:
        hk = max(1.0, float(np.sum(ws * (y - mu) ** 2) / (k - 1)))
        half = float(tdist.ppf(0.975, k - 1) * np.sqrt(hk / ws.sum()))
    else:
        half = float(norm.ppf(0.975) * np.sqrt(1 / ws.sum()))
    return {"k": int(k), "g": mu, "ci95": [mu - half, mu + half], "tau2": float(tau2),
            "I2": float(max(0.0, (q - (k - 1)) / q)) if q > 0 else 0.0}
