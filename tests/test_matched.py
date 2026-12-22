import io

import numpy as np
import pytest

from seprx.stats.matched import (hedges_g, holm, matched_auroc, matched_scores, paired_auroc, random_effects,
                                 shuffled_scores, tost, wan_mean_sd)


def _sets(rng, n=400, m=5, shift=0.0):
    set_id = np.repeat(np.arange(n), m + 1)
    is_case = np.tile(np.r_[True, np.zeros(m, bool)], n)
    return rng.standard_normal(n * (m + 1)) + shift * is_case, set_id, is_case


def test_matched_auroc_equals_the_normal_formula():
    from scipy.stats import norm
    x, s, c = _sets(np.random.default_rng(0), n=4000, shift=0.5)
    r = matched_auroc(x, s, c)
    assert r["auroc"] == pytest.approx(norm.cdf(0.5 / np.sqrt(2)), abs=4 * r["se"])
    assert r["auroc"] == pytest.approx(np.mean(matched_scores(x, s, c)))


def test_interval_covers_when_controls_are_shared():
    rng, hit, n_rep = np.random.default_rng(1), 0, 400
    for _ in range(n_rep):
        ctrl = rng.standard_normal(60)                      # few controls, each used many times
        n, m = 80, 10
        pick = np.array([rng.choice(60, m, replace=False) for _ in range(n)])
        x = np.column_stack([rng.standard_normal(n), ctrl[pick]]).ravel()
        person = np.column_stack([1000 + np.arange(n), pick]).ravel()
        r = matched_auroc(x, np.repeat(np.arange(n), m + 1), np.tile(np.arange(m + 1) == 0, n), person)
        hit += r["ci95"][0] <= 0.5 <= r["ci95"][1]
    assert 0.91 <= hit / n_rep <= 0.985


def test_missing_values_ties_and_shuffling():
    s, c = np.array([0, 0, 0, 1, 1]), np.array([1, 0, 0, 1, 0], bool)
    assert matched_scores([1.0, 1.0, np.nan, np.nan, 2.0], s, c)[0] == 0.5
    assert np.isnan(matched_scores([1.0, 1.0, np.nan, np.nan, 2.0], s, c)[1])
    x, s, c = _sets(np.random.default_rng(2), n=3000, shift=3.0)
    assert np.mean(shuffled_scores(x, s, c, np.random.default_rng(3))) == pytest.approx(0.5, abs=0.03)
    assert paired_auroc([2, 3, 1, np.nan], [1, 1, 1, 0])["auroc"] == pytest.approx(5 / 6)


def test_holm_and_equivalence():
    assert np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert tost(0.50, 0.01, 0.45, 0.55)["p_equiv"] < 0.001
    assert tost(0.54, 0.01, 0.45, 0.55)["p_equiv"] > 0.05


def test_meta_analysis_helpers():
    m, sd = wan_mean_sd(-0.6745, 0.0, 0.6745, 10_000)
    assert m == pytest.approx(0) and sd == pytest.approx(1, abs=0.01)
    g, v = hedges_g(1.0, 1.0, 50, 0.0, 1.0, 50)
    assert g == pytest.approx(1 - 3 / (4 * 98 - 1)) and v == pytest.approx(0.04 + g**2 / 200)
    r = random_effects([g, g, g], [v, v, v])
    assert r["g"] == pytest.approx(g) and r["tau2"] == 0 and r["ci95"][0] < g < r["ci95"][1]


def test_short_control_stays_are_not_read_at_discharge():
    pd = pytest.importorskip("pandas")
    from seprx.data.mimic import run_study
    rng = np.random.default_rng(0)
    vit = {i: pd.DataFrame({"hr": rng.normal(80, 5, h)}, index=np.arange(h)) for i, h in ((1, 120), (2, 120), (3, 60))}
    study = run_study(vit, pd.Series({1: 100.0}), leads=(0,))
    assert set(study["stay_id"]) == {1, 2}                  # stay 3 never reaches hour 100


def test_logger_forwards_only_known_commands():
    from seprx.io.bench import forward_keys
    port = io.BytesIO()
    forward_keys(io.StringIO("s\nhello\nX\n\ni\n"), port)
    assert port.getvalue() == b"s\nx\ni\n"
