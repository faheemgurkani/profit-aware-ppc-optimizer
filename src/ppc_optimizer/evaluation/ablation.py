"""Run the full engine vs ablations vs baselines over replications.

Task: T-C8 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/experiment-protocol.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def run_ablations(cfg: dict) -> pd.DataFrame:
    """Return: Policy × replication × metric table."""
    raise NotImplementedError("T-C8: run_ablations")
