"""Baseline forecasters M0–M2 (T-A7): global mean, rolling mean, Beta–Binomial empirical Bayes.

All models share the interface ``fit(train) -> self`` / ``predict(df) -> np.ndarray`` on the
ModelTable; baselines are "as-of" estimators and need no fitting beyond the table columns.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_PRIOR = (1.0, 20.0)


def fit_beta_prior(
    orders: np.ndarray,
    clicks: np.ndarray,
    min_strength: float = 2.0,
    max_strength: float = 300.0,
    fallback: tuple[float, float] | None = None,
    min_units: int = 8,
) -> tuple[float, float]:
    """Method-of-moments Beta(α, β) prior for binomial rates, corrected for binomial noise.

    Between-unit variance = click-weighted variance of raw rates − expected sampling variance.
    With fewer than ``min_units`` units, or a non-positive between-unit variance estimate (common
    for small groups), the ``fallback`` prior is returned instead of an over-confident one.
    """
    orders = np.asarray(orders, float)
    clicks = np.asarray(clicks, float)
    m = clicks > 0
    if m.sum() < min_units or clicks[m].sum() < 20:
        return fallback or DEFAULT_PRIOR
    o, k = orders[m], clicks[m]
    mean = float(np.clip(o.sum() / k.sum(), 1e-4, 0.9))
    r = o / k
    v_w = float(np.sum(k * (r - mean) ** 2) / k.sum())
    sampling = mean * (1 - mean) * m.sum() / k.sum()
    between = v_w - sampling
    if between <= 0:
        return fallback or (mean * max_strength, (1 - mean) * max_strength)
    s = mean * (1 - mean) / between - 1.0
    s = float(np.clip(s, min_strength, max_strength))
    return mean * s, (1 - mean) * s


def eb_posterior(
    orders: np.ndarray, clicks: np.ndarray, alpha: float | np.ndarray, beta: float | np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Posterior Beta parameters (α + O, β + K − O)."""
    orders = np.asarray(orders, float)
    clicks = np.asarray(clicks, float)
    return np.asarray(alpha) + orders, np.asarray(beta) + clicks - orders


class GlobalMean:
    """M0: as-of global click-weighted CVR of the last 8 weeks."""

    name = "M0_global"

    def fit(self, train: pd.DataFrame) -> GlobalMean:
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return df["global_cvr_8"].fillna(0.05).to_numpy(float)


class RollingMean:
    """M1: Σorders/Σclicks over the last ``window`` weeks; fallback product → global mean."""

    name = "M1_rolling"

    def __init__(self, window_weeks: int = 4):
        self.w = window_weeks

    def fit(self, train: pd.DataFrame) -> RollingMean:
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        p = df[f"cvr_{self.w}"].to_numpy(float)
        fb = df["prod_cvr_8"].where(df["prod_cvr_8"] > 0, df["global_cvr_8"]).to_numpy(float)
        return np.where(np.isnan(p), fb, p)


class BetaBinomialEB:
    """M2: posterior mean with a per-product Beta prior fitted as-of (columns eb_alpha/eb_beta)."""

    name = "M2_eb"

    def fit(self, train: pd.DataFrame) -> BetaBinomialEB:
        return self

    def posterior(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        return eb_posterior(df["orders_8"], df["clicks_8"], df["eb_alpha"], df["eb_beta"])

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        a, b = self.posterior(df)
        return a / (a + b)
