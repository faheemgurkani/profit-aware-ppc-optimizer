"""Leakage-safe rolling/lagged window aggregates over weekly panels.

Task: T-A6 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def rolling_features(weekly: pd.DataFrame, windows: list[int], cols: list[str]) -> pd.DataFrame:
    """Return: Features computed strictly from weeks < t for each target week t."""
    raise NotImplementedError("T-A6: rolling_features")
