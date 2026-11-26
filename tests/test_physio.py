import numpy as np
import pytest

from seprx.physio.microvascular import MicrovascularParams, VOTProtocol, vot_curve
from seprx.physio.nirs import (TissueOptics, detector_intensities, fit_default_calibration, mbll_changes,
                               srs_sto2, EXTINCTION)
from seprx.physio.oscillometry import BPTruth, estimate_bp, simulate_inflation
from seprx.physio.systemic import MU_FOLD, SystemicModel


def test_fold_location_and_sqrt_law():
    m = SystemicModel()
    assert m.upper_equilibrium(MU_FOLD - 1e-3) is None
    assert m.upper_equilibrium(MU_FOLD + 1e-6) == pytest.approx(1 / np.sqrt(3), abs=2e-3)
    # lambda_1^2 linear in (mu - mu_c) close to the fold  (Wissel's square-root law)
    d = np.array([1e-4, 2e-4, 4e-4, 8e-4])
    lam = np.array([m.leading_eigenvalue(MU_FOLD + x) for x in d])
    assert np.all(lam < 0)
    ratio = (lam**2) / d
    assert np.ptp(ratio) / ratio.mean() < 0.05


def test_vot_curve_phases():
    p = MicrovascularParams()
    pr = VOTProtocol()
    t = pr.time()
    s = vot_curve(t, p, pr.t_occ, pr.t_rel)
    base = s[t < pr.t_occ]
    assert np.allclose(base, p.s_base)
    occ = (t >= pr.t_occ + 1) & (t < pr.t_rel)
    slope = np.polyfit(t[occ], s[occ], 1)[0]
    assert slope == pytest.approx(-p.m, rel=1e-3)
    post = t >= pr.t_rel
    assert s[post].max() > p.s_base + 0.02          # reactive hyperemia overshoot
    assert abs(s[-1] - p.s_base) < abs(s[post].max() - p.s_base)   # returns towards baseline (rate q0, slow)


def test_vot_ode_solution_matches_numerical_integration():
    p = MicrovascularParams(h=3.0, tau_h=25.0)
    t = np.linspace(0, 120, 12001)
    s0 = 0.6
    S = s0
    out = []
    for ti in t:
        out.append(S)
        q = p.q0 * (1 + p.h * np.exp(-ti / p.tau_h))
        S += (q * (p.s_art - S) - p.m) * (t[1] - t[0])
    # semi-analytic: occlusion long enough that S(t_rel) = s0
    t_occ = 0.0
    t_rel = (p.s_base - s0) / p.m
    sa = vot_curve(t + t_rel, p, t_occ, t_rel)
    assert np.max(np.abs(sa - np.array(out))) < 2e-3


def test_srs_recovers_sto2_after_calibration():
    cal = fit_default_calibration()
    for s in (0.5, 0.7, 0.85):
        est = cal(srs_sto2(detector_intensities(TissueOptics(sto2=s)))[0])
        assert est == pytest.approx(s, abs=0.01)


def test_mbll_inverts_forward_changes():
    dc = np.array([5.0, -3.0]) * 1e-6     # M
    E = np.array([EXTINCTION[760], EXTINCTION[850]])
    dOD = E @ dc * 3.0 * 4.0
    out = mbll_changes(dOD, 3.0, 4.0)
    assert np.allclose(out.ravel(), [5.0, -3.0], atol=1e-9)


def test_oscillometry_accuracy():
    rng = np.random.default_rng(0)
    errs = []
    for _ in range(10):
        bp = BPTruth(sbp=rng.uniform(100, 160), dbp=rng.uniform(55, 85), hr_bpm=rng.uniform(60, 110))
        t, p = simulate_inflation(bp, p_end=bp.sbp + 50, rng=rng)
        r = estimate_bp(t, p)
        assert r.ok
        errs.append([r.sbp - bp.sbp, r.map - bp.map])
    e = np.abs(np.array(errs))
    assert e[:, 0].mean() < 8 and e[:, 1].mean() < 6
