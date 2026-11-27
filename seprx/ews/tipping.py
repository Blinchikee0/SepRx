r"""Bayesian square-root tipping forecaster.

Near a fold the leading eigenvalue obeys lambda_1 ∝ sqrt(mu - mu_c) (Wissel 1984).
If the control parameter drifts approximately linearly, any rate that is an
affine function of |lambda_1| follows

    r(t) = a + b sqrt( (t_c - t)_+ ),        t_c = tipping time            (M_tc)

where r is the recovery rate normalised by the patient's own baseline and a >= 0
is a floor (local autoregulation that does not vanish).  For a *given* t_c the
model is linear in (a, b), so with a Gaussian prior (a, b) ~ N(m0, S0) and
heteroscedastic Gaussian noise  e_i ~ N(0, v_i),  v_i = (r_i SE(log k_i))^2 + sigma_phys^2,
the marginal likelihood is available in closed form (Woodbury, 2x2 algebra):

    log p(r | t_c) = log N(r ; G m0, V + G S0 G^T)

The posterior over t_c on a grid is p(t_c | r) ∝ p(t_c) p(r | t_c).  A competing
"no tipping" model M_inf: r = a + b (t - t_now) (slow linear trend) receives prior
mass p_no_tip.  Outputs: P(t_c <= t_now + H) for any horizon H, quantiles of the
time-to-tipping, P(M_inf).

The clinical event (observed shock) follows the fold with a delay; the prior field
``shift_h`` (learned by empirical Bayes, :mod:`seprx.ews.empirical_bayes`) maps the
fold time onto the event time: event = t_c + shift_h.

Efficiency: all grid nodes are evaluated at once (:func:`batch_marginal`, explicit
2x2 algebra, O(J n) numpy work, no Python loop over the grid).

This is the falsifiable core of the SEPSIS-λ hypothesis: under H_dyn the data
prefer the sqrt shape; under H_level (generic biomarker) they prefer a linear
decline — the Bayes factor between the two is a Phase-3 end-point.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

import numpy as np

LOG2PI = np.log(2 * np.pi)


@dataclass
class TippingPrior:
    a_mean: float = 0.30
    a_sd: float = 0.30
    b_mean: float = 0.15          # per sqrt(hour)
    b_sd: float = 0.15
    lin_a_mean: float = 1.0
    lin_a_sd: float = 0.30
    lin_b_mean: float = 0.0       # per hour
    lin_b_sd: float = 0.02
    p_no_tip: float = 0.5
    sigma_phys: float = 0.08      # between-test physiological variability (normalised units)
    shift_h: float = 0.0          # delay fold -> observed clinical event (empirical Bayes)
    horizon_h: float = 72.0
    lookback_h: float = 6.0
    grid_step_h: float = 0.25


@dataclass
class TippingPosterior:
    t_now: float
    tc_grid: np.ndarray           # grid of EVENT times (fold time + shift_h)
    w_grid: np.ndarray            # posterior mass on each event time (sums to 1 - p_no_tip)
    p_no_tip: float
    ab_mean: Dict[str, np.ndarray] = field(default_factory=dict)
    k_ref: float = np.nan
    ab_cov: Optional[np.ndarray] = None      # (J, 2, 2) posterior covariance of (a, b) per node

    def p_tip_within(self, H: float) -> float:
        return float(self.w_grid[self.tc_grid <= self.t_now + H].sum())

    def time_to_tip_quantiles(self, qs: Sequence[float] = (0.1, 0.5, 0.9)) -> np.ndarray:
        w = self.w_grid / max(self.w_grid.sum(), 1e-300)
        cdf = np.cumsum(w)
        idx = np.minimum(np.searchsorted(cdf, np.asarray(qs, float)), cdf.size - 1)
        return self.tc_grid[idx] - self.t_now

    def entropy_tip(self, H: float) -> float:
        p = np.clip(self.p_tip_within(H), 1e-12, 1 - 1e-12)
        return float(-(p * np.log(p) + (1 - p) * np.log(1 - p)))


def batch_marginal(y: np.ndarray, v: np.ndarray, g: np.ndarray, m0, s0):
    """Closed-form Bayesian regression y = a + b g + e for MANY regressors g at once.

    y, v : (n,) observations and noise variances;  g : (J, n) second regressor of J models;
    prior (a, b) ~ N(m0, diag(s0^2)).  Returns log marginal likelihood (J,), posterior mean
    (J, 2) and posterior covariance (J, 2, 2).  With P = S0^-1 + G^T W G and u = G^T W r:

        quad = r^T W r - u^T P^-1 u,   log|Σ| = log|V| + log|S0| + log|P|.
    """
    g = np.atleast_2d(np.asarray(g, float))
    W = 1.0 / v
    ma, mb = m0
    sa2, sb2 = s0[0] ** 2, s0[1] ** 2
    p11 = 1.0 / sa2 + W.sum()
    p12 = g @ W
    p22 = 1.0 / sb2 + (g * g) @ W
    det = p11 * p22 - p12 * p12
    r = y[None, :] - ma - mb * g
    Wr = r * W[None, :]
    u1 = Wr.sum(1)
    u2 = (Wr * g).sum(1)
    quad = (r * Wr).sum(1) - (p22 * u1 * u1 - 2 * p12 * u1 * u2 + p11 * u2 * u2) / det
    logdet = np.log(v).sum() + np.log(sa2 * sb2) + np.log(det)
    ll = -0.5 * (quad + logdet + y.size * LOG2PI)
    rhs1 = ma / sa2 + W @ y
    rhs2 = mb / sb2 + g @ (W * y)
    mean = np.stack([(p22 * rhs1 - p12 * rhs2) / det, (p11 * rhs2 - p12 * rhs1) / det], -1)
    cov = np.empty((g.shape[0], 2, 2))
    cov[:, 0, 0] = p22 / det
    cov[:, 1, 1] = p11 / det
    cov[:, 0, 1] = cov[:, 1, 0] = -p12 / det
    return ll, mean, cov


def _gauss_marginal(y, G, v, m0, S0):
    """Single-model wrapper, G = [1, g]."""
    ll, mean, cov = batch_marginal(np.asarray(y, float), np.asarray(v, float), np.asarray(G)[:, 1][None, :],
                                   np.asarray(m0, float), np.sqrt(np.diag(S0)))
    return float(ll[0]), mean[0], cov[0]


class TippingForecaster:
    def __init__(self, prior: Optional[TippingPrior] = None, n_baseline: int = 4):
        self.prior = prior or TippingPrior()
        self.n_baseline = n_baseline

    def normalise(self, k: np.ndarray) -> float:
        return float(np.mean(k[: self.n_baseline])) if k.size else np.nan

    def _prep(self, t_obs, k_obs, logk_se, k_ref):
        t_obs, k_obs, logk_se = (np.asarray(a, float) for a in (t_obs, k_obs, logk_se))
        k_ref = self.normalise(k_obs) if k_ref is None else k_ref
        y = k_obs / k_ref
        v = (y * logk_se) ** 2 + self.prior.sigma_phys**2
        return t_obs, y, v, k_ref

    def _grid(self, t_now: float) -> np.ndarray:
        pr = self.prior
        return np.arange(t_now - pr.lookback_h, t_now + pr.horizon_h + 1e-9, pr.grid_step_h)

    def _sqrt_regressor(self, ev_grid: np.ndarray, t) -> np.ndarray:
        tc = ev_grid - self.prior.shift_h                 # fold time = event time - delay
        return np.sqrt(np.clip(tc[:, None] - np.asarray(t, float)[None, :], 0.0, None))

    def posterior(self, t_obs: np.ndarray, k_obs: np.ndarray, logk_se: np.ndarray, t_now: float,
                  k_ref: Optional[float] = None) -> TippingPosterior:
        pr = self.prior
        t_obs, y, v, k_ref = self._prep(t_obs, k_obs, logk_se, k_ref)
        grid = self._grid(t_now)
        ll, means, covs = batch_marginal(y, v, self._sqrt_regressor(grid, t_obs),
                                         (pr.a_mean, pr.b_mean), (pr.a_sd, pr.b_sd))
        ll_lin, mean_lin, cov_lin = batch_marginal(y, v, (t_obs - t_now)[None, :],
                                                   (pr.lin_a_mean, pr.lin_b_mean), (pr.lin_a_sd, pr.lin_b_sd))
        logp = np.r_[ll + np.log((1 - pr.p_no_tip) / grid.size), ll_lin + np.log(pr.p_no_tip)]
        logp -= logp.max()
        p = np.exp(logp)
        p /= p.sum()
        return TippingPosterior(t_now=t_now, tc_grid=grid, w_grid=p[:-1], p_no_tip=float(p[-1]),
                                ab_mean={"sqrt_map": means[int(np.argmax(ll))], "linear": mean_lin[0],
                                         "sqrt_all": means, "linear_cov": cov_lin[0]},
                                k_ref=k_ref, ab_cov=covs)

    # --------------------------------------------------------- predictive / EIG
    def predictive_components(self, t_obs, k_obs, logk_se, t_now, t_new, se_new=0.05, k_ref=None):
        """Mixture predictive for a normalised measurement at t_new: weights, means, variances."""
        pr = self.prior
        post = self.posterior(t_obs, k_obs, logk_se, t_now, k_ref)
        g = self._sqrt_regressor(post.tc_grid, [t_new])[:, 0]
        m, S = post.ab_mean["sqrt_all"], post.ab_cov
        mus = m[:, 0] + m[:, 1] * g
        vs = S[:, 0, 0] + 2 * g * S[:, 0, 1] + g * g * S[:, 1, 1] + se_new**2 + pr.sigma_phys**2
        gl = t_new - t_now
        ml, Sl = post.ab_mean["linear"], post.ab_mean["linear_cov"]
        mus = np.r_[mus, ml[0] + ml[1] * gl]
        vs = np.r_[vs, Sl[0, 0] + 2 * gl * Sl[0, 1] + gl * gl * Sl[1, 1] + se_new**2 + pr.sigma_phys**2]
        w = np.r_[post.w_grid, post.p_no_tip]
        return post, w, mus, vs


def bayes_factor_sqrt_vs_linear(t_obs, k_obs, logk_se, prior: Optional[TippingPrior] = None) -> float:
    """log Bayes factor  log p(r | sqrt-tipping family) - log p(r | linear-decline family).

    The linear family is r = a + b t with a vague slope prior — the 'generic biomarker'
    hypothesis H_level.  Positive values favour the dynamical (critical-slowing) hypothesis.
    """
    pr = prior or TippingPrior()
    t_obs, k_obs, logk_se = (np.asarray(a, float) for a in (t_obs, k_obs, logk_se))
    y = k_obs / np.mean(k_obs[:4])
    v = (y * logk_se) ** 2 + pr.sigma_phys**2
    t_last = t_obs.max()
    grid = np.arange(t_last - pr.lookback_h, t_last + pr.horizon_h, pr.grid_step_h)
    lls, _, _ = batch_marginal(y, v, np.sqrt(np.clip(grid[:, None] - t_obs[None, :], 0, None)),
                               (pr.a_mean, pr.b_mean), (pr.a_sd, pr.b_sd))
    ll_sqrt = np.log(np.mean(np.exp(lls - lls.max()))) + lls.max()
    ll_lin = batch_marginal(y, v, (t_obs - t_obs[0])[None, :], (1.0, -0.02), (0.3, 0.05))[0][0]
    return float(ll_sqrt - ll_lin)
