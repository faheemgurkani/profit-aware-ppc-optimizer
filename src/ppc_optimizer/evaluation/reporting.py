"""Write metric tables (markdown/CSV) and figures to reports/.

Task: T-X3 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/experiment-protocol.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def write_table(df: pd.DataFrame, name: str) -> Path:
    """Return: Path of the written markdown table."""
    raise NotImplementedError("T-X3: write_table")
