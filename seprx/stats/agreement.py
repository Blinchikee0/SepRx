r"""Statistics for the bench study (Step 2) and for Phase 1/2 planning.

Repeatability (same person, repeated tests in rest):
    within-subject SD  s_w = sqrt(mean of within-subject variances)       (one-way ANOVA MS_within)
    repeatability coefficient  RC = 1.96 * sqrt(2) * s_w   (95 % of test–retest differences lie within ±RC)
    within-subject CV on the log scale: CV = sqrt(exp(s_w,log^2) - 1)
    ICC(1,1) = (MS_b - MS_w) / (MS_b + (k-1) MS_w)  for k repeats per subject/session

Agreement of two methods (Phase 1: patch vs reference VOT) — Bland & Altman (1986):
    bias d̄, limits of agreement d̄ ± 1.96 s_d, with approximate 95 % CIs of the limits
    se(LoA) ≈ s_d sqrt(1/n + 1.96^2 / (2(n-1)))

Effect of an intervention (exercise, cooling, breath-hold) on log tau_rec — paired design:
    exact sign-flip permutation test of the mean paired difference (n <= 20) or Monte Carlo
    + bootstrap CI.  A shift counts as 'detectable' if it exceeds 2 x the within-subject SD (pre-declared).

Sample sizes:
    Bland–Altman: n such that the half-width of the LoA CI <= target (relative to s_d)
    Cohen's kappa (Phase 2): n for H0: kappa <= kappa0 vs kappa1 via the large-sample variance
    of kappa for 2 raters / K categories (Fleiss, Cohen & Everitt 1969, simplified binary-marginal form).
"""
from __future__ import annotations

import itertools
from typing import Dict, Sequence

import numpy as np
from scipy.stats import norm


def repeatability(groups: Sequence[Sequence[float]], log: bool = True) -> Dict[str, float]:
    """groups: list of repeated measurements per session/subject (e.g. tau_rec in seconds)."""
    g = [np.log(np.asarray(x, float)) if log else np.asarray(x, float) for x in groups if len(x) >= 2]
    k = np.array([x.size for x in g])
    N, a = k.sum(), len(g)
    grand = np.concatenate(g).mean()
    ss_w = sum(((x - x.mean()) ** 2).sum() for x in g)
    ss_b = sum(x.size * (x.mean() - grand) ** 2 for x in g)
    ms_w = ss_w / (N - a)
    ms_b = ss_b / max(a - 1, 1)
    k0 = (N - (k**2).sum() / N) / max(a - 1, 1)
    sw = float(np.sqrt(ms_w))
    out = {"n_sessions": a, "n_tests": int(N), "s_w": sw, "RC": 1.96 * np.sqrt(2) * sw,
           "ICC": float((ms_b - ms_w) / (ms_b + (k0 - 1) * ms_w)) if a > 1 else np.nan}
    if log:
        out["CV_within"] = float(np.sqrt(np.exp(sw**2) - 1))
        out["RC_ratio"] = float(np.exp(out["RC"]))     # multiplicative: 95 % of retest ratios within [1/RC, RC]
    return out


def bland_altman(a: Sequence[float], b: Sequence[float]) -> Dict[str, float]:
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    n = d.size
    m, s = d.mean(), d.std(ddof=1)
    lo, hi = m - 1.96 * s, m + 1.96 * s
    se_bias = s / np.sqrt(n)
    se_loa = s * np.sqrt(1 / n + 1.96**2 / (2 * (n - 1)))
    t = 1.96 if n > 60 else float(__import__("scipy.stats", fromlist=["t"]).t.ppf(0.975, n - 1))
    # proportional bias: slope of difference vs mean
    slope = float(np.polyfit((a + b) / 2, d, 1)[0]) if n > 2 else np.nan
    return {"n": n, "bias": m, "bias_ci": (m - t * se_bias, m + t * se_bias), "sd_diff": s,
            "loa_low": lo, "loa_high": hi, "loa_low_ci": (lo - t * se_loa, lo + t * se_loa),
            "loa_high_ci": (hi - t * se_loa, hi + t * se_loa), "proportional_bias_slope": slope}


def paired_permutation(before: Sequence[float], after: Sequence[float], log: bool = True,
                       n_mc: int = 20000, rng=None) -> Dict[str, float]:
    """Sign-flip permutation test of the mean paired difference (exact for n <= 16)."""
    rng = np.random.default_rng(0) if rng is None else rng
    x, y = np.asarray(before, float), np.asarray(after, float)
    d = (np.log(y) - np.log(x)) if log else (y - x)
    n = d.size
    obs = abs(d.mean())
    if n <= 16:
        signs = np.array(list(itertools.product([-1, 1], repeat=n)))
    else:
        signs = rng.choice([-1, 1], size=(n_mc, n))
    null = np.abs((signs * d).mean(1))
    p = float((np.sum(null >= obs - 1e-12)) / null.size)
    boots = rng.choice(d, size=(5000, n), replace=True).mean(1)
    ci = np.percentile(boots, [2.5, 97.5])
    out = {"n": n, "mean_diff": float(d.mean()), "p_value": p, "ci95": (float(ci[0]), float(ci[1]))}
    if log:
        out["ratio"] = float(np.exp(d.mean()))
        out["ratio_ci95"] = (float(np.exp(ci[0])), float(np.exp(ci[1])))
    return out


def n_bland_altman(rel_halfwidth: float = 0.3, conf: float = 0.95) -> int:
    """Smallest n with CI half-width of each LoA <= rel_halfwidth * s_d."""
    z = norm.ppf(0.5 + conf / 2)
    for n in range(5, 100000):
        if z * np.sqrt(1 / n + 1.96**2 / (2 * (n - 1))) <= rel_halfwidth:
            return n
    return -1


def kappa_se(kappa: float, p_pos: float, n: int) -> float:
    """Large-sample SE of Cohen's kappa for 2 raters, binary outcome with equal marginals p_pos."""
    pe = p_pos**2 + (1 - p_pos) ** 2
    po = kappa * (1 - pe) + pe
    return float(np.sqrt(po * (1 - po) / (n * (1 - pe) ** 2)))


def n_kappa(kappa0: float = 0.6, kappa1: float = 0.8, p_pos: float = 0.43, alpha: float = 0.05,
            power: float = 0.8) -> int:
    """n to show kappa > kappa0 when the true kappa is kappa1 (one-sided), binary IP-vs-not."""
    za, zb = norm.ppf(1 - alpha), norm.ppf(power)
    for n in range(10, 100000):
        if (kappa1 - kappa0) >= za * kappa_se(kappa0, p_pos, n) + zb * kappa_se(kappa1, p_pos, n):
            return n
    return -1
