"""Leakage guard for the feature builder (T-A6)."""

import numpy as np
import pandas as pd

from ppc_optimizer.features.build import build_model_table, feature_columns

CFG = {"features": {"windows_weeks": [1, 2, 4, 8]}}


def test_features_use_only_past_weeks(toy_daily, toy_products):
    base = build_model_table(toy_daily, toy_products, None, CFG)
    cutoff = pd.Timestamp("2026-02-09")  # perturb everything from this date on
    changed = toy_daily.copy()
    late = changed["date"] >= cutoff
    changed.loc[late, ["clicks", "orders", "spend"]] *= 3
    pert = build_model_table(changed, toy_products, None, CFG)
    feats = [c for c in feature_columns() if c in base.columns and c != "relevance_score"]
    key = ["unit_key", "week"]
    m = base.merge(pert, on=key, suffixes=("", "_p"))
    early = m["week"] < cutoff + pd.Timedelta(
        days=6
    )  # target week ends before/at the first changed week
    for f in feats:
        a, b = m.loc[early, f].to_numpy(float), m.loc[early, f + "_p"].to_numpy(float)
        assert np.allclose(a, b, equal_nan=True), f"feature {f} leaks future data"


def test_target_is_week_t_and_future_row_exists(toy_daily, toy_products):
    t = build_model_table(toy_daily, toy_products, None, CFG)
    assert t["is_future"].any() and not t.loc[t["is_future"], "has_target"].any()
    assert (t.loc[t["has_target"], "cvr_t"].between(0, 1)).all()
