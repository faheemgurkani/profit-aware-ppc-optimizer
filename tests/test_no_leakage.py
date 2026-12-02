"""Leakage guard for the feature builder (T-A6). Enabled once build_model_table exists."""

import pytest


@pytest.mark.skip(reason="T-A6: enable when features.build.build_model_table is implemented")
def test_features_use_only_past_weeks() -> None:
    """Every feature for target week t must be computed from weeks < t only."""
