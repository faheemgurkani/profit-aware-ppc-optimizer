# profit-aware-ppc-optimizer

**Machine learning for profit-aware Amazon PPC optimisation**: an explainable decision-support system for keyword selection, conversion forecasting and advertising bids.

SE-807 Machine Learning project (MS-AIAS, NUST) by **Abdul Ahad** (538491), **Abdul Wahab** (624118) and **Muhammad Faheem** (583671).

> **Status:** the core scope is implemented and evaluated end to end. `make all` rebuilds every table and figure. The work still needing the team is listed in [`docs/04-plan/implementation-plan.md`](docs/04-plan/implementation-plan.md#execution-status-updated-2-dec-2026): the human annotation round, slides and demo, and the instructor name on the report.

---

## What it does

Sellers often judge keywords by ACOS alone and act on very little data. This project:

1. **Forecasts** next-week conversion rate per search term (rolling mean → Beta–Binomial EB → logistic → LightGBM), with **calibrated uncertainty intervals**.
2. **Scores relevance** of customer search terms to the advertised product (TF-IDF/BM25 vs Sentence-Transformers), evaluated on Amazon's **ESCI** benchmark and a team-annotated sample.
3. **Recommends** RAISE / LOWER / KEEP / NEGATE / HARVEST / **COLLECT_MORE_DATA** actions from **expected contribution per click** = *p̂ · margin − CPC*. Bids stay within hard limits, and every action carries an explanation.
4. **Evaluates** the whole policy against ACOS-only and fixed-rule baselines, with ablations, inside a **ground-truth simulator**.
5. **Presents** everything in a Streamlit dashboard.

## Research questions (SE-807 §3)

1. Can ML forecast keyword-level conversion more reliably than historical averages or fixed rules?
2. Does combining semantic relevance and product margin give more useful recommendations?
3. Can uncertainty checks prevent premature bid changes and negative keywords when evidence is weak?

The wider research questions (RQ1–RQ5) from the research proposal are mapped in [`docs/03-experiments/experiment-protocol.md`](docs/03-experiments/experiment-protocol.md).

## Architecture

```mermaid
flowchart LR
    E[(ESCI)] --> S[Simulator] --> A[Search Term reports]
    R[(Real ST reports<br/>optional)] -.-> A
    A --> F[Data & features]
    F --> M[Forecasting + intervals]
    E --> N[Relevance NLP]
    N --> F
    M --> D[Decision engine<br/>profit · gates · constraints]
    N --> D
    D --> UI[Streamlit dashboard]
    S -. ground truth .-> V[Policy evaluation & ablations]
    D --> V
```

## Quickstart

```bash
# prerequisites: uv (https://docs.astral.sh/uv/), git, ~2 GB disk
make setup        # uv sync + pre-commit hooks
make test lint    # unit + dashboard smoke tests, ruff
make esci         # download ESCI (~1.2 GB, Git LFS objects)
make all          # simulate → relevance → features → train → recommend → evaluate → sensitivity
make app          # Streamlit dashboard at http://localhost:8501
```
A full `make all` takes about 10 minutes on a laptop. Most of that is sentence-embedding encoding, plus a one-time model download from Hugging Face. Every stage is also a CLI command: `uv run ppc --help`.

## Repository map

| Path | What |
|---|---|
| `docs/00-proposals/` | Original proposals (scope source of truth) |
| `docs/01-research/` | [Literature review](docs/01-research/literature-review.md), [domain primer](docs/01-research/domain-primer.md), [datasets](docs/01-research/datasets.md), [related tools](docs/01-research/related-tools.md) |
| `docs/02-design/` | [Architecture](docs/02-design/system-architecture.md), [schema](docs/02-design/data-schema.md), [simulator](docs/02-design/simulator-design.md), [forecasting](docs/02-design/forecasting-design.md), [relevance](docs/02-design/relevance-design.md), [decision engine](docs/02-design/decision-engine-design.md), [dashboard](docs/02-design/dashboard-design.md) |
| `docs/03-experiments/` | [Protocol](docs/03-experiments/experiment-protocol.md), [metrics](docs/03-experiments/evaluation-metrics.md), [annotation guidelines](docs/03-experiments/annotation-guidelines.md) |
| `docs/04-plan/` | [Implementation plan](docs/04-plan/implementation-plan.md), [timeline](docs/04-plan/timeline.md), [work breakdown](docs/04-plan/work-breakdown.md), [risks](docs/04-plan/risk-register.md), [extensions](docs/04-plan/extensions-roadmap.md) |
| `docs/adr/` | Architecture decision records |
| `configs/` | All parameters (simulator, forecasting, relevance, decision) |
| `src/ppc_optimizer/` | Package: `data`, `simulation`, `features`, `forecasting`, `relevance`, `decision`, `evaluation`, `cli` |
| `app/` | Streamlit dashboard |
| `notebooks/` | Thin, numbered experiment notebooks |
| `data/`, `models/`, `reports/` | Generated artefacts (gitignored, except labels and tables) |
| `report/` | Final report sources |

## Milestones

| Milestone | Target | Status |
|---|---|---|
| M0 Bootstrap | 4 Dec 2026 | Done |
| M1 Data foundation | 11 Dec 2026 | Done |
| M2 Models | 20 Dec 2026 | Done (human annotation round pending) |
| M3 Decision engine + evaluation | 28 Dec 2026 | Done |
| M4 Dashboard + integration | 1 Jan 2027 | Done |
| M5 Report + release v1.0 | 6 Jan 2027 | Report generated; slides/demo and v1.0 tag pending |

## Responsible use

All results in this repository are produced on **public (ESCI) and simulated** data. They are scenario estimates, **not** evidence of real-world advertising gains (SE-807 §9). No seller data or credentials are stored here. Any automated campaign changes (future extension) require advertiser permission, hard limits and user approval.

## License
MIT. See [LICENSE](LICENSE). The ESCI data is Apache-2.0 (Amazon Science) and is not redistributed here.
