"""Policy metrics against simulator ground truth: true profit, ACOS/ROAS, violations, abstention, unsafe actions.

Task: T-C7 — see docs/04-plan/implementation-plan.md
Design: docs/03-experiments/evaluation-metrics.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def score_policy(
    outcomes: pd.DataFrame, recs: pd.DataFrame, truth: pd.DataFrame, cfg: dict
) -> dict[str, float]:
    """Return: Metric dict."""
    raise NotImplementedError("T-C7: score_policy")
