"""Map Amazon Sponsored Products Search Term report exports to the canonical schema (T-A3).

Header names vary across report versions; matching is case-insensitive on stripped names,
with aliases. Currency / percent strings ("$1,234.50", "12.5%") are parsed. Derived ratio
columns are dropped and recomputed downstream.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np
import pandas as pd

from ppc_optimizer.data.schema import validate_search_term_daily

# canonical name -> accepted header aliases (lower-cased, whitespace-collapsed)
HEADER_ALIASES: dict[str, list[str]] = {
    "date": ["date", "start date", "day"],
    "portfolio": ["portfolio name", "portfolio"],
    "currency": ["currency"],
    "campaign_name": ["campaign name", "campaign"],
    "ad_group_name": ["ad group name", "ad group"],
    "targeting": ["targeting", "keyword", "keyword text"],
    "match_type": ["match type"],
    "search_term": ["customer search term", "search term", "query"],
    "impressions": ["impressions"],
    "clicks": ["clicks"],
    "spend": ["spend", "cost"],
    "sales": ["7 day total sales", "7 day total sales ($)", "sales", "total sales"],
    "orders": ["7 day total orders (#)", "7 day total orders", "orders", "total orders"],
    "units": ["7 day total units (#)", "7 day total units", "units"],
    "adv_sku_units": ["7 day advertised sku units (#)", "7 day advertised sku units"],
    "adv_sku_sales": ["7 day advertised sku sales", "7 day advertised sku sales ($)"],
    "other_sku_units": ["7 day other sku units (#)", "7 day other sku units"],
    "other_sku_sales": ["7 day other sku sales", "7 day other sku sales ($)"],
    "product_id": ["asin", "advertised asin", "product_id"],
}
DROPPED = {
    "click-thru rate (ctr)",
    "cost per click (cpc)",
    "total advertising cost of sales (acos)",
    "total return on advertising spend (roas)",
    "7 day conversion rate",
}
_MONEY = ["spend", "sales", "adv_sku_sales", "other_sku_sales"]
_COUNTS = ["impressions", "clicks", "orders", "units", "adv_sku_units", "other_sku_units"]


def _norm(h: str) -> str:
    return re.sub(r"\s+", " ", str(h).strip().lower())


def stable_id(text: str, prefix: str) -> str:
    """Deterministic short id (used to hash campaign / ad-group names)."""
    return f"{prefix}_{hashlib.sha1(str(text).encode()).hexdigest()[:10]}"


def parse_number(s: pd.Series) -> pd.Series:
    """Parse '$1,234.50', '12%', '—', '' into floats (NaN when empty)."""
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    cleaned = (
        s.astype(str)
        .str.strip()
        .str.replace(r"[^\d.\-eE]", "", regex=True)
        .replace({"": np.nan, "-": np.nan, ".": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def normalise_columns(raw: pd.DataFrame) -> pd.DataFrame:
    lookup = {alias: canon for canon, aliases in HEADER_ALIASES.items() for alias in aliases}
    rename, keep = {}, []
    for col in raw.columns:
        n = _norm(col)
        if n in DROPPED:
            continue
        if n in lookup:
            rename[col] = lookup[n]
            keep.append(col)
    return raw[keep].rename(columns=rename)


def to_canonical(raw: pd.DataFrame, ad_group_products: pd.DataFrame | None = None) -> pd.DataFrame:
    """Convert a raw report frame (Amazon headers or canonical) to SearchTermDaily."""
    df = normalise_columns(raw)
    missing = {"date", "campaign_name", "ad_group_name", "search_term", "clicks"} - set(df.columns)
    if missing:
        raise ValueError(f"report is missing required columns: {sorted(missing)}")
    df["date"] = pd.to_datetime(df["date"])
    for c in _MONEY:
        if c in df:
            df[c] = parse_number(df[c]).fillna(0.0)
    for c in _COUNTS:
        if c in df:
            df[c] = parse_number(df[c]).fillna(0).round().astype("int64")
    for c in ["impressions", "orders", "units"]:
        if c not in df:
            df[c] = 0
    for c in ["spend", "sales"]:
        if c not in df:
            df[c] = 0.0
    df["campaign_id"] = df["campaign_name"].map(lambda x: stable_id(x, "cmp"))
    df["ad_group_id"] = df["ad_group_name"].map(lambda x: stable_id(x, "ag"))
    df["search_term"] = df["search_term"].astype(str).str.lower().str.split().str.join(" ")
    df["targeting"] = df.get("targeting", pd.Series("*", index=df.index)).astype(str).str.lower()
    mt = df.get("match_type", pd.Series("auto", index=df.index)).astype(str).str.lower().str.strip()
    df["match_type"] = mt.replace(
        {"-": "auto", "": "auto", "nan": "auto", "targeting_expression": "auto"}
    )
    if "product_id" not in df:
        if ad_group_products is None:
            df["product_id"] = df["ad_group_id"]
        else:
            m = ad_group_products.set_index("ad_group_name")["product_id"]
            df["product_id"] = df["ad_group_name"].map(m).fillna("unknown")
    return validate_search_term_daily(df)


def read_search_term_report(
    path: Path, ad_group_products: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Read a CSV/XLSX Search Term report export and return a canonical SearchTermDaily frame."""
    path = Path(path)
    raw = pd.read_excel(path) if path.suffix.lower() in {".xlsx", ".xls"} else pd.read_csv(path)
    return to_canonical(raw, ad_group_products)


def to_amazon_headers(df: pd.DataFrame) -> pd.DataFrame:
    """Inverse mapping used by the simulator to export an Amazon-style CSV."""
    out = pd.DataFrame(
        {
            "Date": df["date"].dt.strftime("%b %d, %Y"),
            "Currency": "USD",
            "Campaign Name": df["campaign_name"],
            "Ad Group Name": df["ad_group_name"],
            "Targeting": df["targeting"],
            "Match Type": df["match_type"].str.upper().replace({"AUTO": "-"}),
            "Customer Search Term": df["search_term"],
            "Impressions": df["impressions"],
            "Clicks": df["clicks"],
            "Click-Thru Rate (CTR)": (df["clicks"] / df["impressions"].replace(0, np.nan)).map(
                lambda v: "" if pd.isna(v) else f"{v:.2%}"
            ),
            "Cost Per Click (CPC)": (df["spend"] / df["clicks"].replace(0, np.nan)).map(
                lambda v: "" if pd.isna(v) else f"${v:.2f}"
            ),
            "Spend": df["spend"].map(lambda v: f"${v:,.2f}"),
            "7 Day Total Sales": df["sales"].map(lambda v: f"${v:,.2f}"),
            "7 Day Total Orders (#)": df["orders"],
            "7 Day Total Units (#)": df["units"],
        }
    )
    return out
