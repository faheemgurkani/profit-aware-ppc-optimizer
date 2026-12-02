"""Stochastic auction / traffic model for one simulated day (T-A4).

Equations: docs/02-design/simulator-design.md §3. Everything is vectorised over *units*
(one unit = one targeting row: auto target or exact keyword for a search term).
"""

from __future__ import annotations

import numpy as np


def impression_share(bid: np.ndarray, midpoint: np.ndarray, steepness: float) -> np.ndarray:
    """Saturating logistic share of auctions won as a function of the bid."""
    return 1.0 / (1.0 + np.exp(-steepness * (bid - midpoint)))


def neg_binomial(mean: np.ndarray, shape: float, rng: np.random.Generator) -> np.ndarray:
    """Negative-binomial draw parameterised by mean and shape r (variance = m + m²/r)."""
    mean = np.maximum(mean, 1e-12)
    return rng.negative_binomial(shape, shape / (shape + mean))


def simulate_day(
    *,
    demand: np.ndarray,
    bid: np.ndarray,
    midpoint: np.ndarray,
    ctr: np.ndarray,
    theta: np.ndarray,
    price: np.ndarray,
    campaign_idx: np.ndarray,
    budget: np.ndarray,
    cfg: dict,
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Simulate impressions → clicks → spend (budget-capped) → orders/units/sales for each unit."""
    t = cfg["traffic"]
    share = impression_share(bid, midpoint, t["bid_response"]["steepness"])
    impressions = neg_binomial(demand * share, t["impressions_dispersion"], rng)
    clicks = rng.binomial(impressions, ctr)
    disc = rng.uniform(t["cpc_discount"]["low"], t["cpc_discount"]["high"], bid.size)
    spend = bid * disc * clicks

    # campaign daily budget: thin clicks proportionally when the campaign would overspend
    camp_spend = np.bincount(campaign_idx, weights=spend, minlength=budget.size)
    frac = np.minimum(1.0, budget / np.maximum(camp_spend, 1e-9))
    f = frac[campaign_idx]
    limited = f < 1.0
    if limited.any():
        clicks = np.where(limited, rng.binomial(clicks, f), clicks)
        impressions = np.where(limited, rng.binomial(impressions, f), impressions)
        spend = bid * disc * clicks

    orders = rng.binomial(clicks, theta)
    units = orders + rng.poisson(t["units_extra_poisson"] * orders)
    sales = units * price
    return {
        "impressions": impressions,
        "clicks": clicks,
        "spend": np.round(spend, 2),
        "orders": orders,
        "units": units,
        "sales": np.round(sales, 2),
        "budget_limited": limited,
    }
