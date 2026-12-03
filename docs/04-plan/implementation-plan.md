# Implementation and execution plan

**Window:** Wed 2 Dec 2026 to **Wed 6 Jan 2027**, the SE-807 final submission (about 5 weeks including the holiday buffer).
**Scope:** SE-807 committed core (§10). Research-proposal-only items are in `extensions-roadmap.md`.
**Companion docs:** `timeline.md` (Gantt), `work-breakdown.md` (owners and dependencies), `risk-register.md`.

---

## Execution status (updated 2 Dec 2026)

The full pipeline has been implemented and run end to end (`make all`), ahead of the schedule below. Results are in `reports/tables/` and `reports/figures/`, and the decisions taken along the way are in `reports/tables/experiment_log.md`.

| Status | Tasks |
|---|---|
| **Done** | T-X0, T-A1–T-A11, T-B1–T-B5, T-B7, T-C1–T-C11, T-X2 (all 37 references verified against Crossref, arXiv, JMLR, NeurIPS or publisher records; see literature-review.md §9), T-X3 (report generated from tables), T-X5 (release v1.0) |
| **Done with a disclosed deviation** | **T-B6**: the 300-pair sample was labelled by an automated pass (`label_assistant`). Binary κ against the human ESCI labels is ≈ 0.69 (`reports/tables/annotation_agreement.md`). The human columns remain open |
| **Team action / deferred** | **T-X1** done except collaborators and the Projects board: `main` is protected (1 approving review; admins may push) and issues #1–#39 track every task. Collaborators need GitHub usernames; the board needs `gh auth refresh -s project`. **T-X2b** optional classmate rating of explanations. **T-X4** slides and demo recording (deferred) |
| **Deviations** | The catalogue comes from ESCI *large* (ESCI small judges almost every product for one query only). Phrase and broad match are not simulated. `full_asym` is a post-hoc exploratory variant. All are documented in the design docs and the experiment log |

---

## 0. How we work

- **Workstreams:** **WS-A** data, simulator and forecasting · **WS-B** NLP relevance and annotation · **WS-C** decision engine, dashboard and integration · **X** shared. The team confirms owners in `work-breakdown.md` at the M0 kick-off.
- **Git flow:** `main` is protected. Each task gets a branch `feat/<task-id>-short-name` and a PR with at least one reviewer from *another* workstream. Squash-merge. See `CONTRIBUTING.md`.
- **Definition of Done (every task):**
  1. Code is in `src/ppc_optimizer/…`; notebooks only call it.
  2. Unit tests are written and `make test lint` passes.
  3. Parameters live in `configs/`, not in the code.
  4. The relevant design doc is updated if behaviour changed.
  5. Outputs are reproducible from `make <target>`.
  6. The PR is reviewed and merged.
- **Weekly rhythm:** Monday 30-minute planning (move the task board), Thursday 30-minute sync (blockers, results), Sunday evening: each workstream writes 3 lines in `reports/tables/experiment_log.md`.
- **Task board:** GitHub Projects (Backlog → In progress → Review → Done). One issue per task ID below.
- **Library docs:** check current APIs (LightGBM, sentence-transformers, Streamlit, pandera, scipy) in official docs or Context7 before implementing. Do not rely on memory.

---

## M0: Bootstrap and kick-off (Wed 2 to Fri 4 Dec)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-X0 | Repository bootstrap: structure, configs, stubs, docs | X | — | This repo | `uv sync`; `pytest` green on import tests; `ruff` clean |
| T-X1 | Create GitHub repo `profit-aware-ppc-optimizer`, push, protect `main`, add collaborators, create the Projects board and one issue per task | X | T-X0 | Remote repo + board | All 3 members can push branches. Issues T-* exist |
| T-X1b | Kick-off meeting: read all docs, confirm owners, adjust dates | X | T-X0 | Updated `work-breakdown.md` | Owners filled in. Everyone runs `make setup test` locally |

**M0 exit:** everyone has a working environment, and the board is populated.

---

