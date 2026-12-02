"""Precision/recall/macro-F1/PR-AUC for relevance scorers, plus inter-annotator agreement.

Task: T-B5 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/evaluation-metrics.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def evaluate_relevance(
    scores: dict[str, np.ndarray], labels: np.ndarray, thresholds: dict[str, float]
) -> pd.DataFrame:
    """Return: Metrics table per scorer."""
    raise NotImplementedError("T-B5: evaluate_relevance")


def fleiss_kappa(ratings: np.ndarray) -> float:
    """Return: Fleiss' kappa for an (items × categories) count matrix."""
    raise NotImplementedError("T-B5: fleiss_kappa")
