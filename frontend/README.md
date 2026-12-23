# Front end: Profit-aware PPC optimizer console

A local web console that runs the project's **real trained pipeline** on input you enter, in the same visual language as the presentation (`presentation/index.html`).

Nothing in it re-implements the method. Every number comes from the package in `src/ppc_optimizer`:

| Stage | Code called |
|---|---|
| Relevance | Saved MiniLM calibrators (`models/relevance_calibrators.pkl`), plus TF-IDF and BM25 for comparison |
| Features | `features.build.build_model_table`: leakage-safe windows and empirical-Bayes priors |
| Forecast | `models/forecaster.pkl`: the selected M3 logistic model with its hybrid 80% interval |
| Decision | `decision.rules.decide_actions` for `full` (v1), `full_asym`, `no_uncertainty` and `v2_safe` |
| Simulation | `simulation.policies_replay.replay` + `evaluation.policy_eval.score_policy` |

## Run

```bash
make all                          # once: builds data/, models/ and reports/tables/
uv run python frontend/server.py  # → http://127.0.0.1:8600
```

The server uses only the Python standard library, so it adds no dependencies. It binds to `127.0.0.1`. An optional first argument sets the port: `uv run python frontend/server.py 8700`. The first scoring request takes a few seconds while MiniLM loads; later ones take about 0.1 s.

## What each section shows

### 01 · Score a search term
- Enter a product, a search term, its match type, the current bid and the last eight weeks of clicks and orders.
- The five stages (relevance → features → forecast → expected value → decision) fill in from the live result.
- Four engines decide side by side, each with its reason codes and the engine's own explanation. A short list then says why they differ.
- **Seven scenarios** reproduce the behaviours claimed in the presentation:

| # | Scenario | What it shows |
|---|---|---|
| 01 | Thin and clearly losing | v1 waits (under 15 clicks); v2_safe makes a confident LOWER |
| 02 | Thin and unclear | v1 aggressive lowers on a point estimate; v2_safe waits (the H2 mechanism) |
| 03 | Two lucky clicks | Without gates the engine raises on a 50% raw rate; v2_safe never raises early |
| 04 | Irrelevant and losing | Low relevance lets v2_safe negate at 15 clicks; v1 needs 25 |
| 05 | Relevant, losing for weeks | NEGATE on sustained loss |
| 06 | Proven winner in auto | HARVEST to an exact keyword |
| 07 | Profitable exact keyword, underbid | RAISE |

- **Evidence over time:** set a hidden true CVR and add weeks of traffic. Orders are drawn from that rate, and every week is scored again by the real model. The chart shows the 80% interval against break-even and each engine's action, week by week.

### 02 · Account, next week
- Every active term of the simulated account (1,523 terms), scored for the upcoming week by v1, v2_safe and the no-gate engine.
- Shows the share of terms left waiting (88% → 68%), the action mix, and a v1 → v2_safe transition matrix.
- A filterable table lists every term; select a row to send that term through section 01.

### 03 · Simulator evaluation
- Runs the closed-loop experiment for any seeds and scenario: one world in about 8 s, or the full 20-world confirmation (seeds 3000–3019) in about 2.5 min.
- Draws the same strip plot, profit-vs-wrong-actions scatter and paired tests (bootstrap CI, Wilcoxon, Holm) as the presentation, and places the committed means next to the live ones.

## Notes
- All policy results are simulated scenario estimates, not real-world gains.
- `data/`, `models/` and parts of `reports/` are generated locally and are not in git. A re-run on another machine reproduces the conclusions, but exact dollar amounts can differ by a few percent from the committed tables. Section 03 shows both.
- User-entered terms are added to the simulated account as a new auto (or exact) unit of the chosen product, so the product's empirical-Bayes prior and the global rates are the real ones.
