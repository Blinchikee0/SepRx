"""One stay at the bed. Lines of the rig go in, commands for the rig and a picture of the patient come out.

The class knows nothing about cables, files or browsers, so the tests can run days of a stay in seconds. feed() is
quick and may be called for every line; work() does the slow part (curve fit, forecast) after a test has ended.
"""
from __future__ import annotations

import math
import threading
from collections import deque
from dataclasses import asdict, dataclass
from typing import Deque, Dict, List, Optional

import numpy as np

from ..io.cycle import AMBIENT, PHASES, SATURATED, Cycle, CycleReader, LightCalibration
from ..io.protocol import LineDecoder
from ..pipeline.closed_loop import SepRxMonitor
from .plan import TestPlan

# after these the arm can simply be tested again; any other reason needs somebody to look at the rig first
HARMLESS = ("persistent motion", "SBP not found below cap", "inflation timeout (leak?)", "light sensor silent",
            "cuff pressure lost during the occlusion", "motion sensor fault", "the rig restarted", "incomplete recording")
P_WATCH = 0.10
SILENT_S = 5.0


@dataclass
class TestRow:
    """One line of the table of tests."""
    __test__ = False

    number: int
    t_h: float
    result: str                 # usable, not usable, stopped
    note: str = ""
    tau_s: float = math.nan     # recovery time, with the limits of one standard error
    tau_low_s: float = math.nan
    tau_high_s: float = math.nan
    systolic: float = math.nan
    diastolic: float = math.nan
    pulse: float = math.nan
    skin_c: float = math.nan
    p_6h: float = math.nan
    p_12h: float = math.nan
    p_24h: float = math.nan


class Timeline:
    """Turns the clock of the rig, which starts at zero after every restart, into the time of the stay."""

    def __init__(self):
        self._offset: Optional[float] = None
        self._last_ms = 0.0

    def seconds(self, t_ms: float, clock_s: float) -> float:
        if self._offset is None or t_ms < self._last_ms - 1000:
            self._offset = clock_s - t_ms / 1000.0
        self._last_ms = t_ms
        return t_ms / 1000.0 + self._offset


@dataclass
class Picture:
    """What the monitor said after the last test. The screen reads this copy, because the monitor itself is in an
    unfinished state while it works."""
    usable: int = 0
    last_h: Optional[float] = None          # last usable test
    baseline_s: Optional[float] = None
    p_12h: float = 0.0
    p_no_shock: Optional[float] = None
    time_to_shock_h: Optional[List[Optional[float]]] = None
    alarm_h: Optional[float] = None
    alarm_reason: str = ""


