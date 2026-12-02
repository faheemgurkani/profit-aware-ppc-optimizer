"""Map Amazon Sponsored Products Search Term report exports (CSV/XLSX) to the canonical schema.

Task: T-A3 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/data-schema.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def read_search_term_report(path: Path) -> pd.DataFrame:
    """Return: Canonical SearchTermDaily frame; column names normalised, currency/percent strings parsed."""
    raise NotImplementedError("T-A3: read_search_term_report")
