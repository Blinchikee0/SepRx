r"""Latent neural SDE with control input and a per-sequence static latent.

Generative model (prior), for one VOT cycle:

    w   ~ N(0, I)                          slowly varying patient state for this cycle
    z_0 ~ N(0, I)
    dz  = f_theta(z, u_t, w) dt + diag(g_theta) dW_t        u_t: cuff occlusion (control)
    y_t ~ N(C z_t + d, diag(sigma^2))

Variational posterior (Li, Wong, Chen & Duvenaud, AISTATS 2020):

    q(w), q(z_0)  from a GRU encoder run backwards over (y, u)
    dz  = h_phi(z, u_t, w, c_t) dt + diag(g_theta) dW_t    (same diffusion!)

Because both SDEs share the diffusion, Girsanov gives the path KL

    KL = E_q ∫ 1/2 || (h_phi - f_theta) / g_theta ||^2 dt

ELBO = E_q[ sum_t log p(y_t | z_t) ] - KL_path - KL(q(z_0)||p) - KL(q(w)||p).

Resilience read-out.  For a cycle with posterior mean w*, find the resting fixed
point z* : f_theta(z*, u=0, w*) = 0 (Newton), then

    lambda_1 = max Re eig( ∂f_theta/∂z |_{z*, u=0, w*} )

 -  the learned analogue of the systemic eigenvalue in the SEPSIS-λ theory.  The
network is trained to reconstruct *dynamics under a known input*, never to
classify sepsis, which is what makes the read-out portable across hospitals.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import torch
from torch import nn


def mlp(i, o, h=64, depth=2, act=nn.Tanh):
    layers, d = [], i
    for _ in range(depth):
        layers += [nn.Linear(d, h), act()]
        d = h
    layers.append(nn.Linear(d, o))
    return nn.Sequential(*layers)


@dataclass(frozen=True)
class LatentSDEConfig:
    obs_dim: int = 1
    u_dim: int = 1
    z_dim: int = 2
    w_dim: int = 2
    ctx_dim: int = 16
    hidden: int = 64
    dt: float = 0.1          # model time units per sample
    structured: bool = False  # drift = A(w)(z - z0(w)) + G(w) u + small NN residual
    res_scale: float = 0.05   # initial weight of the NN residual in the structured drift
    skew: bool = False        # structured: allow a skew-symmetric part (complex modes); False = real rates
    residual: bool = True     # structured: add the NN residual (False = purely linear-in-z drift)
    free_bits_w: float = 0.0  # "free bits" (nats per dim) for KL(q(w)||p): counters posterior collapse of w


class LatentSDE(nn.Module):
    """Latent SDE; with ``cfg.structured`` the prior drift is

        f(z, u, w) = A(w) (z - z0(w)) + G(w) u + alpha * MLP(z, u, w),
        A(w) = -diag(softplus(d(w)) + 1e-3) + (K(w) - K(w)^T)

    The symmetric part of A is negative definite, so every eigenvalue has Re < 0 (stable by
    construction), and - unlike a free MLP - the eigenvalues of A are invariant to the choice of
    latent coordinates and fixed by the input->output transfer function: they are identifiable
    recovery rates of the cycle, read out without Newton fixed points or path Jacobians.
    """

    def __init__(self, cfg: LatentSDEConfig = LatentSDEConfig()):
        super().__init__()
        self.cfg = c = cfg
        self.encoder = nn.GRU(c.obs_dim + c.u_dim, c.ctx_dim, batch_first=True)
        self.q_head = nn.Linear(c.ctx_dim, 2 * (c.z_dim + c.w_dim))
        self.f = mlp(c.z_dim + c.u_dim + c.w_dim, c.z_dim, c.hidden)
        self.h = mlp(c.z_dim + c.u_dim + c.w_dim + c.ctx_dim, c.z_dim, c.hidden)
        self.log_g = nn.Parameter(torch.full((c.z_dim,), -2.0))
        self.dec = nn.Linear(c.z_dim, c.obs_dim)
        self.log_sigma = nn.Parameter(torch.full((c.obs_dim,), -3.0))
        if c.structured:
            n_skew = c.z_dim * (c.z_dim - 1) // 2
            self.A_head = mlp(c.w_dim, c.z_dim + n_skew + c.z_dim + c.z_dim * c.u_dim, 32, depth=1)
            self.alpha = nn.Parameter(torch.tensor(float(c.res_scale)))
            self._triu = torch.triu_indices(c.z_dim, c.z_dim, offset=1)

    # parts
    def g(self):
        return torch.exp(self.log_g)

    def _structure(self, w):
        """A(w) (B, z, z), z0(w) (B, z), G(w) (B, z, u)."""
        c = self.cfg
        n_skew = c.z_dim * (c.z_dim - 1) // 2
        out = self.A_head(w)
        d, k, z0, G = torch.split(out, [c.z_dim, n_skew, c.z_dim, c.z_dim * c.u_dim], -1)
        A = torch.diag_embed(-(nn.functional.softplus(d) + 1e-3))
        if c.skew:
            K = torch.zeros_like(A)
            K[..., self._triu[0], self._triu[1]] = k
            A = A + K - K.transpose(-1, -2)
        # skew=False: latent axes ARE the modes, eigenvalues = -softplus(d) are real and distinct
        return A, z0, G.reshape(*G.shape[:-1], c.z_dim, c.u_dim)

    def drift_prior(self, z, u, w):
        if not self.cfg.structured:
            return self.f(torch.cat([z, u, w], -1))
        A, z0, G = self._structure(w)
        lin = (A @ (z - z0).unsqueeze(-1)).squeeze(-1) + (G @ u.unsqueeze(-1)).squeeze(-1)
        if not self.cfg.residual:
            return lin
        return lin + self.alpha * self.f(torch.cat([z, u, w], -1))

    @torch.no_grad()
    def linear_eigenvalues(self, w: torch.Tensor) -> np.ndarray:
        """Eigenvalues of A(w), sorted by real part (structured model only); (B, z) complex."""
        if not self.cfg.structured:
            raise ValueError("linear_eigenvalues requires cfg.structured=True")
        A, _, _ = self._structure(torch.atleast_2d(w))
        ev = torch.linalg.eigvals(A).numpy()
        return np.take_along_axis(ev, np.argsort(ev.real, axis=-1), axis=-1)

    def encode(self, y, u):
        """y: (B,T,obs), u: (B,T,u) -> ctx (B,T,ctx), q params for z0 and w."""
        x = torch.cat([y, u], -1).flip(1)
        ctx, hT = self.encoder(x)
        ctx = ctx.flip(1)
        stats = self.q_head(hT[-1])
        zd, wd = self.cfg.z_dim, self.cfg.w_dim
        mz, lz, mw, lw = torch.split(stats, [zd, zd, wd, wd], -1)
        return ctx, (mz, lz.clamp(-8, 4)), (mw, lw.clamp(-8, 4))

    # ELBO
    def elbo(self, y, u, n_samples: int = 1, kl_weight: float = 1.0):
        B, T, _ = y.shape
        dt = self.cfg.dt
        ctx, (mz, lz), (mw, lw) = self.encode(y, u)
        y_r = y.repeat(n_samples, 1, 1)
        u_r = u.repeat(n_samples, 1, 1)
        ctx_r = ctx.repeat(n_samples, 1, 1)
        z = mz.repeat(n_samples, 1) + torch.exp(0.5 * lz).repeat(n_samples, 1) * torch.randn(B * n_samples, self.cfg.z_dim)
        w = mw.repeat(n_samples, 1) + torch.exp(0.5 * lw).repeat(n_samples, 1) * torch.randn(B * n_samples, self.cfg.w_dim)
        g = self.g()
        sig = torch.exp(self.log_sigma)
        loglik = 0.0
        path_kl = 0.0
        for t in range(T):
            mu_y = self.dec(z)
            loglik = loglik + (-0.5 * ((y_r[:, t] - mu_y) / sig) ** 2 - torch.log(sig) - 0.5 * np.log(2 * np.pi)).sum(-1)
            if t == T - 1:
                break
            fz = self.drift_prior(z, u_r[:, t], w)
            hz = self.h(torch.cat([z, u_r[:, t], w, ctx_r[:, t]], -1))
            path_kl = path_kl + 0.5 * (((hz - fz) / g) ** 2).sum(-1) * dt
            z = z + hz * dt + g * np.sqrt(dt) * torch.randn_like(z)
        kl0 = 0.5 * (torch.exp(lz) + mz**2 - 1 - lz).sum(-1)
        klw_d = 0.5 * (torch.exp(lw) + mw**2 - 1 - lw)            # (B, w_dim)
        fb = self.cfg.free_bits_w
        if fb > 0:   # Kingma et al. 2016: no pressure below fb nats per dimension (batch-averaged)
            klw = torch.clamp(klw_d.mean(0), min=fb).sum().expand(klw_d.shape[0])
        else:
            klw = klw_d.sum(-1)
        elbo = loglik.view(n_samples, B).mean(0) - kl_weight * (path_kl.view(n_samples, B).mean(0) + kl0 + klw)
        return elbo.mean(), {"loglik": float(loglik.detach().mean()), "path_kl": float(path_kl.detach().mean()),
                             "kl0": float(kl0.detach().mean()), "klw": float(klw.detach().mean())}

    # read-outs
    @torch.no_grad()
    def posterior_w(self, y, u):
        _, _, (mw, lw) = self.encode(y, u)
        return mw, torch.exp(0.5 * lw)

    @torch.no_grad()
    def posterior_path(self, y, u):
        """Deterministic (noise-free) posterior mean path z_t, plus posterior mean w. y,u: (B,T,·)."""
        ctx, (mz, _), (mw, _) = self.encode(y, u)
        z, zs = mz, [mz]
        for t in range(y.shape[1] - 1):
            z = z + self.h(torch.cat([z, u[:, t], mw, ctx[:, t]], -1)) * self.cfg.dt
            zs.append(z)
        return torch.stack(zs, 1), mw

    def local_eigenvalues(self, z_path: torch.Tensor, w: torch.Tensor) -> np.ndarray:
        """max Re eig(∂f/∂z) at each state of a path (u = 0): lambda_1(x_hat_t) as in the concept."""
        u0 = torch.zeros(self.cfg.u_dim)
        out = []
        for z in z_path:
            J = torch.autograd.functional.jacobian(lambda zz: self.drift_prior(zz, u0, w), z)
            out.append(float(torch.linalg.eigvals(J).real.max()))
        return np.array(out)

    def observed_eigenvalues(self, z_path: torch.Tensor, w: torch.Tensor, z_ref: torch.Tensor) -> np.ndarray:
        """Real part of the eigenvalue whose mode dominates the decoded response, at each state.

        The largest real part (local_eigenvalues) can belong to a mode the decoder barely sees,
        and which mode is the slow one changes from seed to seed. Here the displacement z - z_ref
        is written in the eigenbasis of the local Jacobian and each mode is weighted by how much
        it moves the output, |C v_i| |a_i|. This does not depend on the latent coordinates and
        uses no labels.
        """
        u0 = torch.zeros(self.cfg.u_dim)
        C = self.dec.weight.detach()
        out = []
        for z in z_path:
            J = torch.autograd.functional.jacobian(lambda zz: self.drift_prior(zz, u0, w), z)
            lam, V = torch.linalg.eig(J)
            a = torch.linalg.solve(V, (z - z_ref).to(V.dtype))
            weight = (C.to(V.dtype) @ V).abs().sum(0) * a.abs()
            out.append(float(lam[int(torch.argmax(weight))].real))
        return np.array(out)

    @torch.no_grad()
    def simulated_rate(self, z0: torch.Tensor, w: torch.Tensor, window: int = 5, settle: int = 200) -> float:
        """Recovery rate of the decoded output when the learned prior is run forward from z0 (u = 0).

        Fits log|y(t) - y_inf| over the first `window` steps, where y_inf is where the prior settles.
        Measured in observation space, so it is a positive rate whatever the latent coordinates are.
        """
        u0 = torch.zeros(1, self.cfg.u_dim)
        z, w = z0.reshape(1, -1), w.reshape(1, -1)
        ys = []
        for k in range(settle):
            if k <= window:
                ys.append(float(self.dec(z)[0, 0]))
            z = z + self.drift_prior(z, u0, w) * self.cfg.dt
        y_inf = float(self.dec(z)[0, 0])
        d = np.abs(np.array(ys) - y_inf)
        if np.any(d <= 1e-9):
            return np.nan
        t = np.arange(d.size) * self.cfg.dt
        return float(-np.polyfit(t, np.log(d), 1)[0])

    def fixed_point(self, w: torch.Tensor, z_init: Optional[torch.Tensor] = None, iters: int = 30):
        z = torch.zeros(self.cfg.z_dim) if z_init is None else z_init.clone()
        u0 = torch.zeros(self.cfg.u_dim)
        for _ in range(iters):
            J = torch.autograd.functional.jacobian(lambda zz: self.drift_prior(zz, u0, w), z)
            fz = self.drift_prior(z, u0, w).detach()
            step = torch.linalg.lstsq(J, -fz.unsqueeze(-1)).solution.squeeze(-1)
            z = z + step.clamp(-1, 1)
            if step.norm() < 1e-6:
                break
        return z.detach()

    def leading_eigenvalue(self, w: torch.Tensor, z_init: Optional[torch.Tensor] = None) -> float:
        """lambda_1 in model time units^-1 (divide by cfg.dt * sample period to convert)."""
        z = self.fixed_point(w, z_init)
        u0 = torch.zeros(self.cfg.u_dim)
        J = torch.autograd.functional.jacobian(lambda zz: self.drift_prior(zz, u0, w), z)
        return float(torch.linalg.eigvals(J).real.max())

    # particle-filter adapters
    def pf_functions(self, u: np.ndarray, w: np.ndarray):
        """Numpy closures for seprx.filtering.particle_filter using the *prior* SDE."""
        dt = self.cfg.dt
        g = self.g().detach().numpy()
        sig = torch.exp(self.log_sigma).detach().numpy()
        W = torch.as_tensor(w, dtype=torch.float32)

        def x0(n, rng):
            return rng.standard_normal((n, self.cfg.z_dim))

        @torch.no_grad()
        def trans(X, k, rng):
            Z = torch.as_tensor(X, dtype=torch.float32)
            U = torch.as_tensor(np.broadcast_to(u[k - 1], (X.shape[0], self.cfg.u_dim)).copy(), dtype=torch.float32)
            f = self.drift_prior(Z, U, W.expand(X.shape[0], -1)).numpy()
            return X + f * dt + g * np.sqrt(dt) * rng.standard_normal(X.shape)

        @torch.no_grad()
        def ll(X, yk):
            mu = self.dec(torch.as_tensor(X, dtype=torch.float32)).numpy()
            return (-0.5 * ((yk - mu) / sig) ** 2 - np.log(sig)).sum(-1)

        return x0, trans, ll


def train_latent_sde(model: LatentSDE, Y: np.ndarray, U: np.ndarray, epochs: int = 200, batch: int = 32,
                     lr: float = 3e-3, kl_anneal: int = 50, seed: int = 0, verbose: bool = False):
    torch.manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    Yt = torch.as_tensor(Y, dtype=torch.float32)
    Ut = torch.as_tensor(U, dtype=torch.float32)
    n = Yt.shape[0]
    hist = []
    for ep in range(epochs):
        perm = torch.randperm(n)
        tot = 0.0
        for i in range(0, n, batch):
            idx = perm[i:i + batch]
            klw = min(1.0, (ep + 1) / kl_anneal)
            elbo, info = model.elbo(Yt[idx], Ut[idx], kl_weight=klw)
            loss = -elbo
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 10.0)
            opt.step()
            tot += float(loss.detach()) * idx.numel()
        hist.append(tot / n)
        if verbose and ep % 20 == 0:
            print(f"epoch {ep:4d}  -ELBO/seq {hist[-1]:.2f}  {info}")
    return hist
