"""Optional cross-encoder re-scorer used as an upper-bound reference.

Task: T-B4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/relevance-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def cross_encoder_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Return: Relevance logit/probability per pair."""
    raise NotImplementedError("T-B4: cross_encoder_scores")
