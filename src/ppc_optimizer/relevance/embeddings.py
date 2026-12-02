"""Sentence-Transformers bi-encoder relevance (all-MiniLM-L6-v2 by default).

Task: T-B3 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/relevance-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def embedding_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Return: Cosine similarity per pair."""
    raise NotImplementedError("T-B3: embedding_scores")
