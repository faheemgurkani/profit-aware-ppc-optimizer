"""M4: LightGBM with the ``cross_entropy`` objective (labels in [0, 1], weight = clicks) (T-A9).

Optional M5: XGBoost ``reg:logistic`` with the same weights.
"""

from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd


class LightGBMCVR:
    name = "M4_lightgbm"

    def __init__(self, features: list[str], params: dict, seed: int = 42):
        self.features = features
        self.params = params
        self.seed = seed
        self.booster: lgb.Booster | None = None
        self.best_iteration: int | None = None

    def _ds(self, df: pd.DataFrame, ref: lgb.Dataset | None = None) -> lgb.Dataset:
        d = df[df["has_target"]]
        return lgb.Dataset(
            d[self.features].astype(float),
            label=d["cvr_t"].clip(0, 1).to_numpy(),
            weight=d["clicks_t"].to_numpy(float),
            reference=ref,
            free_raw_data=False,
        )

    def fit(
        self,
        train: pd.DataFrame,
        valid: pd.DataFrame | None = None,
        n_estimators: int | None = None,
    ) -> LightGBMCVR:
        p = self.params
        params = {
            "objective": "cross_entropy",
            "learning_rate": p.get("learning_rate", 0.05),
            "num_leaves": p.get("num_leaves", 31),
            "min_data_in_leaf": p.get("min_data_in_leaf", 50),
            "feature_fraction": p.get("feature_fraction", 0.8),
            "bagging_fraction": p.get("bagging_fraction", 0.8),
            "bagging_freq": 1,
            "lambda_l2": p.get("lambda_l2", 1.0),
            "seed": self.seed,
            "deterministic": True,
            "num_threads": p.get("num_threads", 4),
            "verbosity": -1,
        }
        dtrain = self._ds(train)
        rounds = n_estimators or p.get("n_estimators", 2000)
        if valid is not None and valid["has_target"].any():
            dvalid = self._ds(valid, dtrain)
            self.booster = lgb.train(
                params, dtrain, num_boost_round=rounds, valid_sets=[dvalid],
                callbacks=[lgb.early_stopping(p.get("early_stopping_rounds", 100), verbose=False)],
            )  # fmt: skip
            self.best_iteration = self.booster.best_iteration
        else:
            self.booster = lgb.train(params, dtrain, num_boost_round=rounds)
            self.best_iteration = rounds
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return self.booster.predict(
            df[self.features].astype(float), num_iteration=self.best_iteration
        )


def fit_lightgbm(X_train, y_train, w_train, X_val, y_val, w_val, cfg: dict) -> object:
    """Functional wrapper (API stability): returns a fitted ``LightGBMCVR``."""
    tr = X_train.assign(cvr_t=y_train, clicks_t=w_train, has_target=np.asarray(w_train) > 0)
    va = X_val.assign(cvr_t=y_val, clicks_t=w_val, has_target=np.asarray(w_val) > 0)
    return LightGBMCVR(list(X_train.columns), cfg).fit(tr, va)
