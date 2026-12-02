"""Forecasts page (T-C9): term-level CVR history with predicted range; model diagnostics."""

import plotly.graph_objects as go
import streamlit as st
from common import ROOT, banner, load, require, table

st.set_page_config(page_title="Forecasts", layout="wide")
st.header("Forecasts")
banner()
mt, fc = load("model_table"), load("forecasts")
if require(mt, "Model table") and require(fc, "Forecasts"):
    hist = mt[mt["has_target"]]
    top = hist.groupby("unit_key")["clicks_t"].sum().sort_values(ascending=False)
    key = st.selectbox(
        "Search term (ordered by clicks)",
        top.index[:300],
        format_func=lambda k: k.split("|")[-1] + "  ·  " + k.split("|")[3],
    )
    h = hist[hist["unit_key"] == key].sort_values("week")
    f = fc[fc["unit_key"] == key]
    fig = go.Figure()
    fig.add_bar(x=h["week"], y=h["cvr_t"], name="observed weekly CVR", marker_color="#9ecae1",
                customdata=h["clicks_t"], hovertemplate="%{y:.1%} on %{customdata} clicks")  # fmt: skip
    if len(f):
        nxt = mt.loc[mt["is_future"], "week"].max()
        r = f.iloc[0]
        fig.add_scatter(x=[nxt], y=[r.p_hat], mode="markers", marker={"size": 12, "color": "#d62728"}, name="predicted next week",
                        error_y={"type": "data", "symmetric": False, "array": [r.p_hi - r.p_hat], "arrayminus": [r.p_hat - r.p_lo]})  # fmt: skip
    fig.update_layout(
        yaxis_tickformat=".0%", title="Weekly conversion rate and next-week forecast (80 % range)"
    )
    st.plotly_chart(fig, use_container_width=True)
    c1, c2 = st.columns(2)
    tm = table("forecast_test_metrics")
    if tm is not None:
        c1.subheader("Holdout metrics")
        c1.dataframe(tm[["model", "bucket", "log_loss", "brier", "mae", "ece"] + (["mae_vs_truth"] if "mae_vs_truth" in tm else [])],
                     hide_index=True, use_container_width=True)  # fmt: skip
    fig_p = ROOT / "reports" / "figures" / "forecast_reliability_test.png"
    if fig_p.exists():
        c2.image(str(fig_p), caption="Reliability diagram (holdout)")
    shap_p = ROOT / "reports" / "figures" / "forecast_shap_importance.png"
    if shap_p.exists():
        st.image(str(shap_p), caption="LightGBM feature importance (mean |SHAP|)")
