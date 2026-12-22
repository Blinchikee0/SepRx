"""The whole chain on a PC: the firmware compiled for this computer, a simulated arm, the bedside program."""
import json
import urllib.error
import urllib.request

import numpy as np
import pytest

from seprx.bedside import BedsideSession, SessionStore, TestPlan
from seprx.bedside.runner import Runner, SimulatedStay, restore
from seprx.bedside.server import Screen
from seprx.io.cycle import CycleReader
from seprx.io.device import SimDevice, arm_settings, find_compiler
from seprx.io.protocol import LineDecoder
from seprx.physio.microvascular import MicrovascularParams
from seprx.physio.patient import VirtualPatient
from seprx.signal.vot import fit_vot, patient_prior

pytestmark = pytest.mark.skipif(find_compiler() is None, reason="needs a C++ compiler")


@pytest.fixture
def device():
    d = SimDevice(5)
    yield d
    d.close()


def run_tests(device, arms):
    decoder, reader, cycles = LineDecoder(), CycleReader(), []
    for p in arms:
        device.set(**arm_settings(p), rest_arm=1)
        lines = device.poll(700)
        device.send("start")
        for line in lines + device.poll(280):
            c = reader.feed(decoder.feed(line))
            if c is not None:
                cycles.append(c)
    assert decoder.damaged == decoder.missing == 0
    return cycles


def test_firmware_and_analysis_recover_a_known_time(device):
    arms = [MicrovascularParams(h=h) for h in (4.0, 2.8, 1.6, 1.0)]
    cycles = run_tests(device, arms)
    prior = patient_prior([c.record for c in cycles])
    for c, p in zip(cycles, arms):
        fit = fit_vot(c.record, prior=prior)
        assert fit.ok and abs(fit.tau_rec / p.tau_rec - 1) < 0.02
        assert abs(c.bp.sbp - 120) < 6 and abs(c.heart_rate - 75) < 2 and c.flags == 0


def test_closing_time_is_taken_from_the_pressure(device):
    c, = run_tests(device, [MicrovascularParams()])
    r = c.record
    i = np.searchsorted(r.t, [r.t_occ - 5, r.t_occ + 5, r.t_rel - 5])
    before, after = np.polyfit(r.t[i[0] - 40:i[0]], r.sto2[i[0] - 40:i[0]], 1)[0], np.polyfit(r.t[i[1]:i[2]], r.sto2[i[1]:i[2]], 1)
    cross = (np.mean(r.sto2[i[0] - 40:i[0]]) - after[1]) / after[0]     # where the falling line leaves the resting level
    assert abs(before) < 5e-4 and abs(cross - r.t_occ) < 1.0


def make_session(folder=None, plan="hourly", **kw):
    return BedsideSession(plan=TestPlan(plan), store=SessionStore(folder) if folder else None, **kw)


def test_stop_button_pauses_everything_until_somebody_has_checked(device):
    s = make_session()
    r = Runner(device, s, 0)
    while s.phase != "HOLD":
        r.step()
    device.set(stop=1)
    r.step()
    assert s.phase == "ABORT" and "STOP" in s.paused and not s.rows == []
    device.set(stop=0)
    r.run(3.0)
    assert len(s.rows) == 1 and s.rows[0].result == "stopped"           # nothing starts on its own
    r.send(s.request("continue"))
    r.run(4.5)
    assert s.rows[-1].result == "usable"


def test_a_harmless_problem_is_repeated_and_the_reason_is_kept(device):
    s = make_session()
    r = Runner(device, s, 0)
    while s.phase != "INFLATE":
        r.step()
    device.set(leak=20)
    r.step()
    while s.reader.running:
        r.step()
    device.set(leak=0.3)
    r.run(1.0)
    assert [t.result for t in s.rows[:2]] == ["stopped", "usable"]
    assert "leak" in s.rows[0].note and not s.paused
    assert s.rows[1].t_h - s.rows[0].t_h > 10 / 60                      # the arm had its rest


def test_rig_that_is_not_ready_is_named_on_the_screen(device):
    device.set(light_sensor_dead=1)
    s = make_session()
    Runner(device, s, 0).run(0.1)
    assert not s.rows and any("light sensor" in w for w in s.warnings())


