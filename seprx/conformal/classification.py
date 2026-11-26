r"""Split conformal prediction sets for the endotype classifier.

Score functions
    LAC  s(x, y) = 1 - p_y(x)                       (smallest average sets)
    APS  s(x, y) = sum_{c: p_c > p_y} p_c + U p_y   (Romano, Sesia & Candès 2020; adaptive)

Calibration: q = Quantile( {s_i}, ceil((n+1)(1-alpha))/n )  gives the marginal
guarantee  P(Y in C(X)) >= 1 - alpha  under exchangeability.

Mondrian (class-conditional) variant: a separate quantile per true class,
guaranteeing coverage *within each endotype* — essential here because a
missed MALS and a missed immunoparalysis lead to opposite drugs.
Group-conditional variant (e.g. per skin phototype or per site) is the same
construction with groups instead of classes.

Safety rule built on top: if the set contains both MALS and IMMUNOPARALYSIS the
output is 'DISCORDANT — do not use for drug choice'.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional

import numpy as np


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    n = scores.size
    if n == 0:
        return np.inf
    level = np.ceil((n + 1) * (1 - alpha)) / n
    if level > 1:
        return np.inf
    return float(np.quantile(scores, level, method="higher"))


def lac_score(probs: np.ndarray) -> np.ndarray:
    return 1.0 - probs


def aps_score(probs: np.ndarray, rng: Optional[np.random.Generator] = None, randomized: bool = True) -> np.ndarray:
    """APS score for every (sample, class) pair, shape like probs."""
    rng = np.random.default_rng(0) if rng is None else rng
    n, K = probs.shape
    order = np.argsort(-probs, axis=1)
    sorted_p = np.take_along_axis(probs, order, axis=1)
    cum = np.cumsum(sorted_p, axis=1)
    u = rng.random((n, 1)) if randomized else np.ones((n, 1))
    s_sorted = cum - sorted_p + u * sorted_p
    out = np.empty_like(probs)
    np.put_along_axis(out, order, s_sorted, axis=1)
    return out


@dataclass
class SplitConformalClassifier:
    alpha: float = 0.1
    score: str = "aps"                 # "aps" | "lac"
    mondrian: Optional[str] = "class"  # None | "class" | "group"
    seed: int = 0
    q: Dict = field(default_factory=dict)

    def _scores(self, probs, rng):
        return aps_score(probs, rng) if self.score == "aps" else lac_score(probs)

    def fit(self, probs: np.ndarray, y: np.ndarray, groups: Optional[np.ndarray] = None):
        rng = np.random.default_rng(self.seed)
        S = self._scores(probs, rng)
        s_true = S[np.arange(y.size), y]
        self.n_classes = probs.shape[1]
        if self.mondrian == "class":
            self.q = {c: conformal_quantile(s_true[y == c], self.alpha) for c in range(self.n_classes)}
        elif self.mondrian == "group":
            assert groups is not None
            self.q = {g: conformal_quantile(s_true[groups == g], self.alpha) for g in np.unique(groups)}
            self.q["__all__"] = conformal_quantile(s_true, self.alpha)
        else:
            self.q = {"__all__": conformal_quantile(s_true, self.alpha)}
        return self

    def predict_set(self, probs: np.ndarray, groups: Optional[np.ndarray] = None) -> np.ndarray:
        rng = np.random.default_rng(self.seed + 1)
        S = self._scores(probs, rng)
        if self.mondrian == "class":
            thr = np.array([self.q[c] for c in range(self.n_classes)])[None, :]
        elif self.mondrian == "group":
            thr = np.array([self.q.get(g, self.q["__all__"]) for g in groups])[:, None]
        else:
            thr = self.q["__all__"]
        sets = S <= thr
        empty = ~sets.any(1)
        sets[empty, np.argmax(probs[empty], 1)] = True   # never return an empty set
        return sets


def coverage(sets: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean(sets[np.arange(y.size), y]))


def class_coverage(sets: np.ndarray, y: np.ndarray) -> Dict[int, float]:
    return {int(c): coverage(sets[y == c], y[y == c]) for c in np.unique(y)}


def mean_set_size(sets: np.ndarray) -> float:
    return float(sets.sum(1).mean())
