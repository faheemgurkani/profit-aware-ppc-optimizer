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

Ready-made inputs for a demo, each with its verified result, are in [`DEMO-INPUTS.md`](DEMO-INPUTS.md).

## Host it on Vercel

The same console, with the same models and the same API, runs as one Vercel Python Function. It is live at **https://ppc-console-zeta.vercel.app**. To redeploy:

```bash
uv run python frontend/build_vercel.py     # → dist/ppc-console/ (gitignored)
cd dist/ppc-console && npx vercel deploy --prod
```

The build keeps the function under Vercel's 500 MB Python limit (about 160 MB of files plus about 300 MB of packages):

- **No torch.** MiniLM (`all-MiniLM-L6-v2`) runs as a numpy forward pass (`minilm.py`). Its cosines match sentence-transformers to within 5e-7.
- **No pyarrow.** The data ships as pickles, and `pd.read_parquet` reads them.
- **No LightGBM.** Only model M4 needs it, and M4 is not the selected model. A stub fails loudly if anything asks for it.
- **TF-IDF and BM25** are counted once at build time (`lexical.py`). The library refits them on all 29,200 texts per call (about 5 s); this gives the same scores (within 1e-13) in under 1 ms.
- **Pinned packages.** `requirements.txt` pins the versions the models were pickled with.

Other differences from the local server:

- **Simulations run one store per request**, through `POST /api/sim/seed` and then `POST /api/sim/paired`. The browser runs three at a time, so the 20-store test fits within serverless time limits. The local server uses the same routes.
- **POST requests must be same-origin JSON.** `vercel_app.py` rejects other origins and content types.
- **Cold starts.** The first request after a quiet period takes 10–20 s while the models load.
- **Slower stores, so the preset tests are precomputed.** Each request gets one slower vCPU (Hobby plan, Fluid compute), and parallel requests often share an instance: one simulated store takes about 18–40 s instead of 4 s. The build therefore precomputes, with the same code, the stores behind the two preset tests (full test 3000–3019, high-noise stress test 6000–6004) into `reports/tables/sim_cache.json`. The hosted Full test returns in seconds, and the page says the stores were precomputed. **Quick check always runs live**, and any other seed or scenario runs live too. A live run on the host matches the cache to within cents (floating-point differences between machines). Locally there is no cache: everything runs live.
- **Faster unit keys.** `data.schema.unit_key` (also used in `decision.engine`) builds keys column-wise instead of with a row-wise `apply`: the same strings, and a store simulates in 4.3 s instead of 7.4 s.
- **Rebuilds keep the project link.** `build_vercel.py` keeps `dist/ppc-console/.vercel`, so `vercel deploy --prod` updates the same project.

| File | Role |
|---|---|
| `api.py` | The JSON API, shared by `server.py` (local) and `vercel_app.py` (hosted) |
| `vercel_app.py` | WSGI `app` for Vercel; copied to `app.py` in the bundle |
| `build_vercel.py` | Assembles `dist/ppc-console/` |
| `minilm.py` | MiniLM in numpy; `uv run python frontend/minilm.py models/minilm_numpy` exports and checks it |
| `lexical.py` | TF-IDF and BM25 with the corpus counted once |

## How to use it

Each tab asks one question and puts the answer first, in large type; labels are a few words, and the technical detail sits in folded panels that open only when you want them. The console is black and white. Shape and weight carry the meaning instead of colour: decisions that grow spend (Raise, Promote) are solid badges, decisions that cut it (Lower, Stop) are outlined, and Wait is a light dashed badge. In the profit-per-click chart the losing side is hatched and the bar turns solid when the whole range sits on one side of break-even.

### Data: "From raw data to a bid decision"
An animated walk-through in seven steps. It plays on its own (about 9 s a step); **Pause**, the back button and **Next step** (or the arrow keys) move by hand.

