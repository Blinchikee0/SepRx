r"""Minimal systemic model with a saddle-node (fold) bifurcation.

State z = (x, y):
    x  - "compensation reserve" (healthy branch x ~ +1, shock attractor x ~ -1)
    y  - slow vascular-tone follower (gives cross-correlation between sub-systems)

    dx = s [ x - x^3 + mu(t) + c (y - x) ] dt + sigma_x dW_1
    dy = s gamma (x - y) dt                 + sigma_y dW_2

At equilibrium y = x, so equilibria satisfy x - x^3 + mu = 0 for any c, gamma.
The Jacobian (divided by s) is

    J/s = [[1 - 3x^2 - c,  c     ],
           [gamma,        -gamma ]],   det(J/s) = gamma (3x^2 - 1).

Hence the 2-D fold coincides with the 1-D fold x_f = 1/sqrt(3),
mu_c = -2/(3 sqrt 3).  Near the fold the leading eigenvalue obeys the
square-root law (Wissel 1984)

    lambda_1  ~  -C sqrt(mu - mu_c)   =>   lambda_1^2  is linear in (t_c - t)

when mu drifts linearly in time.  This scaling is the basis of the
tipping-time forecaster in :mod:`seprx.ews.tipping`.

Time unit: hours.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

MU_FOLD: float = -2.0 / (3.0 * np.sqrt(3.0))  # ~ -0.3849
X_FOLD: float = 1.0 / np.sqrt(3.0)


@dataclass
class SystemicModel:
    s: float = 6.0          # rate scale, 1/h
    c: float = 0.5          # x <- y coupling
    gamma: float = 0.8      # y relaxation (relative)
    sigma_x: float = 0.05   # process noise, per sqrt(h)
    sigma_y: float = 0.05

    # dynamics
    def drift(self, z: np.ndarray, mu: float) -> np.ndarray:
        x, y = z[..., 0], z[..., 1]
        dx = self.s * (x - x**3 + mu + self.c * (y - x))
        dy = self.s * self.gamma * (x - y)
        return np.stack([dx, dy], axis=-1)

    def jacobian(self, z: np.ndarray) -> np.ndarray:
        x = float(z[0])
        return self.s * np.array([[1.0 - 3.0 * x * x - self.c, self.c],
                                  [self.gamma, -self.gamma]])

    # equilibria
    @staticmethod
    def upper_equilibrium(mu: float) -> Optional[float]:
        """Largest real root of x - x^3 + mu = 0 on the healthy branch, None past the fold."""
        if mu < MU_FOLD:
            return None
        roots = np.roots([-1.0, 0.0, 1.0, mu])
        real = roots[np.abs(roots.imag) < 1e-9].real
        xs = real[real >= X_FOLD - 1e-9]
        return float(xs.max()) if xs.size else None

    def eigenvalues(self, mu: float) -> Optional[np.ndarray]:
        x = self.upper_equilibrium(mu)
        if x is None:
            return None
        ev = np.linalg.eigvals(self.jacobian(np.array([x, x])))
        return ev[np.argsort(-ev.real)]

    def leading_eigenvalue(self, mu: float) -> float:
        """lambda_1 (1/h) on the healthy branch; 0.0 at/after the fold."""
        ev = self.eigenvalues(mu)
        return 0.0 if ev is None else float(ev[0].real)

    # simulation
    def simulate(self, mu_fn: Callable[[float], float], t_end: float, dt: float = 1.0 / 60.0,
                 z0: Optional[np.ndarray] = None, rng: Optional[np.random.Generator] = None):
        """Euler-Maruyama integration. Returns (t, Z) with Z shape (n, 2)."""
        rng = np.random.default_rng() if rng is None else rng
        n = int(np.ceil(t_end / dt)) + 1
        t = np.arange(n) * dt
        Z = np.empty((n, 2))
        if z0 is None:
            x0 = self.upper_equilibrium(mu_fn(0.0))
            x0 = 1.0 if x0 is None else x0
            z0 = np.array([x0, x0])
        Z[0] = z0
        sq = np.sqrt(dt) * np.array([self.sigma_x, self.sigma_y])
        noise = rng.standard_normal((n - 1, 2)) * sq
        for k in range(n - 1):
            Z[k + 1] = Z[k] + self.drift(Z[k], mu_fn(t[k])) * dt + noise[k]
        return t, Z


@dataclass(frozen=True)
class LinearMu:
    """mu(t) = mu0 for t < onset, then decreases linearly with `rate_per_h` (picklable, unlike a closure)."""
    mu0: float
    rate_per_h: float
    onset_h: float = 0.0

    def __call__(self, t: float) -> float:
        return self.mu0 - self.rate_per_h * max(0.0, t - self.onset_h)


def linear_mu(mu0: float, rate_per_h: float, onset_h: float = 0.0) -> Callable[[float], float]:
    """mu(t) = mu0 for t < onset, then decreases linearly with `rate_per_h`."""
    return LinearMu(float(mu0), float(rate_per_h), float(onset_h))


def fold_time(mu0: float, rate_per_h: float, onset_h: float = 0.0) -> float:
    """Deterministic time at which mu(t) crosses MU_FOLD (inf if no drift)."""
    if rate_per_h <= 0:
        return float("inf")
    return onset_h + (mu0 - MU_FOLD) / rate_per_h


def transition_time(t: np.ndarray, Z: np.ndarray, threshold: float = 0.0) -> float:
    """First time the reserve x falls below `threshold` (observed shock onset)."""
    idx = np.flatnonzero(Z[:, 0] < threshold)
    return float(t[idx[0]]) if idx.size else float("inf")
