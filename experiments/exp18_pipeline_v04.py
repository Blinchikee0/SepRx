"""Experiment 18: the whole monitoring pipeline with personal-prior fits and re-learned empirical-Bayes priors.

Same virtual patients and records as experiment 10 (training seed 1001, test seed 21). Two pipelines:
  v0.3  every test fitted with the population prior, priors learned on those fits (as in exp10);
  v0.4  tests fitted with a personal prior after the first 10 valid ones, priors re-learned on those fits.
Both use the combined forecaster (tempered model for probabilities, narrow model for timing) and the CUSUM
baseline prior. Writes docs/results/exp18.json and the v0.4 priors to docs/results/eb_prior.json.

    python experiments/exp18_pipeline_v04.py
"""
from __future__ import annotations

import dataclasses
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp10_empirical_bayes import cached, evaluate  # noqa: E402
from seprx.ews.empirical_bayes import fit_baseline_prior, fit_tipping_prior, save_priors, simulate_training_series  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402
from seprx.signal.vot import fit_series  # noqa: E402

OUT = ROOT / "docs" / "results"


def test_cohort(n, seed=21, personal_prior_after=0):
    rng = np.random.default_rng(seed)
    cohort = []
    for septic in (True, False):
        for _ in range(n):
            pt = random_patient(rng, septic=septic)
            shock = pt.shock_time
            t_end = min(72.0, shock - 0.5) if np.isfinite(shock) else 72.0
            hours = np.arange(0.0, t_end + 1e-9, 1.0)
            fits = fit_series([pt.vot_record(float(th)) for th in hours], personal_prior_after)
            cohort.append((septic, shock, t_end, list(zip(hours.tolist(), fits))))
    return cohort


def pipeline(train, test):
    tip, cv = fit_tipping_prior(train, return_cv=True)
    base = fit_baseline_prior(train)
    timing = dataclasses.replace(fit_tipping_prior(train, tune_p=False), p_no_tip=tip.p_no_tip)
    res = evaluate(test, tip, base, timing=timing)
    return res, tip, base, timing, cv


def main(n_train=60, n_test=30):
    out = {}
    priors = {}
    for tag, ppa in (("v0.3_population_prior", 0), ("v0.4_personal_prior", 10)):
        t0 = time.time()
        train = cached(f"exp18_train_{n_train}_pp{ppa}",
                       lambda ppa=ppa: simulate_training_series(n_train, n_train, seed=1001, personal_prior_after=ppa))
        test = cached(f"exp18_test_{n_test}_pp{ppa}", lambda ppa=ppa: test_cohort(n_test, personal_prior_after=ppa))
        res, tip, base, timing, cv = pipeline(train, test)
        res["baseline_s_w"] = base.s_w
        res["sigma_phys"] = tip.sigma_phys
        res["fold_to_shock_delay_h"] = tip.shift_h
        out[tag] = res
        priors[tag] = (tip, base, timing, res["ttt_cqr_margin_h"])
        print(f"{tag}: {json.dumps(res, default=float)}  ({time.time() - t0:.0f}s)", flush=True)
    json.dump(out, open(OUT / "exp18.json", "w"), indent=1, default=float)
    tip, base, timing, margin = priors["v0.4_personal_prior"]
    save_priors(OUT / "eb_prior.json", tip, base)
    d = json.load(open(OUT / "eb_prior.json"))
    d["timing_prior"] = dataclasses.asdict(timing)
    d["ttt_cqr_margin_h"] = margin
    d["personal_prior_after"] = 10
    json.dump(d, open(OUT / "eb_prior.json", "w"), indent=1)


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
