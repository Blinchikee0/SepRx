"""Experiment 13: do the VOT standard errors give intervals with the right coverage?

Fits clean simulated records with the Laplace SE and with the parametric bootstrap SE and counts how
often the true log k_rec falls inside the 68% and 95% intervals.

    python experiments/exp13_vot_uncertainty.py [n_records]
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.physio.patient import VirtualPatient  # noqa: E402
from seprx.signal.vot import fit_vot  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results"


def main(n=100, n_boot=30):
    z = {"laplace": [], "bootstrap": []}
    t0 = time.time()
    for i in range(n):
        rec = VirtualPatient(seed=500 + i, p_motion=0, p_incomplete=0).vot_record(0.0)
        truth = np.log(rec.meta["k_rec_true"])
        for se in z:
            f = fit_vot(rec, se=se, n_boot=n_boot)
            if np.isfinite(f.log_k_se) and f.log_k_se > 0:
                z[se].append((np.log(f.k_rec) - truth) / f.log_k_se)
        if (i + 1) % 20 == 0:
            print(f"{i + 1}/{n}  {time.time() - t0:.0f}s", flush=True)
    res = {}
    for se, v in z.items():
        v = np.abs(np.array(v))
        res[se] = {"n": int(v.size), "cov68": float(np.mean(v <= 1.0)), "cov95": float(np.mean(v <= 1.96)),
                   "median_abs_z": float(np.median(v))}
    json.dump(res, open(OUT / "exp13_vot_uncertainty.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
