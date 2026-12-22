"""Decision-engine safety properties (T-C2/T-C4)."""

import numpy as np
import pandas as pd

from ppc_optimizer.decision.rules import V2, count_constraint_violations, decide_actions


def random_table(n: int, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    p = rng.beta(1, 15, n)
    width = rng.uniform(0, 0.2, n)
    clicks = rng.integers(0, 200, n)
    return pd.DataFrame(
        {
            "bid": rng.uniform(0.2, 4.0, n).round(2),
            "clicks_8": clicks,
            "orders_8": rng.binomial(clicks, p),
            "spend_8": clicks * 0.8,
            "sales_8": rng.uniform(0, 500, n),
            "cpc_est": rng.uniform(0.1, 3, n),
            "p_hat": p,
            "p_lo": np.clip(p - width / 2, 0, 1),
            "p_hi": np.clip(p + width / 2, 0, 1),
            "contribution": rng.uniform(1, 30, n),
            "price": rng.uniform(10, 100, n),
            "relevance_score": rng.uniform(0, 1, n),
            "match_type": rng.choice(["auto", "exact"], n),
            "exact_active": rng.random(n) < 0.3,
            "seller_protected": rng.random(n) < 0.1,
        }
    )


def test_bids_respect_limits_and_step_sizes(dcfg):
    for abl in ["full", "no_margin", "no_relevance", "no_uncertainty", "full_asym", *V2]:
        recs = decide_actions(random_table(10_000), dcfg, abl)
        assert count_constraint_violations(recs, dcfg) == 0
        assert (
            recs.loc[recs["action"] == "RAISE", "new_bid"]
            .ge(recs.loc[recs["action"] == "RAISE", "current_bid"])
            .all()
        )
        assert (
            recs.loc[recs["action"] == "LOWER", "new_bid"]
            .lt(recs.loc[recs["action"] == "LOWER", "current_bid"])
            .all()
        )


def test_low_evidence_terms_abstain(dcfg):
    t = random_table(5000)
    recs = decide_actions(t, dcfg)
    low = t["clicks_8"] < dcfg["evidence"]["min_clicks_bid_change"]
    assert (recs.loc[low, "action"] == "COLLECT_MORE_DATA").all()
    assert not (recs.loc[low, "action"] == "NEGATE").any()


def test_relevance_alone_never_negates(dcfg):
    t = random_table(5000)
    t["relevance_score"] = 0.0
    t["p_lo"], t["p_hi"] = 0.0, 0.9  # irrelevant but conversion evidence inconclusive
    recs = decide_actions(t, dcfg)
    assert not (recs["action"] == "NEGATE").any()


def test_seller_protected_keywords_are_never_negated(dcfg):
    t = random_table(5000)
    t["seller_protected"] = True
    assert not (decide_actions(t, dcfg)["action"] == "NEGATE").any()


def test_every_recommendation_has_reasons(dcfg):
    recs = decide_actions(random_table(2000), dcfg)
    assert recs["reason_codes"].map(len).gt(0).all()


def test_asymmetric_gate_only_allows_decreases_on_thin_evidence(dcfg):
    t = random_table(5000)
    recs = decide_actions(t, dcfg, "full_asym")
    low = t["clicks_8"] < dcfg["evidence"]["min_clicks_bid_change"]
    assert set(recs.loc[low, "action"]) <= {
        "COLLECT_MORE_DATA",
        "LOWER",
        "KEEP",
    }  # KEEP = LOWER stuck at min bid
