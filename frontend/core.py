"""Front-end back end: thin wrappers around the real ppc_optimizer pipeline.

Nothing here re-implements the method. Relevance uses the saved MiniLM calibrators, features come
from ``build_model_table``, forecasts from the saved forecaster (``models/forecaster.pkl``),
actions from ``decide_actions`` and simulations from ``replay`` + ``score_policy``.
"""

from __future__ import annotations

import copy
import json
import pickle
import threading
import time

import numpy as np
import pandas as pd
from scipy import stats

from ppc_optimizer.cli import SENSITIVITY, _redraw_theta
from ppc_optimizer.config import load_config
from ppc_optimizer.data.schema import TERM_KEY, unit_key
from ppc_optimizer.decision.engine import build_decision_table
from ppc_optimizer.decision.explain import add_explanations
from ppc_optimizer.decision.rules import decide_actions
from ppc_optimizer.evaluation.policy_eval import score_policy
from ppc_optimizer.features.build import build_model_table
from ppc_optimizer.forecasting.baselines import BetaBinomialEB
from ppc_optimizer.forecasting.forecaster import Forecaster
from ppc_optimizer.paths import MODELS, PROCESSED, SYNTHETIC, TABLES
from ppc_optimizer.simulation.policies_replay import replay

ENGINES = ["full", "full_asym", "no_uncertainty", "v2_safe"]
ENGINE_NAMES = {
    "full": "v1 engine",
    "full_asym": "v1 aggressive",
    "no_uncertainty": "No uncertainty gates",
    "v2_safe": "v2_safe (proposed)",
    "v2": "v2",
    "v2_safe_norel": "v2_safe − relevance",
    "acos_only": "ACOS-only rule",
    "fixed_rule": "Fixed click rule",
    "no_op": "No-op",
    "oracle": "Oracle (ceiling)",
}
MAX_PARALLEL_SIMS = 4
MINILM_NUMPY = MODELS / "minilm_numpy"
LEXICAL_PKL = MODELS / "lexical.pkl"
SIM_CACHE = TABLES / "sim_cache.json"


class BusyError(RuntimeError):
    """Raised when the simulated-store limit is reached (HTTP 429)."""


SIM_POLICIES = ["oracle", "no_uncertainty", "full_asym", "v2", "v2_safe", "v2_safe_norel",
                "full", "fixed_rule", "acos_only", "no_op"]  # fmt: skip


