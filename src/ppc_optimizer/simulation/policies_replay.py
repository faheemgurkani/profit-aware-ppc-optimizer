"""Closed-loop replay: apply a recommendation policy weekly inside the simulator (common random numbers).

Task: T-C6 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def replay(policy: object, cfg: dict, horizon_weeks: int, seed: int) -> pd.DataFrame:
    """Return: Per-week outcomes (true profit, spend, sales, actions) for the policy."""
    raise NotImplementedError("T-C6: replay")
