"""Calibration diagnostics: click-weighted ECE and reliability-diagram data."""

from __future__ import annotations

import numpy as np
import pandas as pd


def reliability_table(
    y: np.ndarray, p: np.ndarray, w: np.ndarray, n_bins: int = 10, strategy: str = "quantile"
) -> pd.DataFrame:
    """Per-bin weighted mean prediction vs weighted mean outcome."""
    p = np.asarray(p, float)
    if strategy == "quantile":
        edges = np.unique(np.quantile(p, np.linspace(0, 1, n_bins + 1)))
    else:
        edges = np.linspace(0, max(p.max(), 1e-6), n_bins + 1)
    b = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
    df = pd.DataFrame({"b": b, "y": y * w, "p": p * w, "w": w})
    g = df.groupby("b").sum()
    return pd.DataFrame(
        {"pred": g["p"] / g["w"], "obs": g["y"] / g["w"], "weight": g["w"]}
    ).reset_index(drop=True)


def expected_calibration_error(
    y: np.ndarray, p: np.ndarray, w: np.ndarray, n_bins: int = 10
) -> float:
    t = reliability_table(y, p, w, n_bins)
    return float(np.sum(t["weight"] * np.abs(t["obs"] - t["pred"])) / t["weight"].sum())
