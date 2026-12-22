"""Diagnose the original engine: why it abstains so often and why relevance gates cost profit.

Replays the simulator on development seeds (default 2000–2004), joins every decision to the
simulator's true conversion rate and prints: the abstention breakdown (click gate vs interval
width), how often the interval was already confident on abstained terms, how informative the
relevance score is for sparse vs data-rich terms, and where `full` and `no_relevance` disagree.
The key numbers are also written to ``reports/tables/engine_v2_diagnosis.csv`` (used by the report).

    uv run python scripts/engine_v2_diagnose.py --seed0 2000 --reps 5
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ppc_optimizer.config import load_config
from ppc_optimizer.paths import PROCESSED, SYNTHETIC, TABLES
from ppc_optimizer.simulation.policies_replay import replay

POLICIES = ["full", "no_relevance", "no_uncertainty", "oracle"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--seed0", type=int, default=2000)
    p.add_argument("--reps", type=int, default=5)
    p.add_argument("--save", type=Path, default=None, help="optional parquet of all decisions")
    p.add_argument("--out", type=Path, default=TABLES / "engine_v2_diagnosis.csv")
    args = p.parse_args()

    dcfg, scfg = load_config("decision.yaml"), load_config("simulator.yaml")
    fcfg = load_config("forecasting.yaml")
    summ = json.loads((TABLES / "forecast_summary.json").read_text())
    catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
    terms = pd.read_parquet(SYNTHETIC / "terms.parquet")
    rel = pd.read_parquet(PROCESSED / "relevance.parquet")
    contrib = catalog.set_index("product_id")["contribution"]
    disc = float(np.mean(list(scfg["traffic"]["cpc_discount"].values())))
    ev_cfg = dcfg["evidence"]

    parts = []
    for seed in range(args.seed0, args.seed0 + args.reps):
        res = replay(catalog, terms, rel, scfg, fcfg, dcfg, summ["selected_model"], summ["lgb_rounds"],
                     POLICIES, seed, dcfg["evaluation"]["start_week"], dcfg["evaluation"]["horizon_weeks"])  # fmt: skip
        for name, (sim, recs) in res.items():
            gt = sim.ground_truth()[["unit_id", "week_start", "theta", "esci_label"]]
            r = recs.merge(
                gt.rename(columns={"week_start": "date"}), on=["unit_id", "date"], how="left"
            )
            r["true_ev"] = r["theta"] * r["product_id"].map(contrib) - r["current_bid"] * disc
            parts.append(r.assign(policy=name, seed=seed))
    df = pd.concat(parts, ignore_index=True)
    if args.save:
        df.assign(reason_codes=df["reason_codes"].map(",".join)).to_parquet(args.save)

    full = df[df["policy"] == "full"]
    print("== FULL: action mix")
    print(full["action"].value_counts(normalize=True).round(3).to_string())

    ab = full[full["action"] == "COLLECT_MORE_DATA"]
    few = ab["clicks_8"] < ev_cfg["min_clicks_bid_change"]
    wide = (ab["p_hi"] - ab["p_lo"]) > ev_cfg["max_interval_width"]
    print(f"\n== abstentions n={len(ab)}: click gate only {(few & ~wide).mean():.2f}, "
          f"width only {(~few & wide).mean():.2f}, both {(few & wide).mean():.2f}")  # fmt: skip
    print(
        "clicks_8 quartiles among abstained:", ab["clicks_8"].quantile([0.25, 0.5, 0.75]).to_dict()
    )
    neg, pos = ab[ab["ev_click_hi"] < 0], ab[ab["ev_click_lo"] > 0]
    key = {
        "seeds": f"{args.seed0}-{args.seed0 + args.reps - 1}",
        "abstention_rate": (full["action"] == "COLLECT_MORE_DATA").mean(),
        "abstain_share_click_gate": few.mean(),
        "abstain_median_clicks": ab["clicks_8"].median(),
        "abstain_confident_unprofitable_n": len(neg),
        "abstain_confident_unprofitable_correct": (neg["true_ev"] < 0).mean(),
        "abstain_confident_profitable_n": len(pos),
        "abstain_confident_profitable_correct": (pos["true_ev"] > 0).mean(),
    }
    print(
        f"interval already confident-unprofitable n={len(neg)}: truly unprofitable {(neg['true_ev'] < 0).mean():.2f}"
    )
    print(
        f"interval already confident-profitable   n={len(pos)}: truly profitable   {(pos['true_ev'] > 0).mean():.2f}"
    )

    print("\n== relevance as a signal of true profitability, by data volume")
    f2 = full.dropna(subset=["relevance_score", "true_ev"])
    for label, m in [
        ("clicks_8 < 15", f2["clicks_8"] < 15),
        ("clicks_8 >= 15", f2["clicks_8"] >= 15),
    ]:
        g = f2[m]
        y = g["true_ev"] > 0
        key[f"auc_relevance_{'sparse' if '<' in label else 'rich'}"] = roc_auc_score(
            y, g["relevance_score"]
        )
        print(f"{label:15s} n={len(g):6d}  AUC relevance={roc_auc_score(y, g['relevance_score']):.3f}  "
              f"AUC p_hat={roc_auc_score(y, g['p_hat']):.3f}  AUC ev_click={roc_auc_score(y, g['ev_click']):.3f}")  # fmt: skip
    print("\n== true profitability by ESCI label")
    print(f2.groupby("esci_label").agg(n=("true_ev", "size"), share_profitable=("true_ev", lambda s: (s > 0).mean()),
                                       mean_relevance=("relevance_score", "mean")).round(3).to_string())  # fmt: skip

    print("\n== full vs no_relevance: decisions that differ on identical unit-weeks")
    k = ["seed", "unit_id", "date"]
    a = full.set_index(k)[["action", "true_ev", "relevance_score"]]
    b = (
        df[df["policy"] == "no_relevance"]
        .set_index(k)[["action"]]
        .rename(columns={"action": "action_norel"})
    )
    d = a.join(b, how="inner")
    d = d[d["action"] != d["action_norel"]]
    extra = d[(d["action"] == "LOWER") & (d["action_norel"] == "NEGATE")]
    key["extra_negations_without_veto_n"] = len(extra)
    key["extra_negations_without_veto_correct"] = (extra["true_ev"] < 0).mean()
    key["mean_relevance_label_I"] = f2.loc[f2["esci_label"] == "I", "relevance_score"].mean()
    print(d.groupby(["action", "action_norel"]).agg(n=("true_ev", "size"), share_profitable=("true_ev", lambda s: (s > 0).mean()),
                                                     mean_relevance=("relevance_score", "mean")).round(3).to_string())  # fmt: skip
    pd.Series(key, name="value").rename_axis("metric").to_csv(args.out)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
