"""Out-of-distribution guard: two independent estimates of the same eigenvalue must agree.

z = (l1 - l2) / sqrt(se1^2 + se2^2).  |z| > z_max  ->  the flexible model (neural SDE)
has left its training distribution or the linear model is misspecified; the system must
*lower its confidence* (widen intervals / abstain), never silently output a number.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def consistency_z(l1: float, se1: float, l2: float, se2: float) -> float:
    return float((l1 - l2) / np.sqrt(se1**2 + se2**2 + 1e-18))


@dataclass(frozen=True)
class ConsistencyMonitor:
    z_max: float = 3.0
    inflate: float = 2.0       # interval inflation factor when inconsistent

    def check(self, l1, se1, l2, se2) -> dict:
        z = consistency_z(l1, se1, l2, se2)
        ok = bool(np.isfinite(z) and abs(z) <= self.z_max)
        return {"z": z, "consistent": ok, "interval_inflation": 1.0 if ok else self.inflate,
                "message": "ok" if ok else "estimators disagree: confidence lowered"}
