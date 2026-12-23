"""Assemble the modelling table: features up to week t−1, target in week t (T-A6).

Spec: docs/02-design/data-schema.md §2 (ModelTable) and forecasting-design.md §2.
Rows exist for every unit already seen (≥1 click) before week t. Rows whose target week has
zero clicks are kept (``has_target = False``) so the engine still gets predictions; they are
excluded from losses. One extra *future* week (index = n_weeks) is appended for live scoring.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ppc_optimizer.data.cleaning import to_weekly
from ppc_optimizer.data.schema import TERM_KEY, unit_key
from ppc_optimizer.features.windows import dense_panel, prefix, window_sum
from ppc_optimizer.forecasting.baselines import fit_beta_prior

ADDITIVE = ["clicks", "impressions", "orders", "spend", "sales"]
WINDOWS = [1, 2, 4, 8]
EB_WINDOW = 8


def _safe_div(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1), np.nan)


def feature_columns(windows: list[int] = WINDOWS) -> list[str]:
    cols = []
    for w in windows:
        cols += [f"clicks_{w}", f"impressions_{w}", f"orders_{w}", f"spend_{w}", f"sales_{w}"]
        cols += [f"cvr_{w}", f"ctr_{w}", f"cpc_{w}", f"acos_{w}"]
    cols += ["clicks_all", "orders_all", "cvr_all", "term_age_weeks", "spend_trend", "cvr_delta"]
    cols += ["is_exact", "price", "contribution", "margin", "relevance_score"]
    cols += ["eb_alpha", "eb_beta", "eb_mean", "prod_cvr_8", "global_cvr_8"]
    return cols


def build_model_table(
    daily: pd.DataFrame,
    products: pd.DataFrame,
    relevance: pd.DataFrame | None,
    cfg: dict,
    include_future: bool = True,
    only_future: bool = False,
) -> pd.DataFrame:
    """One row per (unit, target week t) with features from weeks < t and target in week t."""
    windows = cfg.get("features", {}).get("windows_weeks", WINDOWS)
    weekly = to_weekly(daily)
    units, weeks, arr = dense_panel(weekly, TERM_KEY, ADDITIVE)
    prod_of_unit = units.merge(
        weekly[[*TERM_KEY, "product_id"]].drop_duplicates(TERM_KEY), on=TERM_KEY
    )["product_id"]
    units["product_id"] = prod_of_unit.to_numpy()
    n_u, n_w = arr["clicks"].shape
    n_t = n_w + (1 if include_future else 0)
    if include_future:
        arr = {k: np.concatenate([v, np.zeros((n_u, 1))], axis=1) for k, v in arr.items()}
        weeks = weeks.append(pd.DatetimeIndex([weeks[-1] + pd.Timedelta(days=7)]))

    cs = {k: prefix(v) for k, v in arr.items()}
    seen = cs["clicks"] > 0  # seen[:, t] = any click before week t
    first = np.where(seen.any(1), seen.argmax(1), n_t + 1)
    rows, t = np.nonzero(seen[:, :n_t])
    t = t.astype(int)
    if only_future:  # live scoring: only the upcoming week (much faster for weekly replay)
        keep = t == n_t - 1
        rows, t = rows[keep], t[keep]

    out = units.iloc[rows][[*TERM_KEY, "product_id"]].reset_index(drop=True)
    keys = unit_key(units)
    out["unit_key"] = keys.to_numpy()[rows]
    out["week"] = weeks[t]
    out["week_idx"] = t
    for w in windows:
        s = {k: window_sum(cs[k], t, w, rows) for k in ADDITIVE}
        for k in ADDITIVE:
            out[f"{k}_{w}"] = s[k]
        out[f"cvr_{w}"] = _safe_div(s["orders"], s["clicks"])
        out[f"ctr_{w}"] = _safe_div(s["clicks"], s["impressions"])
        out[f"cpc_{w}"] = _safe_div(s["spend"], s["clicks"])
        out[f"acos_{w}"] = _safe_div(s["spend"], s["sales"])
    out["clicks_all"] = cs["clicks"][rows, t]
    out["orders_all"] = cs["orders"][rows, t]
    out["cvr_all"] = _safe_div(out["orders_all"].to_numpy(), out["clicks_all"].to_numpy())
    out["term_age_weeks"] = t - first[rows]
    sp = [window_sum(cs["spend"], t - k, 1, rows) for k in range(4)]  # spend of weeks t-1..t-4
    out["spend_trend"] = (sp[0] + sp[1] - sp[2] - sp[3]) / 4.0
    out["cvr_delta"] = out[f"cvr_{windows[0]}"] - out[f"cvr_{windows[-1]}"]
    out["is_exact"] = (out["match_type"] == "exact").astype(int)

    prod = products.set_index("product_id")
    for c in ["price", "contribution", "margin"]:
        out[c] = out["product_id"].map(prod[c]).astype(float)
    if relevance is not None and len(relevance):
        rel = relevance.drop_duplicates(["product_id", "search_term"]).set_index(
            ["product_id", "search_term"]
        )["relevance_score"]
        idx = pd.MultiIndex.from_frame(out[["product_id", "search_term"]])
        out["relevance_score"] = rel.reindex(idx).to_numpy()
    else:
        out["relevance_score"] = np.nan

    # targets (week t) — assigned positionally before any merge
    out["clicks_t"] = arr["clicks"][rows, t]
    out["orders_t"] = arr["orders"][rows, t]
    out["cvr_t"] = _safe_div(out["orders_t"].to_numpy(), out["clicks_t"].to_numpy())

    # as-of empirical-Bayes priors per product (only weeks < t are used)
    o8 = window_sum(cs["orders"], t, EB_WINDOW, rows)
    k8 = window_sum(cs["clicks"], t, EB_WINDOW, rows)
    out["_o8"], out["_k8"] = o8, k8
    pri = []
    for wk, g in out.groupby("week_idx"):
        ga, gb = fit_beta_prior(g["_o8"].to_numpy(), g["_k8"].to_numpy())
        for pid, gp in g.groupby("product_id"):
            a, b = fit_beta_prior(gp["_o8"].to_numpy(), gp["_k8"].to_numpy(), fallback=(ga, gb))
            pri.append(
                (
                    wk,
                    pid,
                    a,
                    b,
                    gp["_o8"].sum() / max(gp["_k8"].sum(), 1),
                    g["_o8"].sum() / max(g["_k8"].sum(), 1),
                )
            )
    pri = pd.DataFrame(
        pri, columns=["week_idx", "product_id", "eb_alpha", "eb_beta", "prod_cvr_8", "global_cvr_8"]
    )
    out = out.merge(pri, on=["week_idx", "product_id"], how="left")
    rel_thr = cfg.get("features", {}).get("eb_prior_relevance_threshold")
    if rel_thr is not None and out["relevance_score"].notna().any():
        # relevance-informed prior (engine v2r): one prior per (product, relevant / not relevant)
        # stratum, falling back to the product prior when a stratum is too small to fit.
        hi = (out["relevance_score"].fillna(0.5) >= rel_thr).to_numpy()
        for _wk, g in out.groupby("week_idx"):
            for (_pid, _h), gs in g.groupby([g["product_id"], hi[g.index]]):
                fb = (gs["eb_alpha"].iloc[0], gs["eb_beta"].iloc[0])
                a, b = fit_beta_prior(gs["_o8"].to_numpy(), gs["_k8"].to_numpy(), fallback=fb)
                out.loc[gs.index, ["eb_alpha", "eb_beta"]] = (a, b)
    out["eb_mean"] = (out["eb_alpha"] + out["_o8"]) / (
        out["eb_alpha"] + out["eb_beta"] + out["_k8"]
    )
    out = out.drop(columns=["_o8", "_k8"])
    out["has_target"] = out["clicks_t"] > 0
    last_complete = daily["date"].max() - pd.Timedelta(days=6)
    out["is_future"] = out["week_idx"] >= n_w
    out["is_provisional"] = (out["week"] >= last_complete.normalize()) & ~out["is_future"]
    return out
