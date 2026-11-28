import dataclasses

import numpy as np

from seprx.ews.empirical_bayes import TrainSeries, fit_tipping_prior
from seprx.ews.tipping import TippingForecaster, TippingPrior, shape_regressor


def test_shape_regressor_limits():
    tau = np.array([-2.0, 0.0, 1.0, 4.0, 9.0, 100.0])
    assert np.allclose(shape_regressor(tau), np.sqrt(np.clip(tau, 0, None)))
    capped = shape_regressor(tau, onset_h=4.0)
    assert np.allclose(capped[3:], 2.0)                        # plateau before onset
    sat = shape_regressor(tau, sat_h=10.0)
    assert np.all(sat <= np.sqrt(10.0) + 1e-12)
    assert np.all(np.diff(sat) >= 0)
    assert np.allclose(shape_regressor(tau[:3], sat_h=1e9), np.sqrt(np.clip(tau[:3], 0, None)), atol=1e-6)


def test_single_shape_prior_equals_default_model():
    rng = np.random.default_rng(0)
    t = np.arange(0.0, 20.0)
    k = 0.05 * (1 + 0.05 * rng.standard_normal(t.size))
    se = np.full(t.size, 0.02)
    a = TippingForecaster(TippingPrior()).posterior(t, k, se, 19.0)
    b = TippingForecaster(TippingPrior(onset_h=(1e9,), sat_h=(0.0,))).posterior(t, k, se, 19.0)
    assert np.allclose(a.w_grid, b.w_grid) and np.isclose(a.p_no_tip, b.p_no_tip)


def test_p_tip_within_many_matches_posterior():
    pr = TippingPrior(onset_h=(10.0, 30.0), sat_h=(0.0, 20.0))
    t = np.arange(0.0, 16.0)
    k = 0.05 * np.r_[np.ones(8), np.linspace(1.0, 0.7, 8)]
    se = np.full(t.size, 0.02)
    fc = TippingForecaster(pr)
    many = fc.p_tip_within_many(t, k, se, 15.0, 12.0, [0.2, 0.5])
    for p, m in zip((0.2, 0.5), many):
        post = TippingForecaster(dataclasses.replace(pr, p_no_tip=p)).posterior(t, k, se, 15.0)
        assert np.isclose(post.p_tip_within(12.0), m)
        assert np.isclose(post.w_grid.sum() + post.p_no_tip, 1.0)
        assert np.isclose(post.comp_w.sum(), post.w_grid.sum())


def _series(rng, event, onset, sat, a=0.2, b=0.25, sd=0.03):
    t = np.arange(0.0, event - 0.5)
    g = shape_regressor(event - 2.5 - t, onset, sat)
    y = a + b * g
    y = y / y[:4].mean() + sd * rng.standard_normal(t.size)
    return TrainSeries(t, 0.05 * np.clip(y, 0.05, None), np.full(t.size, 0.01), float(event))


def test_empirical_bayes_learns_the_plateau_and_times_the_event():
    rng = np.random.default_rng(1)
    train = [_series(rng, float(rng.uniform(28, 40)), 18.0, 20.0) for _ in range(30)]
    train += [TrainSeries(np.arange(72.0), 0.05 * (1 + 0.03 * rng.standard_normal(72)), np.full(72, 0.01),
                          np.inf) for _ in range(20)]
    onset, sat = (8.0, 18.0, 40.0, 1e4), (0.0, 20.0, 80.0)
    pr = fit_tipping_prior(train, tune_p=False, onset_h=onset, sat_h=sat)
    w = np.array(pr.shape_w).reshape(len(onset), len(sat))
    assert np.unravel_index(np.argmax(w), w.shape) == (1, 1)
    plain = fit_tipping_prior(train, tune_p=False)
    errs = {"shape": [], "plain": []}
    for _ in range(8):
        s = _series(rng, 34.0, 18.0, 20.0)
        for name, p in (("shape", pr), ("plain", plain)):
            fc = TippingForecaster(dataclasses.replace(p, p_no_tip=0.2))
            q = fc.posterior(s.t[:26], s.k[:26], s.se[:26], 25.0).time_to_tip_quantiles((0.5,))[0]
            errs[name].append(abs(q - (34.0 - 25.0)))
    assert np.median(errs["shape"]) < 2.0
    assert np.median(errs["shape"]) < np.median(errs["plain"])


