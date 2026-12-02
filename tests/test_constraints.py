"""Decision-engine safety constraints (T-C2/T-C4). Enabled once the engine exists."""

import pytest


@pytest.mark.skip(reason="T-C4: enable when decision.engine.recommend is implemented")
def test_bids_respect_limits_and_step_sizes() -> None:
    """new_bid ∈ [min_bid, max_bid]; relative change within max_step_up / max_step_down."""


@pytest.mark.skip(reason="T-C2: enable when decision.rules.decide_action is implemented")
def test_low_evidence_terms_abstain() -> None:
    """Terms below min_clicks or with wide intervals get COLLECT_MORE_DATA, never NEGATE."""


@pytest.mark.skip(reason="T-C2: relevance alone must never negate")
def test_relevance_alone_never_negates() -> None:
    """Low relevance with insufficient conversion evidence must not yield NEGATE."""
