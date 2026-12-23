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

## How to use it

Each tab asks one question, puts the answer first, and keeps the technical detail in folded sections (`+`) that open only when you want them.

### 1 · Try a search term: "Should we change the bid on this search term?"
1. **Pick an example.** Seven cards reproduce the behaviours claimed in the presentation (table below).
2. **Read the decision.** What the new rules (v2_safe) do next to the old rules (v1), with a three-sentence explanation in plain words, four key numbers, and the likely profit per click against break-even.

Folded sections:
- **Or enter your own search term:** product, term, match type, bid, and the last eight weeks of clicks and sales. Example searches from the ESCI dataset are one click away.
- **How the system decided:** the five steps with their timings. Relevance (MiniLM, compared with TF-IDF and BM25), history and features, the M0–M3 forecasts with the 80% range, the profit-per-click formula, and all four rule sets with their reasons.
- **Experiment: add new weeks of data:** set a true conversion rate, add weeks of traffic one at a time, and watch when each rule set becomes willing to act.

| # | Example | What it shows |
|---|---|---|
| 01 | Few clicks, clearly losing | v1 waits (under 15 clicks); v2_safe lowers the bid because even the optimistic estimate loses money |
| 02 | Few clicks, unclear | v1 aggressive lowers on the middle estimate; v2_safe waits because the range crosses break-even (H2) |
| 03 | Two lucky clicks | Without uncertainty checks the system raises the bid; v2_safe never spends more on thin data |
| 04 | Unrelated search | Low relevance lets v2_safe stop showing ads at 15 clicks; v1 needs 25 |
| 05 | Losing for weeks | v2_safe stops showing ads after a sustained loss |
| 06 | Proven winner | Promote to its own exact keyword |
| 07 | Profitable, bid too low | Raise the bid |

### 2 · The whole account: "What changes across the whole account next week?"
- Every active term of the simulated account (1,523 terms), decided for next week.
- Shows the share of terms each rule set leaves waiting (88% for v1, 68% for v2_safe), what each rule set does, and the biggest changes.
- The table lists the terms whose decision changes. Click one to open it in tab 1. The full old-vs-new comparison table is folded below.

### 3 · Does it make more money?
- Opens on the committed 20-store test from the slides, so the result is visible straight away.
- **Quick check** runs one simulated store live (about 8 s). **Full test** reruns all 20 (about 2.5 min).
- Four headline numbers (profit per store, gain over v1, wrong decisions compared with v1 aggressive, share of the perfect-knowledge profit), then profit per store for the main rule sets.
- Folded: scenario and seed settings, the high-noise stress test, profit vs wrong decisions, the paired tests (bootstrap CI, Wilcoxon, Holm), and every average next to the committed table.

## Notes
- All policy results are simulated scenario estimates, not real-world gains.
- `data/`, `models/` and parts of `reports/` are generated locally and are not in git. A re-run on another machine reproduces the conclusions, but exact dollar amounts can differ by a few percent from the committed tables. Section 03 shows both.
- User-entered terms are added to the simulated account as a new auto (or exact) unit of the chosen product, so the product's empirical-Bayes prior and the global rates are the real ones.
