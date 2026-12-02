"""Shared loaders and UI helpers for the Streamlit dashboard (T-C9)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ppc_optimizer.paths import PROCESSED, SYNTHETIC, TABLES  # noqa: E402

ACTION_COLORS = {
    "RAISE": "#2e7d32", "HARVEST": "#1565c0", "KEEP": "#616161", "COLLECT_MORE_DATA": "#ef6c00",
    "REVIEW": "#6a1b9a", "LOWER": "#c62828", "NEGATE": "#000000",
}  # fmt: skip


@st.cache_data(show_spinner=False)
def load(name: str, where: str = "processed") -> pd.DataFrame | None:
    base = {"processed": PROCESSED, "synthetic": SYNTHETIC}[where]
    p = base / f"{name}.parquet"
    return pd.read_parquet(p) if p.exists() else None


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame | None:
    p = TABLES / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else None


def summary(name: str) -> dict:
    p = TABLES / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def banner() -> None:
    st.warning(
        "SIMULATED DATA — scenario estimates built on the public ESCI dataset, not real seller results.",
        icon="⚠️",
    )


def require(df, what: str) -> bool:
    if df is None:
        st.error(f"{what} not found. Run `make all` first.")
        return False
    return True