def _f(x):
    """JSON-safe float."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if not np.isfinite(x) else x


class Core:
    def __init__(self) -> None:
        t0 = time.perf_counter()
        self.dcfg = load_config("decision.yaml")
        self.fcfg = load_config("forecasting.yaml")
        self.scfg = load_config("simulator.yaml")
        self.rcfg = load_config("relevance.yaml")
        self.catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
        self.terms = pd.read_parquet(SYNTHETIC / "terms.parquet")
        self.units = pd.read_parquet(SYNTHETIC / "units.parquet")
        self.daily = pd.read_parquet(SYNTHETIC / "search_term_report.parquet")
        self.rel = pd.read_parquet(PROCESSED / "relevance.parquet")
        # Both pickles are this project's own artefacts, written by `make all` on this machine
        # (models/ is gitignored and never downloaded); the CLI loads them the same way.
        self.forecaster = Forecaster.load(MODELS / "forecaster.pkl")
        with open(MODELS / "relevance_calibrators.pkl", "rb") as fh:
            self.rart = pickle.load(fh)
        self.summ = json.loads((TABLES / "forecast_summary.json").read_text())
        # stores precomputed with this same code by build_vercel.py (hosted build only); empty locally
        self.sim_cache = json.loads(SIM_CACHE.read_text()) if SIM_CACHE.exists() else {}
        self._st = None
        self._st_lock = threading.Lock()
        self._lex = None
        self._lex_lock = threading.Lock()
        # simulated stores run one request each; cap how many run at once on this process
        self._sims = threading.BoundedSemaphore(MAX_PARALLEL_SIMS)
        # the account's "now": features as of the last complete week, scored for the next one
        self.account_table = build_model_table(
            self.daily, self.catalog, self.rel, self.fcfg, include_future=True, only_future=True
        )
        self.account_fc = self.forecaster.predict(self.account_table)
        self.week0 = pd.Timestamp(self.scfg["start_date"])
        self.n_weeks = int(self.scfg["n_weeks"])
        self.load_seconds = time.perf_counter() - t0

    # ------------------------------------------------------------------ catalogue
    def products(self) -> list[dict]:
        out = []
        for r in self.catalog.itertuples():
            n_terms = int((self.units["product_id"] == r.product_id).sum())
            out.append({
                "product_id": r.product_id, "title": r.title, "brand": getattr(r, "product_brand", ""),
                "price": _f(r.price), "cogs": _f(r.cogs), "referral_fee": _f(r.referral_fee),
                "fba_fee": _f(r.fba_fee), "contribution": _f(r.contribution), "margin": _f(r.margin),
                "breakeven_acos": _f(r.breakeven_acos), "n_terms": n_terms,
            })  # fmt: skip
        return out

    def examples(self, product_id: str) -> list[dict]:
        """Real search terms of this product with their ESCI label and stored relevance."""
        r = self.rel[self.rel["product_id"] == product_id]
        r = r.sort_values("relevance_score", ascending=False)
        pick = pd.concat([r.head(4), r.tail(4)]).drop_duplicates("search_term")
        return [{"search_term": x.search_term, "esci": x.esci_label, "relevance": _f(x.relevance_score)}
                for x in pick.itertuples()]  # fmt: skip

    # ------------------------------------------------------------------ relevance
    def _lexical(self):
        """TF-IDF/BM25 corpus statistics, counted once (frontend/lexical.py; same scores as the
        library, which refits on all ~29k texts per call). The hosted build ships them precounted."""
        with self._lex_lock:
            if self._lex is None:
                if LEXICAL_PKL.exists():  # written by build_vercel.py from this repo's own corpus
                    with open(LEXICAL_PKL, "rb") as fh:
                        self._lex = pickle.load(fh)
                else:
                    from lexical import Lexical

                    corpus = self.rart["corpus"] + self.catalog["text"].drop_duplicates().tolist()
                    self._lex = Lexical(
                        corpus, self.rcfg["models"]["tfidf"], self.rcfg["models"]["bm25"]
                    )
        return self._lex

    def _sentence_model(self):
        """MiniLM: the numpy export when present (no torch; same cosines to ~1e-6), else
        sentence-transformers. Export with `uv run python frontend/minilm.py models/minilm_numpy`."""
        with self._st_lock:
            if self._st is None:
                if (MINILM_NUMPY / "weights.npz").exists():
                    from minilm import NumpyMiniLM

                    self._st = NumpyMiniLM(MINILM_NUMPY)
                else:
                    from sentence_transformers import SentenceTransformer

                    from ppc_optimizer.relevance.embeddings import _device

                    self._st = SentenceTransformer(
                        self.rcfg["models"]["bi_encoder"]["model"], device=_device()
                    )
        return self._st

    def relevance(self, product_id: str, term: str, all_scorers: bool = True) -> dict:
        """MiniLM (the engine's scorer); with ``all_scorers`` also TF-IDF and BM25 for comparison."""
        t0 = time.perf_counter()
        text = self.catalog.set_index("product_id").loc[product_id, "text"]
        m = self._sentence_model()
        emb = m.encode([term, text], normalize_embeddings=True, convert_to_numpy=True)
        cos = float(emb[0] @ emb[1])
        raw = {"R3_minilm": cos}
        if all_scorers:
            lex = self._lexical()
            raw = {"R1_tfidf": lex.tfidf(term, text), "R2_bm25": lex.bm25(term, text), **raw}
        cal, thr = self.rart["calibrators"], self.rart["thresholds"]
        scorers = []
        for n, v in raw.items():
            p = float(cal[n].transform(np.array([v]))[0])
            scorers.append(
                {"id": n, "raw": v, "prob": p, "threshold": float(thr[n]), "relevant": p >= thr[n]}
            )
        sel = next(s for s in scorers if s["id"] == self.rart["selected"])
        return {"product_text": text[:600], "cosine": cos, "score": sel["prob"], "threshold": sel["threshold"],
                "relevant": sel["relevant"], "selected": self.rart["selected"], "scorers": scorers,
                "seconds": time.perf_counter() - t0}  # fmt: skip

    # ------------------------------------------------------------------ one search term, end to end
    def _template_unit(self, product_id: str, match_type: str = "auto") -> pd.Series:
        u = self.units[
            (self.units["product_id"] == product_id) & (self.units["match_type"] == match_type)
        ]
        if u.empty:
            u = self.units[self.units["product_id"] == product_id]
        return u.iloc[0]

    def score_term(
        self, product_id: str, term: str, bid: float, weeks: list[dict], match_type: str = "auto"
    ) -> dict:
        """Run a user-entered search term through the real pipeline.

        ``weeks``: up to 8 dicts {clicks, orders, spend?} for the most recent weeks (oldest first).
        The term is added to the simulated account as a new auto-targeting unit of ``product_id``;
        every other term of the account is unchanged, so product priors are the real ones.
        """
        timings = {}
        t = time.perf_counter()
        term = " ".join(str(term).strip().lower().split())[:120] or "custom search term"
        rel = self.relevance(product_id, term, all_scorers=False)
        timings["relevance"] = time.perf_counter() - t

        t = time.perf_counter()
        prod = self.catalog.set_index("product_id").loc[product_id]
        tmpl = self._template_unit(
            product_id, match_type if match_type in ("auto", "exact") else "auto"
        )
        key = {c: tmpl[c] for c in TERM_KEY}
        key["search_term"] = term
        key["match_type"] = tmpl["match_type"]
        key["targeting"] = "user-input"  # unique targeting value → never collides with a real unit
        weeks = (weeks or [])[-8:]
        rows = []
        cpc_default = round(0.82 * bid, 2)
        n = len(weeks)
        for i, w in enumerate(weeks):
            wk = self.n_weeks - n + i
            clicks = max(0, int(w.get("clicks", 0) or 0))
            orders = min(clicks, max(0, int(w.get("orders", 0) or 0)))
            spend = w.get("spend")
            spend = (
                round(clicks * cpc_default, 2) if spend in (None, "") else max(0.0, float(spend))
            )
            rows.append({
                "unit_id": -1, "date": self.week0 + pd.Timedelta(weeks=wk),
                "campaign_id": key["campaign_id"], "campaign_name": tmpl["campaign_name"],
                "ad_group_id": key["ad_group_id"], "ad_group_name": tmpl["ad_group_name"],
                "targeting": key["targeting"], "match_type": key["match_type"], "search_term": term,
                "product_id": product_id, "impressions": int(max(clicks, 1) * 260), "clicks": clicks,
                "spend": spend, "orders": orders, "units": orders, "sales": round(orders * prod["price"], 2),
            })  # fmt: skip
        if not rows or sum(r["clicks"] for r in rows) == 0:
            rows.append({**rows[-1]} if rows else {})
            if not rows[0]:
                rows[0] = {"unit_id": -1, "date": self.week0 + pd.Timedelta(weeks=self.n_weeks - 1),
                           "campaign_id": key["campaign_id"], "campaign_name": tmpl["campaign_name"],
                           "ad_group_id": key["ad_group_id"], "ad_group_name": tmpl["ad_group_name"],
                           "targeting": key["targeting"], "match_type": key["match_type"],
                           "search_term": term, "product_id": product_id}  # fmt: skip
            rows[-1].update(
                {
                    "impressions": 260,
                    "clicks": 1,
                    "spend": cpc_default,
                    "orders": 0,
                    "units": 0,
                    "sales": 0.0,
                }
            )
        daily = pd.concat([self.daily, pd.DataFrame(rows)], ignore_index=True)
        rel_df = pd.concat([self.rel, pd.DataFrame([{"product_id": product_id, "search_term": term,
                                                     "relevance_score": rel["score"]}])], ignore_index=True)  # fmt: skip
        table = build_model_table(
            daily, self.catalog, rel_df, self.fcfg, include_future=True, only_future=True
        )
        mine = table[(table["search_term"] == term) & (table["targeting"] == "user-input")].copy()
        timings["features"] = time.perf_counter() - t

        t = time.perf_counter()
        fc = self.forecaster.predict(mine)
        a, b = BetaBinomialEB().posterior(mine)
        timings["forecast"] = time.perf_counter() - t

        t = time.perf_counter()
        units = pd.DataFrame([{**key, "product_id": product_id, "unit_id": -1, "bid": float(bid), "active": True,
                               "negated": False, "seller_protected": False, "exact_active": False}])  # fmt: skip
        dt = build_decision_table(mine, fc, units, self.catalog)
        decisions = []
        for pol in ENGINES:
            r = add_explanations(
                decide_actions(dt, self.dcfg, pol), self.dcfg["evidence"]["min_clicks_bid_change"]
            ).iloc[0]
            decisions.append({
                "policy": pol, "name": ENGINE_NAMES[pol], "action": r["action"],
                "new_bid": _f(r["new_bid"]), "current_bid": _f(r["current_bid"]),
                "ev": _f(r["ev_click"]), "ev_lo": _f(r["ev_click_lo"]), "ev_hi": _f(r["ev_click_hi"]),
                "target_bid": _f(r["target_bid"]), "reasons": list(r["reason_codes"]),
                "explanation": r["explanation"],
            })  # fmt: skip
        timings["decision"] = time.perf_counter() - t

        row = dt.iloc[0]
        f = mine.iloc[0]
        cpc = float(row["cpc_est"])
        contribution = float(row["contribution"])
        feats = ["clicks_1", "orders_1", "clicks_4", "orders_4", "clicks_8", "orders_8", "cvr_8", "cvr_all",
                 "cpc_8", "acos_8", "term_age_weeks", "eb_alpha", "eb_beta", "eb_mean", "prod_cvr_8",
                 "global_cvr_8", "relevance_score", "margin", "price", "contribution"]  # fmt: skip
        models = {
            "M0 global mean": _f(f["global_cvr_8"]),
            "M1 rolling mean (4 wk)": _f(f["cvr_4"]),
            "M2 empirical Bayes": _f(a[0] / (a[0] + b[0])),
            "M3 logistic (selected)": _f(fc["p_hat"].iloc[0]),
        }
        return {
            "term": term,
            "product_id": product_id,
            "bid": bid,
            "match_type": key["match_type"],
            "relevance": rel,
            "features": {k: _f(f[k]) for k in feats if k in f},
            "history": [
                {
                    "week": int(self.n_weeks - n + i),
                    "clicks": r["clicks"],
                    "orders": r["orders"],
                    "spend": r["spend"],
                }
                for i, r in enumerate(rows[-n:] if n else rows)
            ],  # fmt: skip
            "forecast": {
                "p_hat": _f(fc["p_hat"].iloc[0]),
                "p_lo": _f(fc["p_lo"].iloc[0]),
                "p_hi": _f(fc["p_hi"].iloc[0]),
                "model": fc["model"].iloc[0],
                "post_a": _f(a[0]),
                "post_b": _f(b[0]),
                "models": models,
            },  # fmt: skip
            "economics": {
                "price": _f(prod["price"]),
                "contribution": contribution,
                "cpc": cpc,
                "breakeven_cvr": _f(cpc / contribution) if contribution > 0 else None,
                "target_profit_share": self.dcfg["economics"]["target_profit_share"],
            },  # fmt: skip
            "decisions": decisions,
            "rules": {
                "min_clicks": self.dcfg["evidence"]["min_clicks_bid_change"],
                "min_clicks_negate": self.dcfg["evidence"]["min_clicks_negate"],
                "max_width": self.dcfg["evidence"]["max_interval_width"],
                "bids": self.dcfg["bids"],
                "v2_relevance_threshold": self.dcfg["engine_v2"]["relevance_threshold"],
            },  # fmt: skip
            "timings": timings,
        }

    def unit_history(self, key: str) -> dict:
        """Last 8 weeks of a real account term, to load it into the term flow."""
        d = self.daily.copy()
        d["unit_key"] = unit_key(d)
        d = d[d["unit_key"] == key]
        if d.empty:
            return {}
        d["week"] = ((d["date"] - self.week0).dt.days // 7).astype(int)
        w = d.groupby("week")[["clicks", "orders", "spend"]].sum()
        w = w.reindex(range(self.n_weeks - 8, self.n_weeks), fill_value=0)
        u = self.units.copy()
        u["unit_key"] = unit_key(u)
        bid = float(u.loc[u["unit_key"] == key, "bid"].iloc[0])
        return {"product_id": d["product_id"].iloc[0], "search_term": d["search_term"].iloc[0], "bid": bid,
                "weeks": [{"clicks": int(r.clicks), "orders": int(r.orders), "spend": round(float(r.spend), 2)}
                          for r in w.itertuples()]}  # fmt: skip

    # ------------------------------------------------------------------ whole account, next week
    def account(self) -> dict:
        t0 = time.perf_counter()
        dt = build_decision_table(self.account_table, self.account_fc, self.units, self.catalog)
        out, rows = {}, None
        for pol in ["full", "v2_safe", "no_uncertainty"]:
            r = decide_actions(dt, self.dcfg, pol)
            out[pol] = r["action"].value_counts().to_dict()
            col = r[["action", "new_bid"]].rename(
                columns={"action": f"a_{pol}", "new_bid": f"b_{pol}"}
            )
            rows = col if rows is None else rows.join(col)
        base = dt[["unit_key", "product_id", "search_term", "match_type", "clicks_8", "orders_8", "bid",
                   "p_hat", "p_lo", "p_hi", "relevance_score", "contribution", "cpc_est"]].join(rows)  # fmt: skip
        r = decide_actions(dt, self.dcfg, "v2_safe")
        base["ev_lo"], base["ev_hi"] = r["ev_click_lo"].to_numpy(), r["ev_click_hi"].to_numpy()
        titles = self.catalog.set_index("product_id")["title"]
        base["title"] = base["product_id"].map(titles).str.slice(0, 60)
        recs = base.replace([np.inf, -np.inf], np.nan)
        recs = recs.astype(object).where(recs.notna(), None)
        return {"counts": out, "n": len(dt), "rows": recs.to_dict("records"),
                "seconds": time.perf_counter() - t0,
                "as_of_week": self.n_weeks - 1}  # fmt: skip

    # ------------------------------------------------------------------ closed-loop simulation, one store
    def cached_seed(self, seed: int, scenario: str, policies: list[str]) -> list[dict] | None:
        """The store as precomputed at build time, if it is in the cache. Policies are replayed
        independently (same seed, same market draws), so a subset is the matching rows."""
        rows = self.sim_cache.get(f"{scenario}|{seed}")
        return None if rows is None else [r for r in rows if r["policy"] in policies]

    def run_seed(self, seed: int, scenario: str, policies: list[str]) -> list[dict]:
        """Replay every policy on one simulated store (seed) and score it against the hidden truth.

        One store per request keeps each call short (seconds), so the browser runs a 20-store test
        as 20 calls and no background job state is needed, locally or on serverless hosting.
        """
        if not self._sims.acquire(blocking=False):
            raise BusyError("too many simulated stores running at once; try again shortly")
        try:
            rows: list[dict] = []
            scfg, terms = self.scfg, self.terms
            start = self.dcfg["evaluation"]["start_week"]
            if scenario != "base":
                ov = SENSITIVITY[scenario]
                scfg = copy.deepcopy(scfg)
                if "latent_cvr" in ov:
                    scfg["latent_cvr"].update(ov["latent_cvr"])
                    terms = _redraw_theta(terms, self.catalog, scfg["latent_cvr"], scfg["seed"])
                if "dynamics" in ov:
                    scfg["dynamics"].update(ov["dynamics"])
                start = ov.get("start_week", start)
            contrib = self.catalog.set_index("product_id")["contribution"]
            disc = float(np.mean(list(scfg["traffic"]["cpc_discount"].values())))
            res = replay(self.catalog, terms, self.rel, scfg, self.fcfg, self.dcfg,
                         self.summ["selected_model"], self.summ["lgb_rounds"], policies, seed,
                         start, self.dcfg["evaluation"]["horizon_weeks"])  # fmt: skip
            for name, (sim, recs) in res.items():
                m = score_policy(sim, recs, start, self.catalog, self.dcfg)
                row = {"policy": name, "seed": seed, "true_profit": m["true_profit"],
                       "abstention_rate": m.get("abstention_rate"), "unsafe_actions": m.get("unsafe_actions"),
                       "direction_accuracy": m.get("direction_accuracy"),
                       "constraint_violations": m.get("constraint_violations", 0), "n_actions": m.get("n_actions")}  # fmt: skip
                if len(recs) and "p_hat" in recs:
                    gt = sim.ground_truth()[["unit_id", "week_start", "theta"]]
                    x = recs.merge(
                        gt.rename(columns={"week_start": "date"}),
                        on=["unit_id", "date"],
                        how="left",
                    )
                    tev = x["theta"] * x["product_id"].map(contrib) - x["current_bid"] * disc
                    a = x["action"]
                    row["harmful_lower"] = int(((a == "LOWER") & (tev > 0)).sum())
                    row["bad_harvest"] = int(((a == "HARVEST") & (tev < 0)).sum())
                    row["wrong_actions"] = int(
                        row["unsafe_actions"] + row["harmful_lower"] + row["bad_harvest"]
                    )
                    cnt = a.value_counts()
                    row["actions"] = {k: int(cnt.get(k, 0)) for k in
                                      ["RAISE", "LOWER", "NEGATE", "HARVEST", "KEEP", "COLLECT_MORE_DATA", "REVIEW"]}  # fmt: skip
                else:
                    row["wrong_actions"] = row.get("unsafe_actions")
                rows.append(
                    {
                        k: (_f(v) if isinstance(v, (float, np.floating)) else v)
                        for k, v in row.items()
                    }
                )
            return rows
        finally:
            self._sims.release()

    @staticmethod
    def paired(rows: list[dict], best: str = "v2_safe") -> list[dict]:
        df = pd.DataFrame(rows)
        if df.empty or best not in set(df["policy"]):
            return []
        piv = df.pivot_table(index="seed", columns="policy", values="true_profit")
        out = []
        for other in [p for p in piv.columns if p not in (best, "no_op", "oracle")]:
            d = (piv[best] - piv[other]).dropna()
            if len(d) == 0:
                continue
            bs = np.random.default_rng(0).choice(d.to_numpy(), (5000, len(d))).mean(1)
            p = stats.wilcoxon(d).pvalue if len(d) >= 2 and (d != 0).any() else None
            out.append({"other": other, "mean_diff": _f(d.mean()), "lo": _f(np.percentile(bs, 2.5)),
                        "hi": _f(np.percentile(bs, 97.5)), "wins": int((d > 0).sum()), "n": int(len(d)),
                        "p": _f(p)})  # fmt: skip
        ps = [o["p"] for o in out]
        if all(p is not None for p in ps) and ps:
            order = np.argsort(ps)
            m, run = len(ps), 0.0
            for rank, i in enumerate(order):
                run = max(run, min(1.0, (m - rank) * ps[i]))
                out[i]["p_holm"] = run
        return out

    def committed(self) -> dict:
        """The frozen confirmation and stress-test tables, as committed in reports/tables."""

        def read(name):
            p = TABLES / name
            return pd.read_csv(p) if p.exists() else pd.DataFrame()

        by = read("engine_v2_confirm_base_by_rep.csv")
        means = read("engine_v2_confirm_base_means.csv")
        paired = read("engine_v2_confirm_base_paired.csv")
        sens = {}
        for s in SENSITIVITY:
            m = read(f"engine_v2_sensitivity_{s}_means.csv")
            if not m.empty:
                sens[s] = (
                    m.replace([np.inf, -np.inf], np.nan)
                    .astype(object)
                    .where(m.notna(), None)
                    .to_dict("records")
                )

        def clean(d: pd.DataFrame) -> list[dict]:
            return (
                d.replace([np.inf, -np.inf], np.nan)
                .astype(object)
                .where(d.notna(), None)
                .to_dict("records")
            )

        return {"by_rep": clean(by[["policy", "seed", "true_profit", "wrong_actions"]]) if not by.empty else [],
                "means": clean(means), "paired": clean(paired), "sensitivity": sens}  # fmt: skip
