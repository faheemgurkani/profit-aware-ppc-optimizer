"""Baseline policies (T-C3): ACOS-only rule, fixed click-threshold rule, no-op.

Inputs: the same decision table as the engine (only history columns are used).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.decision.rules import clip_bid


def _acos(t: pd.DataFrame) -> np.ndarray:
    s = t["sales_8"].to_numpy(float)
    return np.where(s > 0, t["spend_8"].to_numpy(float) / np.where(s > 0, s, 1), np.inf)


def _finish(
    t: pd.DataFrame, action: np.ndarray, new_bid: np.ndarray, policy: str, reason: np.ndarray
) -> pd.DataFrame:
    out = t.copy()
    out["action"] = action
    out["current_bid"] = t["bid"].to_numpy(float)
    out["new_bid"] = np.where(action == "NEGATE", np.nan, new_bid)
    out["reason_codes"] = [[r] for r in reason]
    out["policy"] = policy
    return out


def acos_rule_policy(table: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """ACOS > target → −step; ACOS < target with orders → +step; spend without sales → −step."""
    r = cfg["baselines"]["acos_rule"]
    bid = table["bid"].to_numpy(float)
    acos = _acos(table)
    spend = table["spend_8"].to_numpy(float)
    orders = table["orders_8"].to_numpy(float)
    up = (acos < r["target_acos"]) & (orders > 0)
    down = (acos > r["target_acos"]) & (spend > 0)
    action = np.select([down, up], ["LOWER", "RAISE"], "KEEP")
    new = np.where(down, bid * (1 - r["step"]), np.where(up, bid * (1 + r["step"]), bid))
    new = np.where(action == "KEEP", bid, clip_bid(new, bid, cfg))
    reason = np.select([down, up], ["ACOS_ABOVE_TARGET", "ACOS_BELOW_TARGET"], "WITHIN_TARGET")
    return _finish(table, action, new, "acos_only", reason)


def fixed_rule_policy(table: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """≥N clicks & 0 orders → NEGATE; ACOS < 20 % → +10 %; ACOS > 40 % → −10 %."""
    r = cfg["baselines"]["fixed_rule"]
    bid = table["bid"].to_numpy(float)
    acos = _acos(table)
    clicks = table["clicks_8"].to_numpy(float)
    orders = table["orders_8"].to_numpy(float)
    negate = (
        (clicks >= r["negate_after_clicks"])
        & (orders <= r["negate_if_orders"])
        & ~table["seller_protected"].to_numpy(bool)
    )
    up = acos < r["raise_if_acos_below"]
    down = (acos > r.get("lower_if_acos_above", 0.40)) & np.isfinite(acos)
    action = np.select([negate, up, down], ["NEGATE", "RAISE", "LOWER"], "KEEP")
    new = np.where(
        action == "RAISE",
        bid * (1 + r["step"]),
        np.where(action == "LOWER", bid * (1 - r["step"]), bid),
    )
    new = np.where(action == "KEEP", bid, clip_bid(new, bid, cfg))
    reason = np.select(
        [negate, up, down], ["NO_SALE_AFTER_N_CLICKS", "ACOS_LOW", "ACOS_HIGH"], "WITHIN_TARGET"
    )
    return _finish(table, action, new, "fixed_rule", reason)


def no_op_policy(table: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    n = len(table)
    return _finish(
        table, np.full(n, "KEEP"), table["bid"].to_numpy(float), "no_op", np.full(n, "NO_OP")
    )
