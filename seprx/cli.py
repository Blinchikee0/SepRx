"""Command line.

    python -m seprx live --sim            the bedside program with the firmware on a simulated arm
    python -m seprx live --port COM5      the same with the real rig
    python -m seprx live --replay FILE    the same with a recording
    python -m seprx demo                  the calculation alone, as text and a picture
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import time
import webbrowser

import numpy as np


def run_demo(seed: int = 3, hypothesis: str = "dynamic", stable: bool = False, out: str | None = None,
             max_h: float = 72.0, quiet: bool = False, priors: str | None = None):
    from .endotype.synth import AssayConfig, sample_patient
    from .physio.patient import VirtualPatient
    from .pipeline.closed_loop import ImmunoChipAnalyzer, SepRxMonitor, doctor_screen_text

    pt = VirtualPatient(mu0=0.0, drift_per_h=0.0 if stable else 0.02, onset_h=6.0, hypothesis=hypothesis, seed=seed)
    shock = pt.shock_time
    if priors:
        from .ews.empirical_bayes import monitor_kwargs
        mon = SepRxMonitor(**monitor_kwargs(priors))
    else:
        mon = SepRxMonitor()
    t_end = min(max_h, shock - 0.5) if np.isfinite(shock) else max_h
    for th in np.arange(0.0, t_end + 1e-9, 1.0):
        st = mon.ingest(float(th), pt.vot_record(float(th)))
        if st.request_probe and th + 0.25 < t_end:          # repeat test before an alarm is raised
            mon.ingest(float(th) + 0.25, pt.vot_record(float(th) + 0.25))
    rep = None
    if mon.alarm_time is not None:
        chip = ImmunoChipAnalyzer().train_synthetic(n=1200, seed=seed)
        sample = sample_patient(np.random.default_rng(seed + 100), AssayConfig(n_cells=800))
        rep = chip.analyze(sample)
    text = doctor_screen_text(mon, rep)
    if not quiet:
        print(text)
        print(f"[simulation truth] fold at {pt.t_fold:.1f} h, observed shock at {shock:.1f} h"
              + (f", alarm lead time {shock - mon.alarm_time:.1f} h" if mon.alarm_time is not None and np.isfinite(shock) else ""))
    if out:
        plot_screen(mon, pt, rep, out)
    return mon, pt, rep


def plot_screen(mon, pt, rep, out):
    """Picture of the stay: recovery time, forecast and the blood test after the alarm."""
    from .plotstyle import BLUE, INK, MUTED, ORANGE, PALE, pyplot, save
    plt = pyplot()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(11.2, 3.3), gridspec_kw={"width_ratios": [1.3, 1.3, 1], "wspace": 0.3})
    good = [s for s in mon.history if s.valid]
    bad = [s.t_h for s in mon.history if not s.valid]
    a.plot([s.t_h for s in good], [1 / s.fit.k_rec for s in good], "o-", ms=3.5, lw=1.6, color=BLUE)
    if bad:
        a.plot(bad, np.zeros(len(bad)), "x", color=MUTED, label="rejected test", clip_on=False)
        a.legend(loc="center left")
    a.set(xlabel="hours", ylabel="recovery time, s", ylim=(0, None), title="A. Recovery time")
    seen = [s for s in mon.history if s.p_tip]
    for hours, color in zip(mon.horizons, (INK, ORANGE, PALE)):
        b.plot([s.t_h for s in seen], [100 * s.p_tip[hours] for s in seen], lw=1.8, color=color, label=f"within {hours:g} h")
    b.set(xlabel="hours", ylabel="risk of shock, %", ylim=(0, 104), title="B. Forecast")
    b.legend(loc="center left", bbox_to_anchor=(0, 0.6))
    for ax in (a, b):
        end = ax.get_xlim()[1]
        for at, name, color in ((mon.alarm_time, "alarm", ORANGE), (pt.shock_time, "shock", INK)):
            if at is not None and np.isfinite(at) and at <= end + 5:
                ax.axvline(at, color=color, lw=1, ls="--")
                ax.text(at, 1.01, name, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=10, color=color)
    if rep is not None:
        names = ("MALS", "immuno-\nparalysis", "between\nthe two")
        inside = [n in rep.conformal_set for n in ("MALS", "IMMUNOPARALYSIS", "INTERMEDIATE")]
        c.bar(names, 100 * np.asarray(rep.probs), 0.6, color=[BLUE if k else PALE for k in inside])
        for i, v in enumerate(rep.probs):
            c.text(i, 100 * v + 1.5, f"{100 * v:.0f}", ha="center", fontsize=10)
        c.tick_params(axis="x", length=0)
        c.set(ylim=(0, 104), ylabel="probability, %", title="C. Blood test after the alarm")
    else:
        c.text(0.5, 0.5, "no alarm, no blood test", ha="center", va="center")
        c.axis("off")
    save(fig, out)
    plt.close(fig)


PRIORS = pathlib.Path(__file__).resolve().parents[1] / "docs" / "results" / "eb_prior.json"


def run_live(a) -> int:
    from .bedside import BedsideSession, SessionStore, TestPlan
    from .bedside.runner import Runner, SimulatedStay, restore
    from .ews.empirical_bayes import monitor_kwargs
    from .io.cycle import LightCalibration
    from .io.device import RecordedDevice, SerialDevice, SimDevice
    from .physio.patient import VirtualPatient
    from .pipeline.closed_loop import SepRxMonitor

    priors = a.priors or (PRIORS if PRIORS.exists() else None)
    store = SessionStore(a.folder) if a.folder else None
    if a.port and store is None:
        store = SessionStore(pathlib.Path("data") / time.strftime("stay_%Y-%m-%d_%H-%M"))
    session = BedsideSession(SepRxMonitor(**(monitor_kwargs(priors) if priors else {})), TestPlan(a.plan), store,
                             LightCalibration.load(a.calibration) if a.calibration else None, a.patient)
    started, hook, until = 0.0, None, a.hours
    if store is not None and store.has_history:
        print("reading the earlier part of this stay ...")
        started = restore(session, store.raw_path)
    if a.sim:
        patient = VirtualPatient(mu0=0.0, drift_per_h=0.0 if a.stable else 0.02, onset_h=6.0, seed=a.seed)
        device = SimDevice(a.seed)
        hook = SimulatedStay(patient, device, a.seed)
        session.patient = a.patient or f"simulated patient {a.seed}"
        until = min(until, patient.shock_time - 0.2)
    elif a.replay:
        device = RecordedDevice(a.replay)
        session.plan = TestPlan("manual")
    else:
        device = SerialDevice(a.port)
    runner, screen = Runner(device, session, a.speed, hook, started), None
    if not a.no_screen:
        from .bedside.server import Screen
        screen = Screen(runner, a.http).start()
        print(f"screen: {screen.url}   (Ctrl+C ends the program)")
        if not a.no_browser:
            webbrowser.open(screen.url)
    try:
        runner.run(until)
        if screen is not None and runner.simulated:
            session.error = "The simulated stay is over. Start the program again for another one."
            print("the simulated stay is over, the screen stays open until Ctrl+C")
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        if session.reader.running and not runner.simulated:
            device.send("stop")
        if screen is not None:
            screen.close()
        device.close()
        if store is not None:
            store.close()
    print_stay(session)
    return 0


def print_stay(session) -> None:
    for r in session.rows:
        risk = f"{100 * r.p_12h:3.0f}%" if np.isfinite(r.p_12h) else "   -"
        print(f"{r.t_h:6.2f} h  {r.result:<10}  tau {r.tau_s:5.1f} s  risk 12 h {risk}  {r.systolic:.0f}/{r.diastolic:.0f}  {r.note}")
    status = session.status()
    print(f"{status['title']}. {status['advice']}")
    if session.monitor.alarm_time is not None:
        print(f"alarm at {session.monitor.alarm_time:.1f} h: {session.monitor.alarm_reason}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="seprx")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="closed-loop demo on a virtual patient")
    d.add_argument("--seed", type=int, default=3)
    d.add_argument("--hypothesis", choices=["dynamic", "level"], default="dynamic")
    d.add_argument("--stable", action="store_true", help="non-progressing patient (false-alarm check)")
    d.add_argument("--out", default=None)
    d.add_argument("--priors", default=None,
                   help="empirical-Bayes priors JSON (docs/results/eb_prior.json, written by experiment 21)")
    v = sub.add_parser("live", help="the bedside program: rig, monitor and screen")
    source = v.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="serial port of the rig, for example COM5 or /dev/ttyACM0")
    source.add_argument("--sim", action="store_true", help="firmware on a simulated arm")
    source.add_argument("--replay", metavar="FILE", help="a recording (raw.log)")
    v.add_argument("--folder", help="where to keep the stay; an existing folder is continued")
    v.add_argument("--patient", default="", help="label on the screen; do not use a name")
    v.add_argument("--plan", choices=["adaptive", "hourly", "manual"], default="adaptive")
    v.add_argument("--calibration", help="JSON file with the gains measured on a phantom")
    v.add_argument("--priors", help="empirical-Bayes priors JSON")
    v.add_argument("--speed", type=float, default=30.0, help="simulation: times faster than real, 0 without waiting")
    v.add_argument("--hours", type=float, default=72.0, help="end after so many hours")
    v.add_argument("--seed", type=int, default=3)
    v.add_argument("--stable", action="store_true", help="simulate a patient who does not get worse")
    v.add_argument("--http", type=int, default=8765, help="port of the screen")
    v.add_argument("--no-screen", action="store_true")
    v.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if a.cmd == "demo":
        run_demo(a.seed, a.hypothesis, a.stable, a.out, priors=a.priors)
    if a.cmd == "live":
        return run_live(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
