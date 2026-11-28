"""Experiment 22: is the v0.6 tipping model only good on the simulator it was fitted to?

Both prior sets were fitted on the default simulator (training seed 1001). Here they forecast fresh patients
(seed 22) from simulators that differ from it in ways the shape model could have latched onto:

    default            the training configuration
    slow_follower      vascular-tone follower twice as slow (gamma 0.4): more saturation far from the fold
    fast_follower      follower twice as fast (gamma 1.6): closer to the pure square-root law
    strong_coupling    x <- y coupling c = 1.0 instead of 0.5
    fast_drift         control parameter drifts twice as fast: shorter decline, shorter plateau-to-fold
    noisy_tests        test-to-test physiological variability doubled
    level_hypothesis   H_level: recovery rate falls linearly with severity, no square-root shape at all

Tests are fitted as the monitor does (personal prior after 10 valid tests); the alarm rule is the v0.5 one for
both prior sets, so only the forecaster differs.

    python experiments/exp22_forecaster_robustness.py [n_workers]
"""
from __future__ import annotations

import dataclasses
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp10_empirical_bayes import evaluate  # noqa: E402
from seprx.ews.empirical_bayes import load_priors  # noqa: E402
from seprx.ews.tipping import TippingPrior  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.physio.systemic import SystemicModel  # noqa: E402

OUT = ROOT / "docs" / "results"
VARIANTS = {"default": {}, "slow_follower": {"systemic": SystemicModel(gamma=0.4)},
            "fast_follower": {"systemic": SystemicModel(gamma=1.6)},
            "strong_coupling": {"systemic": SystemicModel(c=1.0)}, "fast_drift": {"drift_x": 2.0},
            "noisy_tests": {"test_jitter": 0.16}, "level_hypothesis": {"hypothesis": "level"}}


def cohort(n, variant, seed=22):
    kw = dict(VARIANTS[variant])
    drift_x = kw.pop("drift_x", 1.0)
    rng = np.random.default_rng(seed)
    pts = []
    for septic in (True, False):
        for _ in range(n):
            pt = random_patient(rng, septic=septic, **kw)
            if drift_x != 1.0:
                pt = dataclasses.replace(pt, drift_per_h=pt.drift_per_h * drift_x)
            pts.append((septic, pt))
    return pts


def _fit_patient(args):
    from seprx.signal.vot import fit_series
    septic, pt = args
    shock = pt.shock_time
    t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
    hours = np.arange(0.0, t_end + 1e-9, 1.0)
    fits = fit_series([pt.vot_record(float(th)) for th in hours], 10)
    return septic, shock, t_end, list(zip(hours.tolist(), fits))


def main(workers=8, n=30):
    tip5, base5 = load_priors(OUT / "eb_prior_v05.json")
    timing5 = TippingPrior(**json.load(open(OUT / "eb_prior_v05.json"))["timing_prior"])
    tip6, base6 = load_priors(OUT / "eb_prior.json")
    res = {}
    for v in VARIANTS:
        t0 = time.time()
        with ProcessPoolExecutor(workers) as ex:
            fitted = list(ex.map(_fit_patient, cohort(n, v), chunksize=1))
        res[v] = {"n_septic": sum(c[0] for c in fitted), "n_stable": sum(not c[0] for c in fitted),
                  "v0.5": evaluate(fitted, tip5, base5, timing=timing5), "v0.6": evaluate(fitted, tip6, base6)}
        print(v, f"{time.time() - t0:.0f}s", json.dumps({k: {m: round(x, 3) for m, x in res[v][k].items()
                                                              if isinstance(x, float)}
                                                          for k in ("v0.5", "v0.6")}), flush=True)
        json.dump(res, open(OUT / "exp22_forecaster_robustness.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
