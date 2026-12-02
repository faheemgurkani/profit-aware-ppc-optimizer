"""Campaign budget allocation with a linear programme (T-C5). Design §5.

maximise Σ v_k x_k  s.t. Σ x_k = B,
          max(B·min_share, cur_k·(1−Δ)) ≤ x_k ≤ min(B·max_share, cur_k·(1+Δ), cap_k)
where v_k = pessimistic expected contribution per ad dollar, cur_k = current budget,
Δ = max_change and cap_k = 2 × trailing max daily spend (budget that cannot be spent is
left unallocated instead of being forced onto a campaign).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linprog


def campaign_values(
    recs: pd.DataFrame, daily: pd.DataFrame, current: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Per campaign: pessimistic value per $ (EV_lo × clicks / spend), spend cap, current budget."""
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
    g = g.reset_index()
    if current is not None:
        g = g.merge(current[["campaign_id", "daily_budget"]], on="campaign_id", how="left")
    return g


def allocate_budget(campaigns: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return campaigns with ``recommended_budget`` and reason codes."""
    b = cfg["budget"]
    k = len(campaigns)
    cur = campaigns["daily_budget"].to_numpy(float) if "daily_budget" in campaigns else None
    B = float(cur.sum()) if b["total_daily_budget"] == "current" else float(b["total_daily_budget"])
    v = campaigns["value_per_dollar"].to_numpy(float)
    lo = np.full(k, B * b["min_campaign_share"])
    hi = np.minimum(np.full(k, B * b["max_campaign_share"]), campaigns["cap"].to_numpy(float))
    if cur is not None:
        d = b.get("max_change", 1.0)
        lo = np.maximum(lo, cur * (1 - d))
        hi = np.minimum(hi, cur * (1 + d))
    hi = np.maximum(hi, lo)
    if lo.sum() > B + 1e-9:
        raise ValueError("infeasible budget: lower bounds exceed the total budget")
    total = min(B, hi.sum())  # remainder stays unallocated if every campaign is capped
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
    reason = np.where(res.x > lo + 1e-6, "BUDGET_SHIFT_TO_HIGHER_VALUE", "AT_LOWER_BOUND")
    out["budget_reason"] = np.where(v < 0, "NEGATIVE_PESSIMISTIC_VALUE", reason)
    out["unallocated"] = B - total
    return out
