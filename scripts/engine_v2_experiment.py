"""Engine v2 policy experiment in the ground-truth simulator.

Runs the closed-loop replay (same protocol as ``ppc evaluate``) for a seed range and scenario,
adds a fuller safety measure and writes three tables to ``reports/tables``:

* ``engine_v2_<label>_<scenario>_by_rep.csv``  — policy × replication metrics
* ``engine_v2_<label>_<scenario>_means.csv``   — means over replications
* ``engine_v2_<label>_<scenario>_paired.csv``  — paired profit differences vs ``--best``
  (bootstrap 95 % CI, Wilcoxon signed-rank, Holm-adjusted)

``wrong_actions`` = unsafe actions (NEGATE on a truly profitable / RAISE on a truly unprofitable
term) + LOWER on a truly profitable term + HARVEST of a truly unprofitable term.

Commands used for the committed tables (run ``make all`` first):

    # design phase — development seeds 2000–2009
    uv run python scripts/engine_v2_experiment.py --seed0 2000 --reps 10 --label dev --best v2r \
        --policies full full_asym v2 v2_safe v2r v2r_safe v2_no_relevance v2_low_all \
        v2_norel_all no_uncertainty acos_only fixed_rule no_op oracle
    # confirmation — untouched seeds 3000–3019, design frozen beforehand
    uv run python scripts/engine_v2_experiment.py --seed0 3000 --reps 20 --label confirm
    # sensitivity — untouched seeds 6000–6004
    for s in weak_relevance_link high_noise short_history; do
        uv run python scripts/engine_v2_experiment.py --seed0 6000 --reps 5 --label sensitivity \
            --scenario $s
    done
"""

from __future__ import annotations

import argparse
import copy
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from ppc_optimizer.cli import SENSITIVITY, _redraw_theta
from ppc_optimizer.config import load_config
from ppc_optimizer.evaluation.ablation import holm
from ppc_optimizer.evaluation.policy_eval import score_policy
from ppc_optimizer.paths import PROCESSED, SYNTHETIC, TABLES
from ppc_optimizer.simulation.policies_replay import replay

CONFIRM_POLICIES = ["full", "full_asym", "v2", "v2_safe", "v2_safe_norel", "no_uncertainty",
                    "acos_only", "fixed_rule", "no_op", "oracle"]  # fmt: skip
MEAN_COLS = ["true_profit", "unsafe_actions", "harmful_lower", "bad_harvest", "wrong_actions",
             "direction_accuracy", "abstention_rate", "n_actions", "n_negate", "n_negate_early",
             "constraint_violations"]  # fmt: skip


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--seed0", type=int, required=True)
    p.add_argument("--reps", type=int, required=True)
    p.add_argument("--scenario", default="base", choices=["base", *SENSITIVITY])
    p.add_argument("--label", required=True, help="table name prefix, e.g. dev / confirm")
    p.add_argument("--best", default="v2_safe", help="policy the paired tests compare against")
    p.add_argument("--policies", nargs="+", default=CONFIRM_POLICIES)
    p.add_argument("--out", type=Path, default=TABLES)
    return p.parse_args()


def extra_safety(recs: pd.DataFrame, sim, contrib: pd.Series, disc: float, dcfg: dict) -> dict:
    gt = sim.ground_truth()[["unit_id", "week_start", "theta"]]
    x = recs.merge(gt.rename(columns={"week_start": "date"}), on=["unit_id", "date"], how="left")
    true_ev = x["theta"] * x["product_id"].map(contrib) - x["current_bid"] * disc
    a = x["action"]
    early = x["clicks_8"] < dcfg["evidence"]["min_clicks_negate"]
    return {
        "harmful_lower": int(((a == "LOWER") & (true_ev > 0)).sum()),
        "bad_harvest": int(((a == "HARVEST") & (true_ev < 0)).sum()),
        "n_negate_early": int(((a == "NEGATE") & early).sum()),
    }


def main() -> None:
    args = parse_args()
    dcfg, scfg = load_config("decision.yaml"), load_config("simulator.yaml")
    fcfg = load_config("forecasting.yaml")
    summ = json.loads((TABLES / "forecast_summary.json").read_text())
    catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
    terms = pd.read_parquet(SYNTHETIC / "terms.parquet")
    rel = pd.read_parquet(PROCESSED / "relevance.parquet")
    start = dcfg["evaluation"]["start_week"]
    if args.scenario != "base":  # same perturbations as `ppc sensitivity`
        ov = SENSITIVITY[args.scenario]
        scfg = copy.deepcopy(scfg)
        if "latent_cvr" in ov:
            scfg["latent_cvr"].update(ov["latent_cvr"])
            terms = _redraw_theta(terms, catalog, scfg["latent_cvr"], scfg["seed"])
        if "dynamics" in ov:
            scfg["dynamics"].update(ov["dynamics"])
        start = ov.get("start_week", start)
    contrib = catalog.set_index("product_id")["contribution"]
    disc = float(np.mean(list(scfg["traffic"]["cpc_discount"].values())))

    rows, t0 = [], time.time()
    for r in range(args.reps):
        seed = args.seed0 + r
        res = replay(catalog, terms, rel, scfg, fcfg, dcfg, summ["selected_model"], summ["lgb_rounds"],
                     args.policies, seed, start, dcfg["evaluation"]["horizon_weeks"])  # fmt: skip
        for name, (sim, recs) in res.items():
            m = score_policy(sim, recs, start, catalog, dcfg)
            if len(recs) and "p_hat" in recs:
                m |= extra_safety(recs, sim, contrib, disc, dcfg)
                m["wrong_actions"] = m["unsafe_actions"] + m["harmful_lower"] + m["bad_harvest"]
            rows.append(
                {"policy": name, "replication": r, "seed": seed, "scenario": args.scenario, **m}
            )
        print(f"  {args.scenario} rep {r + 1}/{args.reps} ({time.time() - t0:.0f}s)", flush=True)

    df = pd.DataFrame(rows)
    mean = df.groupby("policy", sort=False)[[c for c in MEAN_COLS if c in df]].mean()
    piv = df.pivot(index="replication", columns="policy", values="true_profit")
    cmp = []
    for other in [p for p in args.policies if p not in (args.best, "no_op", "oracle")]:
        d = piv[args.best] - piv[other]
        bs = np.random.default_rng(0).choice(d.to_numpy(), (5000, len(d))).mean(1)
        cmp.append({f"{args.best}_minus": other, "mean_diff": d.mean(),
                    "ci95": f"[{np.percentile(bs, 2.5):.0f}, {np.percentile(bs, 97.5):.0f}]",
                    "wins": f"{(d > 0).sum()}/{len(d)}",
                    "p": stats.wilcoxon(d).pvalue if (d != 0).any() else 1.0})  # fmt: skip
    cmp = pd.DataFrame(cmp)
    cmp["p_holm"] = holm(cmp["p"].tolist())

    stem = f"engine_v2_{args.label}_{args.scenario}"
    args.out.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out / f"{stem}_by_rep.csv", index=False)
    mean.to_csv(args.out / f"{stem}_means.csv")
    cmp.to_csv(args.out / f"{stem}_paired.csv", index=False)
    print(f"\n### {args.scenario}, seeds {args.seed0}..{args.seed0 + args.reps - 1}\n")
    print(mean.round(3).to_string())
    print(f"\n{args.best} vs others (true profit, paired):")
    print(cmp.round(4).to_string(index=False))
    assert df["constraint_violations"].sum() == 0, "constraint violations in replay"


if __name__ == "__main__":
    main()
