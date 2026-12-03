"""`ppc` command-line interface (T-C10). Each command is one pipeline stage (see Makefile).

Order: simulate → relevance → build-features → train → recommend → evaluate.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
import typer

from ppc_optimizer.config import load_config
from ppc_optimizer.paths import LABELS, MODELS, PROCESSED, ROOT, SYNTHETIC

app = typer.Typer(help="Profit-aware Amazon PPC optimizer pipeline.", no_args_is_help=True)


def _say(msg: str) -> None:
    typer.secho(msg, fg="cyan")


def _truth_weekly() -> pd.DataFrame | None:
    p = SYNTHETIC / "ground_truth.parquet"
    if not p.exists():
        return None
    from ppc_optimizer.data.schema import unit_key

    gt = pd.read_parquet(p)
    return pd.DataFrame(
        {
            "unit_key": unit_key(gt),
            "week": gt["week_start"] + pd.Timedelta(days=6),
            "theta": gt["theta"],
        }
    )


@app.command()
def simulate(
    config: str = "simulator.yaml", seed: int = typer.Option(None, help="Override config seed")
) -> None:
    """Generate synthetic Search Term reports + ground truth (T-A4)."""
    from ppc_optimizer.simulation.generate import generate

    cfg = load_config(config)
    t0 = time.perf_counter()
    paths = generate(cfg, seed)
    rep = pd.read_parquet(paths["report"])
    _say(f"simulated {rep['date'].nunique()} days, {len(rep):,} report rows, "
         f"{rep[['campaign_id', 'search_term']].drop_duplicates().shape[0]:,} terms in {time.perf_counter() - t0:.1f}s")  # fmt: skip


@app.command()
def relevance(config: str = "relevance.yaml", skip_experiment: bool = False) -> None:
    """Relevance experiment on ESCI + scoring of simulator terms (T-B1..T-B7)."""
    from ppc_optimizer.evaluation import plots
    from ppc_optimizer.evaluation.reporting import write_json, write_table
    from ppc_optimizer.relevance.pipeline import run_relevance_experiment, score_terms

    cfg = load_config(config)
    if not skip_experiment:
        t0 = time.perf_counter()
        res = run_relevance_experiment(cfg)
        note = f"ESCI small/US, {res['n_queries']} queries, {res['n_pairs']:,} val+test pairs; metrics on test; thresholds tuned on val."
        write_table(res["metrics"], "relevance_esci_test", "Relevance scorers on ESCI test", note)
        pc = res["per_class"].reset_index().rename(columns={"index": "scorer"})
        write_table(
            pc,
            "relevance_per_class",
            "Share predicted relevant by ESCI class (test)",
            "E/S should be high, C/I low.",
        )
        if res["cross_encoder"] is not None:
            write_table(
                res["cross_encoder"],
                "relevance_cross_encoder_subsample",
                "Cross-encoder vs others on a 300-query test subsample",
            )
        err = res["errors"].sample(min(30, len(res["errors"])), random_state=cfg["seed"])
        write_table(err[["query", "product_title", "esci_label", "score"]].assign(product_title=lambda d: d["product_title"].str.slice(0, 80)),
                    "relevance_error_sample", "30 misclassified test pairs (selected scorer)")  # fmt: skip
        write_json({"selected": res["selected"], "val_macro_f1": res["val_macro_f1"], "mcnemar_tfidf_vs_minilm": res["mcnemar_tfidf_vs_minilm"],
                    "label_balance": res["label_balance"], "seconds": time.perf_counter() - t0}, "relevance_summary")  # fmt: skip
        plots.bar(
            res["metrics"].set_index("scorer")["macro_f1"],
            "relevance_macro_f1",
            "Macro-F1 on ESCI test",
            "macro-F1",
        )
        _say(f"relevance experiment done; selected scorer = {res['selected']}")
    catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
    terms = pd.read_parquet(SYNTHETIC / "terms.parquet")
    pairs = terms[["product_id", "search_term", "esci_label", "label_source"]].merge(
        catalog[["product_id", "text", "title"]], on="product_id"
    )
    scored = score_terms(pairs, cfg)
    scored = scored.merge(
        pairs[["product_id", "search_term", "esci_label", "label_source"]],
        on=["product_id", "search_term"],
    )
    scored.to_parquet(PROCESSED / "relevance.parquet", index=False)
    # in-domain check against the real ESCI labels carried by simulator terms
    from ppc_optimizer.relevance.evaluate import evaluate_relevance

    esci_terms = scored[scored["label_source"] == "esci"]
    y = esci_terms["esci_label"].isin(["E", "S"]).astype(int).to_numpy()
    import pickle

    with open(MODELS / "relevance_calibrators.pkl", "rb") as fh:
        art = pickle.load(fh)
    sc = {n: esci_terms[f"{n}_prob"].to_numpy() for n in ["R1_tfidf", "R2_bm25", "R3_minilm"]}
    write_table(evaluate_relevance(sc, y, {n: art["thresholds"][n] for n in sc}), "relevance_in_domain_simulator_terms",
                "Relevance on the simulator's ESCI-labelled terms (in-domain)", f"n = {len(esci_terms)} pairs.")  # fmt: skip
    _write_annotation_sheet(scored, catalog, cfg)
    _say(
        f"scored {len(scored):,} simulator (term, product) pairs → data/processed/relevance.parquet"
    )


def _write_annotation_sheet(scored: pd.DataFrame, catalog: pd.DataFrame, cfg: dict) -> None:
    """300-pair blank annotation sheet for the team (T-B6); never overwrites existing labels."""
    path = LABELS / "annotation_round1.csv"
    if path.exists():
        return
    n = cfg["in_domain_eval"]["n_terms"]
    s = scored.sample(frac=1.0, random_state=cfg["seed"])
    strat = s.groupby("esci_label").head(max(1, n // 4))  # stratified by ESCI class …
    s = pd.concat([strat, s.drop(strat.index)]).head(n)  # … topped up at random (few C pairs exist)
    s = s.sample(frac=1.0, random_state=cfg["seed"] + 1)  # hide label order from annotators
    sheet = pd.DataFrame({
        "pair_id": np.arange(len(s)), "search_term": s["search_term"].to_numpy(), "product_id": s["product_id"].to_numpy(),
        "product_title": s["product_id"].map(catalog.set_index("product_id")["title"]).to_numpy(),
    })  # fmt: skip
    for who in ("ahad", "wahab", "faheem"):
        sheet[f"label_{who}"] = ""
        sheet[f"unsure_{who}"] = ""
    sheet["final_label"] = ""
    sheet["notes"] = ""
    LABELS.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(path, index=False)


@app.command("build-features")
def build_features(config: str = "forecasting.yaml") -> None:
    """Build the leakage-safe modelling table (T-A6)."""
    from ppc_optimizer.data.schema import validate_search_term_daily
    from ppc_optimizer.features.build import build_model_table

    cfg = load_config(config)
    daily = validate_search_term_daily(pd.read_parquet(ROOT / cfg["input"]))
    products = pd.read_parquet(SYNTHETIC / "products.parquet")
    rel_p = PROCESSED / "relevance.parquet"
    rel = pd.read_parquet(rel_p) if rel_p.exists() else None
    table = build_model_table(daily, products, rel, cfg)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    table.to_parquet(PROCESSED / "model_table.parquet", index=False)
    _say(
        f"model table: {len(table):,} rows, {table['has_target'].sum():,} with targets, relevance={'yes' if rel is not None else 'no'}"
    )


@app.command()
def train(config: str = "forecasting.yaml") -> None:
    """Rolling-origin CV, model selection, holdout, intervals; fit deployable forecaster (T-A7..T-A11)."""
    from ppc_optimizer.evaluation import plots
    from ppc_optimizer.evaluation.reporting import write_json, write_table
    from ppc_optimizer.forecasting.evaluate import MODEL_ORDER, run_forecasting_experiment
    from ppc_optimizer.forecasting.forecaster import Forecaster

    cfg = load_config(config)
    table = pd.read_parquet(PROCESSED / "model_table.parquet")
    truth = _truth_weekly()
    t0 = time.perf_counter()
    res = run_forecasting_experiment(table, cfg, truth)
    note = "SIMULATED data; click-weighted metrics; buckets = clicks in the target week."
    write_table(
        res.cv_metrics,
        "forecast_cv_metrics",
        "Forecasting — rolling-origin CV (validation folds pooled)",
        note,
    )
    write_table(
        res.test_metrics,
        "forecast_test_metrics",
        "Forecasting — final holdout (last 4 complete weeks)",
        note,
    )
    write_table(res.selection, "forecast_model_selection", "Model selection (paired bootstrap on per-click log loss)",
                "delta > 0 means the candidate is better.")  # fmt: skip
    write_table(res.coverage, "forecast_interval_coverage", "Interval coverage on the holdout (80 % nominal)",
                "beta/engine coverage is of the latent CVR θ (simulator truth); conformal coverage is of observed next-week CVR.")  # fmt: skip
    te = res.test_predictions[res.test_predictions["has_target"]]
    plots.reliability_plot(
        te, ["M1_rolling", "M2_eb", "M3_logistic", "M4_lightgbm"], "forecast_reliability_test"
    )
    plots.metric_by_bucket(
        res.test_metrics,
        "log_loss",
        "forecast_logloss_by_bucket",
        "Holdout log loss by click bucket",
    )
    if "mae_vs_truth" in res.test_metrics:
        plots.metric_by_bucket(
            res.test_metrics,
            "mae_vs_truth",
            "forecast_mae_truth_by_bucket",
            "Holdout MAE vs true CVR by click bucket",
        )
    # EXP-F2: does the relevance feature help forecasting? (same protocol, feature removed)
    if table["relevance_score"].notna().any():
        res_nr = run_forecasting_experiment(table.assign(relevance_score=np.nan), cfg, truth)
        a = res.test_metrics.query("bucket == 'all'").set_index("model")
        b = res_nr.test_metrics.query("bucket == 'all'").set_index("model")
        cmp_ = pd.DataFrame({"log_loss_with_relevance": a["log_loss"], "log_loss_without": b["log_loss"],
                             "mae_vs_truth_with": a.get("mae_vs_truth"), "mae_vs_truth_without": b.get("mae_vs_truth")})  # fmt: skip
        cmp_["delta_log_loss"] = cmp_["log_loss_without"] - cmp_["log_loss_with_relevance"]
        write_table(cmp_.loc[["M3_logistic", "M4_lightgbm"]].reset_index(), "forecast_relevance_feature_ablation",
                    "EXP-F2: forecasting with vs without the relevance feature (holdout, all buckets)",
                    "delta > 0 means relevance helps.")  # fmt: skip
    # deployable forecaster: selected model refit on all complete weeks
    fc = Forecaster(res.selected, cfg, res.lgb_rounds).fit(table)
    fc.save(MODELS / "forecaster.pkl")
    future = table[table["is_future"]]
    fc.predict(future).to_parquet(PROCESSED / "forecasts.parquet", index=False)
    # SHAP global importance for the LightGBM model (always reported for interpretability)
    lgbm = res.extras["final_models"]["M4_lightgbm"]
    X = te[res.extras["features"]].astype(float)
    contrib = lgbm.booster.predict(X, pred_contrib=True)[:, :-1]
    imp = pd.DataFrame(
        {"feature": X.columns, "mean_abs_shap": np.abs(contrib).mean(0)}
    ).sort_values("mean_abs_shap", ascending=False)
    write_table(
        imp.head(20), "forecast_shap_importance", "LightGBM mean |SHAP| (holdout, logit scale)"
    )
    plots.bar(
        imp.head(12).set_index("feature")["mean_abs_shap"],
        "forecast_shap_importance",
        "LightGBM mean |SHAP| (top 12)",
        "mean |SHAP|",
    )
    write_json({"selected_model": res.selected, "lgb_rounds": res.lgb_rounds, "features": res.extras["features"],
                "models": MODEL_ORDER, "seconds": time.perf_counter() - t0}, "forecast_summary")  # fmt: skip
    _say(
        f"selected model: {res.selected} (lgb rounds {res.lgb_rounds}); forecasts for {len(future):,} units"
    )


@app.command()
def recommend(config: str = "decision.yaml") -> None:
    """Recommendations for the upcoming week + budget allocation (T-C4, T-C5, T-C11)."""
    from ppc_optimizer.decision.budget import allocate_budget, campaign_values
    from ppc_optimizer.decision.engine import build_decision_table
    from ppc_optimizer.decision.engine import recommend as rec
    from ppc_optimizer.decision.explain import shap_top3
    from ppc_optimizer.decision.rules import count_constraint_violations
    from ppc_optimizer.evaluation.reporting import write_table
    from ppc_optimizer.forecasting.forecaster import Forecaster

    cfg = load_config(config)
    t0 = time.perf_counter()
    table = pd.read_parquet(PROCESSED / "model_table.parquet")
    future = table[table["is_future"]]
    fcs = pd.read_parquet(PROCESSED / "forecasts.parquet")
    units = pd.read_parquet(SYNTHETIC / "units.parquet")
    products = pd.read_parquet(SYNTHETIC / "products.parquet")
    dt = build_decision_table(future, fcs, units, products)
    recs = rec(dt, cfg)
    fc = Forecaster.load(MODELS / "forecaster.pkl")
    if fc.model_name == "M4_lightgbm":
        recs["shap_top3"] = shap_top3(fc.model.booster, recs[fc.features])
    else:
        recs["shap_top3"] = ""
    viol = count_constraint_violations(recs, cfg)
    assert viol == 0, f"{viol} constraint violations"
    recs.to_parquet(PROCESSED / "recommendations.parquet", index=False)
    daily = pd.read_parquet(SYNTHETIC / "search_term_report.parquet")
    current = pd.read_parquet(SYNTHETIC / "campaigns.parquet")
    budget = allocate_budget(campaign_values(recs, daily, current), cfg)
    budget.to_parquet(PROCESSED / "budget.parquet", index=False)
    counts = recs["action"].value_counts().rename_axis("action").reset_index(name="count")
    write_table(
        counts,
        "recommendation_action_counts",
        "Recommended actions for the upcoming week",
        "SIMULATED data.",
    )
    elapsed = time.perf_counter() - t0
    (PROCESSED / "recommend_timing.txt").write_text(f"{elapsed:.3f}\n")
    _say(
        f"{len(recs):,} recommendations in {elapsed:.2f}s; 0 constraint violations; actions: {dict(recs['action'].value_counts())}"
    )


@app.command()
def evaluate(
    config: str = "decision.yaml",
    replications: int = typer.Option(None),
    horizon: int = typer.Option(None),
) -> None:
    """Closed-loop policy comparison and ablations in the simulator (T-C6..T-C8)."""
    import json

    from ppc_optimizer.evaluation import plots
    from ppc_optimizer.evaluation.ablation import run_ablations, summarise
    from ppc_optimizer.evaluation.reporting import write_table
    from ppc_optimizer.paths import TABLES

    dcfg = load_config(config)
    scfg = load_config("simulator.yaml")
    fcfg = load_config("forecasting.yaml")
    ev = dcfg["evaluation"]
    reps = replications or ev["replications"]
    hz = horizon or ev["horizon_weeks"]
    summ = json.loads((TABLES / "forecast_summary.json").read_text())
    catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
    terms = pd.read_parquet(SYNTHETIC / "terms.parquet")
    rel_p = PROCESSED / "relevance.parquet"
    rel = pd.read_parquet(rel_p) if rel_p.exists() else None
    t0 = time.perf_counter()
    results, logs = run_ablations(catalog, terms, rel, scfg, fcfg, dcfg, summ["selected_model"], summ["lgb_rounds"],
                                  reps, ev["start_week"], hz)  # fmt: skip
    results.to_csv(TABLES / "policy_results_by_replication.csv", index=False)
    logs.to_parquet(PROCESSED / "policy_action_logs.parquet", index=False)
    summary = summarise(results)
    note = f"SIMULATED scenario estimates; {reps} replications × {hz} weeks from week {ev['start_week']}; common random numbers."
    write_table(
        summary,
        "policy_ablation_summary",
        "Policy comparison and ablations",
        note,
        floatfmt="{:.3f}",
    )
    cols = ["policy", "true_profit", "realised_profit", "acos", "roas", "profit_per_ad_dollar", "n_actions", "n_negate",
            "n_raise", "n_lower", "n_harvest", "abstention_rate", "unsafe_actions", "unsafe_per_100_actions",
            "direction_accuracy", "false_negation_cost", "constraint_violations"]  # fmt: skip
    means = (
        results[[c for c in cols if c in results]]
        .groupby("policy", sort=False)
        .mean()
        .reset_index()
    )
    write_table(
        means,
        "policy_metrics_mean",
        "Policy metrics (mean over replications)",
        note,
        floatfmt="{:.3f}",
    )
    plots.profit_distribution(results, "policy_profit_distribution")
    plots.unsafe_vs_profit(summary, "policy_unsafe_vs_profit")
    assert results["constraint_violations"].sum() == 0, "constraint violations in replay"
    _say(f"evaluation done in {time.perf_counter() - t0:.0f}s")


@app.command()
def annotation(config: str = "relevance.yaml") -> None:
    """Agreement statistics for the in-domain annotation sheet (T-B6).

    Compares the disclosed automated pass (``label_assistant``) with Amazon's human ESCI labels on
    the pairs whose label comes from ESCI (sampled negatives carry an *assumed* label and are
    reported separately), checks the selected relevance scorer against the annotations, and — once
    the three human columns are filled — computes Fleiss' and pairwise Cohen's kappa.
    """
    from ppc_optimizer.evaluation.reporting import write_table
    from ppc_optimizer.relevance.evaluate import cohen_kappa, evaluate_relevance, fleiss_kappa

    load_config(config)  # validates the config path
    sheet = pd.read_csv(LABELS / "annotation_round1.csv", dtype=str).fillna("")
    rel = pd.read_parquet(PROCESSED / "relevance.parquet")
    df = sheet.merge(rel, on=["product_id", "search_term"], how="left")
    rows = []
    binar = lambda s: s.isin(["E", "S"]).astype(int).to_numpy()  # noqa: E731
    for src, g in [
        ("ESCI human label", df[df["label_source"] == "esci"]),
        ("sampled negative (assumed I)", df[df["label_source"] == "sampled"]),
    ]:
        a, gold = g["label_assistant"], g["esci_label"]
        rows.append({"comparison": f"assistant vs {src}", "n": len(g), "accuracy_4class": float((a == gold).mean()),
                     "kappa_4class": cohen_kappa(a.to_numpy(), gold.to_numpy()) if src.startswith("ESCI") else float("nan"),
                     "accuracy_binary": float((binar(a) == binar(gold)).mean()),
                     "kappa_binary": cohen_kappa(binar(a), binar(gold)) if src.startswith("ESCI") else float("nan")})  # fmt: skip
    write_table(pd.DataFrame(rows), "annotation_agreement",
                "In-domain annotation: automated (assistant) pass vs Amazon ESCI labels",
                "Assistant labels are a disclosed automated annotation, not human labels. Binary: E+S = relevant.")  # fmt: skip
    import pickle

    with open(MODELS / "relevance_calibrators.pkl", "rb") as fh:
        art = pickle.load(fh)
    y = binar(df["label_assistant"])
    sc = {n: df[f"{n}_prob"].to_numpy() for n in ["R1_tfidf", "R2_bm25", "R3_minilm"]}
    m = evaluate_relevance(sc, y, {n: art["thresholds"][n] for n in sc})
    write_table(m, "relevance_vs_assistant_labels", "Relevance scorers on the 300 in-domain pairs (assistant labels as reference)",
                f"n = {len(df)}; thresholds from ESCI-val.")  # fmt: skip
    human = ["label_ahad", "label_wahab", "label_faheem"]
    done = df[(df[human] != "").all(axis=1)]
    if len(done):
        cats = ["E", "S", "C", "I"]
        counts = np.stack([sum((done[c] == k).astype(int) for c in human) for k in cats], axis=1)
        _say(f"human annotation: n={len(done)}, Fleiss kappa={fleiss_kappa(counts):.3f}")
    else:
        _say("human annotation columns are empty — Fleiss kappa not computed")
    _say(f"annotation agreement written ({len(df)} pairs)")


SENSITIVITY = {
    # (a) weak relevance→CVR link: ESCI classes much closer in latent CVR (threat R3)
    "weak_relevance_link": {"latent_cvr": {"E": {"a": 3.0, "b": 22.0}, "S": {"a": 2.5, "b": 25.0},
                                           "C": {"a": 2.0, "b": 28.0}, "I": {"a": 1.5, "b": 30.0}}},
    # (b) high noise: 2× CVR drift and 2× structural-break rate
    "high_noise": {"dynamics": {"cvr_drift_sigma": 0.04, "structural_break_prob": 0.06}},
    # (c) short history: policies start after 9 instead of 18 weeks
    "short_history": {"start_week": 9},
}  # fmt: skip


def _redraw_theta(terms: pd.DataFrame, catalog: pd.DataFrame, lat: dict, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    eff = terms["product_id"].map(catalog.set_index("product_id")["product_effect"]).to_numpy()
    cls = {k: v for k, v in lat.items() if k in ("E", "S", "C", "I")}
    a = terms["esci_label"].map({k: v["a"] for k, v in cls.items()}).to_numpy()
    b = terms["esci_label"].map({k: v["b"] for k, v in cls.items()}).to_numpy()
    return terms.assign(theta0=np.minimum(rng.beta(a, b) * eff, 0.6))


@app.command()
def sensitivity(config: str = "decision.yaml", replications: int = 5) -> None:
    """Re-run the policy comparison under perturbed simulator assumptions (protocol §5)."""
    import copy
    import json

    from ppc_optimizer.evaluation.ablation import run_ablations
    from ppc_optimizer.evaluation.reporting import write_table
    from ppc_optimizer.paths import TABLES

    dcfg = load_config(config)
    base_s = load_config("simulator.yaml")
    fcfg = load_config("forecasting.yaml")
    summ = json.loads((TABLES / "forecast_summary.json").read_text())
    catalog = pd.read_parquet(SYNTHETIC / "products.parquet")
    terms0 = pd.read_parquet(SYNTHETIC / "terms.parquet")
    rel_p = PROCESSED / "relevance.parquet"
    rel = pd.read_parquet(rel_p) if rel_p.exists() else None
    pols = [
        "full",
        "full_asym",
        "no_relevance",
        "no_uncertainty",
        "acos_only",
        "fixed_rule",
        "no_op",
        "oracle",
    ]
    rows = []
    for name, ov in SENSITIVITY.items():
        scfg = copy.deepcopy(base_s)
        terms, start = terms0, dcfg["evaluation"]["start_week"]
        if "latent_cvr" in ov:
            scfg["latent_cvr"].update(ov["latent_cvr"])
            terms = _redraw_theta(terms0, catalog, scfg["latent_cvr"], scfg["seed"])
        if "dynamics" in ov:
            scfg["dynamics"].update(ov["dynamics"])
        start = ov.get("start_week", start)
        _say(f"sensitivity: {name}")
        res, _ = run_ablations(catalog, terms, rel, scfg, fcfg, dcfg, summ["selected_model"], summ["lgb_rounds"],
                               replications, start, dcfg["evaluation"]["horizon_weeks"], pols, seed0=5000)  # fmt: skip
        m = res.groupby("policy", sort=False)[
            ["true_profit", "unsafe_actions", "abstention_rate", "constraint_violations"]
        ].mean()
        rows.append(m.reset_index().assign(scenario=name))
        assert res["constraint_violations"].sum() == 0
    out = pd.concat(rows, ignore_index=True)[
        [
            "scenario",
            "policy",
            "true_profit",
            "unsafe_actions",
            "abstention_rate",
            "constraint_violations",
        ]
    ]
    write_table(out, "policy_sensitivity", "Sensitivity of the policy comparison to simulator assumptions",
                f"SIMULATED; {replications} replications per scenario; means.", floatfmt="{:.3f}")  # fmt: skip
    _say("sensitivity done")


if __name__ == "__main__":
    app()
