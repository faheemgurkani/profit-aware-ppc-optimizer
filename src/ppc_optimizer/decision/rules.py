"""Action taxonomy, evidence gates and hard constraints (T-C2).

Rule table (first match wins): docs/02-design/decision-engine-design.md §3–4. Vectorised over a
*decision table* with one row per active targeting unit.

Required columns: bid, clicks_8, orders_8, cpc_est, p_hat, p_lo, p_hi, contribution,
relevance_score, match_type, exact_active, seller_protected.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.decision.economics import ev_per_click, target_bid

V2 = (
    "v2",
    "v2_no_relevance",
    "v2_low_all",
    "v2_safe",
    "v2r",
    "v2r_safe",
    "v2_norel_all",
    "v2_safe_norel",
)
# (relevance mode, safe) per v2 policy. relevance mode: "use" = real scores, "none" = every term
# treated as relevant (relevance never triggers), "low_all" = every term treated as low relevance.
# safe = early (sparse-data) action only in the cost-saving direction (confident LOWER), never
# an early RAISE. v2r* differ only in the forecaster's relevance-informed prior; *_norel_all and
# v2_safe_norel also drop relevance from the forecaster (see simulation/policies_replay.py).
_V2_RULES = {"v2": ("use", False), "v2_no_relevance": ("none", False), "v2_low_all": ("low_all", False),
             "v2_safe": ("use", True), "v2r": ("use", False), "v2r_safe": ("use", True),
             "v2_norel_all": ("none", False), "v2_safe_norel": ("none", True)}  # fmt: skip
ABLATIONS = ("full", "no_margin", "no_relevance", "no_uncertainty", "oracle", "full_asym", *V2)
# full_asym (POST-HOC, exploratory): the evidence gate only blocks risky actions
# (RAISE / NEGATE / HARVEST); bid decreases stay allowed on thin evidence because they are
# reversible and cap downside. Added after the first smoke run — reported as exploratory.
#
# v2 (designed on development seeds 2000+, confirmed on untouched seeds; see engine_v2 config):
#   * evidence gate = the EV interval itself. A term with few clicks may act when its EV
#     interval already excludes 0 (confident); only *unconfident* sparse terms abstain.
#     Point-estimate actions (rule 6) still need min_clicks_bid_change clicks.
#   * relevance is used where it carries information (thin data), not as a veto on
#     data-rich terms: a low-relevance term may be negated at min_clicks_bid_change clicks
#     instead of min_clicks_negate; any term may be negated at min_clicks_negate when even
#     the optimistic EV is negative. "Low" = the ESCI-validation threshold of the scorer.
# v2 controls: v2_no_relevance (every term treated as relevant → relevance never triggers) and
# v2_low_all (every term treated as low relevance → early negation for all, i.e. the lower
# click threshold *without* relevance information). v2 must beat both for RQ2 to hold.


def _decide_v2(t, cfg, ablation, p, lo, hi, c, cpc, s, clicks, orders, bid):
    mode, safe = _V2_RULES[ablation]
    ev_cfg, h_cfg, b_cfg = cfg["evidence"], cfg["harvest"], cfg["bids"]
    v2 = cfg["engine_v2"]
    tau = cfg["economics"]["target_profit_share"]
    ev, ev_lo, ev_hi = ev_per_click(p, c, cpc), ev_per_click(lo, c, cpc), ev_per_click(hi, c, cpc)
    b_target = target_bid(p, c, tau)
    s_neg = {"use": s, "none": np.ones_like(s), "low_all": np.zeros_like(s)}[mode]
    s_harv = s if mode == "use" else np.ones_like(s)
    low = s_neg < v2["relevance_threshold"]
    protected = t["seller_protected"].to_numpy(bool)
    is_exact = (t["match_type"] == "exact").to_numpy()
    exact_active = t["exact_active"].to_numpy(bool)
    db = b_cfg["deadband"]
    min_bid_clicks, min_neg = ev_cfg["min_clicks_bid_change"], ev_cfg["min_clicks_negate"]
    confident = (ev_hi < 0) | (ev_lo > 0) if not safe else (ev_hi < 0)
    gate = ((hi - lo) > ev_cfg["max_interval_width"]) | ((clicks < min_bid_clicks) & ~confident)
    r2 = (ev_hi < 0) & ~protected & ((clicks >= min_neg) | (low & (clicks >= min_bid_clicks)))
    r3 = ev_hi < 0
    r4 = (
        (ev_lo > 0)
        & (orders >= h_cfg["min_orders"])
        & (s_harv >= h_cfg["min_relevance"])
        & ~is_exact
        & ~exact_active
    )
    r5 = (ev_lo > 0) & (b_target > bid * (1 + db))
    r6 = (ev < 0) & (b_target < bid * (1 - db))
    r7 = (s < v2["relevance_threshold"]) if mode == "use" else np.zeros_like(gate)
    acts = ["COLLECT_MORE_DATA", "NEGATE", "LOWER", "HARVEST", "RAISE", "LOWER", "REVIEW"]
    action = np.select([gate, r2, r3, r4, r5, r6, r7], acts, default="KEEP")
    return action, ev, ev_lo, ev_hi, b_target, low, protected  # fmt: skip


def clip_bid(proposed: np.ndarray, bid: np.ndarray, cfg: dict) -> np.ndarray:
    """Step limits relative to the current bid, then absolute [min_bid, max_bid]; 2 decimals."""
    b = cfg["bids"]
    new = np.clip(proposed, bid * (1 - b["max_step_down"]), bid * (1 + b["max_step_up"]))
    new = np.clip(new, b["min_bid"], b["max_bid"])
    return np.round(new, 2)


def decide_actions(t: pd.DataFrame, cfg: dict, ablation: str = "full") -> pd.DataFrame:
    """Return ``t`` with action, new_bid, ev_* columns and reason_codes (list[str])."""
    if ablation not in ABLATIONS:
        raise ValueError(f"unknown ablation {ablation}")
    ev_cfg, neg_cfg, h_cfg, b_cfg = cfg["evidence"], cfg["negation"], cfg["harvest"], cfg["bids"]
    tau = cfg["economics"]["target_profit_share"]
    t = t.copy()
    bid = t["bid"].to_numpy(float)
    clicks = t["clicks_8"].to_numpy(float)
    orders = t["orders_8"].to_numpy(float)
    cpc = t["cpc_est"].to_numpy(float)
    p, lo, hi = (t[c].to_numpy(float) for c in ("p_hat", "p_lo", "p_hi"))
    c = t["contribution"].to_numpy(float)
    s = t["relevance_score"].fillna(0.5).to_numpy(float)
    s_neg, s_harv = s, s

    if ablation == "no_margin":  # ACOS-style value: revenue × target ACOS instead of contribution
        aov = np.where(
            orders > 0,
            t["sales_8"].to_numpy(float) / np.maximum(orders, 1),
            t["price"].to_numpy(float),
        )
        c = aov * cfg["baselines"]["acos_rule"]["target_acos"]
    if ablation in ("no_uncertainty", "oracle"):
        lo, hi = p, p
    if ablation == "no_relevance":
        s_neg, s_harv = np.zeros_like(s), np.ones_like(s)

    if ablation in V2:
        action, ev, ev_lo, ev_hi, b_target, low_rel, protected = _decide_v2(
            t, cfg, ablation, p, lo, hi, c, cpc, s, clicks, orders, bid
        )
    else:
        ev = ev_per_click(p, c, cpc)
        ev_lo, ev_hi = ev_per_click(lo, c, cpc), ev_per_click(hi, c, cpc)
        b_target = target_bid(p, c, tau)
        width = hi - lo
        low_rel = s_neg < neg_cfg["max_relevance"]
        protected = t["seller_protected"].to_numpy(bool)
        exact_active = t["exact_active"].to_numpy(bool)
        is_exact = (t["match_type"] == "exact").to_numpy()
        db = b_cfg["deadband"]

        gate = (clicks < ev_cfg["min_clicks_bid_change"]) | (width > ev_cfg["max_interval_width"])
        if ablation in ("no_uncertainty", "oracle"):
            gate = np.zeros_like(gate)
        r2 = (ev_hi < 0) & low_rel & (clicks >= ev_cfg["min_clicks_negate"]) & ~protected
        r3 = ev_hi < 0
        r4 = (
            (ev_lo > 0)
            & (orders >= h_cfg["min_orders"])
            & (s_harv >= h_cfg["min_relevance"])
            & ~is_exact
            & ~exact_active
        )
        r5 = (ev_lo > 0) & (b_target > bid * (1 + db))
        r6 = (ev < 0) & (b_target < bid * (1 - db))
        r7 = s < neg_cfg["max_relevance"]
        acts = ["COLLECT_MORE_DATA", "NEGATE", "LOWER", "HARVEST", "RAISE", "LOWER", "REVIEW"]
        if ablation == "full_asym":
            action = np.select([r2, r3, r4, r5, r6, r7], acts[1:], default="KEEP")
            action = np.where(gate & (action != "LOWER"), "COLLECT_MORE_DATA", action)
        else:
            action = np.select([gate, r2, r3, r4, r5, r6, r7], acts, default="KEEP")

    new_bid = bid.copy()
    lower = action == "LOWER"
    raise_ = action == "RAISE"
    new_bid[lower] = np.minimum(clip_bid(b_target[lower], bid[lower], cfg), bid[lower])
    new_bid[raise_] = np.maximum(clip_bid(b_target[raise_], bid[raise_], cfg), bid[raise_])
    harv = action == "HARVEST"
    new_bid[harv] = np.round(
        np.clip(
            np.minimum(b_target[harv], bid[harv] * (1 + b_cfg["max_step_up"])),
            b_cfg["min_bid"],
            b_cfg["max_bid"],
        ),
        2,
    )
    # a LOWER that cannot move (already at min / within rounding) becomes KEEP
    stuck = lower & (new_bid >= bid)
    action[stuck] = "KEEP"

    reasons: list[list[str]] = []
    for i in range(len(t)):
        r = []
        a = action[i]
        if a == "COLLECT_MORE_DATA":
            r.append("LOW_EVIDENCE")
            if ev[i] < 0:
                r.append("HIGH_COST_LOW_PREDICTED_CVR")
            if s[i] < neg_cfg["max_relevance"]:
                r.append("LOW_RELEVANCE_UNCONFIRMED")
        elif a == "NEGATE":
            r += ["CONFIDENT_UNPROFITABLE", "LOW_RELEVANCE" if low_rel[i] else "SUSTAINED_LOSS"]
        elif a == "LOWER":
            r.append("CONFIDENT_UNPROFITABLE" if ev_hi[i] < 0 else "LIKELY_UNPROFITABLE")
            if ev_hi[i] < 0 and low_rel[i] and protected[i]:
                r.append("SELLER_PROTECTED_KEYWORD")
            if new_bid[i] <= b_cfg["min_bid"]:
                r.append("AT_MIN_BID")
        elif a == "HARVEST":
            r.append("PROVEN_WINNER")
        elif a == "RAISE":
            r += ["CONFIDENT_PROFITABLE", "HEADROOM"]
            if new_bid[i] >= b_cfg["max_bid"]:
                r.append("AT_MAX_BID")
        elif a == "REVIEW":
            r.append("LOW_RELEVANCE_UNCONFIRMED")
        else:
            r.append("WITHIN_TARGET")
        reasons.append(r)

    t["action"] = action
    t["new_bid"] = np.where(
        np.isin(action, ["RAISE", "LOWER", "HARVEST"]),
        new_bid,
        np.where(action == "NEGATE", np.nan, bid),
    )
    t["current_bid"] = bid
    t["ev_click"], t["ev_click_lo"], t["ev_click_hi"] = ev, ev_lo, ev_hi
    t["target_bid"] = b_target
    t["contribution_used"] = c
    t["reason_codes"] = reasons
    t["policy"] = ablation
    return t


def decide_action(row: pd.Series, cfg: dict) -> tuple[str, float, list[str]]:
    """Single-row convenience wrapper around :func:`decide_actions`."""
    r = decide_actions(row.to_frame().T.infer_objects(), cfg).iloc[0]
    return r["action"], float(r["new_bid"]), list(r["reason_codes"])


def count_constraint_violations(recs: pd.DataFrame, cfg: dict) -> int:
    """Bids outside [min, max] or beyond step limits for RAISE/LOWER (must be 0)."""
    b = cfg["bids"]
    m = recs["action"].isin(["RAISE", "LOWER"])
    if not m.any():
        return 0
    nb, cb = recs.loc[m, "new_bid"].to_numpy(float), recs.loc[m, "current_bid"].to_numpy(float)
    tol = 0.006  # rounding to cents
    lo = np.maximum(cb * (1 - b["max_step_down"]), b["min_bid"]) - tol
    hi = np.minimum(cb * (1 + b["max_step_up"]), b["max_bid"]) + tol
    bad = (
        (nb < np.minimum(lo, cb))
        | (nb > np.maximum(hi, cb))
        | (nb < b["min_bid"] - tol)
        | (nb > b["max_bid"] + tol)
    )
    return int(bad.sum())
