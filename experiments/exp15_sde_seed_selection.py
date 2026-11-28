"""Experiment 15: make the latent SDE readout reliable by training several seeds and keeping the
ones that fit best on held-out data.

Model selection uses only the validation ELBO, never k_rec labels. Reports the Spearman
correlation of the readout with the true k_rec for every seed, for the best seed by validation
ELBO, and for the rank average of the top three.

    python experiments/exp15_sde_seed_selection.py [n_seeds] [variant] [n_train]

With n_train above 160 the extra training sequences come from a separate generator, so the validation
and test sets stay the same as in the default run.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import torch
from scipy.stats import rankdata, spearmanr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from exp06_latent_sde import make_data  # noqa: E402
from exp11_structured_sde import VARIANTS  # noqa: E402
from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig, train_latent_sde  # noqa: E402

OUT = ROOT / "docs" / "results"
CACHE = ROOT / "benchmarks" / ".cache"


@torch.no_grad()
def readouts(model, Y, U, i0=61, i1=75):
    """Three label-free readouts over the early recovery window [t_rel + 2 s, t_rel + 30 s] (0.5 Hz)."""
    zp, wm = model.posterior_path(torch.as_tensor(Y, dtype=torch.float32), torch.as_tensor(U, dtype=torch.float32))
    slow, observed, sim = [], [], []
    for i in range(zp.shape[0]):
        with torch.enable_grad():
            slow.append(np.median(model.local_eigenvalues(zp[i, i0:i1], wm[i])))
            observed.append(np.median(model.observed_eigenvalues(zp[i, i0:i1], wm[i], zp[i, -1])))
        sim.append(model.simulated_rate(zp[i, i0], wm[i]))
    return {"slowest_mode": -np.array(slow), "observed_mode": -np.array(observed), "simulated_rate": np.array(sim)}


def _ranks(x):
    x = np.asarray(x, float)
    return rankdata(np.where(np.isfinite(x), x, np.nanmedian(x)))


@torch.no_grad()
def val_elbo(model, Y, U, n_samples=8, reps=4):
    Yt, Ut = torch.as_tensor(Y, dtype=torch.float32), torch.as_tensor(U, dtype=torch.float32)
    return float(np.mean([model.elbo(Yt, Ut, n_samples=n_samples)[0].item() for _ in range(reps)]))


def main(n_seeds=8, variant="free_freebits", n_train=160, n_val=32, n_test=64, epochs=150):
    base = 160
    Y, U, K = make_data(base + n_val + n_test, np.random.default_rng(0))
    va, te = slice(base, base + n_val), slice(base + n_val, None)
    Ytr, Utr = Y[:base], U[:base]
    if n_train > base:
        Ye, Ue, _ = make_data(n_train - base, np.random.default_rng(1))
        Ytr, Utr = np.concatenate([Ytr, Ye]), np.concatenate([Utr, Ue])
    tag = "" if n_train == base else f"_n{n_train}"
    runs = []
    for seed in range(n_seeds):
        torch.manual_seed(seed)
        m = LatentSDE(LatentSDEConfig(obs_dim=1, u_dim=1, z_dim=2, w_dim=2, ctx_dim=16, hidden=48, dt=0.2,
                                      **VARIANTS[variant]))
        t0 = time.time()
        ck = CACHE / f"exp15_{variant}_seed{seed}_e{epochs}{tag}.pt"
        if ck.exists():
            m.load_state_dict(torch.load(ck))
        else:
            train_latent_sde(m, Ytr, Utr, epochs=epochs, batch=32, lr=3e-3, kl_anneal=40, seed=seed)
            CACHE.mkdir(parents=True, exist_ok=True)
            torch.save(m.state_dict(), ck)
        torch.manual_seed(1000 + seed)
        v = val_elbo(m, Y[va], U[va])
        r = readouts(m, Y[te], U[te])
        rho = {k: float(spearmanr(x, K[te], nan_policy="omit").statistic) for k, x in r.items()}
        runs.append({"seed": seed, "val_elbo": v, "spearman": rho, "values": {k: x.tolist() for k, x in r.items()}})
        print(f"seed {seed}: val ELBO {v:8.2f}  " + "  ".join(f"{k} {x:+.3f}" for k, x in rho.items())
              + f"  {time.time() - t0:.0f}s", flush=True)

    order = np.argsort([-r["val_elbo"] for r in runs])
    res = {"variant": variant, "n_seeds": n_seeds, "n_train": n_train,
           "per_seed": [{k: r[k] for k in ("seed", "val_elbo", "spearman")} for r in runs]}
    for key in runs[0]["spearman"]:
        rhos = np.array([r["spearman"][key] for r in runs])
        top3 = np.mean([_ranks(runs[i]["values"][key]) for i in order[:3]], axis=0)
        res[key] = {"mean_over_seeds": float(rhos.mean()), "min_over_seeds": float(rhos.min()),
                    "best_val_elbo_seed": float(runs[order[0]]["spearman"][key]),
                    "top3_val_elbo_rank_average": float(spearmanr(top3, K[te]).statistic),
                    "corr_val_elbo_vs_spearman": float(spearmanr([r["val_elbo"] for r in runs], rhos).statistic)}
    json.dump(res, open(OUT / f"exp15_sde_seed_selection_{variant}{tag}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_seed"}, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]) if a else 8, a[1] if len(a) > 1 else "free_freebits", int(a[2]) if len(a) > 2 else 160)