def test_linear_shape_has_the_same_plateau_as_the_square_root_shapes():
    tau = np.array([0.0, 4.0, 9.0, 16.0, 40.0])
    lin = shape_regressor(tau, onset_h=16.0, sat_h=-1.0)
    sq = shape_regressor(tau, onset_h=16.0)
    assert np.allclose(lin[[0, 3, 4]], sq[[0, 3, 4]])          # 0 at the fold, sqrt(D) on the plateau
    assert np.allclose(lin[1:4], tau[1:4] / 4.0)                  # straight in between


def test_patient_noise_follows_the_patient_and_ignores_a_trend():
    rng = np.random.default_rng(4)
    t = np.arange(30.0)
    se = np.full(t.size, 0.005)
    pr = TippingPrior(sigma_phys=0.05, noise_n0=10.0)
    fc = TippingForecaster(pr)
    quiet = 0.05 * (1 + 0.05 * rng.standard_normal(t.size))
    loud = 0.05 * (1 + 0.15 * rng.standard_normal(t.size))
    falling = 0.05 * (1 - 0.02 * t + 0.05 * rng.standard_normal(t.size))
    v = {name: fc.posterior(t, k, se, 29.0).noise_var for name, k in
         (("quiet", quiet), ("loud", loud), ("falling", falling))}
    assert 0.5 * 0.05 ** 2 < v["quiet"] < 2.0 * 0.05 ** 2
    assert v["loud"] > 3.0 * 0.05 ** 2
    assert v["falling"] < 2.0 * 0.05 ** 2
    off = TippingForecaster(TippingPrior(sigma_phys=0.05)).posterior(t, loud, se, 29.0)
    assert np.isclose(off.noise_var, 0.05 ** 2)


def test_linear_mass_sets_the_prior_share_of_the_straight_decline():
    rng = np.random.default_rng(2)
    train = [_series(rng, float(rng.uniform(28, 40)), 18.0, 20.0) for _ in range(12)]
    train += [TrainSeries(np.arange(72.0), 0.05 * (1 + 0.03 * rng.standard_normal(72)), np.full(72, 0.01),
                          np.inf) for _ in range(8)]
    onset, sat = (12.0, 18.0, 1e4), (0.0, 20.0, -1.0)
    pr = fit_tipping_prior(train, tune_p=False, onset_h=onset, sat_h=sat, linear_mass=0.2)
    w = np.array(pr.shape_w).reshape(len(onset), len(sat))
    assert np.isclose(w[:, 2].sum(), 0.2) and np.isclose(w.sum(), 1.0)


def test_mixed_training_cohort_learns_the_straight_decline_share():
    rng = np.random.default_rng(5)
    train = [_series(rng, float(rng.uniform(28, 40)), 18.0, 20.0) for _ in range(10)]
    train += [_series(rng, float(rng.uniform(28, 40)), 27.0, -1.0) for _ in range(10)]
    train += [TrainSeries(np.arange(72.0), 0.05 * (1 + 0.03 * rng.standard_normal(72)), np.full(72, 0.01),
                          np.inf) for _ in range(8)]
    onset, sat = (12.0, 18.0, 27.0, 1e4), (0.0, 20.0, -1.0)
    pr = fit_tipping_prior(train, tune_p=False, onset_h=onset, sat_h=sat)
    w = np.array(pr.shape_w).reshape(len(onset), len(sat))
    assert 0.3 < w[:, 2].sum() < 0.7
