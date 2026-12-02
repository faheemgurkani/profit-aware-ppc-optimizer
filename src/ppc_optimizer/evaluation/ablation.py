"""Policy comparison and ablations over replications (T-C7, T-C8). Protocol §4–5."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ppc_optimizer.evaluation.policy_eval import score_policy
from ppc_optimizer.simulation.policies_replay import replay

POLICIES = [
    "full",
    "no_margin",
    "no_relevance",
    "no_uncertainty",
    "acos_only",
    "fixed_rule",
    "no_op",
    "oracle",
    "full_asym",  # post-hoc exploratory variant (see decision/rules.py)
]


def run_ablations(
    catalog: pd.DataFrame,
    terms: pd.DataFrame,
    relevance: pd.DataFrame | None,
    scfg: dict,
    fcfg: dict,
    dcfg: dict,
    model_name: str,
    lgb_rounds: int | None,
    replications: int,
    start_week: int,
    horizon: int,
    policies: list[str] = POLICIES,
    seed0: int = 1000,
    progress: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (policy × replication metrics, concatenated recommendation logs)."""
    rows, logs = [], []
    for r in range(replications):
        res = replay(catalog, terms, relevance, scfg, fcfg, dcfg, model_name, lgb_rounds, policies,
                     seed0 + r, start_week, horizon)  # fmt: skip
        for name, (sim, recs) in res.items():
            rows.append(
                {
                    "policy": name,
                    "replication": r,
                    **score_policy(sim, recs, start_week, catalog, dcfg),
                }
            )
            if len(recs):
                logs.append(recs.assign(policy=name, replication=r)[
                    ["policy", "replication", "week", "unit_id", "action", "current_bid", "new_bid", "clicks_8", "orders_8"]])  # fmt: skip
        if progress:
            print(f"  replication {r + 1}/{replications} done", flush=True)
    return pd.DataFrame(rows), pd.concat(logs, ignore_index=True) if logs else pd.DataFrame()


def holm(pvals: list[float]) -> list[float]:
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = running
    return adj.tolist()


def summarise(
    results: pd.DataFrame,
    reference: str = "full",
    metrics: tuple[str, ...] = ("true_profit", "unsafe_actions", "abstention_rate", "acos"),
) -> pd.DataFrame:
    """Mean per policy plus paired difference vs ``reference`` (95 % CI, Wilcoxon, Holm-adjusted)."""
    rows = []
    ref = results[results["policy"] == reference].set_index("replication")
    for pol, g in results.groupby("policy", sort=False):
        g = g.set_index("replication")
        row = {"policy": pol}
        for m in metrics:
            row[f"{m}_mean"] = g[m].mean()
        if pol != reference:
            d = (g["true_profit"] - ref["true_profit"]).dropna()
            row["profit_diff_vs_full"] = d.mean()
            se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else np.nan
            row["profit_diff_ci95"] = f"[{d.mean() - 1.96 * se:.0f}, {d.mean() + 1.96 * se:.0f}]"
            row["wilcoxon_p"] = stats.wilcoxon(d).pvalue if len(d) > 1 and np.any(d != 0) else 1.0
        rows.append(row)
    out = pd.DataFrame(rows)
    m = out["wilcoxon_p"].notna()
    out.loc[m, "wilcoxon_p_holm"] = holm(out.loc[m, "wilcoxon_p"].tolist())
    return out
