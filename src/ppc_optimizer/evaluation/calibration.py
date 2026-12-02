"""Expected calibration error and reliability-diagram data.

Task: T-A11 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/evaluation-metrics.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def expected_calibration_error(
    y: np.ndarray, p: np.ndarray, w: np.ndarray, n_bins: int = 10
) -> float:
    """Return: Weighted ECE."""
    raise NotImplementedError("T-A11: expected_calibration_error")
