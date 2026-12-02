"""Leakage-safe rolling window aggregates over a dense (unit × week) panel (T-A6).

Convention: for target week index ``t`` a window of ``w`` weeks covers weeks [t−w, t−1].
Nothing at index ≥ t is ever read. Implemented with prefix sums: ``cs[:, t]`` = Σ weeks < t.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def dense_panel(
    weekly: pd.DataFrame, key: list[str], cols: list[str]
) -> tuple[pd.DataFrame, pd.DatetimeIndex, dict[str, np.ndarray]]:
    """Return (unit index frame, week index, {col: array[n_units, n_weeks]}) with zero fill."""
    weeks = pd.date_range(weekly["week"].min(), weekly["week"].max(), freq="7D")
    units = weekly[key].drop_duplicates().reset_index(drop=True)
    units["_u"] = np.arange(len(units))
    w = weekly.merge(units, on=key, how="left")
    wi = ((w["week"] - weeks[0]).dt.days // 7).to_numpy()
    ui = w["_u"].to_numpy()
    arrays = {}
    for c in cols:
        a = np.zeros((len(units), len(weeks)))
        np.add.at(a, (ui, wi), w[c].to_numpy(float))
        arrays[c] = a
    return units, weeks, arrays


def prefix(a: np.ndarray) -> np.ndarray:
    """Prefix sums with a leading zero column: out[:, t] = Σ_{s<t} a[:, s]."""
    return np.concatenate([np.zeros((a.shape[0], 1)), np.cumsum(a, axis=1)], axis=1)


def window_sum(cs: np.ndarray, t: np.ndarray, w: int, rows: np.ndarray) -> np.ndarray:
    """Σ over weeks [t−w, t−1] for each (row, t) pair, using prefix sums ``cs``.

    Indices are clamped at 0: a window starting before the data begins only sums what exists
    (and a negative ``t`` yields 0 — never a wrapped-around read of *future* columns).
    """
    t = np.maximum(t, 0)
    return cs[rows, t] - cs[rows, np.maximum(t - w, 0)]


def rolling_features(weekly: pd.DataFrame, windows: list[int], cols: list[str]) -> pd.DataFrame:
    """Convenience wrapper: features for every (unit, week) computed strictly from earlier weeks."""
    from ppc_optimizer.data.schema import TERM_KEY

    units, weeks, arr = dense_panel(weekly, TERM_KEY, cols)
    n_u, n_w = arr[cols[0]].shape
    rows = np.repeat(np.arange(n_u), n_w)
    t = np.tile(np.arange(n_w), n_u)
    out = units.iloc[rows][TERM_KEY].reset_index(drop=True)
    out["week"] = weeks[t]
    for c in cols:
        cs = prefix(arr[c])
        for w in windows:
            out[f"{c}_{w}"] = window_sum(cs, t, w, rows)
    return out
