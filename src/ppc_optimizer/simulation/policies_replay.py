"""Closed-loop policy replay inside the simulator (T-C6). Design: simulator-design.md §5.

For each replication: simulate ``start_week`` weeks of history (seller drift), fit the
forecaster on that history only, snapshot the simulator, then let every policy run the same
``horizon`` weeks from the identical snapshot (common random numbers).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from ppc_optimizer.data.schema import unit_key
from ppc_optimizer.decision.baselines import acos_rule_policy, fixed_rule_policy, no_op_policy
from ppc_optimizer.decision.engine import build_decision_table, recommend
from ppc_optimizer.features.build import build_model_table
from ppc_optimizer.forecasting.forecaster import Forecaster
from ppc_optimizer.simulation.simulator import Simulator

ENGINE_POLICIES = (
    "full",
    "no_margin",
    "no_relevance",
    "no_uncertainty",
    "oracle",
    "full_asym",
    "v2",
    "v2_no_relevance",
    "v2_low_all",
    "v2_safe",
    "v2r",
    "v2r_safe",
    "v2_norel_all",
    "v2_safe_norel",
)
# forecaster variant per policy: "relprior" = relevance-informed EB prior (engine v2r),
# "norel" = no relevance anywhere in the forecaster (feature and prior removed)
FORECAST_VARIANT = {
    "v2r": "relprior",
    "v2r_safe": "relprior",
    "v2_norel_all": "norel",
    "v2_safe_norel": "norel",
}


def _variant_inputs(variant: str, relevance, fcfg: dict, dcfg: dict):
    if variant == "relprior":
        f = {**fcfg, "features": {**fcfg["features"],
             "eb_prior_relevance_threshold": dcfg["engine_v2"]["relevance_threshold"]}}  # fmt: skip
        return relevance, f
    if variant == "norel":
        return None, fcfg
    return relevance, fcfg


BASELINES = {"acos_only": acos_rule_policy, "fixed_rule": fixed_rule_policy, "no_op": no_op_policy}


def make_policy(
    name: str,
    sim: Simulator,
    forecaster: Forecaster,
    catalog: pd.DataFrame,
    relevance: pd.DataFrame | None,
    fcfg: dict,
    dcfg: dict,
    log: list[pd.DataFrame],
) -> Callable:
    relevance, fcfg = _variant_inputs(FORECAST_VARIANT.get(name, "default"), relevance, fcfg, dcfg)

    def policy(obs: pd.DataFrame, units: pd.DataFrame, date: pd.Timestamp) -> pd.DataFrame:
        table = build_model_table(
            obs, catalog, relevance, fcfg, include_future=True, only_future=True
        )
        if name == "oracle":
            th = pd.DataFrame(
                {
                    "unit_key": unit_key(sim.units),
                    "p_hat": sim.theta[sim.units["term_id"].to_numpy()],
                }
            )
            fc = th.assign(p_lo=th["p_hat"], p_hi=th["p_hat"])
        elif name in ENGINE_POLICIES:
            fc = forecaster.predict(table)
        else:
            fc = pd.DataFrame(
                {"unit_key": table["unit_key"], "p_hat": np.nan, "p_lo": np.nan, "p_hi": np.nan}
            )
        dt = build_decision_table(table, fc, units, catalog)
        if name in BASELINES:
            recs = BASELINES[name](dt, dcfg)
        else:
            recs = recommend(dt, dcfg, ablation=name, explain=False)
        recs = recs.assign(week=sim.week, date=date)
        log.append(recs)
        return recs[recs["action"].isin(["RAISE", "LOWER", "NEGATE", "HARVEST"])][
            ["unit_id", "action", "new_bid"]
        ]

    return policy


def replay(
    catalog: pd.DataFrame,
    terms: pd.DataFrame,
    relevance: pd.DataFrame | None,
    scfg: dict,
    fcfg: dict,
    dcfg: dict,
    model_name: str,
    lgb_rounds: int | None,
    policies: list[str],
    seed: int,
    start_week: int,
    horizon: int,
) -> dict[str, tuple[Simulator, pd.DataFrame]]:
    """Run every policy from the same snapshot; return {policy: (simulator, recommendation log)}."""
    base = Simulator(catalog, terms, scfg, seed=seed)
    base.run(start_week)
    hist = base.observed(as_of=base.current_date() - pd.Timedelta(days=1))
    forecasters: dict[str, Forecaster] = {}
    for v in {FORECAST_VARIANT.get(n, "default") for n in policies}:
        rel_v, fcfg_v = _variant_inputs(v, relevance, fcfg, dcfg)
        table = build_model_table(hist, catalog, rel_v, fcfg_v)
        forecasters[v] = Forecaster(model_name, fcfg_v, lgb_rounds).fit(table)
    out = {}
    for name in policies:
        sim = base.copy()
        log: list[pd.DataFrame] = []
        forecaster = forecasters[FORECAST_VARIANT.get(name, "default")]
        pol = make_policy(name, sim, forecaster, catalog, relevance, fcfg, dcfg, log)
        sim.run(horizon, policy=pol, policy_start_week=start_week)
        out[name] = (sim, pd.concat(log, ignore_index=True) if log else pd.DataFrame())
    return out
