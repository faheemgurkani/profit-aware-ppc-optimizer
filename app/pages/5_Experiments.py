"""Experiments page (T-C9): results tables and figures behind the report."""

import streamlit as st
from common import ROOT, banner, table

st.set_page_config(page_title="Experiments", layout="wide")
st.header("Experiments")
banner()
FIG = ROOT / "reports" / "figures"
sections = [
    (
        "Forecasting — model selection",
        "forecast_model_selection",
        ["forecast_logloss_by_bucket", "forecast_mae_truth_by_bucket"],
    ),
    ("Forecasting — holdout metrics", "forecast_test_metrics", ["forecast_reliability_test"]),
    ("Forecasting — interval coverage", "forecast_interval_coverage", []),
    ("Relevance — ESCI test", "relevance_esci_test", ["relevance_macro_f1"]),
    ("Relevance — by ESCI class", "relevance_per_class", []),
    (
        "Policies & ablations",
        "policy_ablation_summary",
        ["policy_profit_distribution", "policy_unsafe_vs_profit"],
    ),
    ("Policy metrics (means)", "policy_metrics_mean", []),
]
for title, tname, figs in sections:
    st.subheader(title)
    t = table(tname)
    if t is None:
        st.caption("not generated yet")
        continue
    st.dataframe(t, hide_index=True, use_container_width=True)
    cols = st.columns(max(1, len(figs)))
    for c, f in zip(cols, figs, strict=False):
        p = FIG / f"{f}.png"
        if p.exists():
            c.image(str(p))
