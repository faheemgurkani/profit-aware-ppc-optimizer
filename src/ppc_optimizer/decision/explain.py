"""Reason-code catalogue and plain-English templates; SHAP top-feature attachment (T-C11).

Task: T-C4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def render_reasons(codes: list[str], evidence: dict) -> str:
    """Return: Human-readable explanation string."""
    raise NotImplementedError("T-C4: render_reasons")
