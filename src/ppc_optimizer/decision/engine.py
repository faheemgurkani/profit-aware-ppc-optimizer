"""Decision engine (T-C4): forecasts + intervals + relevance + economics → explained actions.

``build_decision_table`` turns the *future* rows of the ModelTable (features as of the latest
complete week) into the engine input; ``recommend`` applies the rule layer and explanations.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.data.schema import TERM_KEY
from ppc_optimizer.decision.explain import add_explanations
from ppc_optimizer.decision.rules import decide_actions


def build_decision_table(
    future_rows: pd.DataFrame, forecasts: pd.DataFrame, units: pd.DataFrame, products: pd.DataFrame
) -> pd.DataFrame:
    """Join features (as-of), forecasts (p_hat/p_lo/p_hi) and current unit state (bid, flags)."""
    t = future_rows.merge(
        forecasts[["unit_key", "p_hat", "p_lo", "p_hi"]], on="unit_key", how="left"
    )
    u = units.copy()
    if "unit_key" not in u:
        u["unit_key"] = u[TERM_KEY].astype(str).agg("|".join, axis=1)
    if "exact_active" not in u:
        ex = u[(u["match_type"] == "exact") & u["active"] & ~u["negated"]]
        active_pairs = set(zip(ex["product_id"], ex["search_term"], strict=True))
        u["exact_active"] = [
            (p, s) in active_pairs for p, s in zip(u["product_id"], u["search_term"], strict=True)
        ]
    keep = ["unit_key", "bid", "seller_protected", "exact_active", "negated", "active"]
    keep += [c for c in ("unit_id",) if c in u]
    t = t.merge(u[keep], on="unit_key", how="inner")
    t = t[t["active"] & ~t["negated"]]
    if "price" not in t:
        t = t.merge(products[["product_id", "price", "contribution"]], on="product_id", how="left")
    cpc = t["cpc_8"].to_numpy(float)
    t["cpc_est"] = np.where(
        np.isfinite(cpc) & (t["clicks_8"] > 0), cpc, 0.8 * t["bid"].to_numpy(float)
    )
    return t.reset_index(drop=True)


def recommend(
    table: pd.DataFrame, cfg: dict, ablation: str = "full", explain: bool = True
) -> pd.DataFrame:
    """Recommendation frame with action, bounded new_bid, EV range, reason codes and explanation."""
    recs = decide_actions(table, cfg, ablation)
    if explain:
        recs = add_explanations(recs, cfg["evidence"]["min_clicks_bid_change"])
    return recs
