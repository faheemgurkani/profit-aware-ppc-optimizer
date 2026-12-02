"""Load the Amazon ESCI Shopping Queries Dataset (T-A1).

The products file is ~1.1 GB, so it is always read with column projection and row filters
(pyarrow), and the product subset actually used is cached to data/interim.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ppc_optimizer.paths import ESCI

EXAMPLES = "shopping_queries_dataset_examples.parquet"
PRODUCTS = "shopping_queries_dataset_products.parquet"
PRODUCT_COLS = [
    "product_id",
    "product_title",
    "product_description",
    "product_bullet_point",
    "product_brand",
    "product_color",
    "product_locale",
]


def load_examples(
    esci_dir: Path = ESCI, version: str = "small", locale: str = "us"
) -> pd.DataFrame:
    """Query-product judgements: query_id, query, product_id, esci_label, split."""
    flag = "small_version" if version == "small" else "large_version"
    df = pd.read_parquet(
        Path(esci_dir) / EXAMPLES,
        columns=[
            "example_id",
            "query",
            "query_id",
            "product_id",
            "product_locale",
            "esci_label",
            flag,
            "split",
        ],
        filters=[("product_locale", "==", locale), (flag, "==", 1)],
    )
    df["query"] = df["query"].astype(str).str.lower().str.split().str.join(" ")
    return df.drop(columns=[flag]).reset_index(drop=True)


def load_products(
    esci_dir: Path = ESCI, locale: str = "us", product_ids: list[str] | None = None
) -> pd.DataFrame:
    """Product catalogue rows for a locale, optionally restricted to ``product_ids``."""
    filters: list = [("product_locale", "==", locale)]
    if product_ids is not None:
        filters.append(("product_id", "in", list(product_ids)))
    df = pd.read_parquet(Path(esci_dir) / PRODUCTS, columns=PRODUCT_COLS, filters=filters)
    df = df.drop_duplicates("product_id")
    for c in [
        "product_title",
        "product_description",
        "product_bullet_point",
        "product_brand",
        "product_color",
    ]:
        df[c] = df[c].fillna("").astype(str)
    return df.reset_index(drop=True)


def product_text(products: pd.DataFrame, max_chars: int = 1000) -> pd.Series:
    """Text used for relevance: title . bullets . brand (truncated)."""
    bullets = products["product_bullet_point"].str.replace(r"\s+", " ", regex=True)
    text = products["product_title"] + " . " + bullets + " . " + products["product_brand"]
    return text.str.slice(0, max_chars)
