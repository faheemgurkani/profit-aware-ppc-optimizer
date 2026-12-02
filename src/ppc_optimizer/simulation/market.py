"""Stochastic auction/traffic model: impressions, clicks, CPC, orders with attribution lag.

Task: T-A4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/simulator-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def simulate_day(
    state: pd.DataFrame, bids: pd.Series, day: pd.Timestamp, cfg: dict, rng: np.random.Generator
) -> pd.DataFrame:
    """Return: One day of search-term-level rows."""
    raise NotImplementedError("T-A4: simulate_day")
