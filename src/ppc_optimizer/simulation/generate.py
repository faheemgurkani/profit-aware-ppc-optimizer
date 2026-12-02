"""Generate the synthetic dataset end to end (T-A4): ESCI → catalogue → simulation → files."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ppc_optimizer.data.esci_loader import load_examples, load_products
from ppc_optimizer.data.report_adapter import to_amazon_headers
from ppc_optimizer.data.schema import validate_search_term_daily
from ppc_optimizer.paths import ROOT, SYNTHETIC
from ppc_optimizer.simulation.catalog import build_catalog, select_products
from ppc_optimizer.simulation.simulator import run


def load_or_build_catalog(
    cfg: dict, out_dir: Path = SYNTHETIC
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Catalogue + term pool, cached in ``out_dir`` (the 1.1 GB products file is read once)."""
    cat_p, terms_p = out_dir / "products.parquet", out_dir / "terms.parquet"
    if cat_p.exists() and terms_p.exists():
        return pd.read_parquet(cat_p), pd.read_parquet(terms_p)
    c = cfg["catalog"]
    rng = np.random.default_rng(cfg["seed"])
    examples = load_examples(version=c["esci_version"], locale=c["locale"])
    ids = select_products(examples, cfg, rng)
    products = load_products(locale=c["locale"], product_ids=ids)
    products = (
        products.set_index("product_id")
        .loc[[i for i in ids if i in set(products["product_id"])]]
        .reset_index()
    )
    catalog, terms = build_catalog(products, examples, cfg, rng)
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog.to_parquet(cat_p, index=False)
    terms.to_parquet(terms_p, index=False)
    return catalog, terms


def generate(cfg: dict, seed: int | None = None) -> dict[str, Path]:
    """Run the simulator for ``n_weeks`` with seller-driven bid drift and write all outputs."""
    if seed is not None:
        cfg = {**cfg, "seed": seed}
    out_dir = ROOT / cfg["output"]["dir"]
    catalog, terms = load_or_build_catalog(cfg, out_dir)
    res = run(cfg, catalog, terms)
    report = validate_search_term_daily(res["report"])
    paths = {
        "report": out_dir / "search_term_report.parquet",
        "report_csv": out_dir / "search_term_report.csv",
        "ground_truth": out_dir / "ground_truth.parquet",
        "units": out_dir / "units.parquet",
        "campaigns": out_dir / "campaigns.parquet",
    }
    report.to_parquet(paths["report"], index=False)
    to_amazon_headers(report).to_csv(paths["report_csv"], index=False)
    if cfg["output"]["write_ground_truth"]:
        res["ground_truth"].to_parquet(paths["ground_truth"], index=False)
    res["units"].to_parquet(paths["units"], index=False)
    res["campaigns"].to_parquet(paths["campaigns"], index=False)
    return paths
