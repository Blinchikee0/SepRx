import numpy as np

from seprx.physio.patient import random_patient
from seprx.pipeline.closed_loop import SepRxMonitor
from seprx.signal.vot import DEFAULT_PRIOR, fit_vot, patient_prior


def test_personal_prior_reduces_k_rec_error():
    rng = np.random.default_rng(3)
    err_pop, err_pat = [], []
    for _ in range(3):
        pt = random_patient(rng, septic=False, p_motion=0, p_incomplete=0)
        pp = patient_prior([pt.vot_record(0.0) for _ in range(8)])
        assert pp.s_art[1] < DEFAULT_PRIOR.s_art[1]
        for j in range(4):
            rec = pt.vot_record(1.0 + j)
            truth = np.log(rec.meta["k_rec_true"])
            err_pop.append(np.log(fit_vot(rec).k_rec) - truth)
            err_pat.append(np.log(fit_vot(rec, prior=pp).k_rec) - truth)
    assert np.sqrt(np.mean(np.square(err_pat))) < 0.6 * np.sqrt(np.mean(np.square(err_pop)))


def test_patient_prior_falls_back_with_too_few_records():
    pt = random_patient(np.random.default_rng(4), septic=False, p_motion=0, p_incomplete=0)
    assert patient_prior([pt.vot_record(0.0)]) is DEFAULT_PRIOR


def test_monitor_switches_to_personal_prior_and_replays():
    pt = random_patient(np.random.default_rng(5), septic=False, p_motion=0, p_incomplete=0)
    mon = SepRxMonitor(check_consistency=False, personal_prior_after=5)
    for th in range(7):
        mon.ingest(float(th), pt.vot_record(float(th)))
    assert mon.prior is not None
    assert len(mon.history) == 7
    assert len(mon.T) == sum(s.valid for s in mon.history)


def test_fit_series_matches_monitor_behaviour():
    from seprx.signal.vot import fit_series
    pt = random_patient(np.random.default_rng(6), septic=False, p_motion=0, p_incomplete=0)
    recs = [pt.vot_record(float(h)) for h in range(8)]
    plain = fit_series(recs, personal_prior_after=0)
    assert [f.k_rec for f in plain] == [fit_vot(r).k_rec for r in recs]
    personal = fit_series(recs, personal_prior_after=5)
    assert any(abs(a.k_rec - b.k_rec) > 1e-9 for a, b in zip(plain, personal))
    mon = SepRxMonitor(check_consistency=False, personal_prior_after=5)
    for h, r in enumerate(recs):
        mon.ingest(float(h), r)
    assert np.allclose(mon.K, [f.k_rec for f in personal if f.ok])
    assert fit_series(recs[:3], personal_prior_after=5)[0].k_rec == plain[0].k_rec
