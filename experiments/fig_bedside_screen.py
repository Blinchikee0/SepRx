"""Picture of the bedside screen: a simulated septic patient, a few hours after the alarm.

    python experiments/fig_bedside_screen.py
Needs a C++ compiler for the simulated rig and Edge, Chrome or Chromium for the picture.
"""
import pathlib
import shutil
import subprocess
import tempfile

from seprx.bedside import BedsideSession, TestPlan
from seprx.bedside.runner import Runner, SimulatedStay
from seprx.bedside.server import Screen
from seprx.ews.empirical_bayes import monitor_kwargs
from seprx.io.device import SimDevice
from seprx.physio.patient import VirtualPatient
from seprx.pipeline.closed_loop import SepRxMonitor

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures" / "bedside_screen.png"
HOURS_AFTER_ALARM = 2.6


def browser() -> str:
    for name in ("msedge", "google-chrome", "chromium", "chrome"):
        if shutil.which(name):
            return shutil.which(name)
    for folder in ("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"):
        if pathlib.Path(folder).exists():
            return folder
    raise SystemExit("no Edge, Chrome or Chromium found")


def main():
    patient, device = VirtualPatient(mu0=0.0, drift_per_h=0.02, onset_h=6.0, seed=3), SimDevice(3)
    session = BedsideSession(SepRxMonitor(**monitor_kwargs(ROOT / "docs" / "results" / "eb_prior.json")), TestPlan("adaptive"),
                             patient="simulated patient")
    runner = Runner(device, session, 0, SimulatedStay(patient, device, 3))
    while session.monitor.alarm_time is None or session.now_s < 3600 * (session.monitor.alarm_time + HOURS_AFTER_ALARM):
        runner.step()
    screen = Screen(runner, port=0).start()
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}", "--hide-scrollbars",
                            "--blink-settings=preferredColorScheme=1",
                            "--force-device-scale-factor=1.5", "--window-size=1280,1060", "--virtual-time-budget=2500", f"--screenshot={OUT}",
                            screen.url], check=True, capture_output=True, timeout=60)
    finally:
        screen.close()
        device.close()
    print(OUT.relative_to(ROOT), f"alarm {session.monitor.alarm_time:.1f} h, shock {patient.shock_time:.1f} h, {len(session.rows)} tests")


if __name__ == "__main__":
    main()
