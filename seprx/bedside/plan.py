"""When is the next cuff test? The rig never closes the cuff on its own. Every test is asked for here, and the rig
may still refuse (rest of 10 minutes, 24 tests a day, a sensor that is missing)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from ..ews.adaptive import ProbeScheduler


@dataclass
class TestPlan:
    """mode "adaptive": hourly at first, then only when a test is likely to tell something new, at most max_gap_h apart.
    mode "hourly": one test an hour. mode "manual": only when somebody presses the button."""
    __test__ = False                    # the name starts with Test, pytest should not collect it

    mode: str = "adaptive"
    retry_h: float = 0.2                # after a test that could not be used, a little more than the rest of the arm
    max_retries: int = 2
    probe: ProbeScheduler = field(default_factory=ProbeScheduler)
    _checked_h: Optional[float] = None

    def __post_init__(self):
        if self.mode not in ("adaptive", "hourly", "manual"):
            raise ValueError(f"unknown plan {self.mode!r}")

    @property
    def longest_gap_h(self) -> float:
        return self.probe.max_gap_h if self.mode == "adaptive" else self.probe.min_gap_h

    def reason(self, now_h: float, last_h: Optional[float], last_end_h: Optional[float], bad_in_a_row: int,
               confirm: bool, forecaster, T: List[float], K: List[float], S: List[float]) -> str:
        """Why a test should start now, "" if it should not. last_h: start of the last test, T K S: the usable ones."""
        if self.mode == "manual":
            return ""
        if last_h is None:
            return "first test"
        if confirm and now_h - last_end_h >= self.retry_h:
            return "repeat before an alarm"
        if 0 < bad_in_a_row <= self.max_retries:
            return "repeat, the last test could not be used" if now_h - last_end_h >= self.retry_h else ""
        if now_h - last_h < self.probe.min_gap_h - 1e-6:
            return ""
        if self.mode == "hourly":
            return "one hour is over"
        if self._checked_h is not None and now_h - self._checked_h < 0.25 and now_h - last_h < self.probe.max_gap_h:
            return ""                   # the answer changes slowly and the calculation is not free
        self._checked_h = now_h
        decision = self.probe.should_probe(forecaster, T, K, S, now_h, last_h)
        if not decision["probe"]:
            return ""
        self._checked_h = None
        return decision["why"]
