"""Click-weighted regularised logistic regression on aggregated binomial targets.

Task: T-A8 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def fit_logistic(X: pd.DataFrame, y: np.ndarray, clicks: np.ndarray, cfg: dict) -> object:
    """Return: Fitted sklearn pipeline."""
    raise NotImplementedError("T-A8: fit_logistic")
