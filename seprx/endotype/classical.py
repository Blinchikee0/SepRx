"""Classical (no-deep-learning) endotype classifier + conformal wrapper.

Multinomial logistic regression on per-sample summary features.  Serves as
(i) a strong, interpretable baseline the deep model must beat and
(ii) the fallback that runs on the reader without an accelerator.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..conformal.classification import SplitConformalClassifier
from .synth import ENDOTYPES


@dataclass
class EndotypeReport:
    probs: np.ndarray
    conformal_set: List[str]
    discordant: bool
    message: str


class ClassicalEndotyper:
    def __init__(self, alpha: float = 0.1, C: float = 1.0):
        self.model = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=2000))
        # class-conditional LAC (Sadinle, Lei & Wasserman 2019): smallest sets with per-class coverage
        self.cp = SplitConformalClassifier(alpha=alpha, score="lac", mondrian="class")

    def fit(self, X_train, y_train, X_cal, y_cal):
        self.model.fit(np.nan_to_num(X_train), y_train)
        self.cp.fit(self.predict_proba(X_cal), y_cal)
        return self

    def predict_proba(self, X) -> np.ndarray:
        return self.model.predict_proba(np.nan_to_num(X))

    def report(self, x: np.ndarray) -> EndotypeReport:
        p = self.predict_proba(np.atleast_2d(x))
        s = self.cp.predict_set(p)[0]
        return make_report(p[0], s)


def make_report(p: np.ndarray, s: np.ndarray) -> EndotypeReport:
    names = [ENDOTYPES[i] for i in np.flatnonzero(s)]
    discordant = bool(s[0] and s[1])
    if discordant:
        msg = "DISCORDANT: set contains MALS and IMMUNOPARALYSIS - not usable for drug choice; repeat / reference lab"
    elif len(names) == 1:
        msg = f"single endotype at the calibrated confidence level: {names[0]}"
    else:
        msg = "ambiguous between " + " / ".join(names) + " (no opposite-mechanism conflict)"
    return EndotypeReport(p, names, discordant, msg)
