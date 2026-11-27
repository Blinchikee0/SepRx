import numpy as np
import pytest

from seprx.ews.cusum import BaselineCUSUM, calibrate_h, cusum_arl, cusum_false_alarm_prob
from seprx.ews.fisher import ar1_crlb_closed_form, active_fisher, crlb_lambda, passive_fisher
from seprx.ews.passive import ar1_noise_robust, ar1_ols, ou_mle, phi_to_lambda
from seprx.ews.tipping import TippingForecaster, bayes_factor_sqrt_vs_linear


def ou(lam, D, s, n, dt, rng):
    phi = np.exp(lam * dt)
    q = D / abs(lam) * (1 - phi**2)
    x = np.empty(n)
    x[0] = rng.normal(0, np.sqrt(D / abs(lam)))
    for k in range(1, n):
        x[k] = phi * x[k - 1] + np.sqrt(q) * rng.standard_normal()
    return x + s * rng.standard_normal(n)


def test_whittle_matches_ar1_closed_form():
    I = passive_fisher(-0.05, 1e-6, 1e-14, 1.0, 3600, include_noise_param=False)
    assert np.sqrt(crlb_lambda(I, 0)) == pytest.approx(np.sqrt(ar1_crlb_closed_form(-0.05, 1.0, 3600)), rel=1e-3)


def test_active_information_grows_with_amplitude():
    I1 = active_fisher(-0.03, 0.05, 1e-6, 4e-6, 0.5, 60)
    I2 = active_fisher(-0.03, 0.20, 1e-6, 4e-6, 0.5, 60)
    assert crlb_lambda(I2, 1) < crlb_lambda(I1, 1)


def test_gamma_ratio_is_robust_to_observation_noise():
    rng = np.random.default_rng(0)
    lam, dt = -0.05, 1.0
    est_ols, est_rob = [], []
    for _ in range(30):
        y = ou(lam, 1e-6, 0.004, 4000, dt, rng)    # observation noise comparable to the signal
        est_ols.append(phi_to_lambda(ar1_ols(y), dt))
        est_rob.append(phi_to_lambda(ar1_noise_robust(y), dt))
    assert abs(np.mean(est_rob) / lam - 1) < 0.25
    assert np.mean(est_ols) / lam - 1 > 0.5          # naive AR(1) badly biased


def test_ou_mle():
    rng = np.random.default_rng(1)
    y = ou(-0.1, 1e-4, 0.005, 3000, 1.0, rng)
    r = ou_mle(y, 1.0)
    assert r["lambda"] == pytest.approx(-0.1, rel=0.35)


def test_brook_evans_matches_monte_carlo():
    k, h = 0.5, 3.0
    rng = np.random.default_rng(0)
    rl = []
    for _ in range(1500):
        S, n = 0.0, 0
        while True:
            n += 1
            S = max(0.0, S + rng.standard_normal() - k)
            if S > h:
                break
        rl.append(n)
    assert cusum_arl(k, h) == pytest.approx(np.mean(rl), rel=0.08)


def test_calibrated_h_meets_budget():
    h = calibrate_h(0.5, 168, 0.2)
    assert cusum_false_alarm_prob(0.5, h, 168) <= 0.2 + 1e-6
    assert cusum_false_alarm_prob(0.5, h * 0.9, 168) > 0.2


def test_self_starting_cusum_stable_vs_shift():
    rng = np.random.default_rng(3)
    fa = 0
    for _ in range(40):
        c = BaselineCUSUM()
        base = np.log(16) + rng.normal(0, 0.3)
        for _ in range(168):
            c.update(base + 0.1 * rng.standard_normal())
        fa += c.cusum.alarm_index is not None
    assert fa / 40 <= 0.35
    c = BaselineCUSUM()
    for i in range(60):
        c.update(np.log(16) + 0.1 * rng.standard_normal() + (0.4 if i >= 30 else 0.0))
    assert c.cusum.alarm_index is not None and c.cusum.alarm_index < 45


def _synthetic_rates(tc, n=30, floor=0.3, seed=0, noise=0.03):
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=float)
    k = (floor + (1 - floor) * np.sqrt(np.clip(tc - t, 0, None) / tc)) * 0.07
    k *= np.exp(noise * rng.standard_normal(n))
    return t, k, np.full(n, noise)


def test_tipping_posterior_detects_approach():
    t, k, se = _synthetic_rates(tc=32.0)
    post = TippingForecaster().posterior(t, k, se, t_now=t[-1])
    # true time-to-tipping is 3 h; the floor/slope are weakly identified, so the posterior is
    # honest-but-wide.  Require clear separation from the stable case (P12 < 0.15 there).
    assert post.p_tip_within(12) > 0.35
    q = post.time_to_tip_quantiles((0.5,))[0]
    assert 0 < q < 10


def test_tipping_posterior_stable_patient():
    rng = np.random.default_rng(2)
    t = np.arange(40.0)
    k = 0.07 * np.exp(0.06 * rng.standard_normal(40))
    post = TippingForecaster().posterior(t, k, np.full(40, 0.03), t_now=39)
    assert post.p_tip_within(12) < 0.15


def test_bayes_factor_discriminates_hypotheses_on_virtual_patients():
    from seprx.physio.patient import VirtualPatient
    from seprx.signal.vot import fit_vot
    out = {}
    for hyp in ("dynamic", "level"):
        pt = VirtualPatient(mu0=0.0, drift_per_h=0.02, onset_h=6, seed=3, hypothesis=hyp)
        T, K, S = [], [], []
        for th in range(0, int(pt.shock_time)):
            f = fit_vot(pt.vot_record(float(th)))
            if f.ok:
                T.append(th), K.append(f.k_rec), S.append(f.log_k_se)
        out[hyp] = bayes_factor_sqrt_vs_linear(np.array(T, float), np.array(K), np.array(S))
    assert out["dynamic"] > 3.0
    assert out["level"] < 0.0
