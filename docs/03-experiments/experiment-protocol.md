# Experiment protocol

The rules below make results comparable and honest. Deviations must be recorded in the experiment log (§7).

## 1. Research questions → experiments

| RQ | Source | Experiment | Primary metric | Notebook | Task |
|---|---|---|---|---|---|
| **Q1** Can ML forecast keyword CVR more reliably than historical averages or fixed rules? | SE-807 §3 | EXP-F1: M0–M4 under rolling-origin CV and final holdout | Click-weighted log loss and Brier score, overall and in the 1–4 bucket. MAE vs true θ | 03 | T-A11 |
| **Q2** Do semantic relevance and margin information make recommendations more useful? | SE-807 §3 | EXP-R1: relevance scorers on ESCI. EXP-D2: ablations `no_margin` and `no_relevance` | Macro-F1. True profit and unsafe actions vs full engine | 04, 06 | T-B5, T-C8 |
| **Q3** Do uncertainty checks prevent premature changes and negatives? | SE-807 §3 | EXP-D2: `no_uncertainty` ablation and fixed-rule baseline | Unsafe-action count, abstention rate, true profit | 06 | T-C8 |
| RQ1 Hybrid vs rule-based | Research proposal | EXP-D1: full engine vs ACOS-only vs fixed rule vs no-op vs oracle | True profit, profit per ad dollar | 05 | T-C7 |
| RQ2 Semantic + predictive for purchase potential | Research proposal | EXP-R1, plus relevance as a forecasting feature (EXP-F2: M4 with vs without `relevance_score`) | Macro-F1. Δ log loss | 03, 04 | T-A11, T-B7 |
| RQ3 Profit-aware vs ACOS-only | Research proposal | EXP-D1/D2 (`no_margin`, ACOS-only) | True profit | 05, 06 | T-C8 |
| RQ4 Uncertainty reduces wrong decisions | Research proposal | Same as Q3 | Unsafe actions | 06 | T-C8 |
| RQ5 GenAI agents reduce manual work safely | Research proposal | **Extension E1**, out of core scope | Time on task, approval rate, factual errors | — | E1 |

## 2. Data splits

- **Forecasting:** expanding-window rolling origin with 3 folds and 2-week validation blocks. The **final 4 weeks are a test set touched once**, after model selection is frozen (git tag `forecast-frozen`).
- **Relevance:** ESCI split grouped by query (70/15/15), fixed seed. τ is tuned on val only. The in-domain 300-pair set is evaluation only.
- **Policies:** replay starts at week 18. The forecasting model used inside replay is trained only on weeks < replay week, so it is refit weekly or every 2 weeks. Total replay horizon 4 weeks × 20 replications.

## 3. Seeds and reproducibility

- A master seed in each config (`seed: 42`). Replication *r* uses seed 1000 + r.
- `make all` regenerates everything. Every output table records `git rev-parse --short HEAD` and a config hash.
- The environment is pinned by `uv.lock`, with Python 3.12.

## 4. Statistical comparison

- **Forecast models:** paired bootstrap over terms, 1,000 resamples, for the Δ log loss between consecutive models. Report the 95 % CI.
- **Relevance:** bootstrap over queries for the metric CIs. McNemar's test for paired decisions.
- **Policies:** 20 replications with common random numbers. Report mean ± 95 % CI of the per-replication *difference* from the full engine. Use the Wilcoxon signed-rank test, with Holm correction across comparisons (Demšar, 2006).
- Effect sizes come before p-values. Results are reported as observed, including negative ones (SE-807 §9).

## 5. Ablation matrix

| Policy | Margin | Relevance | Uncertainty gates | Notes |
|---|---|---|---|---|
| full | ✓ | ✓ | ✓ | Proposed |
| no_margin | ✗ (AOV × target ACOS) | ✓ | ✓ | |
| no_relevance | ✓ | ✗ | ✓ | |
| no_uncertainty | ✓ | ✓ | ✗ | |
| acos_only | ✗ | ✗ | ✗ | Baseline 1 |
| fixed_rule | ✗ | ✗ | ✗ | Baseline 2 |
| no_op | — | — | — | Floor |
| oracle | ✓ (true θ) | — | — | Ceiling (simulator only) |

**Sensitivity runs** (reduced: 5 replications): (a) weak relevance→CVR link in the simulator; (b) high noise (2× drift and break rate); (c) a 50 % shorter history.

## 6. Reporting standards

- Every table states its data source (**SIMULATED** / ESCI), n, the split and the seed(s).
- Figures are saved to `reports/figures/` as PNG at 200 dpi, with titles and axis units.
- Every number in the final report is copied from a generated table, never typed by hand.
- The limitations section of the final report must restate `simulator-design.md` §7.

## 7. Experiment log

Keep `reports/tables/experiment_log.md` (committed). Add one row per run: date, who, git hash, config change, result summary and decision taken.
