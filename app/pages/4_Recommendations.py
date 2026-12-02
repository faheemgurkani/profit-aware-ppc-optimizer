"""Recommendations page (T-C9): filterable actions with evidence and explanations."""

import streamlit as st
from common import ACTION_COLORS, banner, load, require

st.set_page_config(page_title="Recommendations", layout="wide")
st.header("Recommendations")
banner()
recs, budget = load("recommendations"), load("budget")
if require(recs, "Recommendations"):
    f1, f2, f3 = st.columns([2, 3, 2])
    camp = f1.selectbox("Campaign", ["(all)", *sorted(recs["campaign_id"].unique())])
    acts = f2.multiselect(
        "Actions", list(ACTION_COLORS), default=["RAISE", "LOWER", "NEGATE", "HARVEST", "REVIEW"]
    )
    min_clicks = f3.slider("Min clicks (8 weeks)", 0, int(recs["clicks_8"].max()), 0)
    v = recs[recs["action"].isin(acts) & (recs["clicks_8"] >= min_clicks)]
    if camp != "(all)":
        v = v[v["campaign_id"] == camp]
    counts = recs["action"].value_counts()
    cols = st.columns(len(ACTION_COLORS))
    for c, a in zip(cols, ACTION_COLORS, strict=True):
        c.metric(a.replace("_", " ").title(), int(counts.get(a, 0)))
    show = v[["search_term", "match_type", "clicks_8", "orders_8", "p_hat", "p_lo", "p_hi", "ev_click_lo", "ev_click_hi",
              "current_bid", "new_bid", "action", "explanation"]].rename(columns={"clicks_8": "clicks (8w)", "orders_8": "orders (8w)"})  # fmt: skip
    st.dataframe(show, hide_index=True, use_container_width=True,
                 column_config={"p_hat": st.column_config.NumberColumn("predicted CVR", format="percent"),
                                "p_lo": st.column_config.NumberColumn("CVR low", format="percent"),
                                "p_hi": st.column_config.NumberColumn("CVR high", format="percent"),
                                "ev_click_lo": st.column_config.NumberColumn("EV/click low", format="dollar"),
                                "ev_click_hi": st.column_config.NumberColumn("EV/click high", format="dollar"),
                                "current_bid": st.column_config.NumberColumn("bid", format="dollar"),
                                "new_bid": st.column_config.NumberColumn("new bid", format="dollar"),
                                "explanation": st.column_config.TextColumn(width="large")})  # fmt: skip
    if len(v):
        pick = st.selectbox(
            "Explain a recommendation",
            v.index,
            format_func=lambda i: f"{v.loc[i, 'action']} · {v.loc[i, 'search_term']}",
        )
        r = v.loc[pick]
        st.info(r["explanation"])
        if isinstance(r.get("shap_top3"), str) and r["shap_top3"]:
            st.caption(f"Top model drivers (SHAP): {r['shap_top3']}")
    bulk = v.assign(Operation="update", Entity="Keyword/Target")[["Operation", "Entity", "campaign_id", "ad_group_id", "targeting",
                                                                   "match_type", "search_term", "action", "current_bid", "new_bid"]]  # fmt: skip
    st.download_button(
        "Download CSV (for manual review / bulk upload)",
        bulk.to_csv(index=False),
        "recommendations.csv",
        "text/csv",
    )
    if budget is not None:
        st.subheader("Budget allocation (LP)")
        st.dataframe(budget, hide_index=True, use_container_width=True)
