"""Experiment 9 — are the 'time-to-shock' intervals on the doctor's screen honest?

The Bayesian sqrt-law forecaster gives a credible interval for the time to tipping, but it models the
*fold* time, while the clinical event is the *observed shock* (which in the fold model follows the fold
with a delay, and earlier under noise-induced escape).  We therefore conformalise the posterior
10–90 % interval with CQR on a calibration cohort and check coverage on a separate test cohort.

Run:  python experiments/exp09_calibrated_time_to_tip.py [n_per_split]
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.conformal.regression import CQR  # noqa: E402
from seprx.ews.tipping import TippingForecaster  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.signal.vot import fit_vot  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


def collect(n, seed, horizon_eval=(3, 24)):
    """(q10, q90, true time-to-shock) at evaluation times where shock is 3–24 h ahead."""
    rng = np.random.default_rng(seed)
    fc = TippingForecaster()
    rows = []
    while len({r[3] for r in rows}) < n:
        pt = random_patient(rng, septic=True)
        pid = int(rng.integers(1e9))
        shock = pt.shock_time
        if not np.isfinite(shock) or shock > 70:
            continue
        T, K, S = [], [], []
        for th in np.arange(0.0, shock - 0.5, 1.0):
            f = fit_vot(pt.vot_record(float(th)))
            if f.ok:
                T.append(th), K.append(f.k_rec), S.append(f.log_k_se)
            ttt = shock - th
            if len(T) >= 8 and horizon_eval[0] <= ttt <= horizon_eval[1] and int(th) % 3 == 0:
                post = fc.posterior(np.array(T), np.array(K), np.array(S), float(th))
                q10, q50, q90 = post.time_to_tip_quantiles((0.1, 0.5, 0.9))
                rows.append((q10, q90, ttt, pid, q50, post.p_no_tip))
    return np.array(rows, float)


def main(n=40):
    cal = collect(n, 101)
    test = collect(n, 202)
    raw_cov = float(np.mean((test[:, 2] >= test[:, 0]) & (test[:, 2] <= test[:, 1])))
    cqr = CQR(alpha=0.2).fit(cal[:, 2], cal[:, 0], cal[:, 1])
    lo, hi = cqr.interval(test[:, 0], test[:, 1])
    conf_cov = float(np.mean((test[:, 2] >= lo) & (test[:, 2] <= hi)))
    res = {"n_eval_cal": int(cal.shape[0]), "n_eval_test": int(test.shape[0]),
           "nominal": 0.8, "raw_bayes_coverage": raw_cov, "cqr_coverage": conf_cov,
           "cqr_margin_h": float(cqr.Q),
           "raw_median_width_h": float(np.median(test[:, 1] - test[:, 0])),
           "cqr_median_width_h": float(np.median(hi - lo)),
           "median_abs_error_q50_h": float(np.median(np.abs(test[:, 4] - test[:, 2])))}
    json.dump(res, open(OUT / "results" / "exp09.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
