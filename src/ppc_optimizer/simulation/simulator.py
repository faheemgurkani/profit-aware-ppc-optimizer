"""Run the simulator over a horizon and export Search Term report + ground truth.

Task: T-A4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/simulator-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def run(cfg: dict, policy: object | None = None) -> dict[str, pd.DataFrame]:
    """Return: {'report': SearchTermDaily, 'ground_truth': latent CVR/EV per term-week, 'bids': bid history}."""
    raise NotImplementedError("T-A4: run")
