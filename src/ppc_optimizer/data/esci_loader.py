"""Load the Amazon ESCI Shopping Queries Dataset (examples + products) from data/external/esci.

Task: T-A1 — see docs/04-plan/implementation-plan.md
Design: docs/01-research/datasets.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def load_examples(esci_dir: Path, version: str = "small", locale: str = "us") -> pd.DataFrame:
    """Return: Query-product pairs with columns query_id, query, product_id, esci_label, split."""
    raise NotImplementedError("T-A1: load_examples")


def load_products(esci_dir: Path, locale: str = "us") -> pd.DataFrame:
    """Return: Product catalog: product_id, product_title, product_description, product_bullet_point, product_brand, product_color."""
    raise NotImplementedError("T-A1: load_products")