def test_an_old_measurement_is_never_called_stable():
    s = BedsideSession(plan=TestPlan("hourly"))
    s._picture.usable, s._picture.last_h = 10, 1.0
    s.now_s = 1.5 * 3600
    assert s.status()["state"] == "stable"
    s.now_s = 4 * 3600
    assert s.status()["state"] == "no data"
    s._picture.alarm_h = 1.0
    assert s.status()["state"] == "alarm"                               # an alarm does not go away by itself


def test_stay_survives_a_restart_of_the_program(device, tmp_path):
    s = make_session(tmp_path)
    Runner(device, s, 0).run(2.3)
    s.store.close()
    again = make_session(tmp_path)
    clock = restore(again, again.store.raw_path)
    assert abs(clock - s.now_s) < 60
    assert [t.t_h for t in again.rows] == pytest.approx([t.t_h for t in s.rows], abs=0.01)
    assert [t.tau_s for t in again.rows] == pytest.approx([t.tau_s for t in s.rows], rel=1e-3)
    assert again.commands(clock) == ["info"]                            # and does not start a test at once
    again.store.close()
    assert len((tmp_path / "tests.csv").read_text().splitlines()) == 1 + len(s.rows)


def test_alarm_comes_before_shock_with_the_real_firmware_in_the_loop(device):
    patient = VirtualPatient(mu0=0.0, drift_per_h=0.05, onset_h=5.0, seed=3)
    s = make_session()
    stay = SimulatedStay(patient, device)
    r = Runner(device, s, 0, stay)
    while s.monitor.alarm_time is None and s.now_s < 3600 * (patient.shock_time - 1):
        r.step()
    assert s.status()["state"] == "alarm" and any(e["kind"] == "alarm" for e in s.events)
    usable = [(row.tau_s, true) for row, (_, true) in zip(s.rows, stay.true_tau) if row.result == "usable"]
    assert len(usable) >= 6 and max(abs(a / b - 1) for a, b in usable) < 0.05


def test_screen_answers_and_only_its_own_page_can_press_buttons(device):
    s = make_session(plan="manual", patient="bed 4")
    r = Runner(device, s, 0)
    r.run(0.05)
    screen = Screen(r, port=0).start()

    def post(body, **headers):
        q = urllib.request.Request(screen.url + "press", json.dumps(body).encode(), headers, method="POST")
        return urllib.request.urlopen(q, timeout=5).status
    try:
        with urllib.request.urlopen(screen.url, timeout=5) as page:
            assert b"SepRx" in page.read()
        with urllib.request.urlopen(screen.url + "state", timeout=5) as answer:
            state = json.load(answer)
        assert state["patient"] == "bed 4" and state["connected"] and state["status"]["state"] == "learning"
        for bad in ({}, {"X-SepRx": "other"}, {"X-SepRx": "screen", "Host": "evil.example"}):
            with pytest.raises(urllib.error.HTTPError) as refused:
                post({"press": "start"}, **bad)
            assert refused.value.code == 403
        with pytest.raises(urllib.error.HTTPError) as wrong:
            post({"press": "explode"}, **{"X-SepRx": "screen"})
        assert wrong.value.code == 400
        assert post({"press": "start"}, **{"X-SepRx": "screen"}) == 200
        while s.phase != "HOLD":
            r.step()
        assert post({"press": "stop"}, **{"X-SepRx": "screen"}) == 200
        r.step()
        assert s.phase == "ABORT" and s.paused
    finally:
        screen.close()


def test_two_programs_may_build_the_simulator_at_the_same_time(monkeypatch):
    from seprx.io import device as module
    exe = module.build_simulator()

    def busy(part, target):
        raise PermissionError
    monkeypatch.setattr(module.os, "replace", busy)
    real_exists, asked = module.Path.exists, []

    def not_there_at_first(path):
        if path == exe and not asked:
            asked.append(path)
            return False
        return real_exists(path)
    monkeypatch.setattr(module.Path, "exists", not_there_at_first)
    assert module.build_simulator() == exe
    assert not list(exe.parent.glob(f"{exe.stem}_*"))
