"""Closed loop:  patch (hourly VOT) -> alarm -> 100 µL blood -> ImmunoChip -> doctor screen.

Design decision carried over from the concept: the alarm triggers a *blood draw*,
never a treatment.  The screen shows numbers with uncertainty and no recommendation.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from scipy.signal import lfilter

from ..conformal.classification import SplitConformalClassifier
from ..endotype.classical import ClassicalEndotyper, EndotypeReport, make_report
from ..endotype.synth import AssayConfig, ImmuneSample, sample_cohort, to_matrix
from ..ews.cusum import BaselineCUSUM
from ..ews.tipping import TippingForecaster, TippingPosterior
from ..koopman.consistency import ConsistencyMonitor
from ..koopman.dmd import recovery_rate_dmd, recovery_rate_dmd_batch  # noqa: F401
from ..physio.microvascular import vot_curve, MicrovascularParams
from ..signal.vot import VOTFit, VOTFitPrior, VOTRecord, fit_vot, patient_prior


@dataclass
class MonitorState:
    t_h: float
    fit: VOTFit
    valid: bool
    cusum: Dict = field(default_factory=dict)
    p_tip: Dict[float, float] = field(default_factory=dict)
    ttt_q: Optional[np.ndarray] = None
    p_no_tip: float = np.nan
    consistency: Dict = field(default_factory=dict)
    alarm: bool = False
    alarm_reason: str = ""


class SepRxMonitor:
    def __init__(self, forecaster: Optional[TippingForecaster] = None, cusum: Optional[BaselineCUSUM] = None,
                 alarm_H: float = 12.0, alarm_p: float = 0.5, horizons=(6.0, 12.0, 24.0),
                 consistency: ConsistencyMonitor = ConsistencyMonitor(), check_consistency: bool = True,
                 ttt_cqr_margin_h: float = 2.8, timing_forecaster: Optional[TippingForecaster] = None,
                 vot_se: str = "laplace", personal_prior_after: int = 0):
        # CQR margin from exp. 9, re-estimate it on local calibration data
        self.ttt_margin = ttt_cqr_margin_h
        # optional narrower model used only for the time-to-shock interval (exp. 10)
        self.fc_timing = timing_forecaster
        self.vot_se = vot_se
        # after this many valid tests, refit them with a personal S_a / tau_h prior and replay (exp. 13)
        self.personal_prior_after = personal_prior_after
        self.prior: Optional[VOTFitPrior] = None
        self._records: List = []
        self.check_consistency = check_consistency
        self.fc = forecaster or TippingForecaster()
        self.cusum = cusum or BaselineCUSUM()
        self._cusum0 = copy.deepcopy(self.cusum)
        self.alarm_H, self.alarm_p, self.horizons = alarm_H, alarm_p, horizons
        self.cons = consistency
        self.T: List[float] = []
        self.K: List[float] = []
        self.S: List[float] = []
        self.history: List[MonitorState] = []
        self.alarm_time: Optional[float] = None
        self.posterior: Optional[TippingPosterior] = None

    def _consistency(self, rec: VOTRecord, fit: VOTFit, n_boot: int = 40) -> Dict:
        """Posterior-predictive check: DMD rate of the data vs. the DMD-rate distribution of the
        fitted model + re-sampled AR(1) residual noise (parametric bootstrap).

        Running the *same* (noise-biased) linear estimator on model replicates cancels the
        known noise bias of DMD, so z measures genuine model-data mismatch only.
        """
        p = fit.params
        mp = MicrovascularParams(p["s_art"], p["m"], p["q0"], p["h"], p["tau_h"])
        valid = np.isfinite(rec.sto2) & (~rec.motion if rec.motion is not None else True)
        model = vot_curve(rec.t, mp, rec.t_occ, rec.t_rel)
        r = (rec.sto2 - model)[valid]
        rho = float(np.clip(np.corrcoef(r[:-1], r[1:])[0, 1], 0, 0.95)) if r.size > 3 else 0.0
        sd = float(np.std(r))
        rng = np.random.default_rng(int(1e3 * rec.meta.get("t_h", 0)) + 7)
        # AR(1) residual replicates, generated with one IIR filter call (stationary start)
        w = rng.standard_normal((n_boot, rec.t.size))
        w[:, 0] /= np.sqrt(1 - rho**2)
        E = lfilter([sd * np.sqrt(1 - rho**2)], [1.0, -rho], w, axis=1)
        Y = np.vstack([rec.sto2, model[None, :] + E])
        base_win = (rec.t >= rec.t_occ - 30) & (rec.t < rec.t_occ)
        bases = np.r_[fit.features["s_base"], np.median(Y[1:, base_win], axis=1)]
        rates = recovery_rate_dmd_batch(rec.t, Y, rec.t_rel, bases)       # row 0 = observed
        d_obs, reps = rates[0], rates[1:]
        reps = reps[np.isfinite(reps)]
        if reps.size < 5 or not np.isfinite(d_obs):
            return {"z": np.nan, "consistent": True, "interval_inflation": 1.0, "message": "check skipped"}
        return self.cons.check(d_obs, 0.0, float(np.mean(reps)), float(np.std(reps) + 1e-9))

    def _fit(self, rec: VOTRecord) -> VOTFit:
        if self.prior is None:
            return fit_vot(rec, se=self.vot_se)
        return fit_vot(rec, se=self.vot_se, prior=self.prior)

    def ingest(self, t_h: float, rec: VOTRecord) -> MonitorState:
        st = self.ingest_fit(t_h, self._fit(rec), rec)
        if self.personal_prior_after and self.prior is None:
            self._records.append((t_h, rec))
            if sum(s.valid for s in self.history) >= self.personal_prior_after:
                st = self._switch_to_personal_prior()
        return st

    def _switch_to_personal_prior(self) -> MonitorState:
        self.prior = patient_prior([r for _, r in self._records])
        self.T, self.K, self.S, self.history = [], [], [], []
        self.alarm_time, self.posterior = None, None
        self.cusum = copy.deepcopy(self._cusum0)
        st = None
        for t_h, rec in self._records:
            st = self.ingest_fit(t_h, self._fit(rec), rec)
        self._records = []
        return st

    def ingest_fit(self, t_h: float, fit: VOTFit, rec: Optional[VOTRecord] = None) -> MonitorState:
        """Update with an already fitted test (lets several monitors share one set of fits)."""
        st = MonitorState(t_h=t_h, fit=fit, valid=fit.ok)
        if fit.ok:
            st.consistency = self._consistency(rec, fit) if (self.check_consistency and rec is not None) else {}
            infl = st.consistency.get("interval_inflation", 1.0)
            self.T.append(t_h)
            self.K.append(fit.k_rec)
            self.S.append(fit.log_k_se * infl)
            st.cusum = self.cusum.update(float(np.log(fit.tau_rec)))
        if len(self.T) >= self.fc.n_baseline + 2:
            post = self.fc.posterior(np.array(self.T), np.array(self.K), np.array(self.S), t_h)
            self.posterior = post
            st.p_tip = {H: post.p_tip_within(H) for H in self.horizons}
            tpost = post if self.fc_timing is None else self.fc_timing.posterior(
                np.array(self.T), np.array(self.K), np.array(self.S), t_h)
            q = tpost.time_to_tip_quantiles((0.1, 0.5, 0.9))
            st.ttt_q = np.array([q[0] - self.ttt_margin, q[1], q[2] + self.ttt_margin])
            st.p_no_tip = post.p_no_tip
        reasons = []
        if st.cusum.get("alarm"):
            reasons.append("CUSUM: sustained rise of tau_rec vs own baseline")
        if st.p_tip.get(self.alarm_H, 0.0) >= self.alarm_p:
            reasons.append(f"P(tipping within {self.alarm_H:g} h) = {st.p_tip[self.alarm_H]:.2f}")
        if reasons and self.alarm_time is None:
            self.alarm_time = t_h
        st.alarm = self.alarm_time is not None
        st.alarm_reason = "; ".join(reasons)
        self.history.append(st)
        return st


class ImmunoChipAnalyzer:
    """Classical endotyper trained on the synthetic cohort (replace with real data in Phase 2)."""

    def __init__(self, alpha: float = 0.1, cfg: AssayConfig = AssayConfig(n_cells=800)):
        self.cfg = cfg
        self.model = ClassicalEndotyper(alpha=alpha)
        self.keys: List[str] = []

    def train_synthetic(self, n: int = 1500, seed: int = 0) -> "ImmunoChipAnalyzer":
        rng = np.random.default_rng(seed)
        X, y, self.keys = to_matrix(sample_cohort(n, rng, self.cfg))
        n_tr = int(0.6 * n)
        self.model.fit(X[:n_tr], y[:n_tr], X[n_tr:], y[n_tr:])
        return self

    def analyze(self, sample: ImmuneSample) -> EndotypeReport:
        x = np.array([sample.features[k] for k in self.keys])
        return self.model.report(x)


def doctor_screen_text(mon: SepRxMonitor, rep: Optional[EndotypeReport] = None) -> str:
    st = mon.history[-1]
    lines = [f"=== SepRx  t = {st.t_h:.0f} h ===",
             f"valid VOT tests: {len(mon.T)} / {len(mon.history)}"]
    if mon.T:
        lines.append(f"tau_rec (last valid): {1 / mon.K[-1]:.1f} s   (baseline {1 / np.mean(mon.K[:4]):.1f} s)")
    if st.p_tip:
        lines.append("P(tipping within 6/12/24 h): " + " / ".join(f"{st.p_tip[h]:.2f}" for h in mon.horizons))
        lines.append(f"time-to-tipping, conformal 80% interval [{max(st.ttt_q[0], 0):.1f}, {st.ttt_q[2]:.1f}] h, "
                     f"median {st.ttt_q[1]:.1f} h (wide by design: trust P(within H) more than the point value)"
                     f"   P(no tipping) = {st.p_no_tip:.2f}")
    if st.consistency and not st.consistency.get("consistent", True):
        lines.append("!! " + st.consistency["message"])
    if st.alarm:
        lines.append(f"ALARM since t = {mon.alarm_time:.0f} h -> draw 100 µL EDTA blood for ImmunoChip  ({st.alarm_reason})")
    if rep is not None:
        lines.append("Endotype probabilities  MALS / IMMUNOPARALYSIS / INTERMEDIATE: "
                     + " / ".join(f"{p:.2f}" for p in rep.probs))
        lines.append(f"90%-conformal set: {{{', '.join(rep.conformal_set)}}} - {rep.message}")
    lines.append("No treatment recommendation is made. Decision rests with the physician.")
    return "\n".join(lines)
