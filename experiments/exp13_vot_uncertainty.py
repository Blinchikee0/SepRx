"""Experiment 13: do the VOT standard errors give intervals with the right coverage?

Part A: one record per patient, population prior, Laplace vs parametric bootstrap SE.
Part B: the patient's own first tests set a personal prior for S_a and tau_h (patient_prior),
later tests are fitted with it. Patients differ in physiology and skin type, a share of them
are septic and drift. Settings of patient_prior were chosen on a different seed (7).

    python experiments/exp13_vot_uncertainty.py [n_records] [n_patients]
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.physio.patient import VirtualPatient, random_patient  # noqa: E402
from seprx.signal.vot import fit_vot, patient_prior  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results"


def summary(err, z):
    err, z = np.asarray(err), np.abs(np.asarray(z))
    return {"n": int(z.size), "rmse_logk": float(np.sqrt(np.mean(err**2))), "bias_logk": float(np.mean(err)),
            "cov68": float(np.mean(z <= 1.0)), "cov95": float(np.mean(z <= 1.96)), "median_abs_z": float(np.median(z))}


def part_a(n, n_boot=30):
    err = {"laplace": [], "bootstrap": []}
    z = {"laplace": [], "bootstrap": []}
    for i in range(n):
        rec = VirtualPatient(seed=500 + i, p_motion=0, p_incomplete=0).vot_record(0.0)
        truth = np.log(rec.meta["k_rec_true"])
        for se in z:
            f = fit_vot(rec, se=se, n_boot=n_boot)
            if np.isfinite(f.log_k_se) and f.log_k_se > 0:
                err[se].append(np.log(f.k_rec) - truth)
                z[se].append(err[se][-1] / f.log_k_se)
    return {se: summary(err[se], z[se]) for se in z}


def part_b(n_patients, n_base=10, n_later=10, seed=2026):
    rng = np.random.default_rng(seed)
    err = {"population_prior": [], "personal_prior": []}
    z = {"population_prior": [], "personal_prior": []}
    for _ in range(n_patients):
        pt = random_patient(rng, p_motion=0, p_incomplete=0)
        pp = patient_prior([pt.vot_record(0.0) for _ in range(n_base)])
        for j in range(n_later):
            rec = pt.vot_record(1.0 + 2.0 * j)
            truth = np.log(rec.meta["k_rec_true"])
            for key, f in (("population_prior", fit_vot(rec)), ("personal_prior", fit_vot(rec, prior=pp))):
                if f.ok:
                    err[key].append(np.log(f.k_rec) - truth)
                    z[key].append(err[key][-1] / f.log_k_se)
    return {k: summary(err[k], z[k]) for k in z}


def main(n=120, n_patients=60):
    t0 = time.time()
    res = {"A_single_record": part_a(n)}
    print(f"part A {time.time() - t0:.0f}s", flush=True)
    res["B_personal_prior"] = part_b(n_patients)
    print(f"part B {time.time() - t0:.0f}s", flush=True)
    json.dump(res, open(OUT / "exp13_vot_uncertainty.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
