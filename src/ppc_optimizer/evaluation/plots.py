"""Matplotlib figures for the report (saved to reports/figures, 200 dpi)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ppc_optimizer.evaluation.calibration import reliability_table  # noqa: E402
from ppc_optimizer.evaluation.reporting import figure_path  # noqa: E402

PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6", "#9D755D"]
SIM = "SIMULATED DATA"


def _save(fig, name: str) -> str:
    p = figure_path(name)
    fig.tight_layout()
    fig.savefig(p, dpi=200)
    plt.close(fig)
    return str(p)


def reliability_plot(df: pd.DataFrame, models: list[str], name: str) -> str:
    fig, ax = plt.subplots(figsize=(5.5, 5))
    hi = 0.0
    for i, m in enumerate(models):
        t = reliability_table(
            df["cvr_t"].to_numpy(), df[m].to_numpy(), df["clicks_t"].to_numpy(float), 10
        )
        ax.plot(t["pred"], t["obs"], "o-", color=PALETTE[i % 8], label=m, ms=4)
        hi = max(hi, t["pred"].max(), t["obs"].max())
    ax.plot([0, hi], [0, hi], "--", color="grey", lw=1)
    ax.set_xlabel("Predicted CVR (click-weighted bin mean)")
    ax.set_ylabel("Observed CVR")
    ax.set_title(f"Reliability diagram — test weeks ({SIM})", fontsize=10)
    ax.legend(fontsize=8)
    return _save(fig, name)


def metric_by_bucket(metrics: pd.DataFrame, metric: str, name: str, title: str) -> str:
    piv = metrics.pivot(index="bucket", columns="model", values=metric)
    order = [b for b in ["1-4", "5-19", "20+", "all"] if b in piv.index]
    piv = piv.loc[order]
    fig, ax = plt.subplots(figsize=(7, 4))
    w = 0.8 / piv.shape[1]
    x = np.arange(len(piv))
    for i, m in enumerate(piv.columns):
        ax.bar(x + i * w, piv[m], width=w, color=PALETTE[i % 8], label=m)
    ax.set_xticks(
        x + w * (piv.shape[1] - 1) / 2, [f"{b} clicks" if b != "all" else "all" for b in piv.index]
    )
    ax.set_ylabel(metric)
    ax.set_title(f"{title} ({SIM})", fontsize=10)
    ax.legend(fontsize=7, ncol=3)
    return _save(fig, name)


def profit_distribution(results: pd.DataFrame, name: str) -> str:
    pols = list(dict.fromkeys(results["policy"]))
    fig, ax = plt.subplots(figsize=(8, 4))
    data = [results.loc[results["policy"] == p, "true_profit"].to_numpy() for p in pols]
    ax.boxplot(data, tick_labels=pols, showmeans=True)
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_ylabel("True contribution profit over horizon ($)")
    ax.set_title(f"Policy comparison across replications ({SIM})", fontsize=10)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    return _save(fig, name)


def unsafe_vs_profit(summary: pd.DataFrame, name: str) -> str:
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for i, r in enumerate(summary.itertuples()):
        ax.scatter(r.unsafe_actions_mean, r.true_profit_mean, color=PALETTE[i % 8], s=60)
        ax.annotate(
            r.policy,
            (r.unsafe_actions_mean, r.true_profit_mean),
            fontsize=8,
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax.set_xlabel("Unsafe actions per replication (mean)")
    ax.set_ylabel("True profit (mean, $)")
    ax.set_title(f"Profit vs unsafe actions ({SIM})", fontsize=10)
    return _save(fig, name)


def bar(series: pd.Series, name: str, title: str, ylabel: str) -> str:
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(series.index.astype(str), series.to_numpy(), color=PALETTE[: len(series)])
    ax.set_title(title, fontsize=10)
    ax.set_ylabel(ylabel)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    return _save(fig, name)


def hist(
    values: np.ndarray, name: str, title: str, xlabel: str, bins: int = 40, logy: bool = False
) -> str:
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.hist(values, bins=bins, color=PALETTE[0])
    if logy:
        ax.set_yscale("log")
    ax.set_title(title, fontsize=10)
    ax.set_xlabel(xlabel)
    return _save(fig, name)
