"""Classical (no-deep-learning) endotype classifier + conformal wrapper.

Multinomial logistic regression on per-sample summary features.  Serves as
(i) a strong, interpretable baseline the deep model must beat and
(ii) the fallback that runs on the reader without an accelerator.

By default the penalty is L1 with its strength chosen by 5-fold cross-validated log-loss on the training
data. In repeated cross-validation on 1000 synthetic patients this beat the fixed L2 C = 1 used before
(balanced accuracy 0.884 -> 0.897 with all features, 0.890 -> 0.907 with ferritin and TNF only).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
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


def l1_logistic_cv(seed: int = 0):
    kw = dict(Cs=np.logspace(-2, 2, 9), cv=5, max_iter=5000, scoring="neg_log_loss", solver="saga", random_state=seed)
    try:
        return LogisticRegressionCV(l1_ratios=(1.0,), use_legacy_attributes=False, **kw)
    except TypeError:                     # scikit-learn < 1.8
        return LogisticRegressionCV(penalty="l1", **kw)


class ClassicalEndotyper:
    def __init__(self, alpha: float = 0.1, C: float | None = None):
        """C=None: L1 penalty with C chosen by cross-validation. A number: fixed L2 penalty with that C."""
        lr = l1_logistic_cv() if C is None else LogisticRegression(C=C, max_iter=2000)
        self.model = make_pipeline(StandardScaler(), lr)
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
