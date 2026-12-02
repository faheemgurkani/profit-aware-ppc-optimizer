"""Predictive intervals: Beta posterior credible intervals and split-conformal intervals.

Task: T-A10 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def beta_interval(a: np.ndarray, b: np.ndarray, level: float) -> tuple[np.ndarray, np.ndarray]:
    """Return: (lower, upper)."""
    raise NotImplementedError("T-A10: beta_interval")


def conformal_interval(
    pred: np.ndarray, calib_pred: np.ndarray, calib_y: np.ndarray, calib_w: np.ndarray, alpha: float
) -> tuple[np.ndarray, np.ndarray]:
    """Return: (lower, upper) clipped to [0, 1]."""
    raise NotImplementedError("T-A10: conformal_interval")
