"""Click-weighted MAE/RMSE, binomial log loss, Brier score.

Task: T-A11 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/evaluation-metrics.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def weighted_mae(y: np.ndarray, p: np.ndarray, w: np.ndarray) -> float:
    """Return: Click-weighted MAE."""
    raise NotImplementedError("T-A11: weighted_mae")


def binomial_log_loss(orders: np.ndarray, clicks: np.ndarray, p: np.ndarray) -> float:
    """Return: Mean per-click binomial log loss."""
    raise NotImplementedError("T-A11: binomial_log_loss")
