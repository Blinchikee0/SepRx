"""The whole device on simulated patients: firmware, light sensor, cable, bedside program, alarm.

Earlier experiments handed finished oxygen curves to the monitor. Here the firmware from firmware/bench_esp32/src runs
on a simulated arm (host_sim/device_sim.cpp). It inflates the cuff, finds the blood pressure, drives the light sensor
and sends its lines. The bedside program asks for the tests, fits them and raises the alarm.

    clean    nothing goes wrong
    rough    0.5% of the lines damaged, 0.5% lost, the arm moves in every sixth test, the light sensor is unplugged
             for an hour, the rig restarts twice

    python experiments/exp27_device_in_the_loop.py [patients per group] [processes]
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from seprx.bedside import BedsideSession, TestPlan
from seprx.bedside.runner import Runner, SimulatedStay
from seprx.ews.empirical_bayes import monitor_kwargs
from seprx.io.device import SimDevice, build_simulator
from seprx.physio.patient import random_patient
from seprx.pipeline.closed_loop import SepRxMonitor

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "results" / "exp27_device_in_the_loop.json"
STABLE_HOURS = 30.0


class RoughHandling:
    """Stands between the simulated rig and the program and makes life harder."""
    simulated = True
    error = ""

    def __init__(self, device: SimDevice, seed: int, hours: float):
        self.device, self.rng = device, np.random.default_rng(seed)
        self.unplugged = float(self.rng.uniform(0.3, 0.7)) * hours
        self.restarts = sorted(self.rng.uniform(0.2, 0.95, 2) * hours, reverse=True)

    def poll(self, seconds):
        h = self.clock() / 3600.0
        self.device.set(light_sensor_dead=float(self.unplugged <= h < self.unplugged + 1.0))
        if self.restarts and h >= self.restarts[-1]:
            self.restarts.pop()
            self.device.restart()
        out = []
        for line in self.device.poll(seconds):
            u = self.rng.random()
            if u < 0.005:
                continue
            if u < 0.010:
                i = int(self.rng.integers(len(line)))
                line = line[:i] + "?" + line[i + 1:]
            out.append(line)
        return out

    def send(self, command):
        if command == "start":
            self.device.set(moving=float(self.rng.random() < 1 / 6))
        self.device.send(command)

    def __getattr__(self, name):
        return getattr(self.device, name)


def stay(job):
    seed, septic, rough = job
    rng = np.random.default_rng(1000 + seed)
    while True:
        patient = random_patient(rng, septic=septic)
        if not septic or 16 < patient.shock_time < 40:
            break
    hours = patient.shock_time - 0.2 if septic else STABLE_HOURS
    sim = SimDevice(seed + 1)
    device = RoughHandling(sim, seed, hours) if rough else sim
    session = BedsideSession(SepRxMonitor(**monitor_kwargs(ROOT / "docs" / "results" / "eb_prior.json")), TestPlan("adaptive"))
    course = SimulatedStay(patient, sim, seed)
    runner = Runner(device, session, 0, course)
    while session.now_s < hours * 3600:
        # somebody is at the bed: whatever paused the rig is looked at and the program goes on
        if session.paused:
            runner.send(session.request("continue"))
        runner.step()
    sim.close()
    true = np.array(course.true_tau).reshape(-1, 2)
    errors = []
    for row in session.rows:
        if row.result == "usable":
            i = int(np.argmin(np.abs(true[:, 0] - row.t_h)))
            errors.append(row.tau_s / true[i, 1] - 1)
    alarm = session.monitor.alarm_time
    return {"seed": seed, "septic": septic, "rough": rough, "hours": round(hours, 2), "tests": len(session.rows),
            "usable": sum(r.result == "usable" for r in session.rows),
            "notes": sorted({r.note for r in session.rows if r.note}),
            "alarm_h": alarm, "lead_h": None if alarm is None or not septic else round(patient.shock_time - alarm, 2),
            "tau_error": [round(float(e), 4) for e in errors], "damaged": session.link.damaged, "missing": session.link.missing,
            "lines": session.link.good}


def summary(rows):
    septic, stable = [r for r in rows if r["septic"]], [r for r in rows if not r["septic"]]
    leads = [r["lead_h"] for r in septic if r["lead_h"] is not None]
    err = np.abs(np.concatenate([r["tau_error"] for r in rows]))
    return {"septic": len(septic), "alarms_before_shock": len(leads), "median_lead_h": round(float(np.median(leads)), 1),
            "shortest_lead_h": round(float(np.min(leads)), 1), "stable": len(stable),
            "false_alarms": sum(r["alarm_h"] is not None for r in stable),
            "tests": sum(r["tests"] for r in rows), "usable_share": round(sum(r["usable"] for r in rows) / sum(r["tests"] for r in rows), 3),
            "tests_per_day_stable": round(24 * sum(r["tests"] for r in stable) / sum(r["hours"] for r in stable), 1),
            "median_tau_error": round(float(np.median(err)), 4), "p95_tau_error": round(float(np.percentile(err, 95)), 4),
            "lines": sum(r["lines"] for r in rows)}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    build_simulator()
    jobs = [(seed, septic, rough) for rough in (False, True) for septic in (True, False) for seed in range(n)]
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(stay, jobs))
    out = {name: summary([r for r in rows if r["rough"] == rough]) for name, rough in (("clean", False), ("rough", True))}
    for name, s in out.items():
        print(name, json.dumps(s))
    notes = sorted({note for r in rows for note in r["notes"]})
    print("reasons for unusable tests:", "; ".join(notes))
    OUT.write_text(json.dumps({"summary": out, "reasons": notes, "stays": rows}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
