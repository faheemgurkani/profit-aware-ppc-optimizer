"""Reason-code catalogue and plain-English explanations (T-C4); SHAP top-3 attachment (T-C11)."""

from __future__ import annotations

import numpy as np
import pandas as pd

REASONS = {
    "LOW_EVIDENCE": "not enough clicks / too uncertain to act",
    "HIGH_COST_LOW_PREDICTED_CVR": "high cost and low predicted conversion",
    "LOW_RELEVANCE_UNCONFIRMED": "search term looks weakly related to the product, but conversion evidence is not conclusive",
    "CONFIDENT_UNPROFITABLE": "even the optimistic conversion estimate loses money at the current CPC",
    "LIKELY_UNPROFITABLE": "the expected value per click is negative",
    "LOW_RELEVANCE": "the search term is semantically unrelated to the product",
    "SELLER_PROTECTED_KEYWORD": "keyword was created by the seller, so it is lowered instead of negated",
    "PROVEN_WINNER": "profitable with several orders — promote to its own exact-match keyword",
    "CONFIDENT_PROFITABLE": "even the pessimistic conversion estimate is profitable",
    "HEADROOM": "the profit-target bid is above the current bid",
    "AT_MIN_BID": "bid hit the minimum allowed",
    "AT_MAX_BID": "bid hit the maximum allowed",
    "WITHIN_TARGET": "performance is within target; no change needed",
}


def render_reasons(codes: list[str], evidence: dict) -> str:
    """Compose one plain-English sentence from reason codes and evidence numbers."""
    a = evidence.get("action", "")
    pct = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    head = {
        "RAISE": f"RAISE bid ${evidence['current_bid']:.2f} → ${evidence['new_bid']:.2f}",
        "LOWER": f"LOWER bid ${evidence['current_bid']:.2f} → ${evidence['new_bid']:.2f}",
        "HARVEST": f"HARVEST as exact keyword at ${evidence['new_bid']:.2f}",
        "NEGATE": "NEGATE (add as negative exact)",
        "KEEP": f"KEEP bid ${evidence['current_bid']:.2f}",
        "COLLECT_MORE_DATA": f"KEEP bid ${evidence['current_bid']:.2f} and collect more data",
        "REVIEW": "REVIEW manually",
    }.get(a, a)
    body = (
        f"predicted CVR {pct(evidence['p_hat'])} (80% range {pct(evidence['p_lo'])}–{pct(evidence['p_hi'])}) "
        f"× ${evidence['contribution']:.2f} margin − ${evidence['cpc']:.2f} CPC = "
        f"{'+' if evidence['ev_click'] >= 0 else '−'}${abs(evidence['ev_click']):.2f} expected value per click; "
        f"{int(evidence['clicks'])} clicks / {int(evidence['orders'])} orders in 8 weeks"
    )
    if evidence.get("relevance") is not None and not np.isnan(evidence["relevance"]):
        body += f"; relevance {evidence['relevance']:.2f}"
    why = "; ".join(REASONS[c] for c in codes if c in REASONS)
    tail = ""
    if a == "COLLECT_MORE_DATA":
        tail = f" Re-check after {evidence.get('min_clicks', 15)} clicks."
    return f"{head}: {why}. ({body}).{tail}"


def add_explanations(recs: pd.DataFrame, min_clicks: int) -> pd.DataFrame:
    recs = recs.copy()
    recs["explanation"] = [
        render_reasons(
            r.reason_codes,
            {
                "action": r.action,
                "current_bid": r.current_bid,
                "new_bid": r.new_bid if not pd.isna(r.new_bid) else 0.0,
                "p_hat": r.p_hat,
                "p_lo": r.p_lo,
                "p_hi": r.p_hi,
                "contribution": r.contribution,
                "cpc": r.cpc_est,
                "ev_click": r.ev_click,
                "clicks": r.clicks_8,
                "orders": r.orders_8,
                "relevance": r.relevance_score,
                "min_clicks": min_clicks,
            },
        )  # fmt: skip
        for r in recs.itertuples()
    ]
    return recs


def shap_top3(booster, X: pd.DataFrame) -> list[str]:
    """Top-3 |SHAP| features per row for a LightGBM booster (TreeSHAP via pred_contrib)."""
    contrib = booster.predict(X.astype(float), pred_contrib=True)[:, :-1]
    names = np.array(X.columns)
    top = np.argsort(-np.abs(contrib), axis=1)[:, :3]
    return [
        ", ".join(f"{names[j]} ({contrib[i, j]:+.2f})" for j in row) for i, row in enumerate(top)
    ]
