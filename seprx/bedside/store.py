"""The folder of one stay: every line as it came, one row per test, one row per event.

    raw.log      lines of the rig, and H lines with the clock of the stay in seconds and the time of day (Unix)
    tests.csv    one row per cuff test
    events.csv   alarms, button presses, faults

raw.log is enough to rebuild everything. If the PC restarts, `seprx live` reads it again and carries on.
"""
from __future__ import annotations

import csv
import time
from dataclasses import asdict, fields
from pathlib import Path


class SessionStore:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.raw_path = self.folder / "raw.log"
        self._raw = open(self.raw_path, "a", encoding="utf-8", newline="\n")
        self._last_clock = None

    @property
    def has_history(self) -> bool:
        return self.raw_path.stat().st_size > 0

    def line(self, line: str, clock_s: float) -> None:
        if self._last_clock is None or clock_s - self._last_clock >= 1.0:
            self._raw.write(f"H,{clock_s:.2f},{time.time():.0f}\n")
            self._last_clock = clock_s
        self._raw.write(line.rstrip("\r\n") + "\n")

    def test(self, row) -> None:
        self._append("tests.csv", [f.name for f in fields(row)], asdict(row))
        self._raw.flush()

    def event(self, t_h: float, kind: str, text: str) -> None:
        self._append("events.csv", ["t_h", "kind", "text"], {"t_h": round(t_h, 4), "kind": kind, "text": text})

    def _append(self, name: str, header, row: dict) -> None:
        path = self.folder / name
        new = not path.exists()
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=header)
            if new:
                w.writeheader()
            w.writerow(row)

    def close(self) -> None:
        self._raw.close()
