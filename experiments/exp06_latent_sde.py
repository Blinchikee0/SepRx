"""Experiment 6 — does a latent neural SDE, trained only to reconstruct VOT dynamics under the
known cuff input, recover the recovery eigenvalue (without ever seeing k_rec labels)?

Data: VOT cycles from virtual patients at random times (k_rec spans healthy -> pre-shock).
Model: seprx.ml.latent_sde.LatentSDE with per-cycle static latent w.
Read-out: lambda_1(w) = max Re eig( df/dz ) at the resting fixed point (u = 0).
Check:   Spearman correlation of -lambda_1 with true k_rec on held-out cycles,
         plus a particle-filter pass with the learned prior SDE.

Run:  python experiments/exp06_latent_sde.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import torch
from scipy.stats import spearmanr

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from seprx.filtering.particle import particle_filter  # noqa: E402
from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig, train_latent_sde  # noqa: E402
from seprx.physio.patient import random_patient  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs"
DECIM = 20          # 10 Hz -> 0.5 Hz
DT_MODEL = 0.2      # model time unit = 10 s


def make_data(n, rng):
    Y, U, K = [], [], []
    while len(Y) < n:
        pt = random_patient(rng, septic=True, p_motion=0.0, p_incomplete=0.0)
        th = float(rng.uniform(0, max(1.0, min(pt.shock_time - 1, 60))))
        rec = pt.vot_record(th)
        y = rec.sto2[::DECIM]
        u = ((rec.t >= rec.t_occ) & (rec.t < rec.t_rel)).astype(float)[::DECIM]
        Y.append((y - 0.75) / 0.1)
        U.append(u)
        K.append(rec.meta["k_rec_true"])
    return np.array(Y)[..., None], np.array(U)[..., None], np.array(K)


def main(n_train=192, n_test=48, seed=0, epochs=150):
    rng = np.random.default_rng(seed)
    Y, U, K = make_data(n_train + n_test, rng)
    model = LatentSDE(LatentSDEConfig(obs_dim=1, u_dim=1, z_dim=2, w_dim=2, ctx_dim=16, hidden=48, dt=DT_MODEL))
    t0 = time.time()
    hist = train_latent_sde(model, Y[:n_train], U[:n_train], epochs=epochs, batch=32, lr=3e-3, kl_anneal=40,
                            seed=seed, verbose=True)
    print(f"training {time.time() - t0:.0f}s")
    Yt = torch.as_tensor(Y[n_train:], dtype=torch.float32)
    Ut = torch.as_tensor(U[n_train:], dtype=torch.float32)
    w_mean, _ = model.posterior_w(Yt, Ut)
    # read-out 1: eigenvalue at the resting fixed point (u = 0)
    lam_rest = np.array([model.leading_eigenvalue(w) for w in w_mean]) / 10.0      # model unit = 10 s
    # read-out 2 (the concept's definition): lambda_1 at the current state estimate x_hat_t,
    # median over the early recovery window [t_rel + 2 s, t_rel + 30 s]
    zp, wm = model.posterior_path(Yt, Ut)
    i0, i1 = 60 + 1, 60 + 15                                                        # 0.5 Hz, t_rel = 120 s
    lam_rel = np.array([np.median(model.local_eigenvalues(zp[i, i0:i1], wm[i])) for i in range(zp.shape[0])]) / 10.0
    rho_rest = spearmanr(-lam_rest, K[n_train:])
    rho_rel = spearmanr(-lam_rel, K[n_train:])
    print(f"Spearman(-lambda_rest, k_rec) = {rho_rest.statistic:.3f} (p={rho_rest.pvalue:.1e})")
    print(f"Spearman(-lambda_release, k_rec) = {rho_rel.statistic:.3f} (p={rho_rel.pvalue:.1e})")
    rho, pval = rho_rel.statistic, rho_rel.pvalue
    lam_per_s = lam_rel

    # particle filter on one held-out cycle with its posterior w
    x0, trans, ll = model.pf_functions(U[n_train, :, :], w_mean[0].numpy())
    pf = particle_filter(Y[n_train, :, :], x0, trans, ll, n_particles=512, rng=np.random.default_rng(1))
    with torch.no_grad():
        recon = model.dec(torch.as_tensor(pf["mean"], dtype=torch.float32)).numpy()[:, 0]
    rmse = float(np.sqrt(np.mean((recon - Y[n_train, :, 0]) ** 2)) * 0.1)
    res = {"spearman_release": float(rho), "p_release": float(pval),
           "spearman_rest": float(rho_rest.statistic), "p_rest": float(rho_rest.pvalue), "pf_log_marginal": pf["log_marginal"],
           "pf_recon_rmse_sto2": rmse, "elbo_curve": hist,
           "lambda1_per_s": lam_per_s.tolist(), "k_rec_true": K[n_train:].tolist()}
    json.dump(res, open(OUT / "results" / "exp06.json", "w"), indent=1)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
    ax[0].plot(hist)
    ax[0].set(xlabel="epoch", ylabel="-ELBO per cycle", title="Latent SDE training", yscale="symlog")
    ax[1].scatter(K[n_train:], -lam_per_s, s=14)
    ax[1].set(xlabel="true k_rec (1/s)", ylabel="-lambda_1 of learned drift (1/s)",
              title=f"lambda_1(x_hat) after release (Spearman {rho:.2f})")
    t = np.arange(Y.shape[1]) * 2.0
    ax[2].plot(t, 0.75 + 0.1 * Y[n_train, :, 0], ".", ms=3, label="observed StO2")
    ax[2].plot(t, 0.75 + 0.1 * recon, "-", label="particle filter (learned SDE)")
    ax[2].set(xlabel="s", ylabel="StO2", title="Online state estimation")
    ax[2].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "exp06_latent_sde.png", dpi=130)


if __name__ == "__main__":
    main()
