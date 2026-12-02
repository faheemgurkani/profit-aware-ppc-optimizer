"""Overview page (T-C9): account KPIs, trends and campaign economics."""

import plotly.express as px
import streamlit as st
from common import banner, load, require

st.set_page_config(page_title="Overview", layout="wide")
st.header("Overview")
banner()
rep, prods = load("search_term_report", "synthetic"), load("products", "synthetic")
if require(rep, "Search Term report") and require(prods, "Products"):
    rep = rep.merge(prods[["product_id", "contribution", "breakeven_acos"]], on="product_id")
    rep["week"] = rep["date"].dt.to_period("W-SUN").dt.end_time.dt.normalize()
    w = rep.groupby("week").agg(spend=("spend", "sum"), sales=("sales", "sum"), clicks=("clicks", "sum"),
                                orders=("orders", "sum"), impressions=("impressions", "sum"))  # fmt: skip
    w["contribution"] = (
        rep.assign(x=rep["orders"] * rep["contribution"]).groupby("week")["x"].sum() - w["spend"]
    )
    last, prev = w.iloc[-2], w.iloc[-3]  # last complete week vs the one before
    k = st.columns(6)
    k[0].metric("Spend", f"${last.spend:,.0f}", f"{last.spend - prev.spend:+,.0f}")
    k[1].metric("Sales", f"${last.sales:,.0f}", f"{last.sales - prev.sales:+,.0f}")
    k[2].metric(
        "Profit after ads",
        f"${last.contribution:,.0f}",
        f"{last.contribution - prev.contribution:+,.0f}",
    )
    k[3].metric("ACOS", f"{last.spend / last.sales:.1%}")
    k[4].metric("ROAS", f"{last.sales / last.spend:.2f}")
    k[5].metric("CVR", f"{last.orders / last.clicks:.1%}")
    st.caption(
        "Last complete week vs previous week. The most recent week is excluded (attribution still incomplete)."
    )
    st.plotly_chart(px.line(w.reset_index().melt("week", ["spend", "sales", "contribution"]), x="week", y="value",
                            color="variable", title="Weekly spend, sales and profit after ads"), use_container_width=True)  # fmt: skip
    camp = rep.groupby(["campaign_name"]).agg(spend=("spend", "sum"), sales=("sales", "sum"),
                                              breakeven_acos=("breakeven_acos", "first")).reset_index()  # fmt: skip
    camp["acos"] = camp["spend"] / camp["sales"]
    camp["profitable"] = camp["acos"] < camp["breakeven_acos"]
    st.subheader("Campaigns: actual ACOS vs break-even ACOS")
    st.plotly_chart(px.scatter(camp, x="breakeven_acos", y="acos", size="spend", color="profitable", hover_name="campaign_name",
                               labels={"breakeven_acos": "Break-even ACOS (margin)", "acos": "Actual ACOS"}), use_container_width=True)  # fmt: skip
    st.dataframe(
        camp.sort_values("spend", ascending=False), use_container_width=True, hide_index=True
    )
