"""LightGBM (objective='cross_entropy', weight=clicks) and optional XGBoost forecasters.

Task: T-A9 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def fit_lightgbm(
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    w_train: np.ndarray,
    X_val: pd.DataFrame,
    y_val: np.ndarray,
    w_val: np.ndarray,
    cfg: dict,
) -> object:
    """Return: Fitted lightgbm.Booster with early stopping on validation log loss."""
    raise NotImplementedError("T-A9: fit_lightgbm")
