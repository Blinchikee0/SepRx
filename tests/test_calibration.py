import numpy as np

from seprx.conformal.calibration import TemperatureConformal, apply_temperature, ece, fit_temperature
from seprx.physio.patient import VirtualPatient
from seprx.signal.vot import fit_vot


def _overconfident(n=3000, k=3, sharpen=3.0, seed=0):
    rng = np.random.default_rng(seed)
    logits = rng.normal(0, 1.2, (n, k))
    p_true = np.exp(logits) / np.exp(logits).sum(1, keepdims=True)
    y = np.array([rng.choice(k, p=row) for row in p_true])
    p_model = np.exp(sharpen * logits)
    return p_model / p_model.sum(1, keepdims=True), y


def test_temperature_recovers_sharpening():
    p, y = _overconfident(sharpen=3.0)
    T = fit_temperature(p, y)
    assert 2.4 < T < 3.6
    q = apply_temperature(p, T)
    assert ece(q, y) < ece(p, y) / 2
    assert np.array_equal(q.argmax(1), p.argmax(1))
    assert np.allclose(q.sum(1), 1.0)


def test_temperature_is_near_one_when_calibrated():
    p, y = _overconfident(sharpen=1.0, seed=1)
    assert 0.85 < fit_temperature(p, y) < 1.15


def test_ece_zero_for_perfect_and_large_for_wrong():
    y = np.array([0, 1, 2, 1])
    perfect = np.eye(3)[y]
    assert ece(perfect, y) == 0.0
    assert ece(np.eye(3)[(y + 1) % 3], y) == 1.0


def test_bootstrap_se_is_not_smaller_than_laplace():
    pt = VirtualPatient(seed=11, p_motion=0, p_incomplete=0)
    rec = pt.vot_record(0.0)
    lap = fit_vot(rec)
    boot = fit_vot(rec, se="bootstrap", n_boot=8)
    assert boot.k_rec == lap.k_rec
    assert boot.log_k_se >= lap.log_k_se
    assert boot.log_k_se < 5 * lap.log_k_se


def test_temperature_conformal_keeps_coverage_and_shrinks_sets():
    from seprx.conformal.classification import SplitConformalClassifier, coverage, mean_set_size
    p, y = _overconfident(n=4000, sharpen=3.0, seed=2)
    cal, te = slice(0, 2000), slice(2000, None)
    tc = TemperatureConformal(alpha=0.1).fit(p[cal], y[cal])
    s = tc.predict_set(p[te])
    raw = SplitConformalClassifier(alpha=0.1, score="aps", mondrian="class").fit(p[cal], y[cal]).predict_set(p[te])
    assert coverage(s, y[te]) > 0.87
    assert mean_set_size(s) <= mean_set_size(raw)


def test_monitor_accepts_bootstrap_se():
    from seprx.pipeline.closed_loop import SepRxMonitor
    rec = VirtualPatient(seed=12, p_motion=0, p_incomplete=0).vot_record(0.0)
    st = SepRxMonitor(vot_se="bootstrap", check_consistency=False).ingest(0.0, rec)
    assert st is not None
