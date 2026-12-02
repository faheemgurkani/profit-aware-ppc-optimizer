"""Search Terms page (T-C9): relevance, spend and harvest candidates."""

import plotly.express as px
import streamlit as st
from common import banner, load, require

st.set_page_config(page_title="Search Terms", layout="wide")
st.header("Search Terms")
banner()
rel, rep = load("relevance"), load("search_term_report", "synthetic")
if require(rel, "Relevance scores") and require(rep, "Report"):
    agg = rep.groupby(["product_id", "search_term"]).agg(clicks=("clicks", "sum"), orders=("orders", "sum"),
                                                          spend=("spend", "sum"), sales=("sales", "sum")).reset_index()  # fmt: skip
    df = agg.merge(rel, on=["product_id", "search_term"], how="left")
    df["cvr"] = df["orders"] / df["clicks"]
    only = st.toggle("Only low-relevance terms with spend (waste candidates)")
    view = df[(df["relevance_score"] < 0.35) & (df["spend"] > 0)] if only else df
    st.plotly_chart(px.scatter(view, x="relevance_score", y="cvr", size="clicks", color="esci_label", hover_name="search_term",
                               labels={"relevance_score": "Relevance (P(relevant))", "cvr": "Observed CVR"},
                               title="Relevance vs observed conversion"), use_container_width=True)  # fmt: skip
    st.dataframe(view.sort_values("spend", ascending=False)[["search_term", "product_id", "clicks", "orders", "spend", "sales",
                 "relevance_score", "esci_label", "label_source"]], hide_index=True, use_container_width=True)  # fmt: skip
    st.caption(
        "`esci_label` is the human ESCI judgement carried into the simulator; the dashboard shows it for transparency only."
    )
