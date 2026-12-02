"""Streamlit entry point (T-C9). Run: `make app`. Design: docs/02-design/dashboard-design.md."""

import streamlit as st

st.set_page_config(page_title="Profit-Aware PPC Optimizer", layout="wide")
st.title("Profit-Aware PPC Optimizer")
st.info(
    "Prototype scaffold. Pages: Overview · Forecasts · Search Terms · Recommendations · Experiments. "
    "Implementation tracked as T-C9."
)
