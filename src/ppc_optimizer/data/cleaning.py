"""Deduplication, inconsistency flags, low-volume flags, weekly aggregation (T-A3)."""

from __future__ import annotations

import pandas as pd

from ppc_optimizer.data.schema import TERM_KEY

ADDITIVE = ["impressions", "clicks", "spend", "orders", "units", "sales"]


def clean_search_terms(df: pd.DataFrame, low_volume_clicks: int = 5) -> pd.DataFrame:
    """Return a cleaned frame; a cleaning log is stored in ``df.attrs['cleaning_log']``."""
    log: list[str] = []
    n0 = len(df)
    key = ["date", *TERM_KEY]
    extra = [c for c in df.columns if c not in key + ADDITIVE]
    agg = {c: "sum" for c in ADDITIVE if c in df}
    agg |= {c: "first" for c in extra}
    out = df.groupby(key, as_index=False, sort=True).agg(agg)
    if len(out) < n0:
        log.append(f"merged {n0 - len(out)} duplicate key rows by summation")
    out["flag_clicks_gt_impr"] = out["clicks"] > out["impressions"]
    out["flag_orders_gt_units"] = out["orders"] > out["units"]
    for f in ["flag_clicks_gt_impr", "flag_orders_gt_units"]:
        if out[f].any():
            log.append(f"{int(out[f].sum())} rows flagged {f}")
    total_clicks = out.groupby(TERM_KEY)["clicks"].transform("sum")
    out["is_low_volume"] = total_clicks < low_volume_clicks
    log.append(f"{int(out['is_low_volume'].mean() * 100)}% of rows belong to low-volume terms")
    out.attrs["cleaning_log"] = log
    return out


def to_weekly(daily: pd.DataFrame, provisional_days: int = 7) -> pd.DataFrame:
    """Aggregate SearchTermDaily to weeks ending Sunday. Marks weeks with incomplete attribution."""
    d = daily.copy()
    d["week"] = d["date"].dt.to_period("W-SUN").dt.end_time.dt.normalize()
    keys = [*TERM_KEY, "product_id", "week"]
    agg = {c: "sum" for c in ADDITIVE}
    weekly = d.groupby(keys, as_index=False, observed=True).agg(agg)
    weekly["days_active"] = d.groupby(keys, observed=True)["date"].nunique().to_numpy()
    cutoff = daily["date"].max() - pd.Timedelta(days=provisional_days - 1)
    weekly["is_provisional"] = weekly["week"] >= cutoff
    return weekly
