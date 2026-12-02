"""Simulator unit economics (T-A4). Shares formulas with ppc_optimizer.decision.economics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.decision.economics import breakeven_acos, contribution_per_unit


def fba_fee(price: np.ndarray, cfg: dict) -> np.ndarray:
    """Per-unit fulfilment fee: min(base + per_dollar·price, max)."""
    f = cfg["fba_fee"]
    return np.minimum(f["base"] + f["per_dollar"] * np.asarray(price, float), f["max"])


def draw_economics(n: int, cfg: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Draw price, COGS and fees for ``n`` products, re-drawing any with non-positive contribution."""
    p = cfg["price_lognormal"]
    out = np.empty(n)
    cogs_share = np.empty(n)
    todo = np.arange(n)
    while todo.size:
        price = np.clip(rng.lognormal(p["mean_log"], p["sigma_log"], todo.size), p["min"], p["max"])
        share = rng.uniform(cfg["cogs_share"]["low"], cfg["cogs_share"]["high"], todo.size)
        c = contribution_per_unit(
            price, share * price, cfg["referral_fee_share"], fba_fee(price, cfg)
        )
        ok = c > 0.5
        out[todo[ok]] = price[ok]
        cogs_share[todo[ok]] = share[ok]
        todo = todo[~ok]
    price = np.round(out, 2)
    cogs = np.round(cogs_share * price, 2)
    fee = np.round(fba_fee(price, cfg), 2)
    referral = np.round(cfg["referral_fee_share"] * price, 2)
    contrib = contribution_per_unit(price, cogs, cfg["referral_fee_share"], fee)
    return pd.DataFrame(
        {
            "price": price,
            "cogs": cogs,
            "referral_fee": referral,
            "fba_fee": fee,
            "contribution": np.round(contrib, 2),
            "margin": contrib / price,
            "breakeven_acos": breakeven_acos(contrib, price),
        }
    )
