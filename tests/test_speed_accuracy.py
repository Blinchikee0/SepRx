"""Equivalence and accuracy tests for the vectorised / exact implementations."""
import numpy as np
import pytest

from seprx.endotype.tnf import TNFKinetics
from seprx.ews.cusum import _transition, calibrate_h
from seprx.ews.empirical_bayes import TrainSeries, fit_baseline_prior, fit_tipping_prior
from seprx.ews.passive import ar1_noise_robust, ar1_ols, window_stats, window_xcorr
from seprx.ews.tipping import batch_marginal
from seprx.koopman.dmd import recovery_rate_dmd, recovery_rate_dmd_batch
from seprx.physio.microvascular import MicrovascularParams, VOTProtocol, _post_release, vot_curve
from seprx.physio.patient import VirtualPatient
from seprx.signal.vot import fit_vot


def test_batch_marginal_equals_direct_algebra():
    rng = np.random.default_rng(0)
    t = np.arange(30.0)
    y = 1 + 0.1 * rng.standard_normal(30)
    v = 0.01 + 0.01 * rng.random(30)
    g = np.sqrt(np.clip(np.array([35.0, 60.0])[:, None] - t[None, :], 0, None))
    ll, m, c = batch_marginal(y, v, g, (0.3, 0.15), (0.3, 0.15))
    for j in range(2):
        G = np.c_[np.ones(30), g[j]]
        S0 = np.diag([0.09, 0.0225])
        Sig = np.diag(v) + G @ S0 @ G.T
        r = y - G @ np.array([0.3, 0.15])
        direct = -0.5 * (r @ np.linalg.solve(Sig, r) + np.linalg.slogdet(Sig)[1] + 30 * np.log(2 * np.pi))
        assert ll[j] == pytest.approx(direct, abs=1e-8)
        P = np.linalg.inv(np.linalg.inv(S0) + (G.T / v) @ G)
        assert np.allclose(c[j], P, atol=1e-12)


def test_vectorised_brook_evans_row_sums():
    R = _transition(0.5, 4.0, 100, 0.0)
    assert np.all(R >= 0) and np.all(R.sum(1) <= 1 + 1e-12)
    assert calibrate_h(0.5, 168, 0.2) == pytest.approx(4.766, abs=2e-3)


def test_vot_fast_path_matches_fine_reference():
    pr, p = VOTProtocol(), MicrovascularParams(h=3.0, tau_h=25.0)
    t = pr.time()
    fast = vot_curve(t, p, pr.t_occ, pr.t_rel)
    tr = t[t >= pr.t_rel] - pr.t_rel
    tg = np.linspace(0, tr.max(), 100001)
    ref = np.interp(tr, tg, _post_release(tg, p, p.s_base - p.m * 60))
    assert np.abs(fast[t >= pr.t_rel] - ref).max() < 1e-6


def test_tnf_closed_form_matches_ode():
    from scipy.integrate import solve_ivp
    k = TNFKinetics(tau_a=3.0, tau_r=40.0, tau_p=200.0)
    sol = solve_ivp(lambda t, y: [1 - np.exp(-t / k.tau_a) - y[0] / k.tau_r, y[0] - y[1] / k.tau_p],
                    [0, 240], [0, 0], rtol=1e-11, atol=1e-13, dense_output=True)
    tt = np.array([10.0, 60.0, 240.0])
    ref = 2000 * sol.sol(tt)[1] / sol.sol([240.0])[1][0]
    assert np.allclose(k.curve(tt), ref, rtol=1e-8)


def test_window_stats_match_scalar_estimators():
    rng = np.random.default_rng(1)
    x = np.cumsum(rng.standard_normal(300)) * 0.1 + rng.standard_normal(300)
    st = window_stats(x, 30)
    w = x[50:80]
    assert st["variance"][50] == pytest.approx(np.var(w))
    assert st["ar1"][50] == pytest.approx(ar1_ols(w))
    assert st["ar1_robust"][50] == pytest.approx(ar1_noise_robust(w), nan_ok=True)
    i = int(np.flatnonzero(np.isfinite(st["ar1_robust"]))[0])
    assert st["ar1_robust"][i] == pytest.approx(ar1_noise_robust(x[i:i + 30]))
    xc = window_xcorr(x, -x + 0.01 * rng.standard_normal(300), 30)
    assert np.all(xc < -0.99)


def test_batched_dmd_equals_single():
    rec = VirtualPatient(seed=2, p_motion=0).vot_record(0.0)
    f = fit_vot(rec)
    a = recovery_rate_dmd(rec.t, rec.sto2, rec.t_rel, f.features["s_base"])["rate"]
    b = recovery_rate_dmd_batch(rec.t, rec.sto2[None, :], rec.t_rel, np.array([f.features["s_base"]]))[0]
    assert a == pytest.approx(b, rel=1e-9)


def test_map_fit_is_unbiased_on_clean_records():
    pt = VirtualPatient(seed=4, p_motion=0, p_incomplete=0, test_jitter=0.0)
    errs = [np.log(f.k_rec / r.meta["k_rec_true"]) for r in (pt.vot_record(0.0) for _ in range(6))
            for f in [fit_vot(r)]]
    assert abs(np.mean(errs)) < 0.03


def test_empirical_bayes_recovers_delay_and_noise():
    rng = np.random.default_rng(3)
    series = []
    for _ in range(40):
        ev = rng.uniform(30, 50)
        t = np.arange(0.0, ev - 0.5)
        a, b = 0.3 + 0.03 * rng.standard_normal(), 0.13 + 0.01 * rng.standard_normal()
        y = a + b * np.sqrt(np.clip(ev - 3.0 - t, 0, None))
        k = 0.07 * y / y[:4].mean() * np.exp(0.05 * rng.standard_normal(t.size))
        series.append(TrainSeries(t, k, np.full(t.size, 0.02), ev))
    for _ in range(20):
        t = np.arange(0.0, 60.0)
        series.append(TrainSeries(t, 0.07 * np.exp(0.05 * rng.standard_normal(60)), np.full(60, 0.02), np.inf))
    pr = fit_tipping_prior(series, tune_p=False)
    assert pr.shift_h == pytest.approx(3.0, abs=0.75)
    assert 0.02 < pr.sigma_phys < 0.08
    bp = fit_baseline_prior(series)
    assert bp.s_w == pytest.approx(0.05, abs=0.02)


def test_structured_latent_sde_is_stable_and_consistent():
    torch = pytest.importorskip("torch")
    from seprx.ml.latent_sde import LatentSDE, LatentSDEConfig
    torch.manual_seed(0)
    m = LatentSDE(LatentSDEConfig(structured=True, hidden=16, ctx_dim=8, res_scale=0.0))
    W = torch.randn(32, 2) * 3
    ev = m.linear_eigenvalues(W)
    assert np.all(ev.real < 0)                       # stable for ANY latent context w
    # with the residual switched off the path Jacobian equals A(w): both read-outs coincide
    lam_lin = ev.real[0, -1]
    lam_jac = m.leading_eigenvalue(W[0])
    assert lam_jac == pytest.approx(lam_lin, abs=1e-5)
