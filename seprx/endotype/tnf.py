r"""Ex-vivo LPS -> TNF-alpha kinetics and an electrochemical aptamer (E-AB) sensor model.

Kinetics (linear signalling cascade, whole blood at 37 °C, t in minutes):

    a(t)  = 1 - exp(-t / tau_a)                    TLR4 pathway activation
    dR/dt = a(t) - R / tau_r                       TNF mRNA (arbitrary units)
    dT/dt = A * R / N - T / tau_p                  secreted TNF (pg/mL), N normalises T(240) = A

A three-stage cascade starts like t^3: protein at 30 min is a small fraction of
the 4-h value.  This is the quantitative reason why the 30-minute incubation in
the original concept is the riskiest number in the whole system (see docs).

E-AB sensor (square-wave voltammetry, methylene-blue reporter):

    occupancy   theta = C / (K_d + C)          (C in molar; TNF trimer 52 kDa)
    i_on(t)     = i0 * D(t) * (1 + g_on  theta) + noise     (signal-on frequency)
    i_off(t)    = i0 * D(t) * (1 - g_off theta) + noise     (signal-off frequency)
    drift D(t)  = 1 - d1 (1 - e^{-t/tau_d}) - d2 t           (fouling + SAM desorption)

Kinetic differential measurement (KDM; Arroyo-Currás et al., PNAS 2017):

    KDM = (i_on/i_on0 - i_off/i_off0) / ((i_on/i_on0 + i_off/i_off0)/2)  ≈ (g_on + g_off) theta

cancels multiplicative drift to first order.  A second, scrambled-sequence
electrode (calibration channel) measures residual drift directly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np

TNF_TRIMER_DA = 52_000.0
PGML_TO_MOLAR = 1e-9 / TNF_TRIMER_DA   # 1 pg/mL -> mol/L


@dataclass(frozen=True)
class TNFKinetics:
    amplitude_pgml: float = 2000.0   # T(240 min)
    tau_a: float = 5.0
    tau_r: float = 40.0
    tau_p: float = 200.0

    def curve(self, t_min: np.ndarray) -> np.ndarray:
        """Exact solution of the cascade (sum of exponentials), normalised so that T(240) = amplitude."""
        t = np.asarray(t_min, float)
        terms = [(1.0, 0.0), (-1.0, 1.0 / self.tau_a)]          # a(t) = 1 - e^{-t/tau_a}
        terms = _first_order_stage(terms, 1.0 / self.tau_r)      # mRNA
        terms = _first_order_stage(terms, 1.0 / self.tau_p)      # secreted protein
        T = _eval_terms(terms, t)
        return self.amplitude_pgml * T / _eval_terms(terms, np.array([240.0]))[0]


def _first_order_stage(terms, beta):
    """Response of y' = u - beta y, y(0) = 0 to u(t) = sum c_i e^{-k_i t} (exact).

    Each term maps to c_i (e^{-k_i t} - e^{-beta t}) / (beta - k_i); a coincident rate is
    nudged by 1e-9 relative (the limit c t e^{-beta t} is approached to ~1e-9).
    """
    out, c_beta = [], 0.0
    for c, k in terms:
        if abs(beta - k) < 1e-12 * max(beta, 1.0):
            k = k * (1 + 1e-9) + 1e-15
        out.append((c / (beta - k), k))
        c_beta -= c / (beta - k)
    out.append((c_beta, beta))
    return out


def _eval_terms(terms, t):
    return sum(c * np.exp(-k * t) for c, k in terms)


@dataclass(frozen=True)
class EABSensor:
    kd_molar: float = 1e-9      # typical aptamer affinity: nM
    i0_nA: float = 200.0
    g_on: float = 0.6
    g_off: float = 0.4
    d1: float = 0.15            # fast fouling amplitude
    tau_d: float = 8.0          # min
    d2: float = 0.0015          # slow desorption per min
    noise_rel: float = 0.004    # per-scan relative noise

    def scan(self, conc_pgml: np.ndarray, t_min: np.ndarray, rng: np.random.Generator,
             scrambled: bool = False) -> Dict[str, np.ndarray]:
        C = np.asarray(conc_pgml, float) * PGML_TO_MOLAR
        theta = 0.0 if scrambled else C / (self.kd_molar + C)
        D = 1.0 - self.d1 * (1 - np.exp(-np.asarray(t_min) / self.tau_d)) - self.d2 * np.asarray(t_min)
        n = np.size(t_min)
        i_on = self.i0_nA * D * (1 + self.g_on * theta) * (1 + self.noise_rel * rng.standard_normal(n))
        i_off = self.i0_nA * D * (1 - self.g_off * theta) * (1 + self.noise_rel * rng.standard_normal(n))
        return {"i_on": i_on, "i_off": i_off}

    def kdm(self, i_on: np.ndarray, i_off: np.ndarray) -> np.ndarray:
        a, b = i_on / i_on[0], i_off / i_off[0]
        return (a - b) / (0.5 * (a + b))

    def invert(self, kdm: np.ndarray) -> np.ndarray:
        """KDM -> concentration (pg/mL).

        With a = 1 + g_on θ, b = 1 - g_off θ:  KDM = g θ / (1 + δ θ),  g = g_on + g_off,
        δ = (g_on - g_off)/2  =>  θ = KDM / (g - δ KDM);  then Langmuir C = K_d θ / (1 - θ).
        """
        g, d = self.g_on + self.g_off, 0.5 * (self.g_on - self.g_off)
        theta = np.clip(kdm / np.maximum(g - d * kdm, 1e-6), 0.0, 0.98)
        return self.kd_molar * theta / (1 - theta) / PGML_TO_MOLAR


def measure_tnf_curve(kin: TNFKinetics, sensor: EABSensor, incubation_min: float, rng: np.random.Generator,
                      scan_every_min: float = 1.0, use_reference: bool = True) -> Dict[str, np.ndarray]:
    t = np.arange(0.0, incubation_min + 1e-9, scan_every_min)
    true = kin.curve(t)
    s = sensor.scan(true, t, rng)
    k = sensor.kdm(s["i_on"], s["i_off"])
    if use_reference:
        ref = sensor.scan(np.zeros_like(t), t, rng, scrambled=True)
        k = k - sensor.kdm(ref["i_on"], ref["i_off"])
    est = sensor.invert(k)
    return {"t": t, "true": true, "kdm": k, "est": est}


def tnf_features(t: np.ndarray, est: np.ndarray) -> Dict[str, float]:
    """Shape features of the measured accumulation curve (robust to noise)."""
    n = max(3, t.size // 4)
    end = float(np.mean(est[-n:]))
    # cubic onset model T ≈ c t^3 fitted on the whole curve (least squares, closed form)
    t3 = t**3
    c = float(np.dot(t3, est) / max(np.dot(t3, t3), 1e-12))
    slope = float(np.polyfit(t[-2 * n:], est[-2 * n:], 1)[0]) if t.size >= 2 * n else np.nan
    # NB: a matched-filter amplitude (projection on the kinetic templates) was tested and gave no
    # AUROC gain (±0.004): with a ~t^3 onset the last quarter already carries almost all the energy.
    return {"tnf_end": end, "tnf_log_end": float(np.log1p(max(end, 0.0))), "tnf_cubic_coef": c,
            "tnf_late_slope": slope}
