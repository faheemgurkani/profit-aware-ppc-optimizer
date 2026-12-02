# System architecture

## 1. The five-stage workflow (SE-807 §6)

```mermaid
flowchart LR
    A["01 Ads reports<br/>(simulator or real ST report)"] --> B["02 Data & features<br/>schema · cleaning · weekly panel · windows"]
    E[(ESCI products & queries)] --> S[Simulator]
    S --> A
    B --> C1["03a Forecasting<br/>EB · logistic · LightGBM<br/>+ intervals"]
    E --> C2["03b Relevance<br/>TF-IDF/BM25 · MiniLM"]
    C2 -->|relevance_score| B
    C1 --> D["04 Decision engine<br/>economics · gates · rules · budget LP<br/>reason codes"]
    C2 --> D
    P[(Product costs)] --> D
    D --> F["05 Dashboard<br/>Streamlit"]
    D --> R[(recommendations.parquet)]
    S -. ground truth .-> V[Policy evaluation]
    R --> V
```

Stages 01–03 are **reproducible and independently testable** (SE-807 §6). Every stage reads from and writes to files under `data/` with a validated schema, so any stage can be re-run on its own.

## 2. Module map

| Stage | Package | Inputs | Outputs | Owner (WS) |
|---|---|---|---|---|
| Ingest | `ppc_optimizer.data` | ST report CSV / simulator parquet, ESCI | `data/interim/search_term_daily.parquet` | A |
| Simulate | `ppc_optimizer.simulation` | ESCI, `configs/simulator.yaml` | `data/synthetic/*.parquet` (+ ground truth) | A |
| Features | `ppc_optimizer.features` | daily panel, products, relevance | `data/processed/model_table.parquet` | A |
| Forecast | `ppc_optimizer.forecasting` | model table | `models/*.txt|pkl`, `data/processed/forecasts.parquet` | A |
| Relevance | `ppc_optimizer.relevance` | ESCI, simulator terms | `data/processed/relevance.parquet`, metrics | B |
| Decide | `ppc_optimizer.decision` | forecasts, relevance, products, configs | `data/processed/recommendations.parquet` | C |
| Evaluate | `ppc_optimizer.evaluation` | all of the above + ground truth | `reports/tables/*.md`, `reports/figures/*.png` | A/B/C |
| Present | `app/` | processed files | Streamlit UI | C |
| Orchestrate | `ppc_optimizer.cli` (`ppc …`) + `Makefile` | configs | — | C |

## 3. Data contracts (summary; full spec in `data-schema.md`)

- **SearchTermDaily**: one row per (date, campaign_id, ad_group_id, targeting, match_type, search_term). Contains counts and money only, no derived ratios.
- **SearchTermWeekly**: the same grain, aggregated to the week ending Sunday.
- **ModelTable**: one row per (term key, target week t). Features use weeks < t only. Target = orders_t / clicks_t, weight = clicks_t.
- **Forecast**: p_hat, p_lo, p_hi, model_name, interval_method.
- **Relevance**: (product_id, search_term) → score in [0, 1] for each scorer, plus the selected score.
- **Recommendation**: term key, action, current_bid, new_bid, ev_click_point/lo/hi, evidence (clicks, orders, spend), reason_codes, explanation.

## 4. Design principles

1. **ML informs, rules decide.** Models produce estimates and intervals. A transparent, unit-tested rule layer turns them into actions, and every constraint is enforced there.
2. **Abstention is a first-class output.** COLLECT_MORE_DATA is a valid recommendation and is counted in the metrics.
3. **No leakage by construction.** Features are computed through a single function that takes `as_of_week`, and a unit test asserts the property.
4. **Config-driven.** All thresholds live in `configs/*.yaml`. Code contains no magic numbers.
5. **Ground truth stays isolated.** Simulator truth is read only by evaluation code.
6. **Reproducibility.** One seed in the config. `make all` regenerates every table and figure.

## 5. Extension hooks

- **E1 LLM explainer:** reads `recommendations.parquet` plus evidence and writes prose. Tool-calling is restricted to read-only queries.
- **E4 Ads API:** a new `data/ads_api.py` produces SearchTermDaily. An `actions/` module applies approved recommendations, with an audit log.
- **E5 platform:** FastAPI wraps the `ppc_optimizer` functions, and Next.js replaces Streamlit. The core package does not change.
