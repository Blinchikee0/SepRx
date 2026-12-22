"""Where the lines come from: the rig on a cable, the rig on a PC, or a recording.

All three answer the same calls. poll(seconds) lets that much time pass on the device and returns the lines it sent,
send(command) passes a command on, clock() is the time in seconds since the connection.
"""
from __future__ import annotations

import hashlib
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

FIRMWARE = Path(__file__).resolve().parents[2] / "firmware" / "bench_esp32"
COMMANDS = ("start", "stop", "reset", "info")


class SerialDevice:
    """The real rig. A thread of its own reads the port, so a long calculation cannot make the PC lose lines."""
    simulated = False

    def __init__(self, port: str, baud: int = 921600):
        import serial  # pyserial (optional dependency)
        self._serial = serial.Serial(port, baud, timeout=0.2)
        self._lines: "queue.Queue[str]" = queue.Queue()
        self._lock = threading.Lock()
        self._t0 = time.monotonic()
        self.error = ""
        self._open = True
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            while self._open:
                line = self._serial.readline()
                if line:
                    self._lines.put(line.decode("utf-8", errors="replace"))
        except Exception as exc:          # the cable was pulled out
            if self._open:
                self.error = str(exc) or type(exc).__name__

    def poll(self, seconds: float) -> List[str]:
        out, end = [], time.monotonic() + seconds
        while True:
            try:
                out.append(self._lines.get(timeout=max(end - time.monotonic(), 0.0)))
            except queue.Empty:
                return out
            if time.monotonic() >= end and self._lines.empty():
                return out

    def send(self, command: str) -> None:
        # x works without a line end and at any moment, see CommandReader in protocol.h
        with self._lock:
            self._serial.write(b"x\n" if command == "stop" else (command + "\n").encode("ascii"))
            self._serial.flush()

    def clock(self) -> float:
        return time.monotonic() - self._t0

    def close(self) -> None:
        self._open = False
        self._serial.close()


class RecordedDevice:
    """Plays a recording. Commands are ignored, because the rig has already done what it did."""
    simulated = True

    def __init__(self, path):
        self._file = open(path, encoding="utf-8", errors="replace")
        self._next: Optional[str] = None
        self._clock = 0.0
        self._offset: Optional[float] = None
        self.last_unix: Optional[float] = None      # time of day of the last H line
        self.finished = False
        self.error = ""

    def _time_of(self, line: str) -> Optional[float]:
        parts = line.split(",", 2)
        try:
            t = float(parts[1].split("|")[0])
        except (IndexError, ValueError):
            return None
        if parts[0] == "H":                         # clock of the stay, written by SessionStore
            self._offset = None
            self.last_unix = float(parts[2]) if len(parts) > 2 else None
            self._clock = max(self._clock, t)
            return None
        if parts[0] not in ("P", "N", "T", "E"):
            return None
        t /= 1000.0
        if self._offset is None or t + self._offset < self._clock - 5:     # first line, or the rig restarted
            self._offset = self._clock - t
        return t + self._offset

    def poll(self, seconds: float) -> List[str]:
        end, out = self._clock + seconds, []
        while True:
            line = self._next if self._next is not None else self._file.readline()
            self._next = None
            if not line:
                self.finished = True
                break
            t = self._time_of(line)
            if t is not None and t > end:
                self._next = line
                break
            out.append(line)
        self._clock = max(self._clock, end)
        return out

    def send(self, command: str) -> None:
        pass

    def clock(self) -> float:
        return self._clock

    def close(self) -> None:
        self._file.close()


def find_compiler() -> Optional[List[str]]:
    if os.environ.get("CXX"):
        return os.environ["CXX"].split()
    for name in ("g++", "clang++", "c++"):
        if shutil.which(name):
            return [name]
    try:
        import ziglang  # noqa: F401  (pip install ziglang brings a complete C++ compiler)
    except ImportError:
        return None
    target = ["-target", "x86_64-windows-gnu"] if sys.platform == "win32" else []
    return [sys.executable, "-m", "ziglang", "c++", *target]


