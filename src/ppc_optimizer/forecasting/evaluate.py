"""Rolling-origin CV, model selection, final holdout and interval coverage (T-A11).

Protocol: docs/03-experiments/experiment-protocol.md §2 and forecasting-design.md §5.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ppc_optimizer.evaluation.metrics import forecast_metrics, per_row_log_loss
from ppc_optimizer.features.build import feature_columns
from ppc_optimizer.forecasting.baselines import BetaBinomialEB, GlobalMean, RollingMean
from ppc_optimizer.forecasting.gbm import LightGBMCVR
from ppc_optimizer.forecasting.linear import LogisticCVR
from ppc_optimizer.forecasting.uncertainty import (
    beta_interval,
    conformal_interval,
    conformal_quantiles,
    hybrid_interval,
)

MODEL_ORDER = ["M0_global", "M1_rolling", "M2_eb", "M3_logistic", "M4_lightgbm"]


def bucket(clicks: np.ndarray, buckets: list[list[int]]) -> np.ndarray:
    out = np.full(len(clicks), "other", dtype=object)
    for lo, hi in buckets:
        out[(clicks >= lo) & (clicks <= hi)] = f"{lo}-{hi}" if hi < 10**5 else f"{lo}+"
    return out


def history_bucket(clicks_8: np.ndarray) -> np.ndarray:
    return np.select(
        [clicks_8 < 5, clicks_8 < 20, clicks_8 < 50], ["h<5", "h5-19", "h20-49"], "h50+"
    )


def rolling_origin_splits(
    weeks: np.ndarray, n_folds: int, min_train_weeks: int, test_weeks: int, val_weeks: int = 2
) -> tuple[list[tuple[np.ndarray, np.ndarray]], np.ndarray]:
    """Return ([(train_weeks, valid_weeks), ...], test_weeks) over sorted target-week indices."""
    weeks = np.sort(np.unique(weeks))
    test = weeks[-test_weeks:]
    rest = weeks[:-test_weeks]
    folds = []
    for k in range(n_folds, 0, -1):
        end = len(rest) - (k - 1) * val_weeks
        val = rest[end - val_weeks : end]
        train = rest[: end - val_weeks]
        if len(train) >= min_train_weeks:
            folds.append((train, val))
    return folds, test


def make_models(cfg: dict, features: list[str], seed: int, lgb_rounds: int | None = None) -> dict:
    m = cfg["models"]
    return {
        "M0_global": GlobalMean(),
        "M1_rolling": RollingMean(m["rolling_mean"]["window_weeks"]),
        "M2_eb": BetaBinomialEB(),
        "M3_logistic": LogisticCVR(features, C=m["logistic"]["C"]),
        "M4_lightgbm": LightGBMCVR(
            features,
            {**m["lightgbm"], **({"n_estimators": lgb_rounds} if lgb_rounds else {})},
            seed,
        ),
    }


def paired_bootstrap(
    ll_a: np.ndarray, ll_b: np.ndarray, clicks: np.ndarray, reps: int, seed: int
) -> tuple[float, float, float]:
    """Mean and 95 % CI of per-click log-loss difference (a − b); positive ⇒ b better."""
    rng = np.random.default_rng(seed)
    n = len(clicks)
    d = ll_a - ll_b
    est = d.sum() / clicks.sum()
    idx = rng.integers(0, n, size=(reps, n))
    boots = d[idx].sum(1) / clicks[idx].sum(1)
    return float(est), float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))


def metrics_table(df: pd.DataFrame, pred_cols: list[str], buckets: list[list[int]]) -> pd.DataFrame:
    rows = []
    df = df.assign(bucket=bucket(df["clicks_t"].to_numpy(), buckets))
    theta = "theta" if "theta" in df else None
    for name in pred_cols:
        for b, g in [("all", df), *list(df.groupby("bucket"))]:
            m = forecast_metrics(g["orders_t"].to_numpy(float), g["clicks_t"].to_numpy(float), g[name].to_numpy(float),
                                 g[theta].to_numpy(float) if theta else None)  # fmt: skip
            rows.append({"model": name, "bucket": b, **m})
    return pd.DataFrame(rows)


@dataclass
class ForecastResult:
    cv_predictions: pd.DataFrame
    cv_metrics: pd.DataFrame
    selection: pd.DataFrame
    selected: str
    test_predictions: pd.DataFrame
    test_metrics: pd.DataFrame
    coverage: pd.DataFrame
    lgb_rounds: int
    extras: dict = field(default_factory=dict)


def select_model(cv: pd.DataFrame, reps: int, seed: int) -> tuple[str, pd.DataFrame]:
    """Simplest model whose log loss beats the current choice significantly overall and is not
    worse on average in the sparsest target bucket (1–4 clicks)."""
    c = cv["clicks_t"].to_numpy(float)
    o = cv["orders_t"].to_numpy(float)
    sparse = cv["clicks_t"].to_numpy() <= 4
    ll = {m: per_row_log_loss(o, c, cv[m].to_numpy(float)) for m in MODEL_ORDER}
    current = MODEL_ORDER[0]
    rows = []
    for cand in MODEL_ORDER[1:]:
        est, lo, hi = paired_bootstrap(ll[current], ll[cand], c, reps, seed)
        d_sparse = (ll[current][sparse] - ll[cand][sparse]).sum() / max(c[sparse].sum(), 1)
        accept = lo > 0 and d_sparse >= 0
        rows.append({"current": current, "candidate": cand, "delta_logloss": est, "ci_low": lo, "ci_high": hi,
                     "delta_sparse_1_4": d_sparse, "accepted": accept})  # fmt: skip
        if accept:
            current = cand
    return current, pd.DataFrame(rows)


def run_forecasting_experiment(
    table: pd.DataFrame, cfg: dict, truth: pd.DataFrame | None = None
) -> ForecastResult:
    seed = cfg["seed"]
    feats = [f for f in feature_columns(cfg["features"]["windows_weeks"]) if f in table.columns]
    if table["relevance_score"].isna().all():
        feats = [f for f in feats if f != "relevance_score"]
    usable = table[~table["is_future"] & ~table["is_provisional"]]
    if truth is not None:
        usable = usable.merge(truth, on=["unit_key", "week"], how="left")
    sp = cfg["split"]
    folds, test_w = rolling_origin_splits(usable.loc[usable["has_target"], "week_idx"].to_numpy(),
                                          sp["n_folds"], sp["min_train_weeks"], sp["test_weeks"])  # fmt: skip
    preds, rounds = [], []
    for k, (tr_w, va_w) in enumerate(folds):
        tr = usable[usable["week_idx"].isin(tr_w)]
        va = usable[usable["week_idx"].isin(va_w)]
        models = make_models(cfg, feats, seed)
        out = va[va["has_target"]].copy()
        for name, mdl in models.items():
            if name == "M4_lightgbm":
                mdl.fit(tr, va)
                rounds.append(mdl.best_iteration)
            else:
                mdl.fit(tr)
            out[name] = mdl.predict(out)
        out["fold"] = k
        preds.append(out)
    cv = pd.concat(preds, ignore_index=True)
    ev = cfg["evaluation"]
    cv_metrics = metrics_table(cv, MODEL_ORDER, ev["click_buckets"])
    selected, selection = select_model(cv, ev["bootstrap_reps"], seed)

    # final refit on everything before the test block; test evaluated once
    lgb_rounds = int(np.median(rounds)) if rounds else cfg["models"]["lightgbm"]["n_estimators"]
    tr = usable[usable["week_idx"] < test_w.min()]
    te = usable[usable["week_idx"].isin(test_w)]
    final = make_models(cfg, feats, seed, lgb_rounds)
    te_out = te.copy()
    for name, mdl in final.items():
        mdl.fit(tr)
        te_out[name] = mdl.predict(te_out)
    te_t = te_out[te_out["has_target"]]
    test_metrics = metrics_table(te_t, MODEL_ORDER, ev["click_buckets"])

    # intervals on the test block
    level = 1 - cfg["uncertainty"]["alpha"]
    a, b = final["M2_eb"].posterior(te_out)
    te_out["p_hat"] = te_out[selected]
    te_out["beta_lo"], te_out["beta_hi"] = beta_interval(a, b, level)
    te_out["p_lo"], te_out["p_hi"] = (
        (te_out["beta_lo"], te_out["beta_hi"])
        if selected == "M2_eb"
        else hybrid_interval(te_out["p_hat"], a, b, level)
    )
    calib = cv[cv["fold"] == cv["fold"].max()]
    qs = conformal_quantiles(calib[selected].to_numpy(), calib["cvr_t"].to_numpy(), calib["clicks_t"].to_numpy(),
                             history_bucket(calib["clicks_8"].to_numpy()), cfg["uncertainty"]["alpha"])  # fmt: skip
    hb = history_bucket(te_out["clicks_8"].to_numpy())
    te_out["conf_lo"], te_out["conf_hi"] = conformal_interval(
        te_out["p_hat"], te_out["clicks_t"], hb, qs
    )
    cov = []
    tt = te_out[te_out["has_target"]].assign(hb=hb[te_out["has_target"].to_numpy()])
    for g, d in [("all", tt), *list(tt.groupby("hb"))]:
        row = {"history_bucket": g, "n": len(d),
               "conformal_cov_observed": float(((d["cvr_t"] >= d["conf_lo"]) & (d["cvr_t"] <= d["conf_hi"])).mean()),
               "width_engine": float((d["p_hi"] - d["p_lo"]).mean())}  # fmt: skip
        if "theta" in d:
            row["beta_cov_theta"] = float(
                ((d["theta"] >= d["beta_lo"]) & (d["theta"] <= d["beta_hi"])).mean()
            )
            row["engine_cov_theta"] = float(
                ((d["theta"] >= d["p_lo"]) & (d["theta"] <= d["p_hi"])).mean()
            )
        cov.append(row)
    return ForecastResult(cv, cv_metrics, selection, selected, te_out, test_metrics, pd.DataFrame(cov), lgb_rounds,
                          {"features": feats, "final_models": final, "conformal_q": qs})  # fmt: skip


def evaluate_forecasts(
    df: pd.DataFrame, pred_cols: list[str], buckets: list[list[int]]
) -> pd.DataFrame:
    """Metrics table: model × click bucket × metric."""
    return metrics_table(df, pred_cols, buckets)
