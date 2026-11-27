import pathlib

import numpy as np

from seprx.cli import run_demo

PRIORS = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results" / "eb_prior.json"


def test_demo_with_v04_priors_alarms_before_shock_and_reports_endotype(tmp_path):
    mon, pt, rep = run_demo(quiet=True, priors=str(PRIORS), out=str(tmp_path / "demo.png"))
    assert mon.prior is not None                      # personal prior switched on from the priors file
    assert mon.alarm_time is not None and mon.alarm_time < pt.shock_time
    assert rep is not None and len(rep.conformal_set) >= 1
    assert (tmp_path / "demo.png").stat().st_size > 10_000


def test_demo_stable_patient_has_no_alarm():
    mon, pt, rep = run_demo(stable=True, quiet=True, max_h=36.0)
    assert not np.isfinite(pt.shock_time) or pt.shock_time > 36.0
    assert mon.alarm_time is None and rep is None
