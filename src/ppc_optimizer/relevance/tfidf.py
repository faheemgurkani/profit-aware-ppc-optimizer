"""TF-IDF cosine and BM25 query-to-product relevance scorers.

Task: T-B2 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/relevance-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def tfidf_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Return: Cosine similarity per pair."""
    raise NotImplementedError("T-B2: tfidf_scores")


def bm25_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Return: BM25 score per pair (min-max normalised per query)."""
    raise NotImplementedError("T-B2: bm25_scores")
