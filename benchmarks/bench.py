"""Speed + accuracy benchmark of SepRx (fixed seeds) — run before/after a change and compare.

    python benchmarks/bench.py <tag>        -> benchmarks/results_<tag>.json
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

OUT = pathlib.Path(__file__).resolve().parent


def timed(fn, repeat=3):
    best = np.inf
    out = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = fn()
        best = min(best, time.perf_counter() - t0)
    return best, out


def speed():
    from seprx.endotype.synth import AssayConfig, sample_cohort
    from seprx.ews.adaptive import expected_information_gain
    from seprx.ews.cusum import BaselineCUSUM
    from seprx.ews.tipping import TippingForecaster
    from seprx.physio.patient import VirtualPatient
    from seprx.pipeline.closed_loop import SepRxMonitor
    from seprx.signal.vot import fit_vot

    r = {}
    pt = VirtualPatient(mu0=0.0, drift_per_h=0.02, onset_h=6, seed=3)
    recs = [pt.vot_record(float(h)) for h in range(20)]
    r["fit_vot_s"] = timed(lambda: [fit_vot(x) for x in recs], 1)[0] / len(recs)
    r["cusum_init_s"] = timed(lambda: BaselineCUSUM(), 1)[0]

    def run(check):
        mon = SepRxMonitor(check_consistency=check)
        for h, x in enumerate(recs):
            mon.ingest(float(h), x)
    r["monitor_per_test_s"] = timed(lambda: run(True), 1)[0] / len(recs)
    r["monitor_per_test_noconsistency_s"] = timed(lambda: run(False), 1)[0] / len(recs)
    rng = np.random.default_rng(0)
    t = np.arange(40.0)
    k = 0.07 * (0.3 + 0.7 * np.sqrt(np.clip(45 - t, 0, None) / 45)) * np.exp(0.03 * rng.standard_normal(40))
    se = np.full(40, 0.03)
    fc = TippingForecaster()
    r["posterior_s"] = timed(lambda: fc.posterior(t, k, se, 39.0))[0]
    r["eig_s"] = timed(lambda: expected_information_gain(fc, t, k, se, 39.0), 1)[0]
    r["cohort200_s"] = timed(lambda: sample_cohort(200, np.random.default_rng(0), AssayConfig(n_cells=500)), 1)[0]
    try:
        from seprx.data.mimic import hourly_vitals, run_study, shock_onsets, synthetic_mimic
        stays, long, s3, vaso, lac = synthetic_mimic(40, seed=1)

        def mim():
            onset = shock_onsets(s3, vaso, lac, stays)
            return run_study(hourly_vitals(long, stays), onset)
        r["mimic40_s"] = timed(mim, 1)[0]
    except ImportError:
        pass
    return r


def acc_vot(n=150, seed=7):
    """k_rec relative error and SE calibration over the physiological range."""
    from seprx.physio.patient import random_patient
    from seprx.signal.vot import fit_vot
    rng = np.random.default_rng(seed)
    err, z = [], []
    while len(err) < n:
        pt = random_patient(rng, septic=True, p_motion=0.0, p_incomplete=0.0)
        th = float(rng.uniform(0, max(1.0, min(pt.shock_time - 1, 60))))
        rec = pt.vot_record(th)
        f = fit_vot(rec)
        if not f.ok:
            continue
        kt = rec.meta["k_rec_true"]
        err.append(np.log(f.k_rec / kt))
        z.append(np.log(f.k_rec / kt) / f.log_k_se)
    err, z = np.array(err), np.array(z)
    return {"vot_logk_rmse": float(np.sqrt(np.mean(err**2))), "vot_logk_bias": float(err.mean()),
            "vot_se_coverage95": float(np.mean(np.abs(z) < 1.96)), "vot_z_sd": float(np.std(z))}


def acc_forecast(n=30, seed=21, H=12.0, priors=None):
    """Brier / log-loss / AUROC of P(shock within H) evaluated hourly; time-to-shock error; alarms."""
    from sklearn.metrics import roc_auc_score
    from seprx.physio.patient import random_patient
    from seprx.pipeline.closed_loop import SepRxMonitor
    rng = np.random.default_rng(seed)
    P, Y, ttt_err, leads, fa, days = [], [], [], [], 0, 0.0
    for septic in (True, False):
        for _ in range(n):
            pt = random_patient(rng, septic=septic)
            shock = pt.shock_time
            t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
            if priors is None:
                mon = SepRxMonitor(check_consistency=False)
            else:
                from seprx.ews.cusum import BaselineCUSUM
                from seprx.ews.tipping import TippingForecaster
                mon = SepRxMonitor(forecaster=TippingForecaster(priors[0]), cusum=BaselineCUSUM(prior=priors[1]),
                                   check_consistency=False)
            for th in np.arange(0.0, t_end + 1e-9, 1.0):
                st = mon.ingest(float(th), pt.vot_record(float(th)))
                if st.p_tip and th >= 8:
                    P.append(st.p_tip[H])
                    Y.append(int(np.isfinite(shock) and shock - th <= H))
                    if np.isfinite(shock) and shock - th <= 24:
                        ttt_err.append(abs(st.ttt_q[1] - (shock - th)))
            if septic and mon.alarm_time is not None:
                leads.append(shock - mon.alarm_time)
            if not septic:
                fa += mon.alarm_time is not None
                days += t_end / 24
    P, Y = np.clip(np.array(P), 1e-6, 1 - 1e-6), np.array(Y)
    return {"fc_brier": float(np.mean((P - Y) ** 2)),
            "fc_logloss": float(-np.mean(Y * np.log(P) + (1 - Y) * np.log(1 - P))),
            "fc_auroc": float(roc_auc_score(Y, P)),
            "fc_ttt_mae_h": float(np.median(ttt_err)),
            "alarm_sensitivity": float(len([l for l in leads if l > 0]) / n),
            "alarm_lead_median_h": float(np.median(leads)) if leads else None,
            "false_alarms_per_day": float(fa / days)}


def acc_endotype(n=1500, seed=0):
    from sklearn.metrics import balanced_accuracy_score, roc_auc_score
    from seprx.endotype.classical import ClassicalEndotyper
    from seprx.endotype.synth import AssayConfig, sample_cohort, to_matrix
    X, y, _ = to_matrix(sample_cohort(n, np.random.default_rng(seed), AssayConfig(n_cells=500)))
    a, b = int(0.5 * n), int(0.75 * n)
    m = ClassicalEndotyper().fit(X[:a], y[:a], X[a:b], y[a:b])
    p = m.predict_proba(X[b:])
    s = m.cp.predict_set(p)
    return {"endo_auroc": float(roc_auc_score(y[b:], p, multi_class="ovr")),
            "endo_balacc": float(balanced_accuracy_score(y[b:], p.argmax(1))),
            "endo_set_size": float(s.sum(1).mean()), "endo_discordant": float(np.mean(s[:, 0] & s[:, 1]))}


def main(tag):
    res = {"speed": speed()}
    print(json.dumps(res, indent=1))
    res["accuracy"] = {**acc_vot(), **acc_forecast(), **acc_endotype()}
    eb = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results" / "eb_prior.json"
    if eb.exists():
        from seprx.ews.empirical_bayes import load_priors
        res["accuracy_eb_priors"] = acc_forecast(priors=load_priors(eb))
        print(json.dumps(res["accuracy_eb_priors"], indent=1, default=float))
    json.dump(res, open(OUT / f"results_{tag}.json", "w"), indent=1, default=float)
    print(json.dumps(res["accuracy"], indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run")
