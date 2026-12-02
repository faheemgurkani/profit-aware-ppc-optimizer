"""T-C1: worked example from docs/01-research/domain-primer.md §3."""

import numpy as np

from ppc_optimizer.decision.economics import (
    breakeven_acos,
    breakeven_cvr,
    contribution_per_unit,
    ev_per_click,
    target_bid,
)


def test_worked_example_product_a_and_b():
    c = contribution_per_unit(
        np.array([25.0, 25.0]), np.array([8.0, 14.0]), 0.15, np.array([5.0, 5.0])
    )
    np.testing.assert_allclose(c, [8.25, 2.25])
    np.testing.assert_allclose(breakeven_acos(c, 25.0), [0.33, 0.09])


def test_ev_and_breakeven_cvr_are_consistent():
    c, cpc = 8.25, 0.95
    p_star = breakeven_cvr(cpc, c)
    assert abs(ev_per_click(p_star, c, cpc)) < 1e-12
    assert ev_per_click(0.2, c, cpc) > 0 > ev_per_click(0.05, c, cpc)


def test_target_bid_keeps_profit_share():
    b = target_bid(0.1, 8.25, 0.3)
    assert np.isclose(b, 0.1 * 8.25 * 0.7)
