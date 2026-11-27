"""Experiment 15b: pool the cached latent SDE models of several variants and select by validation ELBO.

Uses the models trained by exp15_sde_seed_selection.py (benchmarks/.cache/exp15_<variant>_seed<k>_e150.pt),
so nothing is retrained. Reports the Spearman correlation of the simulated-rate readout with k_rec for the best
k models by validation ELBO, pooled across variants.

    python experiments/exp15b_sde_pool.py free_freebits structured_skew_freebits
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import torch
from scipy.stats import spearmanr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp06_latent_sde import make_data  # noqa: E402
from exp11_structured_sde import VARIANTS  # noqa: E402
from exp15_sde_seed_selection import CACHE, OUT, _ranks, val_elbo  # noqa: E402
from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig  # noqa: E402


@torch.no_grad()
def simulated_rates(model, Y, U, i0=61):
    zp, wm = model.posterior_path(torch.as_tensor(Y, dtype=torch.float32), torch.as_tensor(U, dtype=torch.float32))
    return np.array([model.simulated_rate(zp[i, i0], wm[i]) for i in range(zp.shape[0])])


def main(variants, n_train=160, n_val=32, n_test=64, epochs=150, seeds=range(16)):
    rng = np.random.default_rng(0)
    Y, U, K = make_data(n_train + n_val + n_test, rng)
    va, te = slice(n_train, n_train + n_val), slice(n_train + n_val, None)
    pool = []
    for v in variants:
        for s in seeds:
            ck = CACHE / f"exp15_{v}_seed{s}_e{epochs}.pt"
            if not ck.exists():
                continue
            m = LatentSDE(LatentSDEConfig(obs_dim=1, u_dim=1, z_dim=2, w_dim=2, ctx_dim=16, hidden=48, dt=0.2,
                                          **VARIANTS[v]))
            m.load_state_dict(torch.load(ck))
            torch.manual_seed(1000 + s)
            r = simulated_rates(m, Y[te], U[te])
            pool.append({"variant": v, "seed": s, "val_elbo": val_elbo(m, Y[va], U[va]), "rates": r,
                         "spearman": float(spearmanr(r, K[te], nan_policy="omit").statistic)})
    order = np.argsort([-p["val_elbo"] for p in pool])
    res = {"variants": list(variants), "n_models": len(pool),
           "per_model": [{k: p[k] for k in ("variant", "seed", "val_elbo", "spearman")} for p in pool]}
    for k in (1, 3, 5, 8, len(pool)):
        avg = np.mean([_ranks(pool[i]["rates"]) for i in order[:k]], axis=0)
        res[f"top{k}_rank_average"] = float(spearmanr(avg, K[te]).statistic)
    json.dump(res, open(OUT / "exp15b_sde_pool.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_model"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["free_freebits", "structured_skew_freebits"])
