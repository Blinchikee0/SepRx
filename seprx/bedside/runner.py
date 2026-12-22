"""Connects a device, a session and, if wanted, the screen, and keeps them running."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from ..io.device import RecordedDevice, SimDevice, arm_settings
from ..physio.patient import PHOTOTYPE_MELANIN, VirtualPatient
from .session import BedsideSession

IDLE_STEP_S = 30.0


class Runner:
    """speed: how many times faster than the clock a simulated test runs, 0 as fast as possible. Between two tests
    the simulation always jumps ahead. A real rig runs in real time whatever the speed is."""

    def __init__(self, device, session: BedsideSession, speed: float = 1.0,
                 before_step: Optional[Callable[["Runner"], None]] = None, started_at_s: float = 0.0):
        self.device, self.session, self.speed, self.before_step = device, session, speed, before_step
        self.started_at_s = started_at_s           # clock of the stay when this device was connected
        self.stopping = False

    @property
    def simulated(self) -> bool:
        return self.device.simulated

    def clock(self) -> float:
        return self.started_at_s + self.device.clock()

    def send(self, commands: List[str]) -> None:
        for command in commands:
            self.device.send(command)

    def step(self) -> None:
        if self.before_step is not None:
            self.before_step(self)
        session, device = self.session, self.device
        testing = session.reader.running
        seconds, pause = 0.1, 0.0
        if self.simulated:
            if not testing:
                seconds, pause = IDLE_STEP_S, 0.02 if self.speed else 0.0
            elif self.speed:
                seconds, pause = 0.1 * self.speed, 0.1
            else:
                seconds = 5.0
        started = time.monotonic()
        for line in device.poll(seconds):
            session.feed(line, self.clock())
        session.error = "Cable: " + device.error if device.error else ""
        session.now_s = max(session.now_s, self.clock())
        session.work()
        self.send(session.commands(self.clock()))
        if pause:
            time.sleep(max(pause - (time.monotonic() - started), 0.0))

    def run(self, until_h: float = float("inf")) -> None:
        while not self.stopping and self.session.now_s < until_h * 3600.0 and not getattr(self.device, "finished", False):
            self.step()


class SimulatedStay:
    """A patient of the simulator lying on the simulated rig. Between two tests the arm follows the patient's course."""

    def __init__(self, patient: VirtualPatient, device: SimDevice, seed: int = 0):
        self.patient, self.device = patient, device
        self.true_tau: List[Tuple[float, float]] = []      # hour and true recovery time of every test
        self._arm, self._set_s, self._testing = None, None, False
        device.set(melanin=PHOTOTYPE_MELANIN.get(patient.phototype, 0.0), sbp=112 + seed % 17, dbp=66 + seed % 9, hr=84 + seed % 21)

    def __call__(self, runner: Runner) -> None:
        if runner.session.reader.running:
            if not self._testing:
                self._testing = True
                self.true_tau.append((runner.clock() / 3600.0, self._arm.tau_rec))
            return
        now = runner.clock()
        if self._testing or self._set_s is None or now - self._set_s >= 60:
            self._testing, self._set_s = False, now
            self._arm = self.patient.micro_at(now / 3600.0)
            self.device.set(**arm_settings(self._arm), rest_arm=1)


def restore(session: BedsideSession, raw_log: Path) -> float:
    """Read the lines of an interrupted stay again. Returns the clock of the stay for right now, in seconds."""
    device = RecordedDevice(raw_log)
    store, session.store = session.store, None
    while not device.finished:
        for line in device.poll(IDLE_STEP_S):
            session.feed(line, device.clock())
        session.work()
        session.commands(device.clock())
    session.store = store
    device.close()
    session.lost_contact()
    away = max(time.time() - device.last_unix, 0.0) if device.last_unix else 0.0
    return device.clock() + away
