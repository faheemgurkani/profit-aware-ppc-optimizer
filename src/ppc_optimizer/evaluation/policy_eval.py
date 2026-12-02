"""Policy metrics against simulator ground truth (T-C7). Definitions: evaluation-metrics.md §3."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.decision.rules import count_constraint_violations


def score_policy(
    sim, recs: pd.DataFrame, start_week: int, catalog: pd.DataFrame, dcfg: dict
) -> dict[str, float]:
    start = sim.start + pd.Timedelta(weeks=start_week)
    gt = sim.ground_truth()
    gt = gt[gt["week_start"] >= start]
    contrib = catalog.set_index("product_id")["contribution"]
    raw = sim.raw_daily()
    raw = raw[raw["date"] >= start]
    spend, sales = float(gt["spend"].sum()), float(raw["sales"].sum())
    realised = float((raw["orders"] * raw["product_id"].map(contrib)).sum() - raw["spend"].sum())
    out = {
        "true_profit": float((gt["exp_contrib"] - gt["spend"]).sum()),
        "realised_profit": realised,
        "spend": spend,
        "sales": sales,
        "acos": spend / sales if sales else np.nan,
        "roas": sales / spend if spend else np.nan,
    }
    out["profit_per_ad_dollar"] = out["true_profit"] / spend if spend else np.nan
    if recs.empty:
        return out | {"n_decisions": 0, "n_actions": 0, "abstention_rate": 0.0, "unsafe_actions": 0,
                      "unsafe_per_100_actions": 0.0, "constraint_violations": 0, "direction_accuracy": np.nan,
                      "false_negation_cost": 0.0}  # fmt: skip
    # true EV at the moment of the decision, at the pre-action CPC
    disc = np.mean(
        [sim.cfg["traffic"]["cpc_discount"]["low"], sim.cfg["traffic"]["cpc_discount"]["high"]]
    )
    th = gt[["unit_id", "week_start", "theta"]].rename(columns={"week_start": "date"})
    r = recs.merge(th, on=["unit_id", "date"], how="left")
    c = r["product_id"].map(contrib).to_numpy(float)
    r["true_ev"] = r["theta"].to_numpy(float) * c - r["current_bid"].to_numpy(float) * disc
    acted = ~r["action"].isin(["KEEP", "COLLECT_MORE_DATA", "REVIEW"])
    unsafe = ((r["action"] == "NEGATE") & (r["true_ev"] > 0)) | (
        (r["action"] == "RAISE") & (r["true_ev"] < 0)
    )
    directional = r["action"].isin(["RAISE", "LOWER", "NEGATE", "HARVEST"])
    correct = np.where(r["action"].isin(["RAISE", "HARVEST"]), r["true_ev"] > 0, r["true_ev"] < 0)
    wrong_neg = r[(r["action"] == "NEGATE") & (r["true_ev"] > 0)]
    remaining = (start_week + (gt["week_start"].max() - start).days // 7 + 1) - wrong_neg["week"]
    weekly_clicks = wrong_neg["clicks_8"] / 8.0
    out |= {
        "n_decisions": int(len(r)),
        "n_actions": int(acted.sum()),
        "n_negate": int((r["action"] == "NEGATE").sum()),
        "n_raise": int((r["action"] == "RAISE").sum()),
        "n_lower": int((r["action"] == "LOWER").sum()),
        "n_harvest": int((r["action"] == "HARVEST").sum()),
        "abstention_rate": float((r["action"] == "COLLECT_MORE_DATA").mean()),
        "unsafe_actions": int(unsafe.sum()),
        "unsafe_per_100_actions": float(100 * unsafe.sum() / max(acted.sum(), 1)),
        "constraint_violations": count_constraint_violations(r, dcfg),
        "direction_accuracy": float(correct[directional.to_numpy()].mean())
        if directional.any()
        else np.nan,
        "false_negation_cost": float((wrong_neg["true_ev"] * weekly_clicks * remaining).sum()),
    }
    return out
