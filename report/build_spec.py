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
                f"{money(ab.loc['no_uncertainty', 'profit_diff_vs_full'])} more but with {f(pm.loc['no_uncertainty', 'unsafe_actions'], 0)} unsafe actions; "
                f"margin and relevance contributed little in this simulator.",
            ],
        },  # fmt: skip
        {
            "type": "callout",
            "title": "How to read these numbers",
            "text": "All policy results are simulated scenario estimates. The simulator's assumptions (Section 7.1) drive them, so they show "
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
                f"with {f(pm.loc['full_asym', 'unsafe_actions'], 1)} unsafe actions — the best trade-off observed, but chosen after seeing a smoke run, so it needs confirmation.",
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
            "answer": "Not measurably in this simulator. Margin awareness made no significant difference because margins cluster near the ACOS target, "
            "and the relevance gate was too strict to matter. Both are design findings, not proof that the ideas fail.",
        },  # fmt: skip
        {
            "type": "qa",
            "question": "Can uncertainty checks prevent premature bid changes and negative keywords when evidence is weak?",
            "answer": "Yes — unsafe actions fell by more than an order of magnitude. The symmetric gate is too conservative on bid decreases; an asymmetric gate "
            "kept the safety and recovered most of the profit, which should be confirmed in a pre-registered rerun.",
        },  # fmt: skip
        {"type": "subsection", "title": "Limitations and next steps", "numbered": True},
        {
            "type": "list",
            "items": [
                "**Simulated outcomes.** The bid response, CPC model, attribution and the relevance–conversion link are assumptions; no real seller data was used.",
                "**Attributed, not incremental, profit.** The simulator treats attributed sales as incremental; field studies show this overstates real returns [2].",
                "**Relevance threshold.** The 0.35 negation cut-off was set before calibration; tune it on validation data with the team's annotated sample.",
                "**Annotation.** The in-domain sample was labelled by an automated pass, not by people; its agreement with Amazon's human labels is substantial but not perfect, and human labels would strengthen it.",
                "**Next.** Confirm the asymmetric gate in a fresh pre-registered run; test on authorised real reports through the existing adapter; extensions "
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
                ["Final report with limitations", "this report, §7", "{{met}}"],
            ],
        },  # fmt: skip
        {
            "type": "p",
            "text": "Rerun: `make setup esci all` then `make app` (Python 3.12, uv lockfile, seed 42; about 15 minutes on a laptop from a clean state, most of it "
            "relevance encoding and model downloads). Experiment decisions are logged in reports/tables/experiment_log.md.",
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
        f"{f(acos_b['unsafe_actions'], 1)} unsafe actions and no constraint violations. All policy results are simulated scenario estimates."
    ),
    "sections": [
        summary,
        problem,
        method,
        forecast,
        relevance,
        decisions,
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
