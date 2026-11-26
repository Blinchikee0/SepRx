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

This is the falsifiable core of the SEPSIS-λ hypothesis: under H_dyn the data
prefer the sqrt shape; under H_level (generic biomarker) they prefer a linear
decline — the Bayes factor between the two is a Phase-3 end-point.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

import numpy as np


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
    horizon_h: float = 72.0
    lookback_h: float = 6.0
    grid_step_h: float = 0.25


@dataclass
class TippingPosterior:
    t_now: float
    tc_grid: np.ndarray
    w_grid: np.ndarray            # posterior mass on each t_c (sums to 1 - p_no_tip_post)
    p_no_tip: float
    ab_mean: Dict[str, np.ndarray] = field(default_factory=dict)
    k_ref: float = np.nan

    def p_tip_within(self, H: float) -> float:
        return float(self.w_grid[self.tc_grid <= self.t_now + H].sum())

    def time_to_tip_quantiles(self, qs: Sequence[float] = (0.1, 0.5, 0.9)) -> np.ndarray:
        w = self.w_grid / max(self.w_grid.sum(), 1e-300)
        cdf = np.cumsum(w)
        return np.array([self.tc_grid[min(np.searchsorted(cdf, q), cdf.size - 1)] - self.t_now for q in qs])

    def entropy_tip(self, H: float) -> float:
        p = np.clip(self.p_tip_within(H), 1e-12, 1 - 1e-12)
        return float(-(p * np.log(p) + (1 - p) * np.log(1 - p)))


def _gauss_marginal(y, G, v, m0, S0):
    """log N(y; G m0, diag(v) + G S0 G^T) and posterior (mean, cov) of the coefficients."""
    W = 1.0 / v
    S0i = np.linalg.inv(S0)
    P = S0i + (G.T * W) @ G
    Pi = np.linalg.inv(P)
    r = y - G @ m0
    GWr = G.T @ (W * r)
    quad = float(r @ (W * r) - GWr @ Pi @ GWr)
    logdet = float(np.sum(np.log(v)) + np.linalg.slogdet(S0)[1] + np.linalg.slogdet(P)[1])
    ll = -0.5 * (quad + logdet + y.size * np.log(2 * np.pi))
    post_mean = Pi @ (S0i @ m0 + G.T @ (W * y))
    return ll, post_mean, Pi


