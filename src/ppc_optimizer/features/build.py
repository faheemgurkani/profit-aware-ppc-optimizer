"""Assemble the modelling table (features + next-week target) from the canonical daily report.

Task: T-A6 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def build_model_table(
    daily: pd.DataFrame, products: pd.DataFrame, relevance: pd.DataFrame | None, cfg: dict
) -> pd.DataFrame:
    """Return: One row per (term, week t) with features up to t-1 and target cvr_next for week t."""
    raise NotImplementedError("T-A6: build_model_table")