def build_simulator() -> Path:
    """Compile firmware/bench_esp32/host_sim/device_sim.cpp, once for every version of the sources."""
    src, sim = FIRMWARE / "src", FIRMWARE / "host_sim"
    if not (sim / "device_sim.cpp").exists():
        raise RuntimeError("the simulated rig needs the firmware folder of the repository")
    portable = [src / n for n in ("vot_fsm.cpp", "oscillometry.cpp", "protocol.cpp", "app.cpp")]
    digest = hashlib.sha256()
    for f in sorted([*src.glob("*.h"), *portable, *sim.glob("*.h"), sim / "device_sim.cpp"]):
        digest.update(f.read_bytes())
    exe = sim / "build" / ("device_sim_" + digest.hexdigest()[:12] + (".exe" if os.name == "nt" else ""))
    if exe.exists():
        return exe
    compiler = find_compiler()
    if compiler is None:
        raise RuntimeError("no C++ compiler found. Install g++ or clang, or run: python -m pip install ziglang")
    exe.parent.mkdir(exist_ok=True)
    part = exe.with_name(f"{exe.stem}_{os.getpid()}{exe.suffix}")        # two processes may build at the same time
    done = subprocess.run([*compiler, "-std=c++17", "-O2", "-I../src", "device_sim.cpp", *(f"../src/{p.name}" for p in portable),
                           "-o", f"build/{part.name}"], cwd=sim, capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise RuntimeError("the simulated rig does not compile:\n" + done.stderr[-2000:])
    try:
        os.replace(part, exe)
    except PermissionError:                  # Windows: the other process was faster and its program is already running
        if not exe.exists():
            raise
        part.unlink(missing_ok=True)
    return exe


class SimDevice:
    """The firmware itself, compiled for the PC, on a simulated arm. Time passes only inside poll()."""
    simulated = True

    def __init__(self, seed: int = 1, **settings):
        self._p = subprocess.Popen([str(build_simulator()), str(seed)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   bufsize=1 << 20)
        self._lock = threading.RLock()
        self._pending: List[str] = []
        self._ms = 0
        self.error = ""
        self.set(**settings)

    def _ask(self, line: str) -> List[str]:
        with self._lock:
            self._p.stdin.write(line.encode("ascii") + b"\n")
            self._p.stdin.flush()
            out = []
            while True:
                answer = self._p.stdout.readline()
                if not answer:
                    raise RuntimeError("the simulated rig ended")
                if answer.startswith(b"#"):
                    return b"".join(out).decode("ascii").splitlines()
                if answer.startswith(b"?"):
                    self._p.stdout.readline()
                    raise ValueError("the simulated rig does not know: " + answer[2:].decode("ascii").strip())
                out.append(answer)

    def poll(self, seconds: float) -> List[str]:
        with self._lock:
            ms = int(round(seconds * 100)) * 10
            lines = self._pending + self._ask(f"run {ms}")
            self._pending = []
            self._ms += ms
            return lines

    def send(self, command: str) -> None:
        with self._lock:
            self._pending += self._ask(f"send {command}")

    def set(self, **settings: float) -> None:
        for name, value in settings.items():
            self._ask(f"set {name} {float(value):g}")

    def restart(self) -> None:
        with self._lock:
            self._pending += self._ask("restart")

    def clock(self) -> float:
        return self._ms / 1000.0

    def close(self) -> None:
        if self._p.poll() is None:
            try:
                self._p.stdin.write(b"quit\n")
                self._p.stdin.close()
                self._p.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                self._p.kill()
        self._p.stdout.close()


def arm_settings(p) -> Dict[str, float]:
    """MicrovascularParams as settings of the simulated arm."""
    return {"s_art": p.s_art, "m": p.m, "q0": p.q0, "h": p.h, "tau_h": p.tau_h}