class TippingForecaster:
    def __init__(self, prior: Optional[TippingPrior] = None, n_baseline: int = 4):
        self.prior = prior or TippingPrior()
        self.n_baseline = n_baseline

    def normalise(self, k: np.ndarray) -> float:
        return float(np.mean(k[: self.n_baseline])) if k.size else np.nan

    def _design_sqrt(self, t, tc):
        return np.c_[np.ones_like(t), np.sqrt(np.clip(tc - t, 0.0, None))]

    def posterior(self, t_obs: np.ndarray, k_obs: np.ndarray, logk_se: np.ndarray, t_now: float,
                  k_ref: Optional[float] = None) -> TippingPosterior:
        pr = self.prior
        t_obs, k_obs, logk_se = map(lambda a: np.asarray(a, float), (t_obs, k_obs, logk_se))
        k_ref = self.normalise(k_obs) if k_ref is None else k_ref
        y = k_obs / k_ref
        v = (y * logk_se) ** 2 + pr.sigma_phys**2
        grid = np.arange(t_now - pr.lookback_h, t_now + pr.horizon_h + 1e-9, pr.grid_step_h)
        m_s = np.array([pr.a_mean, pr.b_mean])
        S_s = np.diag([pr.a_sd**2, pr.b_sd**2])
        ll = np.empty(grid.size)
        means = np.empty((grid.size, 2))
        for j, tc in enumerate(grid):
            ll[j], means[j], _ = _gauss_marginal(y, self._design_sqrt(t_obs, tc), v, m_s, S_s)
        G_lin = np.c_[np.ones_like(t_obs), t_obs - t_now]
        ll_lin, mean_lin, _ = _gauss_marginal(y, G_lin, v,
                                              np.array([pr.lin_a_mean, pr.lin_b_mean]),
                                              np.diag([pr.lin_a_sd**2, pr.lin_b_sd**2]))
        logp = np.r_[ll + np.log((1 - pr.p_no_tip) / grid.size), ll_lin + np.log(pr.p_no_tip)]
        logp -= logp.max()
        p = np.exp(logp)
        p /= p.sum()
        return TippingPosterior(t_now=t_now, tc_grid=grid, w_grid=p[:-1], p_no_tip=float(p[-1]),
                                ab_mean={"sqrt_map": means[int(np.argmax(ll))], "linear": mean_lin},
                                k_ref=k_ref)

    # --------------------------------------------------------- predictive / EIG
    def predictive_components(self, t_obs, k_obs, logk_se, t_now, t_new, se_new=0.05, k_ref=None):
        """Mixture predictive for a normalised measurement at t_new: weights, means, variances."""
        pr = self.prior
        post = self.posterior(t_obs, k_obs, logk_se, t_now, k_ref)
        y = np.asarray(k_obs, float) / post.k_ref
        v = (y * np.asarray(logk_se, float)) ** 2 + pr.sigma_phys**2
        m_s = np.array([pr.a_mean, pr.b_mean])
        S_s = np.diag([pr.a_sd**2, pr.b_sd**2])
        mus, vs = [], []
        for tc in post.tc_grid:
            _, m, S = _gauss_marginal(y, self._design_sqrt(np.asarray(t_obs, float), tc), v, m_s, S_s)
            g = np.array([1.0, np.sqrt(max(tc - t_new, 0.0))])
            mus.append(g @ m)
            vs.append(g @ S @ g + se_new**2 + pr.sigma_phys**2)
        G_lin = np.c_[np.ones(len(t_obs)), np.asarray(t_obs, float) - t_now]
        _, m, S = _gauss_marginal(y, G_lin, v, np.array([pr.lin_a_mean, pr.lin_b_mean]),
                                  np.diag([pr.lin_a_sd**2, pr.lin_b_sd**2]))
        g = np.array([1.0, t_new - t_now])
        mus.append(g @ m)
        vs.append(g @ S @ g + se_new**2 + pr.sigma_phys**2)
        w = np.r_[post.w_grid, post.p_no_tip]
        return post, w, np.array(mus), np.array(vs)


def bayes_factor_sqrt_vs_linear(t_obs, k_obs, logk_se, prior: Optional[TippingPrior] = None) -> float:
    """log Bayes factor  log p(r | sqrt-tipping family) - log p(r | linear-decline family).

    The linear family is r = a + b t with a vague slope prior — the 'generic biomarker'
    hypothesis H_level.  Positive values favour the dynamical (critical-slowing) hypothesis.
    """
    pr = prior or TippingPrior()
    t_obs, k_obs, logk_se = map(lambda a: np.asarray(a, float), (t_obs, k_obs, logk_se))
    y = k_obs / np.mean(k_obs[:4])
    v = (y * logk_se) ** 2 + pr.sigma_phys**2
    t_last = t_obs.max()
    grid = np.arange(t_last - pr.lookback_h, t_last + pr.horizon_h, pr.grid_step_h)
    m_s, S_s = np.array([pr.a_mean, pr.b_mean]), np.diag([pr.a_sd**2, pr.b_sd**2])
    lls = np.array([_gauss_marginal(y, np.c_[np.ones_like(t_obs), np.sqrt(np.clip(tc - t_obs, 0, None))],
                                    v, m_s, S_s)[0] for tc in grid])
    ll_sqrt = np.log(np.mean(np.exp(lls - lls.max()))) + lls.max()
    ll_lin = _gauss_marginal(y, np.c_[np.ones_like(t_obs), t_obs - t_obs[0]], v,
                             np.array([1.0, -0.02]), np.diag([0.3**2, 0.05**2]))[0]
    return float(ll_sqrt - ll_lin)
