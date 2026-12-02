"""Baseline policies: ACOS-only rule and fixed click-threshold rule.

Task: T-C3 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/decision-engine-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def acos_rule_policy(table: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return: Recommendations frame."""
    raise NotImplementedError("T-C3: acos_rule_policy")


def fixed_rule_policy(table: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return: Recommendations frame."""
    raise NotImplementedError("T-C3: fixed_rule_policy")
