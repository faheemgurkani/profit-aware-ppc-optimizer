"""M3: click-weighted L2 logistic regression on aggregated binomial targets (T-A8).

Each training row (orders_t, clicks_t) is expanded into a positive row with weight orders_t
and a negative row with weight clicks_t − orders_t, which is exactly the binomial likelihood.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

COUNT_COLS_PREFIX = ("clicks_", "impressions_", "orders_", "spend_", "sales_")


def linear_design(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """log1p-transform counts/money, logit-transform rates; keep NaN for the imputer."""
    X = df[features].astype(float).copy()
    for c in features:
        if c.startswith(COUNT_COLS_PREFIX) or c in (
            "clicks_all",
            "orders_all",
            "price",
            "contribution",
        ):
            X[c] = np.log1p(X[c].clip(lower=0))
        elif c.startswith(("cvr_", "eb_mean", "prod_cvr", "global_cvr")) and c != "cvr_delta":
            p = X[c].clip(1e-4, 1 - 1e-4)
            X[c] = np.log(p / (1 - p))
    X["acos_missing"] = df[[c for c in features if c.startswith("acos_")]].isna().mean(axis=1)
    return X.replace([np.inf, -np.inf], np.nan)


class LogisticCVR:
    name = "M3_logistic"

    def __init__(self, features: list[str], C: float = 1.0):
        self.features = features
        self.C = C
        self.model = None

    def fit(self, train: pd.DataFrame) -> LogisticCVR:
        tr = train[train["has_target"]]
        X = linear_design(tr, self.features)
        pos = tr["orders_t"].to_numpy(float)
        neg = (tr["clicks_t"] - tr["orders_t"]).clip(lower=0).to_numpy(float)
        Xx = pd.concat([X, X], ignore_index=True)
        y = np.r_[np.ones(len(X)), np.zeros(len(X))]
        w = np.r_[pos, neg]
        keep = w > 0
        self.model = make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            StandardScaler(),
            LogisticRegression(C=self.C, max_iter=2000),
        )
        self.model.fit(Xx[keep], y[keep], logisticregression__sample_weight=w[keep])
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(linear_design(df, self.features))[:, 1]


def fit_logistic(X: pd.DataFrame, y: np.ndarray, clicks: np.ndarray, cfg: dict) -> object:
    """Functional wrapper kept for API stability: X must already contain ModelTable columns."""
    df = X.assign(
        orders_t=np.asarray(y) * np.asarray(clicks),
        clicks_t=clicks,
        has_target=np.asarray(clicks) > 0,
    )
    return LogisticCVR(list(X.columns), C=cfg.get("C", 1.0)).fit(df)
