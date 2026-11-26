"""Virtual patient: systemic fold dynamics -> microvascular reactivity -> NIRS VOT records.

The coupling systemic -> microvascular is *the scientific hypothesis* of SEPSIS-λ.
Two variants are simulated so that analysis pipelines (and Phase-3 power
calculations) can be tested against both:

    hypothesis="dynamic"  (H_dyn)   k_rec tracks |lambda_1(t)|  -> sqrt(t_c - t) shape
    hypothesis="level"    (H_level) k_rec tracks severity level -> linear shape
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

from ..signal.vot import VOTRecord
from .microvascular import MicrovascularParams, VOTProtocol, hypothesis_params, vot_curve
from .nirs import TissueOptics, fit_default_calibration, simulate_sto2_series
from .systemic import MU_FOLD, SystemicModel, fold_time, linear_mu, transition_time

# effective homogeneous excess absorption (cm^-1) by Fitzpatrick phototype I..VI (toy scale)
PHOTOTYPE_MELANIN = {1: 0.0, 2: 0.002, 3: 0.004, 4: 0.008, 5: 0.014, 6: 0.022}

_CALIB = None


def _calibration():
    global _CALIB
    if _CALIB is None:
        _CALIB = fit_default_calibration()
    return _CALIB


@dataclass
class VirtualPatient:
    mu0: float = 0.0
    drift_per_h: float = 0.0          # 0 -> stable patient (no shock)
    onset_h: float = 6.0              # drift starts after the baseline period
    hypothesis: str = "dynamic"
    phototype: int = 2
    micro: MicrovascularParams = field(default_factory=MicrovascularParams)
    systemic: SystemicModel = field(default_factory=SystemicModel)
    protocol: VOTProtocol = field(default_factory=VOTProtocol)
    test_jitter: float = 0.08         # lognormal sd of test-to-test physiological variability of h
    p_motion: float = 0.05
    p_incomplete: float = 0.02
    seed: Optional[int] = None

    def __post_init__(self):
        self.rng = np.random.default_rng(self.seed)
        self.mu_fn = linear_mu(self.mu0, self.drift_per_h, self.onset_h)
        self.t_fold = fold_time(self.mu0, self.drift_per_h, self.onset_h)
        self.lam0 = self.systemic.leading_eigenvalue(self.mu0)
        self._shock_time: Optional[float] = None

    # ----------------------------------------------------------- systemic truth
    def simulate_systemic(self, t_end_h: float, dt_h: float = 1.0 / 60.0):
        t, Z = self.systemic.simulate(self.mu_fn, t_end_h, dt_h, rng=self.rng)
        self._shock_time = transition_time(t, Z)
        return t, Z

    @property
    def shock_time(self) -> float:
        """Observed shock onset (noise-induced transitions may precede the fold)."""
        if self._shock_time is None:
            horizon = (self.t_fold + 24.0) if np.isfinite(self.t_fold) else 24 * 7.0
            self.simulate_systemic(horizon)
        return self._shock_time

    def lambda1(self, t_h: float) -> float:
        if t_h >= self.shock_time:
            return 0.0
        return self.systemic.leading_eigenvalue(self.mu_fn(t_h))

    def reserve(self, t_h: float) -> float:
        if t_h >= self.shock_time:
            return 0.0
        if self.hypothesis == "dynamic":
            return abs(self.lambda1(t_h)) / abs(self.lam0)
        sev = (self.mu0 - self.mu_fn(t_h)) / (self.mu0 - MU_FOLD)
        return float(np.clip(1.0 - sev, 0.0, 1.0))

    def micro_at(self, t_h: float, jitter: bool = True) -> MicrovascularParams:
        p = hypothesis_params(self.micro, self.reserve(t_h), self.hypothesis)
        if jitter and self.test_jitter > 0:
            p = p.with_(h=p.h * float(np.exp(self.test_jitter * self.rng.standard_normal())))
        return p

    # ----------------------------------------------------------------- records
    def vot_record(self, t_h: float) -> VOTRecord:
        pr = self.protocol
        t = pr.time()
        p = self.micro_at(t_h)
        incomplete = self.rng.random() < self.p_incomplete
        s_true = vot_curve(t, p, pr.t_occ, pr.t_rel, q_occ_frac=0.5 if incomplete else 0.0)
        tissue = TissueOptics(melanin_mua=PHOTOTYPE_MELANIN.get(self.phototype, 0.0))
        s_obs = simulate_sto2_series(s_true, self.rng, tissue=tissue, calib=_calibration())
        motion = np.zeros(t.size, dtype=bool)
        if self.rng.random() < self.p_motion:
            t0 = self.rng.uniform(pr.t_occ - 20, pr.t_rel + 50)
            win = (t >= t0) & (t < t0 + self.rng.uniform(3, 10))
            motion[win] = True
            s_obs[win] += self.rng.normal(0, 0.05) + 0.02 * self.rng.standard_normal(win.sum())
        pressure = np.where((t >= pr.t_occ - 8) & (t < pr.t_rel),
                            np.minimum(180.0, 180.0 * (t - pr.t_occ + 8) / 8), 0.0)
        return VOTRecord(t=t, sto2=s_obs, t_occ=pr.t_occ, t_rel=pr.t_rel, motion=motion, pressure=pressure,
                         spo2=None, meta={"t_h": t_h, "k_rec_true": p.k_rec, "lambda1_true": self.lambda1(t_h),
                                          "incomplete": incomplete, "phototype": self.phototype})

    def schedule(self, t_end_h: float, interval_h: float = 1.0) -> List[float]:
        return list(np.arange(0.0, t_end_h + 1e-9, interval_h))


def random_patient(rng: np.random.Generator, septic: Optional[bool] = None, hypothesis: str = "dynamic",
                   **kw) -> VirtualPatient:
    """Sample a patient with individual baseline physiology (inter-individual variability)."""
    septic = bool(rng.random() < 0.4) if septic is None else septic
    base = MicrovascularParams(m=0.0025 * np.exp(0.2 * rng.standard_normal()),
                               q0=0.0125 * np.exp(0.2 * rng.standard_normal()),
                               h=4.0 * np.exp(0.3 * rng.standard_normal()),
                               tau_h=30.0 * np.exp(0.2 * rng.standard_normal()))
    drift = float(rng.uniform(0.008, 0.03)) if septic else 0.0
    return VirtualPatient(mu0=float(rng.uniform(-0.05, 0.1)), drift_per_h=drift,
                          onset_h=float(rng.uniform(4, 12)), hypothesis=hypothesis,
                          phototype=int(rng.integers(1, 7)), micro=base,
                          seed=int(rng.integers(0, 2**31 - 1)), **kw)
