"""Recordings of the bench rig: write them, read them, analyse them.

    python -m seprx.io.bench log  --port COM5 --out session.csv      (needs: pip install pyserial)
    python -m seprx.io.bench analyze session.csv

The line types are described in firmware/bench_esp32/README.md. For a patient monitor with a screen use
`python -m seprx live`; this module is for a quick look at one session at the bench.
"""
from __future__ import annotations

import argparse
import sys
import threading
from dataclasses import dataclass, field
from typing import List

import numpy as np

from ..signal.vot import VOTRecord, fit_vot, patient_prior
from .cycle import AMBIENT, SATURATED, Cycle, CycleReader, LightCalibration, heart_rate, sto2_from_frames
from .protocol import LineDecoder

__all__ = ["BenchLog", "analyze", "cycles", "heart_rate", "parse", "sto2_from_frames"]


@dataclass
class BenchLog:
    P: np.ndarray = field(default_factory=lambda: np.empty((0, 5)))
    N: np.ndarray = field(default_factory=lambda: np.empty((0, 9)))     # the last column holds the light flags
    T: np.ndarray = field(default_factory=lambda: np.empty((0, 3)))     # ms, skin and outer temperature in Celsius
    events: List[list] = field(default_factory=list)
    cycles: List[Cycle] = field(default_factory=list)
    link: LineDecoder = field(default_factory=LineDecoder)


def parse(path: str, calibration: LightCalibration | None = None) -> BenchLog:
    P, N, T, log = [], [], [], BenchLog()
    reader = CycleReader(calibration or LightCalibration())
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("H,"):       # clock of the stay, written by the bedside program, not by the rig
                continue
            fields = log.link.feed(line)
            if fields is None:
                continue
            try:
                if fields[0] == "P" and len(fields) >= 6:
                    P.append([float(x) for x in fields[1:6]])
                elif fields[0] == "N" and len(fields) >= 9:
                    N.append([float(x) for x in fields[1:9]] + [float(fields[9]) if len(fields) > 9 else 0.0])
                elif fields[0] == "T" and len(fields) >= 4:
                    T.append([float(x) for x in fields[1:4]])
                elif fields[0] == "E":
                    log.events.append(fields[1:])
            except ValueError:
                continue
            cycle = reader.feed(fields)
            if cycle is not None:
                log.cycles.append(cycle)
    log.P, log.N, log.T = np.array(P).reshape(-1, 5), np.array(N).reshape(-1, 9), np.array(T).reshape(-1, 3)
    return log


def cycles(log: BenchLog) -> List[VOTRecord]:
    """The finished cuff tests of a session."""
    return [c.record for c in log.cycles if c.record is not None]


def analyze(path: str, personal: bool = True, calibration: str | None = None) -> None:
    """Fit every VOT cycle of a session. All cycles come from one person, so by default the S_a and tau_h
    of the session's valid cycles are fitted jointly and used as a personal prior (docs/06, section 18)."""
    log = parse(path, LightCalibration.load(calibration) if calibration else None)
    print(f"{log.P.shape[0]} pressure samples, {log.N.shape[0]} NIRS frames, {len(log.events)} events, "
          f"{100 * log.link.loss:.2f}% of the lines lost")
    if log.T.size:
        print(f"skin temperature {np.median(log.T[:, 1]):.1f} C, outer side of the foam {np.median(log.T[:, 2]):.1f} C")
    done = [c for c in log.cycles if c.record is not None]
    recs = [c.record for c in done]
    fits = [fit_vot(r) for r in recs]
    if personal and sum(f.ok for f in fits) >= 3:
        pp = patient_prior(recs)
        fits = [fit_vot(r, prior=pp) for r in recs]
        print(f"personal prior from this session: S_a {pp.s_art[0]:.3f} (sd {pp.s_art[1]:.3f}), "
              f"tau_h {np.exp(pp.log_tau_h[0]):.0f} s (sd {100 * pp.log_tau_h[1]:.0f}%)")
    for i, (c, f) in enumerate(zip(done, fits)):
        print(f"cycle {i}: tau_rec={f.tau_rec:.1f}s  k_rec={f.k_rec:.4f}/s (±{100 * f.log_k_se:.0f}%)  ok={f.ok} {f.reasons}"
              + (f"  BP~{c.bp.sbp:.0f}/{c.bp.dbp:.0f} (MAP {c.bp.map:.0f})" if c.bp is not None else "")
              + (f"  HR {c.heart_rate:.0f}" if np.isfinite(c.heart_rate) else "")
              + ("  LIGHT TOO STRONG" if c.flags & SATURATED else "") + ("  ROOM LIGHT" if c.flags & AMBIENT else ""))
    for c in log.cycles:
        if c.stopped:
            print(f"stopped at {c.t_end_ms / 1000:.0f} s: {c.stopped}")


def forward_keys(src, port) -> None:
    """Send the known commands typed by the user to the board; everything else is ignored."""
    for line in src:
        key = line.strip().lower()
        if key in ("s", "x", "r", "i"):
            port.write((key + "\n").encode("ascii"))


def log_serial(port: str, out: str, baud: int = 921600) -> None:
    import serial  # pyserial (optional dependency)
    with serial.Serial(port, baud, timeout=1) as s, open(out, "w", encoding="utf-8") as f:
        print("logging. s + Enter starts a cycle, x aborts, r resets, i shows the state. Ctrl+C stops the log.")
        threading.Thread(target=forward_keys, args=(sys.stdin, s), daemon=True).start()
        try:
            while True:
                line = s.readline().decode("utf-8", errors="replace")
                if line:
                    f.write(line)
        except KeyboardInterrupt:
            pass


def main(argv=None):
    ap = argparse.ArgumentParser(prog="seprx.io.bench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("path")
    a.add_argument("--no-personal", action="store_true",
                   help="fit each cycle with the population prior only (e.g. if a challenge changes tau_h)")
    a.add_argument("--calibration", help="JSON file with the gains measured on a phantom")
    lg = sub.add_parser("log")
    lg.add_argument("--port", required=True)
    lg.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "analyze":
        analyze(args.path, personal=not args.no_personal, calibration=args.calibration)
    else:
        log_serial(args.port, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
