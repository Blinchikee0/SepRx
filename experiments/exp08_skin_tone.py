"""Experiment 8: skin-tone bias: absolute StO2 vs. the dynamic read-out k_rec.

NIRS / pulse oximetry are known to be biased on darker skin.  Hypothesis: a *rate*
(k_rec, from the shape of the recovery) is much less affected than an absolute level
(baseline StO2), because a multiplicative/offset optical bias largely cancels in a rate.
(Toy optics: melanin modelled as homogeneous excess absorption, see seprx.physio.nirs.)

Run:  python experiments/exp08_skin_tone.py
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.physio.patient import VirtualPatient  # noqa: E402
from seprx.signal.vot import fit_vot, patient_prior  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"


def main(n=40):
    rows = []
    for ph in range(1, 7):
        pt = VirtualPatient(phototype=ph, seed=100 + ph, p_motion=0, p_incomplete=0, test_jitter=0.0)
        pp = patient_prior([pt.vot_record(0.0) for _ in range(10)])     # v0.4: the person's own first tests
        kb, kp, sb = [], [], []
        for _ in range(n):
            rec = pt.vot_record(0.0)
            f = fit_vot(rec)
            kb.append(f.k_rec / rec.meta["k_rec_true"] - 1)
            kp.append(fit_vot(rec, prior=pp).k_rec / rec.meta["k_rec_true"] - 1)
            sb.append(f.features["s_base"] - pt.micro.s_base)
        rows.append({"phototype": ph, "k_rec_rel_bias": float(np.mean(kb)), "k_rec_rel_sd": float(np.std(kb)),
                     "k_rec_rel_bias_personal": float(np.mean(kp)), "k_rec_rel_sd_personal": float(np.std(kp)),
                     "sto2_abs_bias_pts": float(100 * np.mean(sb))})
        print(rows[-1])
    json.dump(rows, open(OUT / "results" / "exp08.json", "w"), indent=1)


if __name__ == "__main__":
    main()
