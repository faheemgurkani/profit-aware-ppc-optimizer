"""Campaign budget allocation via scipy.optimize.linprog under total/min/max share constraints.

Task: T-C5 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def allocate_budget(campaigns: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return: Per-campaign recommended daily budget."""
    raise NotImplementedError("T-C5: allocate_budget")
