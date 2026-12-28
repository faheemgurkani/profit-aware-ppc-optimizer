"""Canonical pandera schemas (T-A3). Spec: docs/02-design/data-schema.md.

Only additive quantities are stored; ratios (CTR, CPC, CVR, ACOS) are always recomputed
after aggregation.
"""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa

MATCH_TYPES = ["exact", "phrase", "broad", "auto"]
TERM_KEY = ["campaign_id", "ad_group_id", "targeting", "match_type", "search_term"]
ACTIONS = ["RAISE", "LOWER", "KEEP", "NEGATE", "HARVEST", "COLLECT_MORE_DATA", "REVIEW"]

_nonneg_int = [pa.Check.ge(0)]
_nonneg = [pa.Check.ge(0.0)]

SearchTermDaily = pa.DataFrameSchema(
    {
        "date": pa.Column("datetime64[ns]", coerce=True),
        "campaign_id": pa.Column(str, coerce=True),
        "ad_group_id": pa.Column(str, coerce=True),
        "targeting": pa.Column(str, coerce=True),
        "match_type": pa.Column(str, pa.Check.isin(MATCH_TYPES)),
        "search_term": pa.Column(str, coerce=True),
        "product_id": pa.Column(str, coerce=True),
        "impressions": pa.Column("int64", _nonneg_int, coerce=True),
        "clicks": pa.Column("int64", _nonneg_int, coerce=True),
        "spend": pa.Column(float, _nonneg, coerce=True),
        "orders": pa.Column("int64", _nonneg_int, coerce=True),
        "units": pa.Column("int64", _nonneg_int, coerce=True),
        "sales": pa.Column(float, _nonneg, coerce=True),
    },
    unique=["date", *TERM_KEY],
    strict=False,
    name="SearchTermDaily",
)

Product = pa.DataFrameSchema(
    {
        "product_id": pa.Column(str, unique=True),
        "title": pa.Column(str),
        "text": pa.Column(str),
        "price": pa.Column(float, pa.Check.gt(0)),
        "cogs": pa.Column(float, _nonneg),
        "referral_fee": pa.Column(float, _nonneg),
        "fba_fee": pa.Column(float, _nonneg),
        "contribution": pa.Column(float),
        "margin": pa.Column(float),
        "breakeven_acos": pa.Column(float),
    },
    strict=False,
    name="Product",
)

Recommendation = pa.DataFrameSchema(
    {
        "action": pa.Column(str, pa.Check.isin(ACTIONS)),
        "current_bid": pa.Column(float, nullable=True),
        "new_bid": pa.Column(float, nullable=True),
        "reason_codes": pa.Column(object),
        "explanation": pa.Column(str),
    },
    strict=False,
    name="Recommendation",
)


def validate_search_term_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Return the validated frame (raises pandera.errors.SchemaError on violations)."""
    return SearchTermDaily.validate(df)


def unit_key(df: pd.DataFrame) -> pd.Series:
    """Single string key for a targeting unit (campaign|ad group|targeting|match|term).

    Joined column-wise: the same strings as a row-wise ``agg("|".join, axis=1)``, about 70x faster,
    which matters because the replay builds keys every simulated week.
    """
    cols = [df[c].astype(str).tolist() for c in TERM_KEY]
    return pd.Series(["|".join(t) for t in zip(*cols, strict=True)], index=df.index)
