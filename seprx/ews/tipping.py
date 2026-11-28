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

Shape family.  The square-root law is asymptotic: it holds close to the fold.  Far from
it the leading eigenvalue is limited by the slow vascular mode, and before the drift
starts the patient sits on a plateau.  The regressor is therefore

    g(tau) = sqrt( x S / (x + S) ),   x = min(tau, D)_+,   tau = t_c - t,

with a saturation scale S (g -> sqrt(x) for x << S) and an onset-to-fold duration D
(g is flat for t < t_c - D).  S = 0 means the pure law and D = inf means no plateau, so
the original model is the special case.  (D, S) are put on a small grid with prior
weights learned by empirical Bayes; the marginal likelihood stays closed form for each
grid point.

Efficiency: all grid nodes and shapes are evaluated at once (:func:`batch_marginal`,
explicit 2x2 algebra, O(C J n) numpy work, no Python loop over the grid).

This is the falsifiable core of the SEPSIS-λ hypothesis: under H_dyn the data
prefer the sqrt shape; under H_level (generic biomarker) they prefer a linear
decline - the Bayes factor between the two is a Phase-3 end-point.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

import numpy as np

LOG2PI = np.log(2 * np.pi)


@dataclass(frozen=True)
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
    onset_h: tuple = ()           # grid of onset-to-fold durations D (h); empty: no plateau
    sat_h: tuple = ()             # grid of saturation scales S (h); empty: pure square-root law
    shape_w: tuple = ()           # prior weight of each (D, S) pair, D-major; empty: uniform
    noise_n0: float = 0.0         # > 0: per-patient noise level, sigma_phys worth noise_n0 tests (see _prep)

    def __post_init__(self):
        for name in ("onset_h", "sat_h", "shape_w"):
            object.__setattr__(self, name, tuple(float(x) for x in getattr(self, name)))

    def shapes(self):
        """(D, S) pairs of the shape grid and their log prior weights."""
        pairs = [(d, s) for d in (self.onset_h or (np.inf,)) for s in (self.sat_h or (0.0,))]
        w = np.asarray(self.shape_w, float) if self.shape_w else np.ones(len(pairs))
        if w.size != len(pairs):
            raise ValueError(f"shape_w has {w.size} weights for {len(pairs)} (D, S) pairs")
        return pairs, np.log(np.maximum(w / w.sum(), 1e-300))


def shape_regressor(tau, onset_h: float = np.inf, sat_h: float = 0.0) -> np.ndarray:
    """g(tau) of the tipping model r = a + b g;  tau = fold time - t in hours (see module docstring).

    sat_h < 0 selects a straight decline to the floor (the H_level shape), scaled so that its plateau is sqrt(D)
    like the square-root shapes, which keeps one prior on b meaningful for all of them.
    """
    x = np.clip(np.minimum(np.asarray(tau, float), onset_h), 0.0, None)
    if sat_h < 0:
        return x / np.sqrt(onset_h if np.isfinite(onset_h) else 1e4)
    if sat_h == 0:
        return np.sqrt(x)
    return np.sqrt(x * sat_h / (x + sat_h))


def _lse(x, axis=None):
    m = np.max(x, axis=axis, keepdims=True)
    return np.squeeze(m, axis=axis) + np.log(np.sum(np.exp(x - m), axis=axis))