## M1: Data foundation (Sat 5 to Fri 11 Dec)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-A1 | `scripts/download_esci.py` + `data/esci_loader.py` | A | T-X1 | Parquet files in `data/external/esci`; loader functions | Row counts and commit hash recorded in `datasets.md` §1. Loader unit test on a 100-row fixture |
| T-A2 | Notebook `01_eda_esci`: label distribution, query length, text coverage, US small subset | A+B | T-A1 | Notebook + 3 figures | Figures saved to `reports/figures/eda_*` |
| T-A3 | `data/schema.py` (pandera), `report_adapter.py`, `cleaning.py` | A | — | Canonical schemas; adapter for Amazon ST CSV headers | Adapter test passes on a hand-written 10-row Amazon-style CSV, including currency and percent strings and alias headers |
| T-A4 | Simulator: `catalog.py`, `economics.py`, `market.py`, `simulator.py`; CLI `ppc simulate` | A | T-A1, T-A3 | `data/synthetic/*.parquet` for 26 weeks, 40 products | Deterministic for a fixed seed (test). Report validates against the schema. Ground truth written separately |
| T-A5 | Notebook `02_simulator_validation` | A | T-A4 | Validation notebook and table | All pass criteria in `simulator-design.md` §6 met, or deviations justified |
| T-A6 | `features/windows.py`, `features/build.py`; CLI `ppc build-features` | A | T-A4 | `model_table.parquet` | `test_no_leakage.py` enabled and passing. Feature list matches `data-schema.md` |
| T-B1 | ESCI relevance subset + grouped split (5k queries, US, small) | B | T-A1 | `data/processed/esci_rel_{train,val,test}.parquet` | No query_id appears in two splits (test). Label balance reported |
| T-B6a | Annotation pilot: sample 30 pairs, all label, refine guidelines | B (+all) | T-A4 | Updated `annotation-guidelines.md` | Edge-case list extended. Pilot κ recorded |
| T-C1 | `decision/economics.py` | C | — | contribution, break-even, EV functions | Unit tests reproduce the worked example in `domain-primer.md` §3 |
| T-C2a | `decision/rules.py` skeleton + reason-code catalogue in `explain.py` | C | T-C1 | Rule table as code | One unit test per row of the action table in `decision-engine-design.md` §3 |

**M1 exit:** `make simulate features` produces a validated, leakage-tested modelling table, and the ESCI splits exist.

---

## M2: Models (Sat 12 to Sun 20 Dec)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-A7 | Baselines M0–M2: global, rolling mean, Beta–Binomial EB | A | T-A6 | `forecasting/baselines.py` | EB prior fitting tested on synthetic Beta data (recovers α, β within 10 %) |
| T-A8 | M3 click-weighted logistic regression | A | T-A6 | `forecasting/linear.py` | Pipeline fitted on train folds only |
| T-A9 | M4 LightGBM (`cross_entropy`, weight = clicks), early stopping; optional XGBoost | A | T-A6 | `forecasting/gbm.py`, saved model | Validation log loss logged per fold |
| T-A10 | Uncertainty: Beta intervals, Mondrian split-conformal, hybrid | A | T-A7, T-A9 | `forecasting/uncertainty.py` | Coverage on validation within 80 % ± 5 % per bucket, or reported |
| T-A11 | `evaluation/metrics.py`, `calibration.py`, `forecasting/evaluate.py`; notebook `03_forecasting`; model selection; tag `forecast-frozen`; final holdout | A | T-A7..A10 | Tables: model × bucket × metric; reliability diagrams; selection memo | Selection rule applied as written. Holdout evaluated once |
| T-B2 | R1 TF-IDF and R2 BM25 scorers | B | T-B1 | `relevance/tfidf.py` | Scores in [0, 1]. Unit tests on toy pairs |
| T-B3 | R3 MiniLM bi-encoder with embedding cache | B | T-B1 | `relevance/embeddings.py` | Encodes the subset in under 15 min on a laptop CPU, or uses Colab |
| T-B4 | R4 cross-encoder on a subsample (optional) and R5 hybrid (optional) | B | T-B3 | `cross_encoder.py` | Marked optional in the results table if skipped |
| T-B5 | Thresholds + evaluation; notebook `04_relevance`; error analysis | B | T-B2, T-B3 | Relevance results table with CIs; McNemar; 30-example error taxonomy | Macro-F1 and PR-AUC reported for every scorer on ESCI-test |
| T-B6 | In-domain 300-pair annotation + κ + adjudication | B (+all) | T-B6a | `data/labels/search_term_relevance_labels.csv` | Fleiss' κ reported. Final labels committed |
| T-B7 | Score all simulator (term, product) pairs with the selected scorer; feed `relevance_score` to features | B | T-B5, T-A6 | `data/processed/relevance.parquet` | EXP-F2 (M4 with/without relevance) is runnable |
| T-C2 | Finish `rules.py`: evidence gates, constraints, ablation switches | C | T-C2a | Rule engine | `tests/test_constraints.py` enabled and passing. Property test: 10k random inputs → 0 violations |
| T-C3 | `decision/baselines.py`: ACOS-only, fixed rule, no-op | C | T-C1 | Baseline policies | Unit tests on hand-built cases |

**M2 exit:** forecasting and relevance results tables exist, and the selected models are frozen.

---

