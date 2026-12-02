"""Campaign budget allocation with a linear programme (T-C5). Design §5.

maximise Σ v_k x_k  s.t. Σ x_k = B, B·min_share ≤ x_k ≤ min(B·max_share, cap_k)
where v_k = pessimistic expected contribution per ad dollar and cap_k = 2 × trailing max daily
spend (no point allocating budget a campaign cannot spend).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linprog


def campaign_values(recs: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """Per campaign: pessimistic value per $ (from EV_lo × clicks / spend) and a spend cap."""
    g = (
        recs.assign(v=recs["ev_click_lo"] * recs["clicks_8"])
        .groupby("campaign_id")
        .agg(v=("v", "sum"), spend=("spend_8", "sum"))
    )
    g["value_per_dollar"] = np.where(
        g["spend"] > 0, g["v"] / g["spend"].where(g["spend"] > 0, 1), 0.0
    )
    peak = daily.groupby(["campaign_id", "date"])["spend"].sum().groupby("campaign_id").max()
    g["cap"] = 2.0 * peak.reindex(g.index).fillna(0.0)
    return g.reset_index()


def allocate_budget(campaigns: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return campaigns with ``recommended_budget`` and reason codes."""
    b = cfg["budget"]
    B = float(b["total_daily_budget"])
    k = len(campaigns)
    v = campaigns["value_per_dollar"].to_numpy(float)
    lo = np.full(k, B * b["min_campaign_share"])
    hi = np.maximum(np.minimum(B * b["max_campaign_share"], campaigns["cap"].to_numpy(float)), lo)
    if lo.sum() > B + 1e-9:
        raise ValueError("infeasible budget: min shares exceed the total budget")
    total = min(B, hi.sum())  # if every campaign is capped, leave the remainder unallocated
    res = linprog(
        -v,
        A_eq=np.ones((1, k)),
        b_eq=[total],
        bounds=list(zip(lo, hi, strict=True)),
        method="highs",
    )
    if not res.success:
        raise ValueError(f"budget LP failed: {res.message}")
    out = campaigns.copy()
    out["recommended_budget"] = np.round(res.x, 2)
    out["budget_reason"] = np.where(
        v < 0,
        "UNPROFITABLE_CAMPAIGN",
        np.where(res.x > lo + 1e-6, "BUDGET_SHIFT_TO_HIGHER_VALUE", "MIN_SHARE"),
    )
    out["unallocated"] = B - total
    return out
