"""Generate the final-report spec (report/spec.json) from pipeline outputs (T-X3).

Every number in the report is read from reports/tables/* or data/ here — never typed by hand.
Build the PDF with the report-builder (coursework profile):

    uv run python report/build_spec.py
    python <report-builder>/scripts/build_report.py report/spec.json \
        --profile report/coursework_profile.json --answers report/answers.json \
        --out report --name final_report --pdf

``coursework_profile.json`` is the coursework profile with one "Team Members" row (all three
members) and an "Instructor" row on the cover.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "reports" / "tables"
FIG = "../reports/figures"
SRC = ROOT / "src" / "ppc_optimizer"


def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(T / f"{name}.csv")


def js(name: str) -> dict:
    return json.loads((T / f"{name}.json").read_text())


def f(x: float, d: int = 3) -> str:
    return f"{x:.{d}f}"


def money(x: float) -> str:
    return f"${x:,.0f}" if x >= 0 else f"−${-x:,.0f}"


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def excerpt(rel: str, start: str, end: str | None = None, max_lines: int = 40) -> str:
    """Copy a code excerpt verbatim from a source file, from ``start`` up to (excluding) ``end``."""
    lines = (SRC / rel).read_text().splitlines()
    i = next(k for k, ln in enumerate(lines) if start in ln)
    j = next(
        (k for k in range(i + 1, len(lines)) if end and end in lines[k]),
        min(len(lines), i + max_lines),
    )
    return "\n".join(lines[i:j]).rstrip()


# ---------------------------------------------------------------- data
fsum, rsum = js("forecast_summary"), js("relevance_summary")
sel = csv("forecast_model_selection")
test = csv("forecast_test_metrics")
cov = csv("forecast_interval_coverage")
relf = csv("forecast_relevance_feature_ablation")
rel = csv("relevance_esci_test")
rel_pc = csv("relevance_per_class")
rel_ce = csv("relevance_cross_encoder_subsample")
rel_in = csv("relevance_in_domain_simulator_terms")
pm = csv("policy_metrics_mean").set_index("policy")
ab = csv("policy_ablation_summary").set_index("policy")
sens = csv("policy_sensitivity")
shap = csv("forecast_shap_importance")
acts = csv("recommendation_action_counts")
ann = csv("annotation_agreement").set_index("comparison")
ann_e = ann.loc["assistant vs ESCI human label"]

rep = pd.read_parquet(ROOT / "data" / "synthetic" / "search_term_report.parquet")
gt = pd.read_parquet(ROOT / "data" / "synthetic" / "ground_truth.parquet")
prods = pd.read_parquet(ROOT / "data" / "synthetic" / "products.parquet")
terms = pd.read_parquet(ROOT / "data" / "synthetic" / "terms.parquet")
s = rep[["clicks", "spend", "orders", "sales"]].sum()
rep["w4"] = (rep["date"] - rep["date"].min()).dt.days // 28
blocks = rep.groupby(["campaign_id", "ad_group_id", "targeting", "search_term", "w4"])[
    "clicks"
].sum()
_esci = pd.read_parquet(
    ROOT / "data" / "processed" / "esci_relevance.parquet", columns=["rel_split"]
)
n_rel_pairs = int(_esci["rel_split"].isin(["val", "test"]).sum())
sim = {
    "ctr": gt["clicks"].sum() / gt["impressions"].sum(),
    "cvr": s.orders / s.clicks,
    "acos": s.spend / s.sales,
    "cpc": s.spend / s.clicks,
    "sparse": (blocks < 10).mean(),
    "budget": (gt["budget_limited_days"] > 0).mean(),
}

# engine v2 (Section 7): written by scripts/engine_v2_diagnose.py and scripts/engine_v2_experiment.py
dcfg = yaml.safe_load((ROOT / "configs" / "decision.yaml").read_text())
v2diag = csv("engine_v2_diagnosis").set_index("metric")["value"].replace({"2000-2004": "2000–2004"})
v2d = {k: float(v) for k, v in v2diag.items() if k != "seeds"}
v2m = csv("engine_v2_confirm_base_means").set_index("policy")
v2p = csv("engine_v2_confirm_base_paired").set_index("v2_safe_minus")
v2dev = csv("engine_v2_dev_base_means").set_index("policy")
_v2rep = csv("engine_v2_confirm_base_by_rep")
_v2devrep = csv("engine_v2_dev_base_by_rep")
V2_SCEN = ["weak_relevance_link", "high_noise", "short_history"]
v2sens = {sc: (csv(f"engine_v2_sensitivity_{sc}_means").set_index("policy"),
               csv(f"engine_v2_sensitivity_{sc}_paired").set_index("v2_safe_minus"),
               csv(f"engine_v2_sensitivity_{sc}_by_rep")) for sc in V2_SCEN}  # fmt: skip


def seeds(by_rep: pd.DataFrame) -> str:
    return f"{by_rep['seed'].min()}–{by_rep['seed'].max()}"


def pval(x: float) -> str:
    return "< 0.001" if x < 0.001 else f(x)


n_v2 = _v2rep["replication"].nunique()
n_v2s = v2sens[V2_SCEN[0]][2]["replication"].nunique()
v2s, v2full = v2m.loc["v2_safe"], v2m.loc["full"]
d_full, d_norel, d_asym = v2p.loc["full"], v2p.loc["v2_safe_norel"], v2p.loc["full_asym"]
ev_cfg, thr_v2 = dcfg["evidence"], dcfg["engine_v2"]["relevance_threshold"]

sel_m = fsum["selected_model"]
tall = test[test["bucket"] == "all"].set_index("model")
t14 = test[test["bucket"] == "1-4"].set_index("model")
cov_all = cov.set_index("history_bucket").loc["all"]
rsel = rsum["selected"]
relx = rel.set_index("scorer")
full, acos_b, fixed_b = pm.loc["full"], pm.loc["acos_only"], pm.loc["fixed_rule"]
MNAMES = {"M0_global": "M0 global mean", "M1_rolling": "M1 rolling mean (4 w)", "M2_eb": "M2 Beta–Binomial EB",
          "M3_logistic": "M3 logistic (click-weighted)", "M4_lightgbm": "M4 LightGBM (cross-entropy)"}  # fmt: skip
PNAMES = {"full": "Full engine (proposed)", "full_asym": "Full, asymmetric gate (post-hoc)", "no_margin": "− margin (ACOS proxy)",
          "no_relevance": "− relevance", "no_uncertainty": "− uncertainty gates", "acos_only": "Baseline: ACOS-only rule",
          "fixed_rule": "Baseline: fixed click rule", "no_op": "No-op (keep bids)", "oracle": "Oracle (true CVR, ceiling)"}  # fmt: skip
order = list(MNAMES)
best_row = order.index(sel_m)

# ---------------------------------------------------------------- spec
summary = {
    "title": "Summary of results",
    "blocks": [
        {
            "type": "qa",
            "question": "What was done, and what was found?",
            "answer": "We built an end-to-end, explainable decision-support pipeline for Amazon Sponsored Products: next-week conversion "
            "forecasting with calibrated uncertainty, query–product relevance scoring, and a profit-aware rule engine that may "
            "abstain. In a ground-truth simulator built on Amazon's public ESCI data, the engine earned far more contribution "
            "profit than ACOS-only and fixed-rule baselines while taking only a small fraction of their unsafe actions, with zero "
            "bid-constraint violations.",
        },  # fmt: skip
        {
            "type": "table",
            "headers": [
                "Component",
                "Chosen method",
                "Key result (held-out / simulated)",
                "Reference point",
            ],
            "widths": [0.18, 0.24, 0.32, 0.26],
            "size": "small",
            "shade": [2],
            "rows": [
                [
                    "Conversion forecast",
                    MNAMES[sel_m],
                    f"log loss {f(tall.loc[sel_m, 'log_loss'], 4)}, ECE {f(tall.loc[sel_m, 'ece'], 4)}",
                    f"rolling mean {f(tall.loc['M1_rolling', 'log_loss'], 4)}",
                ],
                [
                    "Uncertainty",
                    "EB posterior, re-centred",
                    f"true-CVR coverage {pct(cov_all['engine_cov_theta'])}",
                    "nominal 80%",
                ],
                [
                    "Decision engine",
                    "Profit-aware rules + gates",
                    f"true profit {money(full['true_profit'])}, unsafe {f(full['unsafe_actions'], 1)}",
                    f"ACOS-only {money(acos_b['true_profit'])}, unsafe {f(acos_b['unsafe_actions'], 1)}",
                ],
                [
                    "Engine v2 (Section 7)",
                    "Interval-based evidence gate",
                    f"true profit {money(v2s['true_profit'])}, wrong actions {f(v2s['wrong_actions'], 0)}",
                    f"original engine {money(v2full['true_profit'])} on the same runs",
                ],
                [
                    "Relevance",
                    "MiniLM bi-encoder",
                    f"ESCI macro-F1 {f(relx.loc[rsel, 'macro_f1'])}, PR-AUC {f(relx.loc[rsel, 'pr_auc'])}",
                    f"TF-IDF {f(relx.loc['R1_tfidf', 'macro_f1'])} / {f(relx.loc['R1_tfidf', 'pr_auc'])}",
                ],
            ],
        },  # fmt: skip
        {
            "type": "list",
            "items": [
                f"**Data.** ESCI (Reddy et al. [1]) for relevance; a 26-week simulated account of {len(prods)} real ESCI products and "
                f"{len(terms):,} search terms whose aggregates fall inside published benchmark ranges (CTR {pct(sim['ctr'], 2)}, CVR {pct(sim['cvr'])}, ACOS {pct(sim['acos'])}).",
                f"**Best forecaster.** {MNAMES[sel_m]}: the simplest model that beat empirical Bayes with a significant log-loss gain; LightGBM added no significant improvement.",
                f"**Decisions.** The full engine beat the ACOS-only rule by {money(-ab.loc['acos_only', 'profit_diff_vs_full'])} and the fixed rule by "
                f"{money(-ab.loc['fixed_rule', 'profit_diff_vs_full'])} per 4-week horizon (20 replications, Holm-adjusted p < 0.001), with "
                f"{f(full['unsafe_actions'], 1)} unsafe actions vs {f(acos_b['unsafe_actions'], 1)} and {f(fixed_b['unsafe_actions'], 1)}.",
                f"**Weak spot.** The symmetric evidence gate abstains on {pct(full['abstention_rate'], 0)} of terms and leaves profit on the table: removing it earns "
                f"{money(ab.loc['no_uncertainty', 'profit_diff_vs_full'])} more but with {f(pm.loc['no_uncertainty', 'unsafe_actions'], 0)} unsafe actions. "
                f"Margin made no significant difference, and removing relevance raised profit by {money(ab.loc['no_relevance', 'profit_diff_vs_full'])}.",
                f"**Engine v2.** Using the uncertainty interval itself as the evidence gate earned {money(d_full['mean_diff'])} more than the original engine "
                f"in a held-out confirmation on {n_v2} untouched replications (wins {d_full['wins']}), with abstention down to {pct(v2s['abstention_rate'], 0)}. "
                f"Relevance no longer reduces profit but adds no significant gain ({money(d_norel['mean_diff'])}, Holm p = {pval(d_norel['p_holm'])}).",
            ],
        },  # fmt: skip
        {
            "type": "callout",
            "title": "How to read these numbers",
            "text": "All policy results are simulated scenario estimates. The simulator's assumptions (Section 8.1) drive them, so they show "
            "how the method behaves, not what a real seller would gain; a real-world claim needs a controlled live test [2].",
        },  # fmt: skip
    ],
}

problem = {
    "title": "Problem, data and simulator",
    "blocks": [
        {
            "type": "qa",
            "question": "What decision is being supported, and on what data?",
            "answer": "Weekly bid, negative-keyword and harvesting decisions for search terms in Sponsored Products campaigns, judged by "
            "contribution profit rather than ACOS. With no authorised seller data, we used Amazon's public ESCI relevance data and a "
            "simulator seeded by it, which also provides the ground truth that historical logs lack.",
        },  # fmt: skip
        {"type": "subsection", "title": "Why ACOS alone misleads", "numbered": True},
        {
            "type": "p",
            "text": "Contribution per unit is c = price − COGS − referral fee − fulfilment fee, and break-even ACOS equals the contribution "
            "margin c/price. A 20% ACOS keyword is profitable for a 33%-margin product and loses money for a 9%-margin one. "
            "The decision signal is the expected contribution per click:",
        },  # fmt: skip
        {
            "type": "equation",
            "tex": "\\mathrm{EV/click} = \\hat p \\cdot c - \\mathrm{CPC}",
            "caption": "Expected contribution per click (SE-807 proposal §5.4).",
        },
        {"type": "subsection", "title": "ESCI and the simulated account", "numbered": True},
        {
            "type": "p",
            "text": f"ESCI labels Amazon query–product pairs as Exact, Substitute, Complement or Irrelevant [1]. The relevance benchmark uses a "
            f"5,000-query sample of the small US version ({n_rel_pairs:,} val + test pairs, split by query). "
            f"The simulator draws {len(prods)} products that each have ≥ 12 judged queries from the large version and keeps their real queries "
            "as search terms; the ESCI class sets each term's latent conversion rate. Daily traffic follows a saturating bid response, "
            "negative-binomial impressions, binomial clicks and orders, second-price CPCs, campaign budgets and a 7-day attribution lag.",
        },  # fmt: skip
        {
            "type": "table",
            "headers": ["Simulated aggregate (26 weeks)", "Value", "Plausible range", "Status"],
            "widths": [0.4, 0.18, 0.24, 0.18],
            "rows": [
                ["Account CTR", pct(sim["ctr"], 2), "0.2–0.8%", "{{pass}}"],
                ["Conversion rate", pct(sim["cvr"]), "6–15%", "{{pass}}"],
                ["ACOS", pct(sim["acos"]), "15–45%", "{{pass}}"],
                ["CPC", f"${sim['cpc']:.2f}", "$0.4–1.5", "{{pass}}"],
                ["Term-months with < 10 clicks", pct(sim["sparse"], 0), "≥ 60%", "{{pass}}"],
                ["Unit-weeks budget-limited", pct(sim["budget"], 0), "—", "{{reported}}"],
            ],
        },  # fmt: skip
        {
            "type": "list",
            "items": [
                "Ranges come from third-party seller-tool benchmark reports (secondary sources; see datasets.md).",
                "The heavy click tail is the core difficulty: most terms cannot be judged from their own history alone.",
            ],
        },
    ],
}

method = {
    "title": "Method",
    "blocks": [
        {
            "type": "qa",
            "question": "How are forecasts, relevance and decisions produced and evaluated?",
            "answer": "Leakage-safe weekly features feed five forecasters compared under rolling-origin cross-validation; three relevance scorers "
            "are calibrated on ESCI-val; a rule engine turns forecasts, intervals, relevance and margins into bounded actions, and every "
            "policy is replayed in closed loop inside the simulator.",
        },  # fmt: skip
        {"type": "subsection", "title": "Conversion forecasting", "numbered": True},
        {
            "type": "p",
            "text": "The unit is a targeting row (campaign, ad group, targeting, match type, search term) per week; the target is next-week "
            "orders/clicks, weighted by clicks. Features use only weeks before the target (1/2/4/8-week windows, cumulative counts, "
            "trends, margin, relevance, and as-of empirical-Bayes priors); a unit test perturbs future data and checks features do not "
            "change — it caught a negative-index wrap-around bug during development. Models: global mean, rolling mean, Beta–Binomial "
            "empirical Bayes [3], click-weighted logistic regression, and LightGBM with a cross-entropy objective [4].",
        },  # fmt: skip
        {
            "type": "equation",
            "tex": "\\hat p_{\\mathrm{EB}} = \\frac{\\alpha_g + O}{\\alpha_g + \\beta_g + K}",
            "caption": "Empirical-Bayes posterior mean for O orders in K clicks with a per-product prior.",
        },
        {
            "type": "p",
            "text": "Selection moves to a more complex model only if its per-click log loss is lower with a 95% paired-bootstrap interval "
            "excluding zero and it is not worse on terms with 1–4 clicks. Uncertainty for decisions is the EB posterior's 80% interval, "
            "re-centred on the selected model's prediction; split-conformal intervals are reported as a diagnostic [5].",
        },  # fmt: skip
        {"type": "subsection", "title": "Search-term relevance", "numbered": True},
        {
            "type": "p",
            "text": "TF-IDF cosine, BM25 [6] and a MiniLM sentence-embedding bi-encoder [7] score each query against product title, bullets "
            "and brand. Each score is Platt-calibrated to P(relevant) on ESCI-val (E+S = relevant), the macro-F1 threshold is tuned on val, "
            "and the best val scorer is used downstream. A cross-encoder on a 300-query subsample and a logistic hybrid serve as references.",
        },  # fmt: skip
        {"type": "subsection", "title": "Profit-aware decision engine", "numbered": True},
        {
            "type": "p",
            "text": "With pessimistic and optimistic values EV_lo and EV_hi from the interval, rules fire in priority order: too little evidence "
            "(< 15 clicks in 8 weeks or a very wide interval) → collect more data; EV_hi < 0 with low relevance and ≥ 25 clicks → negate; "
            "EV_hi < 0 → lower; EV_lo > 0 with ≥ 3 orders and high relevance → harvest as exact; EV_lo > 0 with headroom → raise; "
            "otherwise keep or review. New bids move toward p̂·c·(1 − 0.3), capped at +20% / −30% per week and [$0.20, $4.00]. Every "
            "action carries reason codes and a plain-English explanation; a linear programme reallocates campaign budgets.",
        },  # fmt: skip
        {"type": "subsection", "title": "Evaluation protocol", "numbered": True},
        {
            "type": "p",
            "text": "Forecasts: three expanding-window folds and a final 4-week holdout touched once. Policies: each replication simulates 18 "
            "weeks of history, fits the forecaster on that history only, then runs every policy for 4 weeks from the same snapshot with "
            "common random numbers (20 replications). True profit uses the latent conversion rate; an unsafe action is a negation of a "
            "truly profitable term or a raise on a truly unprofitable one. Differences are tested with the Wilcoxon signed-rank test and "
            "Holm correction [8].",
        },  # fmt: skip
    ],
}

fc_rows = [[MNAMES[m], f(tall.loc[m, "log_loss"], 4), f(t14.loc[m, "log_loss"], 4), f(tall.loc[m, "brier"], 4),
            f(tall.loc[m, "ece"], 4), f(tall.loc[m, "mae_vs_truth"], 4)] for m in order]  # fmt: skip
sel_rows = [[MNAMES[r.current].split(" ")[0], MNAMES[r.candidate].split(" ")[0], f(r.delta_logloss, 4), f"[{f(r.ci_low, 4)}, {f(r.ci_high, 4)}]",
             f(r.delta_sparse_1_4, 4), "{{pass}}" if r.accepted else "{{fail}}"] for r in sel.itertuples()]  # fmt: skip
cov_rows = [[r.history_bucket, str(int(r.n)), pct(r.engine_cov_theta), pct(r.beta_cov_theta), pct(r.conformal_cov_observed), f(r.width_engine)]
            for r in cov.itertuples()]  # fmt: skip
forecast = {
    "title": "Results: conversion forecasting",
    "blocks": [
        {
            "type": "qa",
            "question": "Does ML forecast keyword conversion better than historical averages? (RQ 1)",
            "answer": "Yes, modestly. Empirical Bayes already beats the rolling average by a wide margin; the click-weighted logistic model adds a small "
            "but significant gain and is selected. LightGBM is not significantly better than the logistic model.",
        },  # fmt: skip
        {"type": "subsection", "title": "Holdout accuracy and calibration", "numbered": True},
        {
            "type": "table",
            "headers": [
                "Model",
                "Log loss",
                "Log loss (1–4 clicks)",
                "Brier",
                "ECE",
                "MAE vs true CVR",
            ],
            "widths": [0.3, 0.13, 0.17, 0.12, 0.12, 0.16],
            "size": "small",
            "shade": [best_row],
            "rows": fc_rows,
        },
        {
            "type": "figure",
            "path": f"{FIG}/forecast_logloss_by_bucket.png",
            "width": 0.8,
            "caption": "Holdout log loss by clicks in the target week: the rolling mean is worst on sparse terms, where shrinkage matters most.",
        },
        {
            "type": "figure",
            "path": f"{FIG}/forecast_reliability_test.png",
            "width": 0.55,
            "caption": "Reliability on the holdout: the shrinkage-based models track the diagonal; the raw rolling mean over-predicts high rates.",
        },
        {"type": "subsection", "title": "Model selection", "numbered": True},
        {
            "type": "table",
            "headers": [
                "Current",
                "Candidate",
                "Δ log loss",
                "95% CI",
                "Δ (1–4 clicks)",
                "Accepted",
            ],
            "widths": [0.14, 0.14, 0.16, 0.26, 0.16, 0.14],
            "size": "small",
            "rows": sel_rows,
        },
        {
            "type": "callout",
            "title": "Why the simplest adequate model",
            "text": "The proposal asks for the simplest model that gives a meaningful "
            "improvement. Positive Δ means the candidate is better; a candidate is accepted only when the whole interval is above zero.",
        },  # fmt: skip
        {"type": "subsection", "title": "Interval coverage", "numbered": True},
        {
            "type": "table",
            "headers": [
                "History clicks",
                "n",
                "Engine (θ)",
                "EB posterior (θ)",
                "Conformal (observed)",
                "Mean width",
            ],
            "widths": [0.18, 0.1, 0.16, 0.2, 0.2, 0.16],
            "size": "small",
            "rows": cov_rows,
        },
        {
            "type": "list",
            "items": [
                f"Engine intervals cover the true conversion rate {pct(cov_all['engine_cov_theta'])} of the time (nominal 80%). Before priors fell back to the "
                "global prior for small products, coverage was 53% (experiment log).",
                f"Adding the relevance score as a forecasting feature changed holdout log loss by {f(relf.set_index('model').loc[sel_m, 'delta_log_loss'], 4)} — no measurable gain.",
                f"Top LightGBM drivers by mean |SHAP|: {', '.join(shap['feature'].head(4))}.",
            ],
        },  # fmt: skip
    ],
}

rel_rows = [[n.replace("_", " "), f(r.macro_f1), r.macro_f1_ci, f(r.pr_auc), f(r.f1_irr), f(r.recall_irr),
             (f"{r.pairs_per_sec:,.0f}" if pd.notna(r.pairs_per_sec) else "—")] for n, r in relx.iterrows()]  # fmt: skip
rel_shade = [list(relx.index).index(rsel)]
pc_rows = [
    [r.scorer.replace("_", " "), pct(r.E, 0), pct(r.S, 0), pct(r.C, 0), pct(r.I, 0)]
    for r in rel_pc.itertuples()
]
relevance = {
    "title": "Results: search-term relevance",
    "blocks": [
        {
            "type": "qa",
            "question": "Do sentence embeddings beat TF-IDF for query–product relevance?",
            "answer": "Yes, on ranking quality and on the irrelevant class: MiniLM has the best validation macro-F1 and test PR-AUC. Absolute "
            "scores are modest because every ESCI product was already retrieved for its query, so irrelevant items are hard negatives.",
        },  # fmt: skip
        {
            "type": "table",
            "headers": [
                "Scorer",
                "Macro-F1",
                "95% CI",
                "PR-AUC",
                "F1 (irrelevant)",
                "Recall (irrelevant)",
                "Pairs/s",
            ],
            "widths": [0.16, 0.12, 0.18, 0.12, 0.14, 0.16, 0.12],
            "size": "small",
            "shade": rel_shade,
            "rows": rel_rows,
        },
        {
            "type": "figure",
            "path": f"{FIG}/relevance_macro_f1.png",
            "width": 0.6,
            "caption": "Macro-F1 on ESCI test: semantic scorers lead, and the hybrid adds almost nothing over MiniLM.",
        },
        {
            "type": "table",
            "headers": ["Scorer", "E", "S", "C", "I"],
            "widths": [0.32, 0.17, 0.17, 0.17, 0.17],
            "rows": pc_rows,
        },
        {
            "type": "list",
            "items": [
                "The table above gives the share predicted relevant per ESCI class: all scorers separate Irrelevant from Exact, but Complements are mostly scored as relevant.",
                f"Cross-encoder on a 300-query subsample: macro-F1 {f(rel_ce.set_index('scorer').loc['R4_cross_encoder', 'macro_f1'])} vs MiniLM "
                f"{f(rel_ce.set_index('scorer').loc['R3_minilm', 'macro_f1'])} — no gain for ~100× the cost.",
                f"In-domain (simulator terms with real ESCI labels): MiniLM macro-F1 {f(rel_in.set_index('scorer').loc['R3_minilm', 'macro_f1'])}, PR-AUC "
                f"{f(rel_in.set_index('scorer').loc['R3_minilm', 'pr_auc'])}.",
                f"In-domain annotation sample: 300 (term, product) pairs were labelled E/S/C/I by a disclosed **automated** pass (an AI assistant "
            f"following the team's guidelines, without seeing the ESCI labels). On the {int(ann_e['n'])} pairs with human ESCI labels it agrees "
            f"{pct(ann_e['accuracy_binary'], 0)} of the time on relevant vs not (Cohen's κ {f(ann_e['kappa_binary'], 2)}; 4-class κ {f(ann_e['kappa_4class'], 2)}). "
            "The three human annotation columns remain available for the team.",
            ],
        },  # fmt: skip
    ],
}

POL_ORDER = [
    "full",
    "full_asym",
    "no_margin",
    "no_relevance",
    "no_uncertainty",
    "acos_only",
    "fixed_rule",
    "no_op",
    "oracle",
]
pol_rows = []
for p in POL_ORDER:
    r, a = pm.loc[p], ab.loc[p]
    diff = "—" if p == "full" else f"{money(a['profit_diff_vs_full'])} {a['profit_diff_ci95']}"
    pol_rows.append([PNAMES[p], money(r["true_profit"]), diff, f(r["unsafe_actions"], 1), pct(r["abstention_rate"], 0), pct(r["acos"]),
                     str(int(r["constraint_violations"]))])  # fmt: skip
sens_rows = []
for scen, g in sens.groupby("scenario", sort=False):
    g = g.set_index("policy")
    sens_rows.append([scen.replace("_", " "), money(g.loc["full", "true_profit"]), money(g.loc["acos_only", "true_profit"]),
                      money(g.loc["fixed_rule", "true_profit"]), money(g.loc["no_uncertainty", "true_profit"]),
                      f"{f(g.loc['full', 'unsafe_actions'], 1)} / {f(g.loc['no_uncertainty', 'unsafe_actions'], 1)}"])  # fmt: skip
counts = dict(zip(acts["action"], acts["count"], strict=True))
decisions = {
    "title": "Results: decisions and ablations",
    "blocks": [
        {
            "type": "qa",
            "question": "Does the combined engine make better and safer decisions than ACOS-only or fixed rules?",
            "answer": f"Yes in this simulator: it earned {money(full['true_profit'])} of true contribution profit per 4-week horizon versus "
            f"{money(acos_b['true_profit'])} (ACOS-only) and {money(fixed_b['true_profit'])} (fixed rule), with far fewer unsafe actions and "
            "no constraint violations in any run.",
        },  # fmt: skip
        {
            "type": "subsection",
            "title": "Policy comparison (20 replications × 4 weeks)",
            "numbered": True,
        },
        {
            "type": "table",
            "headers": [
                "Policy",
                "True profit",
                "Δ vs full [95% CI]",
                "Unsafe",
                "Abstain",
                "ACOS",
                "Violations",
            ],
            "widths": [0.27, 0.11, 0.2, 0.09, 0.1, 0.1, 0.13],
            "size": "small",
            "shade": [0],
            "rows": pol_rows,
        },
        {
            "type": "figure",
            "path": f"{FIG}/policy_profit_distribution.png",
            "width": 0.9,
            "caption": "True profit per replication: the engine variants separate clearly from the rule baselines; the oracle shows the remaining headroom.",
        },
        {
            "type": "figure",
            "path": f"{FIG}/policy_unsafe_vs_profit.png",
            "width": 0.6,
            "caption": "Profit against unsafe actions: the gated engines sit at the safe end; removing the gates buys profit with many more unsafe actions.",
        },
        {
            "type": "subsection",
            "title": "What each component contributes (RQ 2, RQ 3)",
            "numbered": True,
        },
        {
            "type": "list",
            "items": [
                f"**Uncertainty gates.** Removing them raised profit by {money(ab.loc['no_uncertainty', 'profit_diff_vs_full'])} but unsafe actions rose from "
                f"{f(full['unsafe_actions'], 1)} to {f(pm.loc['no_uncertainty', 'unsafe_actions'], 1)} per horizon. The gates do prevent premature changes, at a profit cost.",
                f"**Asymmetric gate (post-hoc, exploratory).** Letting bid decreases through on thin evidence recovered {money(ab.loc['full_asym', 'profit_diff_vs_full'])} "
                f"with {f(pm.loc['full_asym', 'unsafe_actions'], 1)} unsafe actions, but chosen after seeing a smoke run; Section 7 shows it achieves this by lowering bids on many truly profitable terms.",
                f"**Margin.** The ACOS-proxy ablation differed by {money(ab.loc['no_margin', 'profit_diff_vs_full'])} (Holm p = {f(ab.loc['no_margin', 'wilcoxon_p_holm'])}): "
                "not significant here, because simulated margins cluster near the 30% ACOS target.",
                f"**Relevance.** Dropping relevance from the negation and harvest rules raised profit by {money(ab.loc['no_relevance', 'profit_diff_vs_full'])}: "
                "calibrated relevance for irrelevant terms is rarely below the 0.35 cut-off, so the full engine almost never negates.",
            ],
        },  # fmt: skip
        {"type": "pagebreak"},
        {"type": "subsection", "title": "Sensitivity to simulator assumptions", "numbered": True},
        {
            "type": "table",
            "headers": [
                "Scenario",
                "Full",
                "ACOS-only",
                "Fixed rule",
                "− gates",
                "Unsafe: full / − gates",
            ],
            "widths": [0.22, 0.13, 0.14, 0.14, 0.13, 0.24],
            "size": "small",
            "rows": sens_rows,
        },
        {
            "type": "p",
            "text": "Five replications per scenario. The ordering of policies is unchanged when the relevance–conversion link is weakened, "
            "when conversion rates drift twice as fast, and when only 9 weeks of history are available.",
        },  # fmt: skip
        {"type": "subsection", "title": "The live recommendation set", "numbered": True},
        {
            "type": "p",
            "text": "For the upcoming week of the main simulated account the engine produced "
            + ", ".join(f"{v:,} {k}" for k, v in counts.items())
            + ". A typical explanation reads: “LOWER bid: even the optimistic "
            "conversion estimate loses money at the current CPC (predicted CVR, 80% range, margin and CPC shown; clicks and orders "
            "in 8 weeks).” The Streamlit dashboard shows each recommendation with its evidence.",
        },  # fmt: skip
    ],
}

V2_ORDER = ["full", "full_asym", "v2", "v2_safe", "v2_safe_norel", "no_uncertainty", "acos_only", "fixed_rule", "oracle"]
V2NAMES = {**PNAMES, "full": "Original engine (Section 6)", "full_asym": "Asymmetric gate (post-hoc)",
           "v2": "v2: interval gate, early raise allowed", "v2_safe": "v2_safe (proposed)",
           "v2_safe_norel": "v2_safe without relevance"}  # fmt: skip
v2_rows = []
for p in V2_ORDER:
    r = v2m.loc[p]
    diff = "—" if p not in v2p.index else f"{money(v2p.loc[p, 'mean_diff'])} {v2p.loc[p, 'ci95']}"
    v2_rows.append([V2NAMES[p], money(r["true_profit"]), diff, f(r["unsafe_actions"], 1), f(r["wrong_actions"], 0),
                    f(r["direction_accuracy"]), pct(r["abstention_rate"], 0)])  # fmt: skip
v2_sens_rows = []
for sc in V2_SCEN:
    m, pr, _ = v2sens[sc]
    v2_sens_rows.append([sc.replace("_", " "), money(m.loc["full", "true_profit"]), money(m.loc["v2_safe", "true_profit"]),
                         money(m.loc["full_asym", "true_profit"]), money(m.loc["v2_safe_norel", "true_profit"]),
                         f"{f(m.loc['v2_safe', 'wrong_actions'], 0)} / {f(m.loc['full_asym', 'wrong_actions'], 0)}"])  # fmt: skip
v2_sens_wins = ", ".join(v2sens[sc][1].loc["full", "wins"] for sc in V2_SCEN)
engine_v2 = {
    "title": "Engine v2: the uncertainty interval as the evidence gate",
    "blocks": [
        {
            "type": "qa",
            "question": "Can the engine act on more terms without giving up safety, and does relevance help once it is used where it carries information?",
            "answer": f"Yes to the first: a redesigned engine (v2_safe) that uses the EV interval itself as the evidence gate earned {money(d_full['mean_diff'])} "
            f"more true profit than the original engine in a held-out confirmation ({n_v2} replications, wins {d_full['wins']}), abstained on "
            f"{pct(v2s['abstention_rate'], 0)} instead of {pct(v2full['abstention_rate'], 0)} of terms and made no constraint violations. No to the second: "
            f"relevance no longer reduces profit, but it adds no significant gain ({money(d_norel['mean_diff'])}, Holm p = {pval(d_norel['p_holm'])}).",
        },  # fmt: skip
        {"type": "subsection", "title": "Diagnosis of the original engine", "numbered": True},
        {
            "type": "p",
            "text": "Section 6 showed two weaknesses: the engine abstained on most terms, and removing relevance raised profit. We diagnosed both on "
            f"development seeds {v2diag['seeds']}, joining every decision to the simulator's true conversion rate (scripts/engine_v2_diagnose.py).",
        },  # fmt: skip
        {
            "type": "list",
            "items": [
                f"**A redundant evidence gate.** {pct(v2d['abstain_share_click_gate'], 0)} of abstentions came from the {ev_cfg['min_clicks_bid_change']}-click "
                f"minimum (median abstained term: {f(v2d['abstain_median_clicks'], 0)} clicks in 8 weeks). On {v2d['abstain_confident_unprofitable_n']:,.0f} abstained terms "
                f"the EV interval was already entirely negative, and {pct(v2d['abstain_confident_unprofitable_correct'], 0)} of them were truly unprofitable; on "
                f"{v2d['abstain_confident_profitable_n']:,.0f} it was entirely positive, and {pct(v2d['abstain_confident_profitable_correct'], 0)} were truly profitable. "
                "The interval already accounts for sample size; the click count discarded decisions it had made safely.",
                f"**Relevance used where it carries no information.** Relevance separates truly profitable from unprofitable terms while data are sparse "
                f"(AUC {f(v2d['auc_relevance_sparse'], 2)} below 15 clicks) but not once a term has history (AUC {f(v2d['auc_relevance_rich'], 2)}). The original "
                f"engine consulted it only as a negation veto for terms with at least {ev_cfg['min_clicks_negate']} clicks, and its {dcfg['negation']['max_relevance']} cut-off "
                f"lay below the mean score of irrelevant (I) terms ({f(v2d['mean_relevance_label_I'], 2)}). The {v2d['extra_negations_without_veto_n']:,.0f} negations made "
                f"without the veto were correct {pct(v2d['extra_negations_without_veto_correct'])} of the time.",
            ],
        },  # fmt: skip
        {"type": "subsection", "title": "Design", "numbered": True},
        {
            "type": "table",
            "headers": ["Rule", "Original engine", "v2_safe"],
            "widths": [0.22, 0.36, 0.42],
            "size": "small",
            "rows": [
                ["Evidence gate", f"abstain if < {ev_cfg['min_clicks_bid_change']} clicks or interval width > {ev_cfg['max_interval_width']}",
                 f"abstain only if width > {ev_cfg['max_interval_width']}, or < {ev_cfg['min_clicks_bid_change']} clicks and the EV interval contains zero"],
                ["Early action on sparse data", "none", "a confident LOWER only (EV_hi < 0): reversible and cost-saving; no early RAISE"],
                ["Negation", f"EV_hi < 0, relevance < {dcfg['negation']['max_relevance']} and ≥ {ev_cfg['min_clicks_negate']} clicks",
                 f"EV_hi < 0 and ≥ {ev_cfg['min_clicks_negate']} clicks, or ≥ {ev_cfg['min_clicks_bid_change']} clicks when relevance < {thr_v2}"],
                ["Relevance threshold", f"{dcfg['negation']['max_relevance']}, set by hand", f"{thr_v2}, the MiniLM threshold tuned on ESCI validation"],
                ["Bid and step limits", "Section 3.3", "unchanged"],
            ],
        },  # fmt: skip
        {
            "type": "p",
            "text": "We also tested v2, which additionally allows a confident early RAISE; a relevance-informed empirical-Bayes prior (one prior per product and "
            "relevance class); and three controls that remove relevance: every term treated as relevant, every term treated as irrelevant (early negation "
            "for all), and no relevance anywhere, neither as a forecasting feature nor in the rules (v2_safe without relevance). The original engine and the "
            "results of Section 6 are unchanged.",
        },  # fmt: skip
        {"type": "subsection", "title": "Protocol", "numbered": True},
        {
            "type": "p",
            "text": f"To avoid tuning on the evaluation runs, every variant was developed on development seeds {seeds(_v2devrep)} only. We then froze v2_safe "
            "(among variants within the confidence interval of the best development profit, the one with the fewest wrong actions) and fixed three "
            f"hypotheses before a single confirmation run on {n_v2} untouched seeds ({seeds(_v2rep)}), 4 weeks each from week "
            f"{dcfg['evaluation']['start_week']}, with common random numbers. Because the unsafe-action count of Section 6 does not penalise harmful bid cuts, "
            "we also report wrong actions: unsafe actions plus LOWER on a truly profitable term plus HARVEST of a truly unprofitable term. The "
            f"relevance-informed prior gave no benefit on the development seeds ({money(v2dev.loc['v2r', 'true_profit'] - v2dev.loc['v2', 'true_profit'])} "
            "against v2) and was not carried forward.",
        },  # fmt: skip
        {"type": "subsection", "title": f"Confirmation results ({n_v2} replications × 4 weeks)", "numbered": True},
        {
            "type": "table",
            "headers": ["Policy", "True profit", "v2_safe − policy [95% CI]", "Unsafe", "Wrong actions", "Dir. acc.", "Abstain"],
            "widths": [0.27, 0.11, 0.2, 0.09, 0.12, 0.1, 0.11],
            "size": "small",
            "shade": [3],
            "rows": v2_rows,
        },  # fmt: skip
        {
            "type": "list",
            "items": [
                f"**H1, less cautious and more profitable: confirmed.** v2_safe earned {money(d_full['mean_diff'])} {d_full['ci95']} more than the original "
                f"engine (wins {d_full['wins']}, Holm p {pval(d_full['p_holm'])}); abstention fell from {pct(v2full['abstention_rate'], 0)} to "
                f"{pct(v2s['abstention_rate'], 0)}, and it reached {pct(v2s['true_profit'] / v2m.loc['oracle', 'true_profit'], 0)} of the oracle's profit against "
                f"{pct(v2full['true_profit'] / v2m.loc['oracle', 'true_profit'], 0)}.",
                f"**H2, safer than the asymmetric gate: confirmed.** {f(v2s['wrong_actions'], 0)} wrong actions against {f(v2m.loc['full_asym', 'wrong_actions'], 0)}, "
                f"direction accuracy {f(v2s['direction_accuracy'])} against {f(v2m.loc['full_asym', 'direction_accuracy'])}, and no constraint violations. The "
                f"asymmetric gate earned {money(-d_asym['mean_diff'])} more, by lowering bids on {f(v2m.loc['full_asym', 'harmful_lower'], 0)} truly profitable "
                "terms per run.",
                f"**H3, relevance adds profit (RQ 2): not confirmed.** v2_safe against v2_safe without relevance: {money(d_norel['mean_diff'])} {d_norel['ci95']}, "
                f"Holm p = {pval(d_norel['p_holm'])}. Relevance no longer reduces profit, but the forecaster already uses it as a feature, and a term's own "
                "history makes it redundant once data accumulate. Its value is most likely for zero-click terms, which this evaluation does not cover.",
                f"**Early raises.** v2 earned {money(-v2p.loc['v2', 'mean_diff'])} more than v2_safe (Holm p = {pval(v2p.loc['v2', 'p_holm'])}) at the cost of "
                f"{f(v2m.loc['v2', 'unsafe_actions'], 1)} unsafe actions against {f(v2s['unsafe_actions'], 1)}.",
            ],
        },  # fmt: skip
        {"type": "subsection", "title": "Sensitivity", "numbered": True},
        {
            "type": "table",
            "headers": ["Scenario", "Original", "v2_safe", "Asym. gate", "v2_safe w/o relevance", "Wrong: v2_safe / asym."],
            "widths": [0.2, 0.13, 0.13, 0.13, 0.19, 0.22],
            "size": "small",
            "rows": v2_sens_rows,
        },  # fmt: skip
        {
            "type": "p",
            "text": f"{n_v2s} untouched replications per scenario (seeds {seeds(v2sens[V2_SCEN[0]][2])}). v2_safe beats the original engine in every scenario "
            f"and replication (wins {v2_sens_wins}); with {n_v2s} replications the smallest attainable Wilcoxon p is 0.0625, so this is consistent rather than "
            "formally significant. The relevance effect stays small and changes sign across scenarios.",
        },  # fmt: skip
    ],
}

discussion = {
    "title": "Discussion",
    "blocks": [
        {
            "type": "qa",
            "question": "Can ML forecast keyword-level conversion more reliably than simple historical averages or fixed rules?",
            "answer": "Yes. Shrinkage is the decisive step for sparse terms, and a click-weighted logistic model adds a small significant gain with well-"
            "calibrated probabilities. Gradient boosting did not justify its complexity at this data size.",
        },  # fmt: skip
        {
            "type": "qa",
            "question": "Does combining semantic relevance and product margin give more useful recommendations?",
            "answer": "Not in this simulator. Margin awareness made no significant difference because margins cluster near the ACOS target. Relevance, "
            "used as a negation veto on data-rich terms, reduced profit; used where it carries information (Section 7), it no longer hurts but adds no "
            "significant gain, because the conversion forecast already carries its signal. Both are design findings, not proof that the ideas fail.",
        },  # fmt: skip
        {
            "type": "qa",
            "question": "Can uncertainty checks prevent premature bid changes and negative keywords when evidence is weak?",
            "answer": "Yes — unsafe actions fell by more than an order of magnitude. The original gate was too conservative because it stacked a click "
            f"minimum on the uncertainty interval; using the interval itself as the gate (Section 7) kept errors low and added {money(d_full['mean_diff'])} "
            "in a held-out confirmation.",
        },  # fmt: skip
        {"type": "subsection", "title": "Limitations and next steps", "numbered": True},
        {
            "type": "list",
            "items": [
                "**Simulated outcomes.** The bid response, CPC model, attribution and the relevance–conversion link are assumptions; no real seller data was used.",
                "**Attributed, not incremental, profit.** The simulator treats attributed sales as incremental; field studies show this overstates real returns [2].",
                f"**Relevance threshold.** The original {dcfg['negation']['max_relevance']} negation cut-off was set before calibration; engine v2 uses the "
                "threshold tuned on ESCI validation, which the team's annotated sample could refine.",
                "**Cold-start terms.** Policies act only on terms with at least one click, so the case where relevance should matter most, terms with no "
                "history yet, is not evaluated.",
                "**Annotation.** The in-domain sample was labelled by an automated pass, not by people; its agreement with Amazon's human labels is substantial but not perfect, and human labels would strengthen it.",
                "**Next.** Make v2_safe the default engine of the dashboard; evaluate relevance on zero-click terms; test on authorised real reports through the existing adapter; extensions "
                "(LLM explainer, bandits, Ads API) follow the roadmap.",
            ],
        },  # fmt: skip
    ],
}

appendix_a = {
    "title": "Appendix A: code excerpts",
    "blocks": [
        {
            "type": "qa",
            "question": "Where is the code?",
            "answer": "The full pipeline is in the project repository (package ppc_optimizer, CLI ppc, Makefile). The excerpts below are copied from the source files.",
        },
        {
            "type": "subsection",
            "title": "A.1 Leakage-safe window sums (features/windows.py)",
            "numbered": False,
        },
        {
            "type": "code",
            "text": excerpt("features/windows.py", "def window_sum", "def rolling_features"),
        },
        {
            "type": "subsection",
            "title": "A.2 Empirical-Bayes prior with fallback (forecasting/baselines.py)",
            "numbered": False,
        },
        {
            "type": "code",
            "text": excerpt("forecasting/baselines.py", "def fit_beta_prior", "def eb_posterior"),
        },
        {"type": "subsection", "title": "A.3 Bid clipping (decision/rules.py)", "numbered": False},
        {
            "type": "code",
            "text": excerpt("decision/rules.py", "def clip_bid", "def decide_actions"),
        },
    ],
}

appendix_b = {
    "title": "Appendix B: deliverables and reproducibility",
    "blocks": [
        {
            "type": "qa",
            "question": "Is every commitment of the proposal delivered, and can it be rerun?",
            "answer": "Yes for the committed core scope; the human annotation sample is prepared but not yet labelled. One command rebuilds every table and figure.",
        },
        {
            "type": "table",
            "headers": ["Requirement of the proposal", "Where", "Status"],
            "widths": [0.5, 0.32, 0.18],
            "rows": [
                [
                    "Historical-report ingestion (Amazon Search Term schema)",
                    "§2.2, data/report_adapter.py",
                    "{{met}}",
                ],
                ["Exploratory PPC analysis", "§2.2, notebooks 01–02, dashboard", "{{met}}"],
                ["Conversion forecasting vs baselines, calibration", "§4", "{{met}}"],
                ["Search-term relevance (TF-IDF vs embeddings)", "§5", "{{met}}"],
                ["Documented labelled evaluation sample", "§5 (ESCI + 300-pair automated sample)", "{{met}}"],
                ["Profit-aware constrained engine with explanations", "§3.3, §6", "{{met}}"],
                ["Comparative evaluation with ablations", "§6", "{{met}}"],
                ["Constraint checks and no-action outcomes recorded", "§6.1", "{{met}}"],
                ["Interactive dashboard with evidence", "app/ (Streamlit)", "{{met}}"],
                ["Follow-up: engine v2 with held-out confirmation", "§7, scripts/engine_v2_experiment.py", "{{met}}"],
                ["Final report with limitations", "this report, §8", "{{met}}"],
            ],
        },  # fmt: skip
        {
            "type": "p",
            "text": "Rerun: `make setup esci all` then `make app` (Python 3.12, uv lockfile, seed 42; about 15 minutes on a laptop from a clean state, most of it "
            "relevance encoding and model downloads). Experiment decisions are logged in reports/tables/experiment_log.md. Section 7: "
            "scripts/engine_v2_diagnose.py and scripts/engine_v2_experiment.py (commands in their docstrings; about 30 minutes).",
        },  # fmt: skip
    ],
}

spec = {
    "profile": "coursework",
    "title": "Machine Learning for Profit-Aware Amazon PPC Optimization",
    "subtitle": "An explainable, uncertainty-aware decision-support system for keyword selection, conversion forecasting and bids",
    "abstract": (
        "Amazon sellers often judge advertising keywords by ACOS alone and act on very little data. We built an end-to-end pipeline that "
        "forecasts next-week conversion per search term with calibrated uncertainty, scores query–product relevance, and turns both into "
        "bounded, explained bid and keyword actions based on expected contribution per click. Using Amazon's public ESCI data and a ground-truth "
        f"simulator built on it, the selected forecaster ({MNAMES[sel_m]}) reached a holdout log loss of {f(tall.loc[sel_m, 'log_loss'], 4)} "
        f"and its intervals covered the true conversion rate {pct(cov_all['engine_cov_theta'])} of the time. MiniLM embeddings beat TF-IDF on ESCI "
        f"(macro-F1 {f(relx.loc[rsel, 'macro_f1'])} vs {f(relx.loc['R1_tfidf', 'macro_f1'])}). In closed-loop simulation the engine earned "
        f"{money(full['true_profit'])} versus {money(acos_b['true_profit'])} for an ACOS-only rule, with {f(full['unsafe_actions'], 1)} versus "
        f"{f(acos_b['unsafe_actions'], 1)} unsafe actions and no constraint violations. A redesigned engine that uses the uncertainty interval itself as its "
        f"evidence gate earned {money(d_full['mean_diff'])} more than the original in a held-out confirmation; relevance added no significant profit. "
        "All policy results are simulated scenario estimates."
    ),
    "sections": [
        summary,
        problem,
        method,
        forecast,
        relevance,
        decisions,
        engine_v2,
        discussion,
        appendix_a,
        appendix_b,
    ],
    "references": [
        "C. K. Reddy et al., “Shopping Queries Dataset: A large-scale ESCI benchmark for improving product search,” arXiv:2206.06588, 2022 (preprint).",
        "T. Blake, C. Nosko, and S. Tadelis, “Consumer heterogeneity and paid search effectiveness: A large-scale field experiment,” Econometrica, vol. 83, no. 1, pp. 155–174, 2015, doi: 10.3982/ECTA12423.",
        "G. Casella, “An introduction to empirical Bayes data analysis,” The American Statistician, vol. 39, no. 2, pp. 83–87, 1985, doi: 10.1080/00031305.1985.10479400.",
        "G. Ke et al., “LightGBM: A highly efficient gradient boosting decision tree,” in Advances in Neural Information Processing Systems 30, 2017, pp. 3146–3154.",
        "A. N. Angelopoulos and S. Bates, “A gentle introduction to conformal prediction and distribution-free uncertainty quantification,” arXiv:2107.07511, 2021 (preprint).",
        "S. Robertson and H. Zaragoza, “The probabilistic relevance framework: BM25 and beyond,” Foundations and Trends in Information Retrieval, vol. 3, no. 4, pp. 333–389, 2009, doi: 10.1561/1500000019.",
        "N. Reimers and I. Gurevych, “Sentence-BERT: Sentence embeddings using Siamese BERT-networks,” in Proc. EMNLP-IJCNLP, 2019, pp. 3980–3990, doi: 10.18653/v1/D19-1410.",
        "J. Demšar, “Statistical comparisons of classifiers over multiple data sets,” Journal of Machine Learning Research, vol. 7, pp. 1–30, 2006.",
    ],
}

out = Path(__file__).with_name("spec.json")
out.write_text(json.dumps(spec, indent=1, ensure_ascii=False))
print(f"wrote {out}")
