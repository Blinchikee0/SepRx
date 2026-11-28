"""Experiment 23: skin type crossed with physiology, and the second basin of the VOT fit.

Experiment 8 used one default person per skin type. Here every phototype I-VI gets 20 people with random
physiology (random_patient, stable, no motion), 10 tests to build the personal prior and 6 later tests to score.
The recovery rate is fitted from the default start only (v0.5) and with the extra start from a long hyperaemia
(v0.6, `fit_vot(multistart=True)`), each with the population prior and with the personal prior.

    python experiments/exp23_skin_physiology.py [people_per_phototype] [n_workers]
"""
from __future__ import annotations

import dataclasses
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seprx.physio.patient import random_patient  # noqa: E402

OUT = ROOT / "docs" / "results"


def _person(args):
    from seprx.signal.vot import fit_vot, patient_prior
    ph, pt = args
    base = [pt.vot_record(0.0) for _ in range(10)]
    later = [pt.vot_record(1.0 + j) for j in range(6)]
    out = {}
    for ms in (False, True):
        pp = patient_prior(base, multistart=ms)
        for tag, prior in (("population", None), ("personal", pp)):
            err = []
            for rec in later:
                f = fit_vot(rec, multistart=ms) if prior is None else fit_vot(rec, prior=prior, multistart=ms)
                if f.ok:
                    err.append(float(np.log(f.k_rec / rec.meta["k_rec_true"])))
            out[f"{'v0.6' if ms else 'v0.5'}_{tag}"] = err
    return ph, out


def main(n=20, workers=4):
    rng = np.random.default_rng(23)
    jobs = []
    for ph in range(1, 7):
        for _ in range(n):
            pt = random_patient(rng, septic=False, p_motion=0, p_incomplete=0)
            jobs.append((ph, dataclasses.replace(pt, phototype=ph)))
    with ProcessPoolExecutor(workers) as ex:
        people = list(ex.map(_person, jobs, chunksize=1))
    res = {}
    for arm in ("v0.5_population", "v0.5_personal", "v0.6_population", "v0.6_personal"):
        res[arm] = {}
        for ph in range(1, 7):
            per = [o[arm] for p, o in people if p == ph and o[arm]]
            e = np.concatenate(per)
            bias = np.array([np.mean(x) for x in per])
            res[arm][str(ph)] = {"rmse": float(np.sqrt(np.mean(e ** 2))), "median_abs": float(np.median(np.abs(e))),
                                 "worst_person_bias": float(bias[np.argmax(np.abs(bias))]),
                                 "people_with_bias_over_5pct": int(np.sum(np.abs(bias) > 0.05)), "n_people": len(per)}
        e_all = np.concatenate([o[arm] for _, o in people if o[arm]])
        res[arm]["all"] = {"rmse": float(np.sqrt(np.mean(e_all ** 2))), "median_abs": float(np.median(np.abs(e_all))),
                           "p99_abs": float(np.percentile(np.abs(e_all), 99))}
        print(arm, json.dumps({k: {m: round(x, 4) if isinstance(x, float) else x for m, x in v.items()}
                               for k, v in res[arm].items()}), flush=True)
    json.dump(res, open(OUT / "exp23_skin_physiology.json", "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]) if a else 20, int(a[1]) if len(a) > 1 else 4)
