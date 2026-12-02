"""Simulated product catalogue and search-term pool built from ESCI (T-A4).

Design: docs/02-design/simulator-design.md §2. Each selected ESCI product keeps its *real*
judged queries (E/S/C/I) as search terms; a share of extra "sampled" terms drawn from other
products' queries mimics loose auto-targeting matches (labelled I, source=sampled).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.simulation.economics import draw_economics

LABELS = ["E", "S", "C", "I"]


def select_products(examples: pd.DataFrame, cfg: dict, rng: np.random.Generator) -> list[str]:
    """Pick ``n_products`` products with enough judged queries and little query overlap."""
    c = cfg["catalog"]
    counts = examples.groupby("product_id")["query"].nunique()
    cand = counts[counts >= c["min_esci_queries_per_product"]].index.to_numpy()
    rng.shuffle(cand)
    q_by_p = examples[examples["product_id"].isin(cand)].groupby("product_id")["query"].agg(set)
    chosen: list[str] = []
    seen: set[str] = set()
    for pid in cand:
        qs = q_by_p[pid]
        if len(qs & seen) / len(qs) > 0.3:  # near-duplicate product (same query family)
            continue
        chosen.append(pid)
        seen |= qs
        if len(chosen) >= c["n_products"] + 10:  # spares in case of empty text
            break
    return chosen


def build_catalog(
    products: pd.DataFrame, examples: pd.DataFrame, cfg: dict, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (catalog with economics, term pool with latent parameters)."""
    c = cfg["catalog"]
    prods = products[products["product_title"].str.len() > 10].head(c["n_products"]).copy()
    econ = draw_economics(len(prods), c, rng)
    catalog = pd.concat([prods.reset_index(drop=True), econ], axis=1)
    catalog["title"] = catalog["product_title"].str.slice(0, 120)
    bullets = catalog["product_bullet_point"].str.replace(r"\s+", " ", regex=True)
    catalog["text"] = (
        catalog["product_title"] + " . " + bullets + " . " + catalog["product_brand"]
    ).str.slice(0, 1000)
    lat = cfg["latent_cvr"]
    catalog["product_effect"] = np.exp(rng.normal(0, lat["product_effect_sigma"], len(catalog)))

    ex = examples[examples["product_id"].isin(catalog["product_id"])]
    terms = ex[["product_id", "query", "esci_label"]].drop_duplicates(["product_id", "query"])
    terms = terms.rename(columns={"query": "search_term"}).assign(label_source="esci")
    parts = []
    for pid, g in terms.groupby("product_id", sort=False):
        if len(g) > c["max_terms_per_product"]:
            g = g.sample(c["max_terms_per_product"], random_state=int(rng.integers(1 << 31)))
        n_neg = int(round(c["sampled_negative_share"] * len(g)))
        other = terms.loc[
            (terms["product_id"] != pid) & (terms["esci_label"] == "E"), "search_term"
        ]
        other = other[~other.isin(g["search_term"])].drop_duplicates()
        if n_neg and len(other):
            neg = other.sample(min(n_neg, len(other)), random_state=int(rng.integers(1 << 31)))
            g = pd.concat(
                [
                    g,
                    pd.DataFrame(
                        {
                            "product_id": pid,
                            "search_term": neg,
                            "esci_label": "I",
                            "label_source": "sampled",
                        }
                    ),
                ]
            )
        parts.append(g)
    terms = pd.concat(parts, ignore_index=True)

    eff = terms["product_id"].map(catalog.set_index("product_id")["product_effect"]).to_numpy()
    a = terms["esci_label"].map({k: v["a"] for k, v in lat.items() if k in LABELS}).to_numpy()
    b = terms["esci_label"].map({k: v["b"] for k, v in lat.items() if k in LABELS}).to_numpy()
    terms["theta0"] = np.minimum(rng.beta(a, b) * eff, 0.6)
    t = cfg["traffic"]
    v = t["query_volume_lognormal"]
    terms["volume"] = rng.lognormal(v["mean_log"], v["sigma_log"], len(terms))
    base_ctr = terms["esci_label"].map(t["base_ctr"]).to_numpy()
    terms["ctr"] = np.clip(base_ctr * rng.lognormal(0, t["ctr_sigma"], len(terms)), 1e-4, 0.05)
    br = t["bid_response"]
    terms["comp_midpoint"] = br["midpoint_bid"] * rng.lognormal(0, br["midpoint_sigma"], len(terms))
    terms["term_id"] = np.arange(len(terms))
    cols = [
        "product_id",
        "title",
        "text",
        "price",
        "cogs",
        "referral_fee",
        "fba_fee",
        "contribution",
        "margin",
        "breakeven_acos",
        "product_effect",
        "product_brand",
    ]
    return catalog[cols], terms
