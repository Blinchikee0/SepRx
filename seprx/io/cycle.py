"""From the lines of the rig to finished cuff tests.

The curve fit has to know when the artery was closed. The program of the rig reports when the cuff reached its target,
which is 30 mmHg above the systolic pressure, and when the valve opened. Blood stops earlier than the first moment and
returns later than the second. CycleReader therefore takes both times from the measured cuff pressure, at the point
where it crosses the systolic pressure.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from scipy.signal import butter, find_peaks, sosfiltfilt

from ..physio.nirs import SRSCalibration, fit_default_calibration, srs_sto2_many
from ..physio.oscillometry import OscillometryResult, estimate_bp
from ..signal.vot import VOTRecord

# number of the phase in the P lines, the order of enum Phase in vot_fsm.h
PHASES = ("IDLE", "PRECHECK", "BASELINE", "INFLATE", "HOLD", "DEFLATE", "RECOVERY", "DONE", "ABORT")
BASELINE, INFLATE, HOLD, DEFLATE = (PHASES.index(p) for p in ("BASELINE", "INFLATE", "HOLD", "DEFLATE"))

# flags of the N lines, see nirs_frame.h
TIMEOUT, SATURATED, AMBIENT = 1, 2, 4

# feedback resistors of the two detector amplifiers: R35 = 1 MOhm at 15 mm, R36 = 10 MOhm at 30 mm
GAIN_RATIO = 10.0


@lru_cache(maxsize=1)
def _model_calibration() -> SRSCalibration:
    return fit_default_calibration()


@dataclass(frozen=True)
class LightCalibration:
    """gain_*: amplification of the 30 mm detector over the 15 mm detector. offset, slope: StO2 = offset + slope * raw.

    Without a file the gains are the ratio of the resistors and the line comes from the optical model. A block of
    silicone with known properties gives better numbers (docs/07_build_guide.md).
    """
    gain_760: float = GAIN_RATIO
    gain_850: float = GAIN_RATIO
    offset: Optional[float] = None
    slope: Optional[float] = None

    @classmethod
    def load(cls, path) -> "LightCalibration":
        return cls(**json.loads(Path(path).read_text(encoding="utf-8")))

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def sto2(self, frames: np.ndarray) -> np.ndarray:
        """frames: rows t, d1_760, d2_760, d1_850, d2_850, dark1, dark2, motion[, flags]. Unusable frames give NaN."""
        frames = np.atleast_2d(np.asarray(frames, float))
        raw = sto2_from_frames(frames, (self.gain_760, self.gain_850))
        if self.offset is None or self.slope is None:
            return _model_calibration()(raw)
        return self.offset + self.slope * raw


def sto2_from_frames(frames: np.ndarray, gain_ratio=(GAIN_RATIO, GAIN_RATIO), calib: Optional[SRSCalibration] = None) -> np.ndarray:
    """Oxygen saturation for each light frame, NaN where the converter failed or was out of range."""
    out = np.full(frames.shape[0], np.nan)
    light = np.stack([frames[:, 1], frames[:, 2] / gain_ratio[0], frames[:, 3], frames[:, 4] / gain_ratio[1]], axis=1)
    use = np.all(light > 0, axis=1)
    if frames.shape[1] > 8:
        use &= (frames[:, 8].astype(int) & (TIMEOUT | SATURATED)) == 0
    if use.any():
        out[use] = srs_sto2_many(light[use].reshape(-1, 2, 2))
    return calib(out) if calib is not None else out


def heart_rate(t_s: np.ndarray, ecg: np.ndarray, fs: float = 100.0) -> float:
    """Median heart rate in beats per minute from the raw ECG samples, NaN if the trace has no clear beats.

    Pan-Tompkins in short: band-pass 5-20 Hz, square, smooth over 0.12 s, take peaks at least 0.3 s apart.
    """
    if ecg.size < 5 * fs or np.ptp(ecg) == 0:
        return float("nan")
    grid = np.arange(t_s[0], t_s[-1], 1.0 / fs)
    x = sosfiltfilt(butter(2, [5, 20], "bandpass", fs=fs, output="sos"), np.interp(grid, t_s, ecg))
    w = int(0.12 * fs)
    e = np.convolve(x**2, np.ones(w) / w, mode="same")
    peaks, _ = find_peaks(e, height=0.3 * np.percentile(e, 98), distance=int(0.3 * fs))
    if peaks.size < 5:
        return float("nan")
    rr = np.diff(grid[peaks])
    med = float(np.median(rr))
    steady = np.mean(np.abs(rr - med) < 0.25 * med)
    return 60.0 / med if steady > 0.7 and 30 < 60.0 / med < 200 else float("nan")


@dataclass
class Cycle:
    """One run of the cuff, finished or stopped."""
    t_start_ms: float
    t_end_ms: float
    record: Optional[VOTRecord] = None       # None if the test was stopped
    stopped: str = ""                        # reason given by the rig
    bp: Optional[OscillometryResult] = None
    heart_rate: float = float("nan")
    skin_temperature: float = float("nan")
    flags: int = 0                           # light flags seen during the test, combined

    @property
    def pressed(self) -> bool:
        """Did the cuff close far enough to need the rest?"""
        return self.record is not None or self._pressed

    _pressed: bool = False


def closed_interval(P: np.ndarray, sbp: float) -> Optional[Tuple[float, float]]:
    """Device times at which the cuff pressure rose above and fell below the systolic pressure, None if unclear."""
    if P.shape[0] < 100 or not sbp > 40:
        return None
    phase = P[:, 2]
    up, down = P[phase == INFLATE], P[phase >= DEFLATE]
    above, below = np.flatnonzero(up[:, 1] >= sbp), np.flatnonzero(down[:, 1] < sbp)
    if above.size == 0 or below.size == 0:
        return None
    return float(up[above[0], 0]), float(down[below[0], 0])


@dataclass
class CycleReader:
    """Feed it the fields of every line; it returns a Cycle when a test ends."""
    calibration: LightCalibration = field(default_factory=LightCalibration)
    _P: List[List[float]] = field(default_factory=list)
    _N: List[List[float]] = field(default_factory=list)
    _T: List[float] = field(default_factory=list)
    _marks: dict = field(default_factory=dict)
    _sbp: float = 0.0
    _last_ms: float = 0.0

    @property
    def running(self) -> bool:
        return "BASELINE" in self._marks

    def feed(self, fields: List[str]) -> Optional[Cycle]:
        try:
            kind = fields[0]
            if kind == "E":
                return self._event(fields)
            if not self.running:
                return None
            if kind == "P" and len(fields) >= 6:
                self._P.append([float(x) for x in fields[1:6]])
            elif kind == "N" and len(fields) >= 9:
                self._N.append([float(x) for x in fields[1:9]] + [float(fields[9]) if len(fields) > 9 else 0.0])
            elif kind == "T" and len(fields) >= 4:
                self._T.append(float(fields[2]))
        except (ValueError, IndexError):
            return None
        return None

    def _event(self, f: List[str]) -> Optional[Cycle]:
        t = float(f[1])
        if f[2] == "BOOT" and self.running:
            return self._finish(self._last_ms, "the rig restarted")
        if f[2] != "PHASE":
            return None
        phase = f[3]
        self._last_ms = t
        if phase == "BASELINE":
            self._clear()
            self._marks["BASELINE"] = t
        elif phase == "ABORT":
            return self._finish(t, f[4] if len(f) > 4 and f[4] else "stopped") if self.running else None
        elif self.running:
            self._marks[phase] = t
            for part in f[5:]:
                if part.startswith("sbp="):
                    self._sbp = float(part[4:])
            if phase == "DONE":
                return self._finish(t, "")
        return None

    def _clear(self):
        self._P, self._N, self._T, self._marks, self._sbp = [], [], [], {}, 0.0

    def _finish(self, t_end: float, stopped: str) -> Cycle:
        t0, marks = self._marks["BASELINE"], self._marks
        P, N = np.array(self._P, float).reshape(-1, 5), np.array(self._N, float).reshape(-1, 9)
        out = Cycle(t0, t_end, stopped=stopped)
        out._pressed = "INFLATE" in marks
        if self._T:
            out.skin_temperature = float(np.median(self._T))
        rest, up = P[P[:, 2] == BASELINE], P[P[:, 2] == INFLATE]
        if rest.size:
            out.heart_rate = heart_rate(rest[:, 0] / 1000.0, rest[:, 3])
        if up.shape[0] > 200:
            bp = estimate_bp(up[:, 0] / 1000.0, up[:, 1])
            out.bp = bp if bp.ok else None
        out.flags = int(np.bitwise_or.reduce(N[:, 8].astype(int))) if N.size else 0
        if not stopped and "HOLD" in marks and "DEFLATE" in marks and N.shape[0] > 10:
            closed = closed_interval(P, self._sbp) or (marks["HOLD"], marks["DEFLATE"])
            use = (N[:, 0] >= t0) & (N[:, 0] <= t_end)
            fr = N[use]
            out.record = VOTRecord(t=(fr[:, 0] - t0) / 1000.0, sto2=self.calibration.sto2(fr), t_occ=(closed[0] - t0) / 1000.0,
                                   t_rel=(closed[1] - t0) / 1000.0, motion=fr[:, 7] > 0, meta={"t_start_ms": t0})
        elif not stopped:
            out.stopped = "incomplete recording"
        self._clear()
        return out