class BedsideSession:
    def __init__(self, monitor: Optional[SepRxMonitor] = None, plan: Optional[TestPlan] = None, store=None,
                 calibration: Optional[LightCalibration] = None, patient: str = ""):
        self.monitor = monitor or SepRxMonitor()
        self.plan = plan or TestPlan()
        self.store = store
        self.patient = patient
        self.link = LineDecoder()
        self.calibration = calibration or LightCalibration()
        self.reader = CycleReader(self.calibration)
        self.timeline = Timeline()
        self.rows: List[TestRow] = []
        self.events: Deque[Dict] = deque(maxlen=200)
        self.lock = threading.RLock()

        self.now_s = 0.0
        self.phase = "IDLE"
        self.device: Dict[str, str] = {}
        self.stop_released: Optional[bool] = None
        self.fault = ""
        self.paused = ""                        # why nobody may start a test before a person has looked
        self.acknowledged = False
        self.working = False
        self.error = ""
        self._last_line_s: Optional[float] = None
        self._to_analyse: List[tuple] = []
        self._send: List[str] = ["info"]
        self._start_wanted = ""                 # reason of a start that somebody asked for at the screen
        self._asked_s: Optional[float] = None   # start sent, no answer yet
        self._not_before_s = 0.0
        self._refused = ""
        self._last_start_h: Optional[float] = None
        self._last_end_h: Optional[float] = None
        self._bad_in_a_row = 0
        self._live: Dict[str, list] = {"p": [], "s": []}
        self._live_t0 = 0.0
        self._live_marks: Dict[str, float] = {}
        self._first_h: Optional[float] = None
        self._last_flags = 0
        self._picture = Picture()

    # ---- lines from the rig ----

    def feed(self, line: str, clock_s: float) -> None:
        if line.startswith("H,"):
            return
        if self.store is not None:
            self.store.line(line, clock_s)
        with self.lock:
            self.now_s = max(self.now_s, clock_s)
            fields = self.link.feed(line)
            if fields is None:
                return
            self._last_line_s = clock_s
            try:
                self._line(fields, clock_s)
            except (IndexError, ValueError):
                self._note("link", "line not understood: " + ",".join(fields)[:60])

    def _line(self, f: List[str], clock_s: float) -> None:
        kind, t_s = f[0], self.timeline.seconds(float(f[1]), clock_s)
        if kind == "P":
            self.phase = PHASES[int(f[3])]
            if self.reader.running and len(self._live["p"]) < 6000:
                t = t_s - self._live_t0
                if not self._live["p"] or t - self._live["p"][-1][0] >= 0.2:
                    self._live["p"].append((round(t, 2), round(float(f[2]), 1)))
        elif kind == "N" and self.reader.running and len(self._live["s"]) < 6000:
            s = float(self.calibration.sto2(np.array([[float(x) for x in f[1:9]] + [float(f[9]) if len(f) > 9 else 0.0]]))[0])
            self._live["s"].append((round(t_s - self._live_t0, 2), round(100 * s, 2) if math.isfinite(s) else None))
        elif kind == "E":
            self._event(f, t_s)
        cycle = self.reader.feed(f)
        if cycle is not None:
            self._cycle(cycle, t_s)

    def _event(self, f: List[str], t_s: float) -> None:
        what = f[2]
        if what in ("BOOT", "INFO"):
            self.device.update(dict(part.split("=", 1) for part in f[3:] if "=" in part))
            if what == "BOOT":
                self.fault = ""
                self.phase = "IDLE"
                self._note("rig", f"rig started ({self.device.get('reason', '?')})")
                self._send.append("info")
        elif what == "STOP":
            self.stop_released = f[3] == "released"
            if not self.stop_released:
                self._pause("STOP was pressed")
        elif what == "FAULT":
            self.fault = f[3]
            self._pause(f[3])
        elif what == "START":
            self._asked_s = None
            if f[3] == "ok":
                self._refused = ""
                self._start_wanted = ""
                self._last_start_h = t_s / 3600.0
            else:
                wait = float(f[5].split("=")[1]) if len(f) > 5 and "=" in f[5] else 0.0
                self._not_before_s = self.now_s + max(wait + 1.0, 60.0 if f[4].startswith("not ready") else 5.0)
                if f[4] != self._refused and f[4] not in ("resting", "busy"):
                    self._note("rig", "start refused: " + f[4])
                self._refused = f[4]
        elif what == "PHASE":
            self.phase = f[3]
            if f[3] == "BASELINE":
                self._live, self._live_t0, self._live_marks = {"p": [], "s": []}, t_s, {}
            else:
                self._live_marks[f[3]] = round(t_s - self._live_t0, 2)

    def _cycle(self, c: Cycle, t_s: float) -> None:
        t_h = t_s / 3600.0
        start_h = t_h - (c.t_end_ms - c.t_start_ms) / 3.6e6
        self._last_end_h = t_h
        self._last_flags = c.flags
        self._to_analyse.append((start_h, c))
        if c.stopped and c.stopped not in HARMLESS:
            self._pause(c.stopped)
        elif c.stopped:
            self._send.append("reset")
        self._send.append("info")

    def lost_contact(self) -> None:
        """Forget what only matters while the rig is connected. Called after old lines were read from a file."""
        with self.lock:
            self.timeline, self.reader, self.phase = Timeline(), CycleReader(self.calibration), "IDLE"
            self.link._number, self._last_line_s, self._asked_s = None, None, None
            self._start_wanted, self._send = "", ["info"]

    def _pause(self, why: str) -> None:
        if not self.paused:
            self.paused = why
            self._note("stopped", why)

    def _note(self, kind: str, text: str) -> None:
        self.events.append({"t_h": round(self.now_s / 3600.0, 3), "kind": kind, "text": text})
        if self.store is not None:
            self.store.event(self.now_s / 3600.0, kind, text)

    # ---- the slow part ----

    def work(self) -> bool:
        """Analyse the tests that have ended. Returns True if there was something to do."""
        with self.lock:
            todo, self._to_analyse = self._to_analyse, []
            self.working = bool(todo)
        for start_h, c in todo:
            row = TestRow(number=len(self.rows) + 1, t_h=round(start_h, 4), result="stopped", note=c.stopped)
            if c.bp is not None:
                row.systolic, row.diastolic = round(c.bp.sbp, 1), round(c.bp.dbp, 1)
            row.pulse, row.skin_c = round(c.heart_rate, 1), round(c.skin_temperature, 2)
            state = None
            if c.record is not None:
                c.record.meta["t_h"] = start_h
                state = self.monitor.ingest(start_h, c.record)
            with self.lock:
                self._result(row, c, state)
        with self.lock:
            self.working = False
        return bool(todo)

    def _result(self, row: TestRow, c: Cycle, state) -> None:
        if state is not None:
            fit = state.fit
            row.result = "usable" if state.valid else "not usable"
            row.note = "" if state.valid else "; ".join(fit.reasons)
            if state.valid:
                row.tau_s = round(fit.tau_rec, 2)
                row.tau_low_s, row.tau_high_s = (round(fit.tau_rec * math.exp(z * fit.log_k_se), 2) for z in (-1, 1))
            for h, name in ((6.0, "p_6h"), (12.0, "p_12h"), (24.0, "p_24h")):
                if h in state.p_tip:
                    setattr(row, name, round(state.p_tip[h], 3))
        self._bad_in_a_row = 0 if row.result == "usable" else self._bad_in_a_row + 1
        if self._first_h is None:
            self._first_h = row.t_h
        self.rows.append(row)
        if self.monitor.prior is not None:
            self._refit_rows()
        if self.store is not None:
            self.store.test(row)
        had_alarm, self._picture = self._picture.alarm_h is not None, self._take_picture()
        if self._picture.alarm_h is not None and not had_alarm:
            self._note("alarm", self._picture.alarm_reason)

    def _take_picture(self) -> Picture:
        m, out = self.monitor, Picture()
        out.usable, out.last_h = len(m.T), m.T[-1] if m.T else None
        if len(m.K) >= m.fc.n_baseline:
            out.baseline_s = float(np.mean(1.0 / np.array(m.K[: m.fc.n_baseline])))
        out.alarm_h, out.alarm_reason = m.alarm_time, m.alarm_reason
        if m.history:
            last = m.history[-1]
            out.p_12h, out.p_no_shock = last.p_tip.get(12.0, 0.0), last.p_no_tip
            if last.ttt_q is not None:
                out.time_to_shock_h = [round(float(max(x, 0.0)), 1) if math.isfinite(x) else None for x in last.ttt_q]
        return out

    def _refit_rows(self) -> None:
        """A new personal reference changes the earlier results a little; the table follows the monitor."""
        fits = {round(s.t_h, 4): s.fit for s in self.monitor.history if s.valid}
        for row in self.rows:
            fit = fits.get(row.t_h)
            if fit is not None:
                row.tau_s = round(fit.tau_rec, 2)
                row.tau_low_s, row.tau_high_s = (round(fit.tau_rec * math.exp(z * fit.log_k_se), 2) for z in (-1, 1))

    # ---- commands to the rig ----

    def commands(self, clock_s: float) -> List[str]:
        """What to send to the rig now. A test is asked for at most once until the rig has answered."""
        with self.lock:
            self.now_s = max(self.now_s, clock_s)
            out, self._send = self._send, []
            if self._asked_s is not None and clock_s - self._asked_s > 30:
                self._asked_s = None                      # the answer got lost
            if (self.paused or self.working or self._to_analyse or self.reader.running or self._asked_s is not None
                    or clock_s < self._not_before_s or not self.connected or self.phase not in ("IDLE", "DONE")):
                return out
            reason = self._start_wanted or self._planned()
            if reason:
                self._asked_s = clock_s
                self._note("test", reason)
                out.append("start")
            return out

    def _planned(self) -> str:
        m = self.monitor
        confirm = bool(m.history and m.history[-1].request_probe)
        return self.plan.reason(self.now_s / 3600.0, self._last_start_h, self._last_end_h, self._bad_in_a_row, confirm,
                                m.fc, m.T, m.K, m.S)

    def request(self, what: str) -> List[str]:
        """A button on the screen. Returns what has to go to the rig at once."""
        with self.lock:
            if what == "stop":
                self._start_wanted = ""
                self._pause("stopped at the screen")
                return ["stop"]
            if what == "start":
                self._start_wanted = "asked for at the screen"
                self._not_before_s = 0.0
            elif what == "continue":
                self._note("button", f"checked and continued ({self.paused})")
                self.paused = self.fault = ""
                self._bad_in_a_row = 0
                return ["reset", "info"]
            elif what == "acknowledge":
                self.acknowledged = True
                self._note("button", "alarm acknowledged")
            else:
                raise ValueError(f"unknown request {what!r}")
            return []

    # ---- picture of the patient ----

    @property
    def connected(self) -> bool:
        return self._last_line_s is not None and self.now_s - self._last_line_s < SILENT_S

    def _stale(self) -> bool:
        limit = self.plan.longest_gap_h + 1.5
        last = self._picture.last_h if self._picture.last_h is not None else self._first_h or 0.0
        return self.now_s / 3600.0 - last > limit

    def status(self) -> Dict[str, str]:
        """One word for the state, one line to read, one line on what to do. An old measurement is never "stable"."""
        now, needed = self._picture, self.monitor.fc.n_baseline + 2
        if now.alarm_h is not None:
            return {"state": "alarm", "title": "Recovery is slowing down",
                    "advice": "Call the doctor. SepRx asks for a blood sample. It does not recommend a drug."}
        if self._stale():
            return {"state": "no data", "title": "No recent measurement",
                    "advice": "Nothing can be said about the patient. Check the cuff and the sensor."}
        if now.usable < needed:
            return {"state": "learning", "title": "Learning this patient's normal value",
                    "advice": f"{now.usable} of {needed} tests done. No warning is possible yet."}
        if now.p_12h >= P_WATCH:
            return {"state": "watch", "title": "Recovery may be changing", "advice": "The next test comes sooner. Look at the patient."}
        return {"state": "stable", "title": "Recovery is steady", "advice": "The next test follows the plan."}

    def warnings(self) -> List[str]:
        out = []
        if not self.connected:
            out.append("No signal from the rig")
        if self.stop_released is False:
            out.append("The STOP button is pressed")
        if self.paused:
            out.append("No tests until somebody has checked the rig: " + self.paused)
        elif self._refused and self._refused not in ("resting", "busy"):
            out.append("The rig does not start a test: " + self._refused)
        if self.link.loss > 0.01:
            out.append(f"{100 * self.link.loss:.0f}% of the data get lost on the cable")
        if self._last_flags & SATURATED:
            out.append("Too much light at a detector, the last test may be wrong")
        if self._last_flags & AMBIENT:
            out.append("Room light reaches the sensor, cover it")
        if self.rows and self.rows[-1].result != "usable":
            out.append(f"Last test {self.rows[-1].result}: {self.rows[-1].note}")
        if self.error:
            out.append(self.error)
        return out

    def snapshot(self) -> Dict:
        """Everything the screen shows, as plain numbers and text."""
        with self.lock:
            now = self._picture
            return _plain({
                "patient": self.patient, "now_h": round(self.now_s / 3600.0, 4), "status": self.status(),
                "warnings": self.warnings(), "paused": self.paused, "phase": self.phase, "connected": self.connected,
                "device": self.device, "stop_released": self.stop_released, "working": self.working,
                "alarm": None if now.alarm_h is None else {"t_h": round(now.alarm_h, 3), "reason": now.alarm_reason,
                                                           "acknowledged": self.acknowledged},
                "baseline_s": now.baseline_s, "time_to_shock_h": now.time_to_shock_h, "p_no_shock": now.p_no_shock,
                "tests": [asdict(r) for r in self.rows], "events": list(self.events)[-30:],
                "live": {"p": self._live["p"], "s": self._live["s"], "marks": self._live_marks, "running": self.reader.running},
                "plan": self.plan.mode, "lost_lines": self.link.loss,
            })


def _plain(x):
    """JSON knows no NaN and no numpy numbers."""
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(x) else None
    if isinstance(x, np.integer):
        return int(x)
    return x
