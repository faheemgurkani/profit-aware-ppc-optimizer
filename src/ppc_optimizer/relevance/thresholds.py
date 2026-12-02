"""Threshold selection on validation scores (macro-F1).

Task: T-B5 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/relevance-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def tune_threshold(scores: np.ndarray, labels: np.ndarray) -> float:
    """Return: Threshold maximising macro-F1."""
    raise NotImplementedError("T-B5: tune_threshold")
