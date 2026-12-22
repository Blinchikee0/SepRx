"""Host side of the bench prototype: serial logger + log parser -> VOTRecord -> fit.

    python -m seprx.io.bench log  --port COM5 --out session.csv      (needs: pip install pyserial)
    python -m seprx.io.bench analyze session.csv

Firmware line types (see firmware/bench_esp32/src/main.cpp):
    P,t_ms,p_mmHg,phase      N,t_ms,d1_760,d2_760,d1_850,d2_850,dark1,dark2,motion,ecg      E,t_ms,EVENT,...
"""
from __future__ import annotations

import argparse
import sys
import threading
from dataclasses import dataclass, field
from typing import List

import numpy as np

from ..physio.nirs import OptodeGeometry, SRSCalibration, srs_sto2
from ..physio.oscillometry import estimate_bp
from ..signal.vot import VOTRecord, fit_vot, patient_prior


@dataclass
class BenchLog:
    P: np.ndarray = field(default_factory=lambda: np.empty((0, 3)))
    N: np.ndarray = field(default_factory=lambda: np.empty((0, 9)))
    events: List[list] = field(default_factory=list)


def parse(path: str) -> BenchLog:
    P, N, E = [], [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.strip().split(",")
            try:
                if parts[0] == "P" and len(parts) >= 4:
                    P.append([float(parts[1]), float(parts[2]), float(parts[3])])
                elif parts[0] == "N" and len(parts) >= 10:
                    N.append([float(x) for x in parts[1:10]])
                elif parts[0] == "E":
                    E.append(parts[1:])
            except ValueError:
                continue
    return BenchLog(np.array(P).reshape(-1, 3), np.array(N).reshape(-1, 9), E)


def sto2_from_frames(N: np.ndarray, gain_ratio=(1.0, 1.0), calib: SRSCalibration | None = None) -> np.ndarray:
    """SRS StO2 per NIRS frame. gain_ratio = (g760, g850): detector-2/detector-1 gain ratio from a phantom."""
    out = np.full(N.shape[0], np.nan)
    for i, r in enumerate(N):
        I = np.array([[r[1], r[2] / gain_ratio[0]], [r[3], r[4] / gain_ratio[1]]], float)
        if np.all(I > 0):
            out[i] = srs_sto2(I, OptodeGeometry())[0]
    return calib(out) if calib is not None else out


def cycles(log: BenchLog) -> List[VOTRecord]:
    """Cut the session into VOT cycles using PHASE events (HOLD start = t_occ, DEFLATE start = t_rel)."""
    recs = []
    t_start = t_occ = t_rel = None
    for e in log.events:
        if len(e) < 3 or e[1] != "PHASE":
            continue
        t, ph = float(e[0]), e[2]
        if ph == "BASELINE":
            t_start = t
        elif ph == "HOLD":
            t_occ = t
        elif ph == "DEFLATE":
            t_rel = t
        elif ph == "DONE" and None not in (t_start, t_occ, t_rel):
            sel = (log.N[:, 0] >= t_start) & (log.N[:, 0] <= t)
            fr = log.N[sel]
            s = sto2_from_frames(fr)
            tt = (fr[:, 0] - t_start) / 1000.0
            recs.append(VOTRecord(t=tt, sto2=s, t_occ=(t_occ - t_start) / 1000, t_rel=(t_rel - t_start) / 1000,
                                  motion=fr[:, 7] > 0, meta={"t_start_ms": t_start}))
            t_start = t_occ = t_rel = None
        elif ph == "ABORT":
            t_start = t_occ = t_rel = None
    return recs


def analyze(path: str, personal: bool = True) -> None:
    """Fit every VOT cycle of a session. All cycles come from one person, so by default the S_a and tau_h
    of the session's valid cycles are fitted jointly and used as a personal prior (docs/06, section 18)."""
    log = parse(path)
    print(f"{log.P.shape[0]} pressure samples, {log.N.shape[0]} NIRS frames, {len(log.events)} events")
    recs = cycles(log)
    fits = [fit_vot(r) for r in recs]
    if personal and sum(f.ok for f in fits) >= 3:
        pp = patient_prior(recs)
        fits = [fit_vot(r, prior=pp) for r in recs]
        print(f"personal prior from this session: S_a {pp.s_art[0]:.3f} (sd {pp.s_art[1]:.3f}), "
              f"tau_h {np.exp(pp.log_tau_h[0]):.0f} s (sd {100 * pp.log_tau_h[1]:.0f}%)")
    for i, (rec, f) in enumerate(zip(recs, fits)):
        bp = None
        selp = (log.P[:, 0] >= rec.meta["t_start_ms"]) & (log.P[:, 2] == 3)   # phase INFLATE
        if selp.sum() > 200:
            bp = estimate_bp(log.P[selp, 0] / 1000.0, log.P[selp, 1])
        print(f"cycle {i}: tau_rec={f.tau_rec:.1f}s  k_rec={f.k_rec:.4f}/s (±{100 * f.log_k_se:.0f}%)  ok={f.ok} {f.reasons}"
              + (f"  BP~{bp.sbp:.0f}/{bp.dbp:.0f} (MAP {bp.map:.0f})" if bp is not None and bp.ok else ""))


def forward_keys(src, port) -> None:
    """Send the known one-letter commands typed by the user to the board; everything else is ignored."""
    for line in src:
        key = line.strip().lower()
        if key in ("s", "x", "r", "i"):
            port.write(key.encode("ascii"))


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
    lg = sub.add_parser("log")
    lg.add_argument("--port", required=True)
    lg.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "analyze":
        analyze(args.path, personal=not args.no_personal)
    else:
        log_serial(args.port, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
