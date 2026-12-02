"""Deployable forecaster: selected point model + engine interval (hybrid / Beta posterior)."""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from ppc_optimizer.features.build import feature_columns
from ppc_optimizer.forecasting.baselines import BetaBinomialEB
from ppc_optimizer.forecasting.evaluate import make_models
from ppc_optimizer.forecasting.uncertainty import beta_interval, hybrid_interval


class Forecaster:
    def __init__(self, model_name: str, cfg: dict, lgb_rounds: int | None = None):
        self.model_name = model_name
        self.cfg = cfg
        self.lgb_rounds = lgb_rounds
        self.level = 1 - cfg["uncertainty"]["alpha"]
        self.model = None
        self.features: list[str] = []

    def fit(self, table: pd.DataFrame) -> Forecaster:
        usable = table[~table["is_future"] & ~table["is_provisional"]]
        feats = [
            f for f in feature_columns(self.cfg["features"]["windows_weeks"]) if f in table.columns
        ]
        if table["relevance_score"].isna().all():
            feats = [f for f in feats if f != "relevance_score"]
        self.features = feats
        self.model = make_models(self.cfg, feats, self.cfg["seed"], self.lgb_rounds)[
            self.model_name
        ]
        self.model.fit(usable)
        return self

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        a, b = BetaBinomialEB().posterior(df)
        p = np.clip(self.model.predict(df), 1e-5, 1 - 1e-5)
        if self.model_name == "M2_eb":
            lo, hi = beta_interval(a, b, self.level)
        else:
            lo, hi = hybrid_interval(p, a, b, self.level)
        return pd.DataFrame(
            {
                "unit_key": df["unit_key"].to_numpy(),
                "p_hat": p,
                "p_lo": lo,
                "p_hi": hi,
                "model": self.model_name,
            }
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as fh:
            pickle.dump(self, fh)

    @staticmethod
    def load(path: Path) -> Forecaster:
        with open(path, "rb") as fh:
            return pickle.load(fh)