1. **Load:** the real ESCI text (601,354 search–product pairs) and the simulated Search Term report (27,069 rows × 16 columns, 182 days, 1,058 terms, 60 products). The true conversion rates stay locked for evaluation.
2. **Clean:** Amazon headers mapped to one schema, ratio columns dropped, row checks (types, counts ≥ 0, clicks ≤ impressions, duplicates summed).
3. **Features:** days rolled up to weeks, then windows of 1, 2, 4 and 8 weeks before the target week only (52 features, model table 33,621 × 67).
4. **Transform and regularise:** log1p, logit, median imputation, standardisation, empirical-Bayes shrinkage, the L2 penalty and LightGBM's early stopping.
5. **Split:** rolling time folds and the locked final test for the forecaster, a 70/15/15 query split for relevance, and seed sets (dev, confirmation, stress) for the rule sets.
6. **Train and select:** M0–M4 by log loss with the paired bootstrap, the inside of M3, and the relevance chain.
7. **Use:** score, decide, replay and score against the hidden truth.

The same animation is slide 4 of the presentation. The code is in `static/dataflow.js`; the deck carries an inlined copy that must be kept identical.

### Search term: "Should this bid change?"
The inputs sit in a column on the left, in the order you would set them; the answer is on the right.

1. **Pick an example** from the row of chips at the top. Seven examples reproduce the behaviours claimed in the presentation (table below).
2. **Change any input** in the left column. Every input is a fixed choice, so nothing has to be typed: the product (60), the search term (that product's real ESCI searches, grouped by label), the bid (− and + in $0.10 steps, $0.20 to $4.00), the match type, and the last eight weeks (five patterns from 1 click to 200 clicks and 32 sales, plus **Add a week** with 5 clicks and no sale or one sale). The decision is recomputed after each change, in about 0.1 to 0.2 s locally. After two or more added weeks, a small chart under the answer shows how the likely sale rate narrowed and when each rule set started to act.
3. **Read the answer** on the right: the new rules' decision and bid, one short reason, the old rules' call on one line, the likely profit per click against break-even, and three numbers (sale rate, break-even rate, relevance). Cases to build with the inputs are in [DEMO-INPUTS.md](DEMO-INPUTS.md), section B.

Folded sections:
- **How it decided:** the five steps with their timings. Relevance (MiniLM, compared with TF-IDF and BM25), history and features, the M0–M3 forecasts with the 80% range, the profit-per-click formula, and all four rule sets with a short list of why they differ.

| # | Example | What it shows |
|---|---|---|
| 01 | Few clicks, losing | v1 waits (under 15 clicks); v2_safe lowers the bid because even the optimistic estimate loses money |
| 02 | Unclear | v1 aggressive lowers on the middle estimate; v2_safe waits because the range crosses break-even (H2) |
| 03 | Two lucky clicks | Without uncertainty checks the system raises the bid; v2_safe never spends more on thin data |
| 04 | Unrelated search | Low relevance lets v2_safe stop showing ads at 15 clicks; v1 needs 25 |
| 05 | Losing for weeks | v2_safe stops showing ads after a sustained loss |
| 06 | Proven winner | Promote to its own exact keyword |
| 07 | Bid too low | Raise the bid |

### Account: "Next week, across the account"
- Every active term of the simulated account (1,523 terms), decided for next week.
- Shows the share of terms each rule set leaves waiting (88% for v1, 68% for v2_safe), what each rule set does, and the biggest changes.
- The table lists the terms whose decision changes. Click one to open it in the Search term tab. The full old-vs-new comparison is folded below.

### Profit test: "Does it make more money?"
- Opens on the committed 20-store test from the slides, so the result is visible straight away.
- **Quick check** runs one simulated store live (about 5 s locally, 20–40 s hosted). **Full test** reruns all 20 live, three at a time (about 1 minute locally; precomputed on the hosted console).
- Four headline numbers (profit per store, gain over v1, wrong decisions compared with v1 aggressive, share of the perfect-knowledge profit), then profit per store for the main rule sets.
- Folded: scenario and seed settings, the high-noise stress test, profit vs wrong decisions, the paired tests (bootstrap CI, Wilcoxon, Holm), and every average next to the committed table.

## Notes
- All policy results are simulated scenario estimates, not real-world gains.
- `data/`, `models/` and parts of `reports/` are generated locally and are not in git. A re-run on another machine reproduces the conclusions, but exact dollar amounts can differ by a few percent from the committed tables. The Profit test tab shows both.
- User-entered terms are added to the simulated account as a new auto (or exact) unit of the chosen product, so the product's empirical-Bayes prior and the global rates are the real ones.
