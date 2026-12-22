import numpy as np
import pytest
from scipy.linalg import expm

from seprx.conformal.classification import SplitConformalClassifier, class_coverage, coverage
from seprx.conformal.regression import CQR, SplitConformalRegressor
from seprx.filtering.particle import particle_filter
from seprx.koopman.dmd import dmd, dmdc, hankel_dmd, svht_rank
from seprx.physio.microvascular import MicrovascularParams, vot_curve
from seprx.physio.patient import VirtualPatient
from seprx.signal.vot import VOTRecord, fit_vot


def test_vot_fit_recovers_k_rec():
    pt = VirtualPatient(seed=4, p_motion=0, p_incomplete=0, test_jitter=0.0)
    errs = []
    for _ in range(6):
        rec = pt.vot_record(0.0)
        f = fit_vot(rec)
        assert f.ok, f.reasons
        errs.append(f.k_rec / rec.meta["k_rec_true"] - 1)
    assert abs(np.mean(errs)) < 0.05


def test_vot_qc_flags_incomplete_occlusion():
    pt = VirtualPatient(seed=5, p_motion=0, p_incomplete=1.0)
    f = fit_vot(pt.vot_record(0.0))
    assert not f.ok
    assert any("desaturation" in r or "fit" in r for r in f.reasons)


def test_vot_qc_flags_motion():
    pt = VirtualPatient(seed=6, p_motion=1.0, p_incomplete=0)
    flagged = sum(not fit_vot(pt.vot_record(0.0)).ok for _ in range(5))
    assert flagged >= 4


def test_vot_fit_survives_missing_frames():
    rng = np.random.default_rng(3)
    t = np.arange(0, 240, 0.1)
    p = MicrovascularParams(s_art=0.97, m=2.5e-3, q0=0.0125, h=4.0, tau_h=30.0)
    s = vot_curve(t, p, 60.0, 120.0) + rng.normal(0, 0.004, t.size)
    full = fit_vot(VOTRecord(t=t, sto2=s, t_occ=60.0, t_rel=120.0))
    gaps = s.copy()
    gaps[rng.choice(t.size, 60, replace=False)] = np.nan       # the board sends such frames as zeros
    fit = fit_vot(VOTRecord(t=t, sto2=gaps, t_occ=60.0, t_rel=120.0))
    assert full.ok and fit.ok, fit.reasons
    assert abs(np.log(fit.k_rec / full.k_rec)) < 0.05
    gaps[(t > 70) & (t < 100)] = np.nan
    assert "too many missing samples" in fit_vot(VOTRecord(t=t, sto2=gaps, t_occ=60.0, t_rel=120.0)).reasons
    assert not fit_vot(VOTRecord(t=t, sto2=np.full(t.size, np.nan), t_occ=60.0, t_rel=120.0)).ok


def test_dmd_recovers_complex_pair():
    A = np.array([[-0.1, 0.3], [-0.3, -0.1]])
    Ad = expm(A * 0.1)
    x = np.zeros((2, 300))
    x[:, 0] = [1, 0]
    for k in range(299):
        x[:, k + 1] = Ad @ x[:, k]
    r = dmd(x, 0.1)
    assert np.allclose(np.sort_complex(r.omega), np.sort_complex(np.linalg.eigvals(A)), atol=1e-6)


def test_hankel_dmd_decay_rate():
    t = np.arange(0, 60, 0.5)
    x = 0.2 * np.exp(-0.07 * t)
    r = hankel_dmd(x, 0.5, delays=8)
    assert r.leading_rate() == pytest.approx(-0.07, rel=1e-3)


def test_dmdc_separates_input():
    rng = np.random.default_rng(0)
    A = np.array([[-0.2, 0.1], [0.0, -0.5]])
    Ad, Bd = expm(A * 0.1), np.array([[0.0], [0.1]])
    u = rng.standard_normal((1, 400))
    x = np.zeros((2, 401))
    for k in range(400):
        x[:, k + 1] = Ad @ x[:, k] + Bd @ u[:, k]
    r = dmdc(x, u, 0.1, p=3, r=2)
    assert np.allclose(np.sort(r.omega.real), np.sort(np.linalg.eigvals(A).real), atol=1e-6)


def test_svht_rank_noise():
    rng = np.random.default_rng(0)
    L = rng.standard_normal((100, 3)) @ rng.standard_normal((3, 200)) * 3
    s = np.linalg.svd(L + 0.1 * rng.standard_normal(L.shape), compute_uv=False)
    assert svht_rank(s, L.shape) == 3


def test_conformal_classification_coverage():
    rng = np.random.default_rng(0)
    n, K = 4000, 3
    logits = rng.normal(size=(n, K)) * 1.5
    p = np.exp(logits) / np.exp(logits).sum(1, keepdims=True)
    y = np.array([rng.choice(K, p=pi) for pi in p])
    cp = SplitConformalClassifier(alpha=0.1, mondrian="class").fit(p[:2000], y[:2000])
    s = cp.predict_set(p[2000:])
    assert coverage(s, y[2000:]) >= 0.88
    assert min(class_coverage(s, y[2000:]).values()) >= 0.85


def test_conformal_regression_coverage():
    rng = np.random.default_rng(1)
    x = rng.uniform(0, 1, 4000)
    y = 2 * x + rng.normal(0, 0.1 + 0.3 * x)
    yhat = 2 * x
    r = SplitConformalRegressor(alpha=0.1).fit(y[:2000], yhat[:2000])
    lo, hi = r.interval(yhat[2000:])
    assert np.mean((y[2000:] >= lo) & (y[2000:] <= hi)) >= 0.88
    c = CQR(alpha=0.1).fit(y[:2000], yhat[:2000] - 0.1, yhat[:2000] + 0.1)
    lo, hi = c.interval(yhat[2000:] - 0.1, yhat[2000:] + 0.1)
    assert np.mean((y[2000:] >= lo) & (y[2000:] <= hi)) >= 0.88


def test_particle_filter_linear_gaussian():
    rng = np.random.default_rng(0)
    phi, q, r = 0.9, 0.1, 0.2
    x = np.zeros(100)
    for k in range(1, 100):
        x[k] = phi * x[k - 1] + np.sqrt(q) * rng.standard_normal()
    y = x + np.sqrt(r) * rng.standard_normal(100)
    pf = particle_filter(y[:, None],
                         lambda n, g: g.normal(0, np.sqrt(q / (1 - phi**2)), (n, 1)),
                         lambda X, k, g: phi * X + np.sqrt(q) * g.standard_normal(X.shape),
                         lambda X, yk: -0.5 * ((yk - X[:, 0]) ** 2) / r, n_particles=2000, rng=rng)
    # Kalman filter reference
    m, P, km = 0.0, q / (1 - phi**2), []
    for yk in y:
        K = P / (P + r)
        m, P = m + K * (yk - m), (1 - K) * P
        km.append(m)
        m, P = phi * m, phi**2 * P + q
    assert np.sqrt(np.mean((pf["mean"][:, 0] - np.array(km)) ** 2)) < 0.05
