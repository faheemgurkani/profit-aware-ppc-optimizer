"""Streamlit entry point (T-C9). Run: `make app`. Design: docs/02-design/dashboard-design.md."""

import streamlit as st
from common import banner, load, summary

st.set_page_config(page_title="Profit-Aware PPC Optimizer", page_icon="📈", layout="wide")
st.title("Profit-Aware PPC Optimizer")
banner()
rep = load("search_term_report", "synthetic")
fs = summary("forecast_summary")
rs = summary("relevance_summary")
c1, c2, c3, c4 = st.columns(4)
if rep is not None:
    c1.metric("Report days", rep["date"].nunique())
    c2.metric("Search-term rows", f"{len(rep):,}")
c3.metric("Forecast model", fs.get("selected_model", "—"))
c4.metric("Relevance scorer", rs.get("selected", "—"))
st.markdown(
    """
**How it works**

1. **Forecast** next-week conversion rate per search term, with an 80 % uncertainty range.
2. **Score relevance** of each search term to the advertised product.
3. **Decide** using *expected value per click = predicted CVR × contribution margin − CPC*:
   RAISE / LOWER / KEEP / NEGATE / HARVEST, or **COLLECT_MORE_DATA** when evidence is too thin.
   Bids always stay within step and min/max limits.
4. **Explain** every action with reason codes and the numbers behind it.

Use the pages in the sidebar: Overview · Forecasts · Search Terms · Recommendations · Experiments.
"""
)