@dataclass
class TippingPosterior:
    t_now: float
    tc_grid: np.ndarray           # grid of EVENT times (fold time + shift_h)
    w_grid: np.ndarray            # posterior mass on each event time (sums to 1 - p_no_tip)
    p_no_tip: float
    ab_mean: Dict[str, np.ndarray] = field(default_factory=dict)
    k_ref: float = np.nan
    ab_cov: Optional[np.ndarray] = None      # (C J, 2, 2) posterior covariance of (a, b) per shape and node
    comp_w: Optional[np.ndarray] = None      # (C, J) posterior mass per shape and event time
    shapes: tuple = ()                       # the C (D, S) pairs
    noise_var: float = np.nan                # between-test variance used for this patient

    @property
    def comp_tc(self) -> np.ndarray:
        """Event time of every (shape, node) component, flattened like comp_w."""
        return np.tile(self.tc_grid, max(len(self.shapes), 1))

    def shape_probs(self) -> np.ndarray:
        """Posterior probability of each (D, S) pair given tipping."""
        if self.comp_w is None:
            return np.ones(1)
        s = self.comp_w.sum(1)
        return s / max(s.sum(), 1e-300)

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

    def patient_noise_var(self, y: np.ndarray, vm: np.ndarray) -> float:
        """Between-test variance for this patient: sigma_phys^2 shrunk towards the patient's own spread.

        The spread comes from second differences (they remove a local linear trend), through the median so that the
        steep last hours before a fold do not count as noise; for white noise Var(d2) = 6 s^2 and the median of a
        squared standard normal is 0.4549. sigma_phys^2 counts as noise_n0 tests (conjugate-style average).
        """
        pr = self.prior
        s2 = pr.sigma_phys ** 2
        if pr.noise_n0 <= 0 or y.size < 8:
            return s2
        d2 = y[2:] - 2 * y[1:-1] + y[:-2]
        own = max(float(np.median(d2 ** 2)) / 0.4549 / 6.0 - float(np.mean(vm)), 0.0)
        m = d2.size
        return (pr.noise_n0 * s2 + m * own) / (pr.noise_n0 + m)

    def _prep(self, t_obs, k_obs, logk_se, k_ref):
        t_obs, k_obs, logk_se = (np.asarray(a, float) for a in (t_obs, k_obs, logk_se))
        k_ref = self.normalise(k_obs) if k_ref is None else k_ref
        y = k_obs / k_ref
        vm = (y * logk_se) ** 2
        noise = self.patient_noise_var(y, vm)
        return t_obs, y, vm + noise, k_ref, noise

    def _grid(self, t_now: float) -> np.ndarray:
        pr = self.prior
        return np.arange(t_now - pr.lookback_h, t_now + pr.horizon_h + 1e-9, pr.grid_step_h)

    def _regressors(self, ev_grid: np.ndarray, t) -> np.ndarray:
        """(C J, n) regressors for every (shape, event time) pair, shape-major."""
        tau = (ev_grid - self.prior.shift_h)[:, None] - np.asarray(t, float)[None, :]   # fold = event - delay
        pairs, _ = self.prior.shapes()
        return np.concatenate([shape_regressor(tau, d, s) for d, s in pairs])

    def _likelihoods(self, t_obs, k_obs, logk_se, t_now, k_ref=None):
        pr = self.prior
        t_obs, y, v, k_ref, noise = self._prep(t_obs, k_obs, logk_se, k_ref)
        grid = self._grid(t_now)
        pairs, logw = pr.shapes()
        ll, means, covs = batch_marginal(y, v, self._regressors(grid, t_obs),
                                         (pr.a_mean, pr.b_mean), (pr.a_sd, pr.b_sd))
        ll = ll.reshape(len(pairs), grid.size) + logw[:, None]
        ll_lin, mean_lin, cov_lin = batch_marginal(y, v, (t_obs - t_now)[None, :],
                                                   (pr.lin_a_mean, pr.lin_b_mean), (pr.lin_a_sd, pr.lin_b_sd))
        return grid, pairs, ll, means, covs, float(ll_lin[0]), mean_lin[0], cov_lin[0], k_ref, noise

    def posterior(self, t_obs: np.ndarray, k_obs: np.ndarray, logk_se: np.ndarray, t_now: float,
                  k_ref: Optional[float] = None) -> TippingPosterior:
        pr = self.prior
        grid, pairs, ll, means, covs, ll_lin, mean_lin, cov_lin, k_ref, noise = self._likelihoods(
            t_obs, k_obs, logk_se, t_now, k_ref)
        logp = np.r_[ll.ravel() + np.log((1 - pr.p_no_tip) / grid.size), ll_lin + np.log(pr.p_no_tip)]
        logp -= logp.max()
        p = np.exp(logp)
        p /= p.sum()
        comp = p[:-1].reshape(ll.shape)
        return TippingPosterior(t_now=t_now, tc_grid=grid, w_grid=comp.sum(0), p_no_tip=float(p[-1]),
                                ab_mean={"sqrt_map": means[int(np.argmax(ll.ravel()))], "linear": mean_lin,
                                         "sqrt_all": means, "linear_cov": cov_lin},
                                k_ref=k_ref, ab_cov=covs, comp_w=comp, shapes=tuple(pairs), noise_var=noise)

    def p_tip_within_many(self, t_obs, k_obs, logk_se, t_now: float, H: float, p_no_tip) -> np.ndarray:
        """P(event within H) for several values of p_no_tip from one likelihood evaluation."""
        grid, _, ll, _, _, ll_lin, *_ = self._likelihoods(t_obs, k_obs, logk_se, t_now)
        ll = ll - np.log(grid.size)
        within = _lse(ll[:, grid <= t_now + H].ravel()) if np.any(grid <= t_now + H) else -np.inf
        tip = _lse(ll.ravel())
        p = np.asarray(p_no_tip, float)
        num = within + np.log1p(-p)
        return np.exp(num - np.logaddexp(tip + np.log1p(-p), ll_lin + np.log(p)))

    # predictive / EIG
    def predictive_components(self, t_obs, k_obs, logk_se, t_now, t_new, se_new=0.05, k_ref=None):
        """Mixture predictive for a normalised measurement at t_new: weights, means, variances.

        Components are every (shape, event time) pair of the posterior followed by the no-tip model;
        post.comp_tc gives the event time of the tipping components.
        """
        pr = self.prior
        post = self.posterior(t_obs, k_obs, logk_se, t_now, k_ref)
        g = self._regressors(post.tc_grid, [t_new])[:, 0]
        m, S = post.ab_mean["sqrt_all"], post.ab_cov
        noise = post.noise_var if np.isfinite(post.noise_var) else pr.sigma_phys ** 2
        mus = m[:, 0] + m[:, 1] * g
        vs = S[:, 0, 0] + 2 * g * S[:, 0, 1] + g * g * S[:, 1, 1] + se_new**2 + noise
        gl = t_new - t_now
        ml, Sl = post.ab_mean["linear"], post.ab_mean["linear_cov"]
        mus = np.r_[mus, ml[0] + ml[1] * gl]
        vs = np.r_[vs, Sl[0, 0] + 2 * gl * Sl[0, 1] + gl * gl * Sl[1, 1] + se_new**2 + noise]
        w = np.r_[post.comp_w.ravel(), post.p_no_tip]
        return post, w, mus, vs


def bayes_factor_sqrt_vs_linear(t_obs, k_obs, logk_se, prior: Optional[TippingPrior] = None) -> float:
    """log Bayes factor  log p(r | sqrt-tipping family) - log p(r | linear-decline family).

    The linear family is r = a + b t with a vague slope prior - the 'generic biomarker'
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
