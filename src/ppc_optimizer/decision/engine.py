"""Combine forecasts, intervals, relevance and economics into constrained, explained recommendations.

Task: T-C4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def recommend(table: pd.DataFrame, cfg: dict, ablation: str = "full") -> pd.DataFrame:
    """Return: Recommendation frame (canonical Recommendation schema) with action, new_bid, reasons, evidence."""
    raise NotImplementedError("T-C4: recommend")
