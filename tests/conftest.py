import numpy as np
import pandas as pd
import pytest

from ppc_optimizer.config import load_config


@pytest.fixture
def dcfg():
    return load_config("decision.yaml")


@pytest.fixture
def toy_daily():
    """Small synthetic SearchTermDaily: 3 units × 10 weeks with known patterns."""
    rng = np.random.default_rng(0)
    rows = []
    dates = pd.date_range("2026-01-05", periods=70, freq="D")
    for u, (theta, vol) in enumerate([(0.10, 6), (0.02, 3), (0.20, 1)]):
        for d in dates:
            clicks = rng.poisson(vol)
            if clicks == 0:
                continue
            orders = rng.binomial(clicks, theta)
            rows.append(
                {
                    "date": d,
                    "campaign_id": "c1",
                    "ad_group_id": f"ag{u % 2}",
                    "targeting": "*",
                    "match_type": "auto",
                    "search_term": f"term {u}",
                    "product_id": "p1",
                    "impressions": clicks * 50,
                    "clicks": clicks,
                    "spend": round(clicks * 0.8, 2),
                    "orders": orders,
                    "units": orders,
                    "sales": orders * 25.0,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def toy_products():
    return pd.DataFrame(
        {"product_id": ["p1"], "price": [25.0], "contribution": [8.25], "margin": [0.33]}
    )
