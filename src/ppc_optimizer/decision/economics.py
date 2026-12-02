"""Contribution per unit, break-even ACOS, EV per click (point + pessimistic/optimistic).

Task: T-C1 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def contribution_per_unit(
    price: np.ndarray, cogs: np.ndarray, referral_fee_share: float, fba_fee: np.ndarray
) -> np.ndarray:
    """Return: c = price - cogs - referral - fba."""
    raise NotImplementedError("T-C1: contribution_per_unit")


def ev_per_click(cvr: np.ndarray, contribution: np.ndarray, cpc: np.ndarray) -> np.ndarray:
    """Return: cvr * contribution - cpc."""
    raise NotImplementedError("T-C1: ev_per_click")
