"""Predictive intervals (T-A10). Design: docs/02-design/forecasting-design.md §4.

* ``beta_interval`` — credible interval for the *latent* CVR θ from the EB posterior.
* ``conformal_interval`` — Mondrian split-conformal interval for the *observed* next-week CVR,
  with scores normalised by binomial noise; reported as a predictive-coverage diagnostic.
* ``hybrid_interval`` — the engine default: posterior half-widths re-centred on the selected
  model's point estimate (conservative: never narrower than the posterior).
"""

from __future__ import annotations

import numpy as np
from scipy import stats


def beta_interval(a: np.ndarray, b: np.ndarray, level: float) -> tuple[np.ndarray, np.ndarray]:
    alpha = 1.0 - level
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return stats.beta.ppf(alpha / 2, a, b), stats.beta.ppf(1 - alpha / 2, a, b)


def hybrid_interval(
    point: np.ndarray, a: np.ndarray, b: np.ndarray, level: float
) -> tuple[np.ndarray, np.ndarray]:
    lo_b, hi_b = beta_interval(a, b, level)
    mean_b = np.asarray(a, float) / (np.asarray(a, float) + np.asarray(b, float))
    point = np.asarray(point, float)
    lo = np.clip(point - (mean_b - lo_b), 0.0, 1.0)
    hi = np.clip(point + (hi_b - mean_b), 0.0, 1.0)
    return lo, hi


def _weighted_quantile(x: np.ndarray, w: np.ndarray, q: float) -> float:
    o = np.argsort(x)
    cw = np.cumsum(w[o])
    return float(x[o][np.searchsorted(cw, q * cw[-1])])


def conformal_quantiles(
    calib_pred: np.ndarray,
    calib_y: np.ndarray,
    calib_w: np.ndarray,
    calib_group: np.ndarray,
    alpha: float,
) -> dict:
    """Per-group (Mondrian) quantile of normalised scores |y − p| / sqrt(p(1−p)/K)."""
    p = np.clip(calib_pred, 1e-4, 1 - 1e-4)
    s = np.abs(calib_y - p) / np.sqrt(p * (1 - p) / np.maximum(calib_w, 1))
    out = {"__all__": _weighted_quantile(s, np.ones_like(s), 1 - alpha)}
    for g in np.unique(calib_group):
        m = calib_group == g
        if m.sum() >= 30:
            n = m.sum()
            out[g] = _weighted_quantile(s[m], np.ones(n), min(1.0, (1 - alpha) * (n + 1) / n))
    return out


def conformal_interval(
    pred: np.ndarray, clicks: np.ndarray, group: np.ndarray, qs: dict
) -> tuple[np.ndarray, np.ndarray]:
    """Interval for observed CVR given ``clicks`` next-week clicks (clipped to [0, 1])."""
    p = np.clip(np.asarray(pred, float), 1e-4, 1 - 1e-4)
    q = np.array([qs.get(g, qs["__all__"]) for g in group])
    half = q * np.sqrt(p * (1 - p) / np.maximum(clicks, 1))
    return np.clip(p - half, 0, 1), np.clip(p + half, 0, 1)
