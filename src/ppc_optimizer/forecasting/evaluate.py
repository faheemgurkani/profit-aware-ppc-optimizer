"""Rolling-origin CV driver and per-bucket forecast evaluation.

Task: T-A11 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/experiment-protocol.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def rolling_origin_splits(
    weeks: np.ndarray, n_folds: int, min_train_weeks: int, test_weeks: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Return: List of (train_weeks, valid_weeks) index arrays; the final holdout is excluded."""
    raise NotImplementedError("T-A11: rolling_origin_splits")


def evaluate_forecasts(
    df: pd.DataFrame, pred_cols: list[str], buckets: list[list[int]]
) -> pd.DataFrame:
    """Return: Metrics table: model × click bucket × metric."""
    raise NotImplementedError("T-A11: evaluate_forecasts")
