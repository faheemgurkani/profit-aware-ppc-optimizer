"""Rolling historical mean and Beta-Binomial empirical-Bayes shrinkage baselines.

Task: T-A7 — see docs/04-plan/implementation-plan.md
Design: docs/02-design/forecasting-design.md

Status: STUB (bootstrap). Implement in the task above; keep signatures stable or
update the design doc in the same PR.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401

import numpy as np  # noqa: F401
import pandas as pd  # noqa: F401


def fit_beta_prior(orders: np.ndarray, clicks: np.ndarray) -> tuple[float, float]:
    """Return: Method-of-moments / marginal-likelihood estimate of (alpha, beta)."""
    raise NotImplementedError("T-A7: fit_beta_prior")


def eb_posterior(
    orders: np.ndarray, clicks: np.ndarray, alpha: float, beta: float
) -> tuple[np.ndarray, np.ndarray]:
    """Return: Posterior Beta parameters (alpha + orders, beta + clicks - orders)."""
    raise NotImplementedError("T-A7: eb_posterior")
