import copy
import pickle

import numpy as np

from seprx.ews.cusum import BaselineCUSUM, BaselinePrior
from seprx.physio.patient import VirtualPatient, random_patient
from seprx.pipeline.closed_loop import SepRxMonitor, doctor_screen_text
from seprx.signal.vot import VOTFit


def _fit(tau, se=0.01):
    return VOTFit(k_rec=1.0 / tau, tau_rec=tau, log_k_se=se, ok=True)


def _bad():
    return VOTFit(ok=False, reasons=["motion during critical window"])


def _monitor(**kw):
    prior = BaselinePrior(m_pop=np.log(20.0), s_pop=0.3, s_w=0.05)
    return SepRxMonitor(cusum=BaselineCUSUM(prior=prior, budget=0.05), check_consistency=False,
                        personal_prior_after=0, alarm_p=1.1, **kw)


def _baseline(mon, n=14, tau=20.0, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        mon.ingest_fit(float(i), _fit(tau * np.exp(0.03 * rng.standard_normal())))


def test_single_outlier_is_not_confirmed_by_the_repeat_test():
    mon = _monitor(confirm_alarm=True)
    _baseline(mon)
    st = mon.ingest_fit(14.0, _fit(20.0 * np.exp(0.6)))
    assert st.request_probe and not st.alarm
    st = mon.ingest_fit(14.25, _fit(20.0))
    assert not st.alarm and mon.alarm_time is None and "not confirmed" in st.note
    plain = _monitor()
    _baseline(plain)
    assert plain.ingest_fit(14.0, _fit(20.0 * np.exp(0.6))).alarm


def test_sustained_shift_is_confirmed_at_the_repeat_test():
    mon = _monitor(confirm_alarm=True)
    _baseline(mon)
    assert mon.ingest_fit(14.0, _fit(20.0 * np.exp(0.6))).request_probe
    st = mon.ingest_fit(14.25, _fit(20.0 * np.exp(0.6)))
    assert st.alarm and mon.alarm_time == 14.25 and "confirmed" in mon.alarm_reason


def test_alarm_is_raised_when_no_valid_repeat_test_arrives():
    mon = _monitor(confirm_alarm=True, confirm_timeout_h=1.0)
    _baseline(mon)
    mon.ingest_fit(14.0, _fit(20.0 * np.exp(0.6)))
    assert mon.ingest_fit(14.25, _bad()).request_probe
    st = mon.ingest_fit(15.0, _bad())
    assert st.alarm and mon.alarm_time == 15.0


def test_monitors_built_from_one_set_of_arguments_do_not_share_state():
    kw = {"cusum": BaselineCUSUM(prior=BaselinePrior(m_pop=np.log(20.0), s_pop=0.3, s_w=0.05)),
          "check_consistency": False, "personal_prior_after": 0}
    a, b = SepRxMonitor(**kw), SepRxMonitor(**kw)
    for i in range(10):
        a.ingest_fit(float(i), _fit(40.0))
    assert a.cusum.n == 10 and b.cusum.n == 0 and kw["cusum"].n == 0


def test_progressive_personal_prior_and_real_time_alarm():
    rng = np.random.default_rng(11)
    pt = random_patient(rng, septic=True, p_motion=0, p_incomplete=0)
    mon = SepRxMonitor(check_consistency=False, personal_prior_after=(3, 6))
    first_shown, seen = None, []
    for th in np.arange(0.0, min(pt.shock_time - 0.5, 40.0)):
        st = mon.ingest(float(th), pt.vot_record(float(th)))
        seen.append(st.calibration)
        if st.alarm and first_shown is None:
            first_shown = float(th)
    assert seen[2]["personal"] and seen[2]["next_refresh"] == 6 and not seen[2]["done"]
    assert seen[5]["done"] and seen[5]["target"] == 6
    assert not seen[1]["personal"]
    assert mon.alarm_time == first_shown           # never dated before it was shown
    assert "calibration: personal profile from the first 6 valid tests" in doctor_screen_text(mon)


def test_virtual_patient_pickles():
    pt = random_patient(np.random.default_rng(2), septic=True)
    clone = pickle.loads(pickle.dumps(pt))
    assert clone.mu_fn(30.0) == pt.mu_fn(30.0)


def test_monitor_survives_missing_frames():
    rng = np.random.default_rng(1)
    whole, gappy = SepRxMonitor(), SepRxMonitor()
    pt = VirtualPatient(seed=4, p_motion=0, p_incomplete=0)
    for h in range(8):
        rec = pt.vot_record(float(h))
        whole.ingest(float(h), rec)
        cut = copy.deepcopy(rec)
        cut.sto2[rng.choice(cut.sto2.size, 20, replace=False)] = np.nan
        gappy.ingest(float(h), cut)
    assert [s.valid for s in gappy.history] == [s.valid for s in whole.history]
    assert np.allclose(np.log(gappy.K), np.log(whole.K), atol=0.05)
    assert all(np.isfinite(s.consistency["z"]) for s in gappy.history if s.valid)
