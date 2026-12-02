"""Action taxonomy and evidence gates (RAISE, LOWER, KEEP, NEGATE, HARVEST, COLLECT_MORE_DATA, REVIEW).

Task: T-C2 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def decide_action(row: pd.Series, cfg: dict) -> tuple[str, float, list[str]]:
    """Return: (action, new_bid, reason_codes)."""
    raise NotImplementedError("T-C2: decide_action")
