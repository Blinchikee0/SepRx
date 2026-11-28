import pathlib

import numpy as np

from seprx.cli import run_demo

PRIORS = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results" / "eb_prior.json"


def test_demo_with_shipped_priors_alarms_before_shock_and_reports_endotype(tmp_path):
    mon, pt, rep = run_demo(quiet=True, priors=str(PRIORS), out=str(tmp_path / "demo.png"))
    assert mon.prior is not None                      # personal prior switched on from the priors file
    assert mon.alarm_time is not None and mon.alarm_time < pt.shock_time
    assert rep is not None and len(rep.conformal_set) >= 1
    assert (tmp_path / "demo.png").stat().st_size > 10_000


def test_shipped_priors_file_configures_the_monitor():
    from seprx.ews.empirical_bayes import monitor_kwargs
    from seprx.pipeline.closed_loop import SepRxMonitor
    mon = SepRxMonitor(**monitor_kwargs(PRIORS))
    assert mon.prior_steps == (3, 6, 10)
    pairs, logw = mon.fc.prior.shapes()
    assert len(pairs) > 1 and np.isclose(np.exp(logw).sum(), 1.0)
    assert isinstance(mon.confirm_alarm, bool)


def test_demo_stable_patient_has_no_alarm():
    mon, pt, rep = run_demo(stable=True, quiet=True, max_h=36.0)
    assert not np.isfinite(pt.shock_time) or pt.shock_time > 36.0
    assert mon.alarm_time is None and rep is None
