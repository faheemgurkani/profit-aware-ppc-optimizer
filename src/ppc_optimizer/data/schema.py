"""Canonical pandera schemas: SearchTermDaily, SearchTermWeekly, Product, Recommendation.

Task: T-A3 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/data-schema.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def validate_search_term_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Return: Validated frame (raises pandera.errors.SchemaError on contract violations)."""
    raise NotImplementedError("T-A3: validate_search_term_daily")
