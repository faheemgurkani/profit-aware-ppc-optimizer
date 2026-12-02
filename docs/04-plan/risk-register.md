# Risk register

Scale: Likelihood (L) and Impact (I) are scored 1–3. Score = L × I. Review the register every Monday. Owners are confirmed at kick-off.

| # | Risk | L | I | Score | Mitigation | Trigger / contingency | Owner |
|---|---|---|---|---|---|---|---|
| R1 | **No real seller data**, so claims cannot generalise | 3 | 2 | 6 | ESCI + simulator. The adapter is ready for real reports. Every result is labelled "simulated scenario" (SE-807 §5.1, §9) | If authorised data appears before 20 Dec: run forecasting and relevance on it as a bonus section | WS-A |
| R2 | **Simulator realism** is questioned; results are artefacts of its assumptions | 2 | 3 | 6 | Benchmark validation (T-A5). Assumptions listed (`simulator-design.md` §7). Sensitivity runs (weak relevance link, high noise) | If the conclusions flip under sensitivity, report it as the main limitation | WS-A |
| R3 | Simulator imposes relevance→CVR, which **biases the relevance ablation** | 3 | 2 | 6 | Weak-link sensitivity run, discussed explicitly | — | WS-B |
| R4 | ESCI download or memory issues on laptops | 2 | 1 | 2 | Use the small version, US locale, 5k-query subsample. Parquet with column selection | Use Colab for embeddings | WS-B |
| R5 | MiniLM encoding too slow on CPU | 2 | 1 | 2 | Cache embeddings. Encode product texts once. Batch size 128 | Colab GPU. Reduce the subsample | WS-B |
| R6 | **Holiday availability** (25 Dec, 1 Jan) compresses M3–M4 | 3 | 2 | 6 | Front-load M1–M2. Parallel workstreams. Mock data unblocks the dashboard | Apply the cut order in `implementation-plan.md` M5 | All |
| R7 | **Data leakage** inflates forecasting results | 2 | 3 | 6 | Single as-of feature function, leakage unit test, priors fitted per fold, holdout touched once | If found after the freeze: fix, re-run, and document in the experiment log | WS-A |
| R8 | LightGBM is no better than EB | 2 | 1 | 2 | This is acceptable: the simplest-model rule picks EB and we report it honestly | — | WS-A |
| R9 | Low inter-annotator agreement (κ < 0.6) | 2 | 2 | 4 | Pilot round, edge-case list, adjudication | Relabel the disputed subset. Report κ as is | WS-B |
| R10 | Engine produces **constraint violations** or unsafe bids | 1 | 3 | 3 | Hard clip after the rules. Property test with 10k random inputs. Assert in replay | Block the release until fixed | WS-C |
| R11 | Model complexity creep (RL, deep nets) eats the schedule | 2 | 2 | 4 | Extensions are out of core scope. Simplest-model rule | Move work to `extensions-roadmap.md` | All |
| R12 | Dependency or environment breakage (torch, Python version) | 2 | 2 | 4 | `uv.lock` committed. Python pinned to 3.12 | `uv sync --frozen`. Fall back to the CPU torch wheel | WS-C |
| R13 | Overclaiming in the report | 2 | 3 | 6 | Reporting standards (`experiment-protocol.md` §6). Peer review of the report draft | — | All |
| R14 | Merge conflicts in notebooks | 2 | 1 | 2 | nbstripout pre-commit hook. Logic kept in `src/`. One owner per notebook | — | All |
