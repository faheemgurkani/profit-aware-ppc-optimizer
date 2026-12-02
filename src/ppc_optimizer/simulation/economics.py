"""Unit economics used by the simulator (shares formulas with decision.economics).

Task: T-A4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/simulator-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def fba_fee(price: np.ndarray, cfg: dict) -> np.ndarray:
    """Return: Per-unit fulfilment fee."""
    raise NotImplementedError("T-A4: fba_fee")
