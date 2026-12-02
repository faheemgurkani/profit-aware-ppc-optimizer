"""Score calibration (Platt) and threshold selection for relevance scorers (T-B5).

Raw scorer outputs live on different scales (cosine, BM25, logits). Each scorer is mapped to
P(relevant) with a 1-D logistic regression fitted on ESCI-val, so thresholds and the decision
engine's ``max_relevance`` have one meaning across scorers.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score


class PlattCalibrator:
    def __init__(self) -> None:
        self.lr = LogisticRegression(C=1e4, max_iter=1000)

    def fit(self, scores: np.ndarray, labels: np.ndarray) -> PlattCalibrator:
        self.lr.fit(np.asarray(scores, float).reshape(-1, 1), labels)
        return self

    def transform(self, scores: np.ndarray) -> np.ndarray:
        return self.lr.predict_proba(np.asarray(scores, float).reshape(-1, 1))[:, 1]


def tune_threshold(scores: np.ndarray, labels: np.ndarray) -> float:
    """Threshold on (calibrated) scores maximising macro-F1."""
    grid = np.unique(np.quantile(scores, np.linspace(0.01, 0.99, 197)))
    f1 = [f1_score(labels, scores >= t, average="macro") for t in grid]
    return float(grid[int(np.argmax(f1))])
