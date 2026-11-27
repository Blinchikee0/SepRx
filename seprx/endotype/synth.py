r"""Synthetic immune cohort that respects the PROVIDE / ImmunoSep endotype definition.

Ground truth is a *rule* on two latent quantities (Cell Rep Med 2022; JAMA ImmunoSep):
    MALS              ferritin > 4420 ng/mL
    IMMUNOPARALYSIS   not MALS and mHLA-DR < 5000 receptors/monocyte
    INTERMEDIATE      otherwise
Population distributions are tuned so that prevalences ~ 20.0 / 42.9 / 37.1 %.

    log10 ferritin ~ N(3.00, 0.75)              -> P(> 4420) ~ 0.20
    log10 HLA-DR   ~ N(3.667, 0.35)             -> P(< 5000) ~ 0.54

The ImmunoChip never sees HLA-DR.  It sees *function*: the TNF response to LPS
(responsiveness ~ (HLA-DR/15000)^0.9) and leukocyte mechanophenotype; plus a
direct ferritin immunoassay (CV 10 %).  The classifier must therefore infer
the HLA-DR side of the rule from function - the source of irreducible
uncertainty that conformal prediction has to expose.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

from .cells import handcrafted_features, population_for, render, sample_cells
from .tnf import EABSensor, TNFKinetics, measure_tnf_curve, tnf_features

ENDOTYPES = ("MALS", "IMMUNOPARALYSIS", "INTERMEDIATE")
FERRITIN_THR = 4420.0
HLADR_THR = 5000.0


def provide_rule(ferritin: float, hla_dr: float) -> int:
    if ferritin > FERRITIN_THR:
        return 0
    return 1 if hla_dr < HLADR_THR else 2


@dataclass
class ImmuneSample:
    label: int
    ferritin_true: float
    hla_dr: float
    ferritin_meas: float
    tnf: Dict[str, np.ndarray]
    cells: Dict[str, np.ndarray]
    cells_lps: Optional[Dict[str, np.ndarray]] = None
    images: Optional[np.ndarray] = None
    features: Dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class AssayConfig:
    incubation_min: float = 30.0
    sensor: EABSensor = field(default_factory=lambda: EABSensor(kd_molar=1e-11))
    n_cells: int = 2000
    n_images: int = 0                  # >0 to render images for the deep model
    ferritin_cv: float = 0.10
    functional_mechano: bool = False   # zone A re-measured after 15 min LPS (proposed upgrade)


def sample_patient(rng: np.random.Generator, cfg: AssayConfig = AssayConfig()) -> ImmuneSample:
    lf = 10 ** rng.normal(3.00, 0.75)
    hla = 10 ** rng.normal(3.667, 0.35)
    label = provide_rule(lf, hla)
    resp = (hla / 15000.0) ** 0.9 * np.exp(0.25 * rng.standard_normal())
    activation = float(np.clip((np.log10(lf) - 2.5) / 1.5, 0, 1.5)) + 0.2 * rng.standard_normal()
    kin = TNFKinetics(amplitude_pgml=2000.0 * resp * (1 + 0.3 * max(activation, 0)),
                      tau_a=5.0 / (1 + 0.5 * max(activation, 0)), tau_r=40.0)
    tnf = measure_tnf_curve(kin, cfg.sensor, cfg.incubation_min, rng)
    lymph = 0.25 * np.clip(resp, 0.2, 1.5) ** 0.5 * np.exp(0.2 * rng.standard_normal())
    pop = population_for(activation, float(np.clip(resp, 0, 2)), lymph)
    cells = sample_cells(pop, cfg.n_cells, rng)
    cells_lps = None
    if cfg.functional_mechano:
        pop2 = population_for(activation + 0.8 * float(np.clip(resp, 0, 2)), float(np.clip(resp, 0, 2)), lymph)
        cells_lps = sample_cells(pop2, cfg.n_cells, rng)
    fm = lf * np.exp(cfg.ferritin_cv * rng.standard_normal())
    s = ImmuneSample(label, lf, hla, fm, tnf, cells, cells_lps)
    if cfg.n_images:
        sub = {k: v[: cfg.n_images] for k, v in cells.items()}
        s.images = render(sub, rng)
    s.features = featurize(s)
    return s


def featurize(s: ImmuneSample) -> Dict[str, float]:
    f = {"log_ferritin": float(np.log10(s.ferritin_meas))}
    f.update(tnf_features(s.tnf["t"], s.tnf["est"]))
    f.update(handcrafted_features(s.cells))
    if s.cells_lps is not None:
        g = handcrafted_features(s.cells_lps)
        f["delta_di_lps"] = g["di_mean"] - f["di_mean"]
        f["delta_size_lps"] = g["size_mean"] - f["size_mean"]
    return f


def sample_cohort(n: int, rng: np.random.Generator, cfg: AssayConfig = AssayConfig()) -> List[ImmuneSample]:
    return [sample_patient(rng, cfg) for _ in range(n)]


def to_matrix(cohort: List[ImmuneSample]):
    keys = sorted(cohort[0].features)
    X = np.array([[s.features[k] for k in keys] for s in cohort], float)
    y = np.array([s.label for s in cohort], int)
    return X, y, keys
