"""Forecast metrics (definitions: docs/03-experiments/evaluation-metrics.md §1)."""

from __future__ import annotations

import numpy as np

EPS = 1e-6


def weighted_mae(y: np.ndarray, p: np.ndarray, w: np.ndarray) -> float:
    return float(np.sum(w * np.abs(y - p)) / np.sum(w))


def weighted_rmse(y: np.ndarray, p: np.ndarray, w: np.ndarray) -> float:
    return float(np.sqrt(np.sum(w * (y - p) ** 2) / np.sum(w)))


def binomial_log_loss(orders: np.ndarray, clicks: np.ndarray, p: np.ndarray) -> float:
    """Mean per-click binomial log loss."""
    p = np.clip(p, EPS, 1 - EPS)
    ll = orders * np.log(p) + (clicks - orders) * np.log(1 - p)
    return float(-np.sum(ll) / np.sum(clicks))


def per_row_log_loss(orders: np.ndarray, clicks: np.ndarray, p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return -(orders * np.log(p) + (clicks - orders) * np.log(1 - p))


def brier_per_click(orders: np.ndarray, clicks: np.ndarray, p: np.ndarray) -> float:
    return float(np.sum(orders * (1 - p) ** 2 + (clicks - orders) * p**2) / np.sum(clicks))


def forecast_metrics(
    orders: np.ndarray, clicks: np.ndarray, p: np.ndarray, theta: np.ndarray | None = None
) -> dict:
    y = orders / clicks
    out = {
        "n_rows": int(len(clicks)),
        "clicks": int(np.sum(clicks)),
        "mae": weighted_mae(y, p, clicks),
        "rmse": weighted_rmse(y, p, clicks),
        "log_loss": binomial_log_loss(orders, clicks, p),
        "brier": brier_per_click(orders, clicks, p),
    }
    from ppc_optimizer.evaluation.calibration import expected_calibration_error

    out["ece"] = expected_calibration_error(y, p, clicks)
    if theta is not None:
        out["mae_vs_truth"] = weighted_mae(theta, p, clicks)
    return out
