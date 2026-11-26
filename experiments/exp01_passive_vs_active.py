"""Experiment 1 — Is active probing really better than passive critical-slowing-down indicators?

Part A: Cramér–Rao bounds (exact Fisher information, see seprx.ews.fisher)
         passive 1 h and 6 h windows vs. ONE 2-min active probe, as lambda -> 0,
         in two regimes: (i) fixed stationary variance, (ii) fixed noise intensity D
         (variance grows ∝ 1/|lambda| as critical slowing predicts).
Part B: Monte-Carlo robustness to the confounds that occur at the bedside:
         ideal OU / non-stationary noise D(t) / coloured forcing / lambda drifting in the window.

Run:  python experiments/exp01_passive_vs_active.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from scipy.optimize import curve_fit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.ews.fisher import compare  # noqa: E402
from seprx.ews.passive import ar1_noise_robust, ar1_ols, phi_to_lambda  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"
SD_STAT = 0.005      # 0.5 % StO2 stationary fluctuation at the healthy state
S_OBS = 0.002        # 0.2 % measurement noise
A_PROBE = 0.15       # 15 % desaturation by the occlusion
LAM_REF = -0.08


def part_a():
    lams = -np.geomspace(0.08, 0.004, 9)
    rows = []
    for regime in ("fixed_variance", "fixed_D"):
        for lam in lams:
            D = SD_STAT**2 * (abs(lam) if regime == "fixed_variance" else abs(LAM_REF))
            r1 = compare(lam, D, S_OBS**2, 1.0, 3600, A_PROBE, 0.1, 120)
            r6 = compare(lam, D, S_OBS**2, 1.0, 6 * 3600, A_PROBE, 0.1, 120)
            rows.append({"regime": regime, "lambda": lam, "passive_1h": r1["passive_rel_sd"],
                         "passive_6h": r6["passive_rel_sd"], "active_1probe": r1["active_rel_sd"]})
    return rows


def simulate(scenario, lam, T, dt, rng, x0=0.0, A=0.0):
    n = int(T / dt)
    x = np.empty(n)
    x[0] = x0 + A
    xi = 0.0
    tau_c = 60.0
    D0 = SD_STAT**2 * abs(LAM_REF)
    # coloured forcing  dx = lam x dt + xi dt,  dxi = -xi/tau_c dt + sqrt(2 s2/tau_c) dW,
    # with s2 chosen so that var(x) equals the white-noise case: var = s2 tau_c / (|lam|(1+|lam| tau_c))
    s2_xi = (D0 / abs(lam)) * abs(lam) * (1 + abs(lam) * tau_c) / tau_c
    for k in range(1, n):
        t = k * dt
        l = lam
        if scenario == "drift":
            l = -0.03 + 0.02 * t / T if A == 0 else lam
        D = D0
        if scenario == "nonstationary_D":
            D *= 4.0 if (int(t // 600) % 2) else 0.25
        if scenario == "coloured":
            xi += -xi / tau_c * dt + np.sqrt(2 * s2_xi / tau_c * dt) * rng.standard_normal()
            incr = xi * dt
        else:
            incr = np.sqrt(2 * D * dt) * rng.standard_normal()
        x[k] = x[k - 1] + l * x[k - 1] * dt + incr
    return x + S_OBS * rng.standard_normal(n)


def part_b(n_rep=120, seed=1):
    rng = np.random.default_rng(seed)
    lam = -0.02
    res = {}
    for sc in ("ideal", "nonstationary_D", "coloured", "drift"):
        est = {"passive_AR1_OLS": [], "passive_gamma2/gamma1": [], "active_fit": []}
        truth = lam if sc != "drift" else -0.01      # quantity of interest = the *current* lambda
        for _ in range(n_rep):
            y = simulate(sc, lam, 3600.0, 1.0, rng)
            est["passive_AR1_OLS"].append(phi_to_lambda(ar1_ols(y), 1.0))
            est["passive_gamma2/gamma1"].append(phi_to_lambda(ar1_noise_robust(y), 1.0))
            ya = simulate(sc, truth, 120.0, 0.1, rng, A=A_PROBE)
            t = np.arange(ya.size) * 0.1
            try:
                p, _ = curve_fit(lambda tt, a, l, c: a * np.exp(l * tt) + c, t, ya, p0=[A_PROBE, -0.03, 0.0],
                                 bounds=([0, -1, -0.1], [1, 0, 0.1]))
                est["active_fit"].append(p[1])
            except RuntimeError:
                est["active_fit"].append(np.nan)
        res[sc] = {}
        for k, v in est.items():
            v = np.asarray(v, float)
            v = v[np.isfinite(v)]
            res[sc][k] = {"rel_bias": float(np.mean(v) / truth - 1), "rel_rmse": float(np.sqrt(np.mean((v / truth - 1) ** 2))),
                          "n": int(v.size)}
    return res


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = part_a()
    b = part_b()
    (OUT / "results").mkdir(parents=True, exist_ok=True)
    json.dump({"crlb": a, "robustness": b}, open(OUT / "results" / "exp01.json", "w"), indent=1)

    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    for i, regime in enumerate(("fixed_variance", "fixed_D")):
        rr = [r for r in a if r["regime"] == regime]
        x = [abs(r["lambda"]) for r in rr]
        ax[i].loglog(x, [r["passive_1h"] for r in rr], "o-", label="passive, 1 h window")
        ax[i].loglog(x, [r["passive_6h"] for r in rr], "s-", label="passive, 6 h window")
        ax[i].loglog(x, [r["active_1probe"] for r in rr], "^-", label="active, ONE 2-min probe")
        ax[i].invert_xaxis()
        ax[i].set(xlabel="|lambda| (1/s)  -> towards tipping", ylabel="CRLB relative SD of lambda",
                  title=("A: stationary variance fixed" if i == 0 else "A: noise intensity D fixed"))
        ax[i].legend(fontsize=8)
        ax[i].grid(alpha=0.3, which="both")
    scen = list(b)
    meth = list(b[scen[0]])
    w = 0.25
    for j, m in enumerate(meth):
        ax[2].bar(np.arange(len(scen)) + (j - 1) * w, [abs(b[s][m]["rel_bias"]) for s in scen], w, label=m)
    ax[2].set_xticks(np.arange(len(scen)))
    ax[2].set_xticklabels(scen, rotation=15, fontsize=8)
    ax[2].set(ylabel="|relative bias| of lambda", title="B: robustness (Monte Carlo)", yscale="log")
    ax[2].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "exp01_passive_vs_active.png", dpi=130)

    print("Part A (relative SD):")
    for r in a:
        print(f"  {r['regime']:15s} lambda={r['lambda']:+.4f}  passive1h={r['passive_1h']:.3f}  "
              f"passive6h={r['passive_6h']:.3f}  active={r['active_1probe']:.3f}")
    print("Part B (relative bias / RMSE):")
    for s in b:
        print("  " + s + ": " + ", ".join(f"{m}: {v['rel_bias']:+.2f}/{v['rel_rmse']:.2f}" for m, v in b[s].items()))


if __name__ == "__main__":
    main()
