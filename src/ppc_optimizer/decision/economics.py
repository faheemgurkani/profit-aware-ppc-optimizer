"""Unit economics and expected value per click (T-C1).

Formulas are canonical in docs/01-research/domain-primer.md §3–4.
"""

from __future__ import annotations

import numpy as np


def contribution_per_unit(
    price: np.ndarray, cogs: np.ndarray, referral_fee_share: float, fba_fee: np.ndarray
) -> np.ndarray:
    """c = price − cogs − referral_fee_share·price − fba_fee."""
    price = np.asarray(price, dtype=float)
    return price - np.asarray(cogs, float) - referral_fee_share * price - np.asarray(fba_fee, float)


def breakeven_acos(contribution: np.ndarray, price: np.ndarray) -> np.ndarray:
    """ACOS at which ad spend consumes all contribution = contribution margin."""
    return np.asarray(contribution, float) / np.asarray(price, float)


def ev_per_click(cvr: np.ndarray, contribution: np.ndarray, cpc: np.ndarray) -> np.ndarray:
    """Expected contribution per click = cvr · c − cpc."""
    return np.asarray(cvr, float) * np.asarray(contribution, float) - np.asarray(cpc, float)


def breakeven_cvr(cpc: np.ndarray, contribution: np.ndarray) -> np.ndarray:
    """CVR at which EV/click = 0."""
    c = np.asarray(contribution, float)
    return np.where(c > 0, np.asarray(cpc, float) / np.where(c > 0, c, 1.0), np.inf)


def target_bid(cvr: np.ndarray, contribution: np.ndarray, target_profit_share: float) -> np.ndarray:
    """Bid that keeps ``target_profit_share`` of expected contribution as profit."""
    return np.asarray(cvr, float) * np.asarray(contribution, float) * (1.0 - target_profit_share)
