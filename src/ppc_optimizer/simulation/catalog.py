"""Build the simulated product catalog and query pool from ESCI.

Task: T-A4 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/simulator-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def build_catalog(
    products: pd.DataFrame, examples: pd.DataFrame, cfg: dict, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return: (catalog with price/COGS/fees, query pool with ESCI class and latent CVR)."""
    raise NotImplementedError("T-A4: build_catalog")
