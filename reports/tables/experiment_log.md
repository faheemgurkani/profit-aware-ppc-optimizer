# Experiment log

| Date | Who | Git hash | Task | Config change | Result summary | Decision |
|---|---|---|---|---|---|---|
| 2026-12-02 | team | — | T-X0 | — | Repository bootstrapped | Proceed to M0 kick-off |
| 2026-12-02 | team | be24ecd | T-A1 | ESCI download via LFS media URL | examples 51 MB, products 1.1 GB; small/US: 601,354 pairs, 29,844 queries; large/US: 1,818,825 pairs | catalogue from *large* (products need ≥12 judged queries); relevance benchmark on *small* |
| 2026-12-02 | team | be24ecd | T-A5 | simulator v1 (40 products) | report CTR 1.04 % (clicked rows only), budgets never binding | add impressions to ground truth; retune base CTR −33 %, volume ×1.8, budgets 6–25, 60 products |
| 2026-12-02 | team | be24ecd | T-A5 | simulator v1.1 | account CTR 0.30 %, CVR 10.4 %, ACOS 32 %, CPC $0.94, 86 % term-months < 10 clicks, 15 % budget-limited | accepted — all within benchmark ranges |
| 2026-12-02 | team | be24ecd | T-A6 | leakage test | caught negative-index wraparound in `spend_trend` (future data read for early weeks) | fixed `window_sum` clamp; test now passes |
| 2026-12-02 | team | be24ecd | T-A10 | EB prior | 36 % of priors at max strength; engine θ-coverage 53 % | fallback to global prior for <8 units / non-positive variance; θ-coverage 81 % (nominal 80 %) |
| 2026-12-02 | team | be24ecd | T-C2 | width gate 0.08 → 0.15 (dev data, before policy evaluation) | 94 % abstention; half of the ≥15-click terms (72 % of spend) gated by width alone | EV bounds already encode the interval; gate only extreme uncertainty |
| 2026-12-02 | team | b542112 | T-C8 | smoke run (1 rep, 2 weeks, no relevance) | `no_uncertainty` > `full` on profit but 25× unsafe actions | keep `full` as primary; add **post-hoc** `full_asym` (gate blocks only RAISE/NEGATE/HARVEST), reported as exploratory |
| 2026-12-02 | team | d81c44e | T-B5 | relevance experiment (5k ESCI queries, 30k val+test pairs) | test macro-F1: TF-IDF 0.583, BM25 0.579, MiniLM 0.609, hybrid 0.611; cross-encoder subsample 0.601 | MiniLM selected on val macro-F1 (0.643) |
| 2026-12-02 | team | d81c44e | T-A11 | forecasting with relevance feature | M3 logistic selected (Δ log loss vs EB +0.0040, CI [0.0015, 0.0066]); LightGBM not significantly better; relevance feature Δ ≈ 0 | keep M3 |
| 2026-12-02 | team | d81c44e | T-C7/T-C8 | 20 reps × 4 weeks, 9 policies | full beats ACOS-only by $743 and fixed rule by $612 with ~1/85 and ~1/60 of their unsafe actions; no_uncertainty +$871 profit but 31× unsafe; full_asym (exploratory) +$765 at same unsafe count; 0 constraint violations | report as observed |
| 2026-12-02 | team | d81c44e | T-C8 | sensitivity (weak relevance link, high noise, short history; 5 reps each) | policy ranking unchanged in all three scenarios; 0 violations | conclusions robust to these perturbations |
| 2026-12-02 | team | 104b539 | T-C10 | clean-state `make all` (16 min incl. downloads) | all forecasting, relevance, policy and sensitivity tables byte-identical to the committed run (only timings / commit header differ) | pipeline is reproducible from a seed |
| 2026-12-02 | team | ed44cb9 | T-X3 | final report built from tables (12 pp.) | instructor name pending | rebuild once the name is added to `report/answers.json` |
