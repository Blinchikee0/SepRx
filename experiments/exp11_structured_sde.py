"""Experiment 11: structured vs. free latent neural SDE: is the recovery rate identifiable?

Same data, epochs and seeds for both models (data generator of experiment 6).  Read-outs:
  free        lambda_1 of the MLP drift along the posterior path after release (exp 6 read-out)
  structured  same path read-out, AND the eigenvalues of A(w) directly
              (fast = most negative -> reoxygenation, slow = least negative)
Metric: Spearman correlation with the true k_rec on held-out cycles (no k_rec labels in training).

Run:  python experiments/exp11_structured_sde.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import torch
from scipy.stats import spearmanr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp06_latent_sde import make_data  # noqa: E402
from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig, train_latent_sde  # noqa: E402

OUT = ROOT / "docs" / "results"


def readouts(model, Y, U):
    Yt = torch.as_tensor(Y, dtype=torch.float32)
    Ut = torch.as_tensor(U, dtype=torch.float32)
    zp, wm = model.posterior_path(Yt, Ut)
    i0, i1 = 61, 75                                   # 0.5 Hz, t_rel = 120 s -> [122 s, 150 s]
    lam_path = np.array([np.median(model.local_eigenvalues(zp[i, i0:i1], wm[i])) for i in range(zp.shape[0])]) / 10
    out = {"path": -lam_path}
    if model.cfg.structured:
        ev = model.linear_eigenvalues(wm).real / 10   # (B, z) sorted ascending
        out["A_fast"], out["A_slow"] = -ev[:, 0], -ev[:, -1]
    return out


VARIANTS = {"free": dict(structured=False), "structured_skew": dict(structured=True, skew=True),
            "structured_diag": dict(structured=True, skew=False),
            "structured_linear": dict(structured=True, skew=False, residual=False),
            "structured_diag_freebits": dict(structured=True, skew=False, free_bits_w=1.0),
            "free_freebits": dict(structured=False, free_bits_w=1.0),
            "structured_skew_freebits": dict(structured=True, skew=True, free_bits_w=1.0)}


def main(variants=("free", "structured_skew", "structured_diag"), n_train=192, n_test=64, epochs=150, seeds=(0, 1)):
    rng = np.random.default_rng(0)
    Y, U, K = make_data(n_train + n_test, rng)
    out_f = OUT / "exp11.json"
    res = json.load(open(out_f)) if out_f.exists() else {}
    for name in variants:
        for seed in seeds:
            torch.manual_seed(seed)
            m = LatentSDE(LatentSDEConfig(obs_dim=1, u_dim=1, z_dim=2, w_dim=2, ctx_dim=16, hidden=48, dt=0.2,
                                          **VARIANTS[name]))
            t0 = time.time()
            hist = train_latent_sde(m, Y[:n_train], U[:n_train], epochs=epochs, batch=32, lr=3e-3, kl_anneal=40, seed=seed)
            r = readouts(m, Y[n_train:], U[n_train:])
            sp = {k: float(spearmanr(v, K[n_train:]).statistic) for k, v in r.items()}
            res[f"{name}_seed{seed}"] = {"spearman": sp, "final_neg_elbo": float(hist[-1]), "train_s": time.time() - t0}
            print(name, seed, sp, f"-ELBO {hist[-1]:.1f}", f"{time.time() - t0:.0f}s", flush=True)
            json.dump(res, open(out_f, "w"), indent=1)


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("free", "structured_skew", "structured_diag"))
