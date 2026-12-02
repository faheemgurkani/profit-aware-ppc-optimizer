"""Ground-truth PPC simulator (T-A4). Design: docs/02-design/simulator-design.md.

The :class:`Simulator` keeps mutable campaign state (bids, active units, latent CVRs) and
advances one week at a time, optionally letting a *policy* act at each week boundary.
Latent dynamics use RNG streams that depend only on (seed, week), so every policy sees the
same CVR paths and approximately the same traffic draws (common random numbers).
"""

from __future__ import annotations

import copy
from collections.abc import Callable

import numpy as np
import pandas as pd

from ppc_optimizer.data.report_adapter import stable_id
from ppc_optimizer.simulation.market import simulate_day

Policy = Callable[[pd.DataFrame, pd.DataFrame, pd.Timestamp], pd.DataFrame]
REPORT_COLS = [
    "date", "campaign_id", "campaign_name", "ad_group_id", "ad_group_name", "targeting", "match_type",
    "search_term", "product_id", "impressions", "clicks", "spend", "orders", "units", "sales",
]  # fmt: skip


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def _expit(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def build_units(
    catalog: pd.DataFrame, terms: pd.DataFrame, cfg: dict, rng: np.random.Generator
) -> pd.DataFrame:
    """Two potential units per term: an auto target and an exact keyword (initially some active)."""
    c = cfg["campaigns"]
    cat = catalog.set_index("product_id")
    rows = []
    for kind in ("auto", "exact"):
        u = terms[["term_id", "product_id", "search_term", "esci_label"]].copy()
        short = u["product_id"].map(cat["title"]).str.slice(0, 30).str.strip()
        u["campaign_name"] = "SP | " + short + " | " + u["product_id"]
        u["ad_group_name"] = u["campaign_name"] + (" | auto" if kind == "auto" else " | exact")
        if kind == "auto":
            u["targeting"] = np.where(
                u["esci_label"].isin(["E", "S"]), "close-match", "loose-match"
            )
            u["match_type"] = "auto"
        else:
            u["targeting"] = u["search_term"]
            u["match_type"] = "exact"
        u["kind"] = kind
        rows.append(u)
    units = pd.concat(rows, ignore_index=True)
    units["campaign_id"] = units["campaign_name"].map(lambda x: stable_id(x, "cmp"))
    units["ad_group_id"] = units["ad_group_name"].map(lambda x: stable_id(x, "ag"))
    units["unit_id"] = np.arange(len(units))
    n = len(terms)
    lo, hi = c["initial_bid"]["low"], c["initial_bid"]["high"]
    units["bid"] = np.round(rng.uniform(lo, hi, len(units)), 2)
    es = units["esci_label"].isin(["E", "S"]).to_numpy()
    exact_on = (
        (units["kind"] == "exact").to_numpy()
        & es
        & (rng.random(len(units)) < c["initial_exact_share"])
    )
    units["active"] = (units["kind"] == "auto").to_numpy() | exact_on
    units["negated"] = False
    units["seller_protected"] = exact_on  # seller-created exact keywords are never auto-negated
    assert len(units) == 2 * n
    return units


class Simulator:
    """Week-by-week simulator with optional policy control."""

    def __init__(self, catalog: pd.DataFrame, terms: pd.DataFrame, cfg: dict, seed: int):
        self.cfg = cfg
        self.seed = seed
        self.catalog = catalog.reset_index(drop=True)
        self.terms = terms.reset_index(drop=True)
        rng = np.random.default_rng([seed, 999])
        self.units = build_units(self.catalog, self.terms, cfg, rng)
        camps = self.units["campaign_id"].unique()
        self.campaigns = pd.DataFrame({"campaign_id": camps})
        b = cfg["campaigns"]["daily_budget"]
        self.campaigns["daily_budget"] = np.round(rng.uniform(b["low"], b["high"], len(camps)), 0)
        self._camp_idx = pd.Categorical(self.units["campaign_id"], categories=camps).codes.astype(
            int
        )
        cat = self.catalog.set_index("product_id")
        self._price = self.units["product_id"].map(cat["price"]).to_numpy(float)
        self._contrib = self.units["product_id"].map(cat["contribution"]).to_numpy(float)
        self._term = self.units["term_id"].to_numpy()
        self.logit_theta = _logit(self.terms["theta0"].to_numpy())
        self.start = pd.Timestamp(cfg["start_date"])
        self.week = 0
        self.daily: list[pd.DataFrame] = []
        self.truth: list[pd.DataFrame] = []
        self.actions: list[pd.DataFrame] = []

    # ------------------------------------------------------------------ state helpers
    @property
    def theta(self) -> np.ndarray:
        return _expit(self.logit_theta)

    def copy(self) -> Simulator:
        return copy.deepcopy(self)

    def current_date(self) -> pd.Timestamp:
        return self.start + pd.Timedelta(weeks=self.week)

    # ------------------------------------------------------------------ dynamics
    def _demand_shares(self) -> np.ndarray:
        c = self.cfg["campaigns"]
        u = self.units
        act = u["active"].to_numpy() & ~u["negated"].to_numpy()
        n = len(self.terms)
        auto_on, exact_on = act[:n], act[n:]
        es = c["exact_demand_share"]
        share_exact = exact_on * np.where(auto_on, es, 1.0)
        share_auto = auto_on * np.where(exact_on, 1.0 - es, 1.0)
        return np.concatenate([share_auto, share_exact])

    def _seller_drift(self, rng: np.random.Generator) -> None:
        sb = self.cfg["campaigns"]["seller_bid_changes"]
        change = rng.random(len(self.units)) < sb["prob_per_week"]
        mult = np.exp(rng.normal(0, sb["sigma"], len(self.units)))
        bids = self.units["bid"].to_numpy()
        self.units["bid"] = np.round(np.clip(np.where(change, bids * mult, bids), 0.2, 4.0), 2)

    def _evolve_theta(self) -> None:
        d = self.cfg["dynamics"]
        rng = np.random.default_rng([self.seed, self.week, 1])
        n = len(self.logit_theta)
        step = rng.normal(0, d["cvr_drift_sigma"], n)
        brk = rng.random(n) < d["structural_break_prob"]
        jump = rng.normal(0, d["structural_break_sigma"], n)
        self.logit_theta = self.logit_theta + step + brk * jump
        self.logit_theta = np.minimum(self.logit_theta, _logit(np.array([0.6]))[0])

    def apply_actions(self, recs: pd.DataFrame) -> None:
        """Apply a policy's recommendations (keyed by unit_id)."""
        if recs is None or recs.empty:
            return
        u = self.units
        idx = recs["unit_id"].to_numpy()
        act = recs["action"].to_numpy()
        new_bid = recs["new_bid"].to_numpy(float)
        for a in ("RAISE", "LOWER"):
            m = act == a
            u.loc[idx[m], "bid"] = np.round(new_bid[m], 2)
        neg = idx[act == "NEGATE"]
        u.loc[neg, "negated"] = True
        harv = act == "HARVEST"
        if harv.any():
            # activate the exact unit of the same term
            n = len(self.terms)
            exact_units = self._term[idx[harv]] + n
            u.loc[exact_units, "active"] = True
            u.loc[exact_units, "negated"] = False
            u.loc[exact_units, "bid"] = np.round(new_bid[harv], 2)
        log = recs.assign(week=self.week, date=self.current_date())
        self.actions.append(log)

    def step_week(self, policy: Policy | None = None) -> None:
        """Advance one week. ``policy`` (if given) acts on data observed up to the week start."""
        rng_w = np.random.default_rng([self.seed, self.week, 0])
        if policy is not None:
            obs = self.observed(as_of=self.current_date() - pd.Timedelta(days=1))
            recs = policy(obs, self.units.copy(), self.current_date())
            self.apply_actions(recs)
        else:
            self._seller_drift(rng_w)

        cfg = self.cfg
        d = cfg["dynamics"]
        theta_t = self.theta[self._term]
        base = self.terms["volume"].to_numpy()[self._term] * self._demand_shares()
        mid = self.terms["comp_midpoint"].to_numpy()[self._term]
        ctr = self.terms["ctr"].to_numpy()[self._term]
        bid = self.units["bid"].to_numpy(float)
        live = self.units["active"].to_numpy() & ~self.units["negated"].to_numpy()
        budget = self.campaigns["daily_budget"].to_numpy(float)
        disc_mean = np.mean(
            [cfg["traffic"]["cpc_discount"]["low"], cfg["traffic"]["cpc_discount"]["high"]]
        )
        week_tot = {
            k: np.zeros(len(bid))
            for k in ("impressions", "clicks", "spend", "exp_contrib", "limited")
        }
        frames = []
        for day in range(7):
            date = self.current_date() + pd.Timedelta(days=day)
            rng_d = np.random.default_rng([self.seed, self.week, 10 + day])
            season = 1 + d["weekly_seasonality_amplitude"] * np.sin(2 * np.pi * date.dayofweek / 7)
            hol = d["holiday_multiplier"] if date.isocalendar().week in d["holiday_weeks"] else 1.0
            out = simulate_day(
                demand=base * season * hol * live,
                bid=bid,
                midpoint=mid,
                ctr=ctr,
                theta=theta_t,
                price=self._price,
                campaign_idx=self._camp_idx,
                budget=budget,
                cfg=cfg,
                rng=rng_d,
            )
            week_tot["impressions"] += out["impressions"]
            week_tot["clicks"] += out["clicks"]
            week_tot["spend"] += out["spend"]
            week_tot["exp_contrib"] += theta_t * self._contrib * out["clicks"]
            week_tot["limited"] += out["budget_limited"]
            keep = out["clicks"] >= cfg["output"]["report_min_clicks"]
            if keep.any():
                f = self.units.loc[keep, ["unit_id", *REPORT_COLS[1:9]]].copy()
                f.insert(1, "date", date)
                for k in ("impressions", "clicks", "spend", "orders", "units", "sales"):
                    f[k] = out[k][keep]
                frames.append(f)
        if frames:
            self.daily.append(pd.concat(frames, ignore_index=True))
        exp_cpc = bid * disc_mean
        self.truth.append(
            pd.DataFrame(
                {
                    "unit_id": self.units["unit_id"].to_numpy(),
                    "week_start": self.current_date(),
                    "theta": theta_t,
                    "bid": bid,
                    "live": live,
                    "exp_cpc": exp_cpc,
                    "true_ev_click": theta_t * self._contrib - exp_cpc,
                    "impressions": week_tot["impressions"],
                    "clicks": week_tot["clicks"],
                    "spend": week_tot["spend"],
                    "exp_contrib": week_tot["exp_contrib"],
                    "budget_limited_days": week_tot["limited"],
                }
            )
        )
        self._evolve_theta()
        self.week += 1

    def run(
        self, n_weeks: int, policy: Policy | None = None, policy_start_week: int | None = None
    ) -> None:
        for _ in range(n_weeks):
            use = (
                policy
                if (
                    policy is not None
                    and policy_start_week is not None
                    and self.week >= policy_start_week
                )
                else None
            )
            self.step_week(use)

    # ------------------------------------------------------------------ outputs
    def raw_daily(self) -> pd.DataFrame:
        if not self.daily:
            return pd.DataFrame(columns=["unit_id", *REPORT_COLS])
        return pd.concat(self.daily, ignore_index=True)

    def observed(self, as_of: pd.Timestamp | None = None) -> pd.DataFrame:
        """Report as an advertiser would export it on ``as_of``: orders/units/sales of the last
        7 days are thinned by the attribution-lag CDF (orders still to arrive)."""
        daily = self.raw_daily()
        if daily.empty:
            return daily
        as_of = daily["date"].max() if as_of is None else as_of
        daily = daily[daily["date"] <= as_of].copy()
        cdf = np.cumsum(self.cfg["attribution"]["lag_pmf"])
        age = (as_of - daily["date"]).dt.days.to_numpy()
        recent = age < len(cdf) - 1
        if recent.any():
            rng = np.random.default_rng([self.seed, int(as_of.value // 86_400_000_000_000), 7])
            p = cdf[np.clip(age[recent], 0, len(cdf) - 1)]
            o = daily["orders"].to_numpy().copy()
            kept = rng.binomial(o[recent], p)
            ratio = np.where(o[recent] > 0, kept / np.maximum(o[recent], 1), 1.0)
            o[recent] = kept
            for col in ("units", "sales"):
                v = daily[col].to_numpy(float).copy()
                v[recent] = np.round(v[recent] * ratio, 2)
                daily[col] = v
            daily["orders"] = o
            daily["units"] = daily["units"].round().astype("int64")
        return daily.reset_index(drop=True)

    def ground_truth(self) -> pd.DataFrame:
        gt = pd.concat(self.truth, ignore_index=True)
        meta = self.units[
            ["unit_id", "term_id", "product_id", "esci_label", "kind", *REPORT_COLS[1:8]]
        ]
        return gt.merge(meta, on="unit_id", how="left")


def run(
    cfg: dict, catalog: pd.DataFrame, terms: pd.DataFrame, policy: Policy | None = None
) -> dict[str, pd.DataFrame]:
    """Run the full horizon; return report, ground truth, bids and actions."""
    sim = Simulator(catalog, terms, cfg, seed=cfg["seed"])
    sim.run(cfg["n_weeks"], policy=policy, policy_start_week=0 if policy else None)
    return {
        "report": sim.observed(),
        "ground_truth": sim.ground_truth(),
        "units": sim.units,
        "campaigns": sim.campaigns,
    }