## M3: Decision engine and policy evaluation (Mon 21 to Mon 28 Dec)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-C4 | `decision/engine.py` `recommend()` and explanation templates; CLI `ppc recommend` | C | T-C2, T-A10, T-B7 | `recommendations.parquet` | Every row has action, bounded bid, reason codes, explanation and evidence (schema check) |
| T-C5 | `decision/budget.py` LP allocation | C | T-C4 | Budget recommendations | Shares within bounds. Infeasible configs give a clear error. Tested |
| T-C6 | `simulation/policies_replay.py`: closed loop with common random numbers and weekly refit | A+C | T-A4, T-C4 | Replay runner | Same seed + same policy → identical outcome (test). Ground truth isolated (test) |
| T-C7 | `evaluation/policy_eval.py`; notebook `05_decision_eval` (EXP-D1) | C | T-C6 | Policy comparison table + profit distribution plot | Constraint violations = 0 for every policy run |
| T-C8 | `evaluation/ablation.py`; notebook `06_ablations` (EXP-D2) + sensitivity runs | C (+A) | T-C7 | Ablation table, unsafe-action plot, sensitivity table | Wilcoxon + Holm reported. Results written as observed |
| T-C11 | SHAP global importance and per-recommendation top-3 | A+C | T-A11, T-C4 | `shap_top3` column, beeswarm figure | Only if M4 is selected. Otherwise document why it is not needed |

**M3 exit:** EXP-D1 and EXP-D2 tables exist, and every RQ row in `experiment-protocol.md` §1 has a number.

---

## M4: Dashboard and integration (Sat 26 Dec to Fri 1 Jan; overlaps M3)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-C9 | Streamlit pages per `dashboard-design.md` | C (+B) | T-C4 (can start on mock data on 21 Dec) | `app/` | Recommendations page first paint < 3 s. SIMULATED banner shown |
| T-C10 | CLI end-to-end, `make all`, `scripts/run_all.sh`; timing measurement | C | T-C4..C8 | One-command pipeline | Fresh clone → `make setup esci all app` works on 2 machines |
| T-X2 | Literature review finalised: verify every reference and add papers found | B | — | `literature-review.md` v2 | Each reference checked against its source |
| T-X2b | Optional user review: 3–5 classmates rate 10 explanations | X | T-C9 | Likert results | Median/IQR in the report, or noted as not done |

**M4 exit:** the demo works end to end from a clean clone.

---

## M5: Report, slides and release (Sat 2 to Wed 6 Jan)

| ID | Task | WS | Deps | Deliverable | DoD / acceptance |
|---|---|---|---|---|---|
| T-X3 | Final experimental report (coursework template via the `report-builder` skill): summary of results, method, experiments per RQ, limitations (simulator §7), ethics, appendix code + reproducibility | X (all) | M3 | `report/` PDF | Every number traceable to `reports/tables`. Requirement→section table covers SE-807 §11 |
| T-X4 | Slides + 3-minute demo recording | X | T-C9 | Deck + video | Rehearsed once |
| T-X5 | Release: README results table, tag `v1.0`, archive the configs used | X | T-X3 | GitHub release | Tag pushed |

**Buffer:** 4–6 Jan is the only buffer. If M3 slips more than 2 days, cut in this order: T-B4 → XGBoost → sensitivity runs → T-X2b → budget LP (keep the engine). Never cut the baselines, the ablations, or the leakage and constraint tests.

---

## Traceability: SE-807 commitments → tasks

| SE-807 item | Tasks |
|---|---|
| §10 historical-report ingestion | T-A3, T-A4 |
| §10 exploratory PPC analysis | T-A2, T-A5, Overview page (T-C9) |
| §10 conversion forecasting | T-A6..T-A11 |
| §10 search-term relevance scoring | T-B1..T-B7 |
| §10 profit-aware constrained recommendation engine | T-C1..T-C5 |
| §10 comparative evaluation | T-A11, T-B5, T-C7, T-C8 |
| §10 interactive dashboard with evidence | T-C9, T-C11 |
| §11 documented data prep & feature pipeline | T-A3, T-A6, `data-schema.md` |
| §11 baseline + final ML models, notebooks, plots | T-A7..T-A11, notebook 03 |
| §11 NLP module + documented labelled sample | T-B2..T-B6, `annotation-guidelines.md` |
| §11 engine with constraints + explanations | T-C2, T-C4, T-C5 |
| §11 dashboard + final report with limitations | T-C9, T-X3 |
| §8 metrics (all rows) | `evaluation-metrics.md`, T-A11, T-B5, T-C7, T-C10 |
| §9 chronological splits, baselines, ablations, constraint checks, scenario framing | `experiment-protocol.md`, T-A11, T-C8, T-C2 |
