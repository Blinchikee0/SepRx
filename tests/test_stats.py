import numpy as np
import pytest

from seprx.stats.agreement import bland_altman, kappa_se, n_bland_altman, n_kappa, paired_permutation, repeatability


def test_repeatability_recovers_within_sd():
    rng = np.random.default_rng(0)
    groups = [np.exp(np.log(15) + rng.normal(0, 0.3) + 0.1 * rng.standard_normal(5)) for _ in range(200)]
    r = repeatability(groups)
    assert r["s_w"] == pytest.approx(0.1, rel=0.08)
    assert r["ICC"] == pytest.approx(0.09 / (0.09 + 0.01), abs=0.05)


def test_bland_altman_bias_and_limits():
    rng = np.random.default_rng(1)
    a = rng.normal(20, 5, 2000)
    b = a - 1.0 + rng.normal(0, 2, 2000)
    r = bland_altman(a, b)
    assert r["bias"] == pytest.approx(1.0, abs=0.15)
    assert r["loa_high"] - r["loa_low"] == pytest.approx(2 * 1.96 * 2, rel=0.08)


def test_permutation_minimum_p_and_detection():
    before = np.full(6, 16.0)
    after = before * 1.3
    r = paired_permutation(before, after)
    assert r["p_value"] == pytest.approx(2 / 64)
    assert r["ratio"] == pytest.approx(1.3)


def test_sample_sizes_monotone():
    assert n_bland_altman(0.2) > n_bland_altman(0.4)
    assert n_kappa(0.6, 0.7) > n_kappa(0.6, 0.85)
    assert kappa_se(0.6, 0.43, 400) < kappa_se(0.6, 0.43, 100)
