# Extensions roadmap (post-SE-807)

These items come from the **AI Research Proposal** (4–6 months) and SE-807 §10 "Extensions". They start **only after** the core is validated (SE-807 §10: "subject to access and validated core results"). Each extension reuses the core `ppc_optimizer` package unchanged.

| ID | Extension | Research-proposal ref | RQ | Prerequisite | Indicative effort |
|---|---|---|---|---|---|
| **E1** | **LLM explainer / PPC assistant** | §5.6, objective 5 | RQ5 | Core engine (T-C4) | 2–3 weeks |
| **E2** | **Adaptive bidding**: Thompson sampling → contextual bandits → RL (only with a reliable simulator) | §5.4, contribution 4 | RQ1, RQ4 | Simulator + replay (T-C6) | 3–4 weeks |
| **E3** | **Richer forecasters**: CatBoost, neural nets, time-series models, ensembles | §5.3 | RQ2 | T-A11 harness | 2 weeks |
| **E4** | **Amazon Ads API + controlled automation** | §5.7, objective 6 | RQ5 | Ads API access approved; advertiser permission | 4+ weeks |
| **E5** | **Web platform**: FastAPI + PostgreSQL + Next.js; basic and advanced views | §5.1, Phase 5 | — | E1 optional | 4–6 weeks |
| E6 | Keyword clustering and match-type recommendation | §5.2 | RQ2 | T-B7 | 1–2 weeks |
| E7 | Anomaly detection on spend ("unusual spending patterns") | §5.1 | — | T-A6 | 1 week |
| E8 | Bayesian optimisation of engine thresholds in the simulator | §5.4 | RQ1 | T-C8 | 1 week |

## E1: LLM explainer (design notes)
- **Grounding:** the LLM receives only `recommendations.parquet` rows, evidence and pre-computed KPIs through read-only tools (`get_kpis`, `get_recommendations(filter)`, `explain_term(term)`). It **never** produces a bid or an action itself (SE-807 §5.5).
- **Answers must** separate *observed* from *predicted* numbers and cite the rows they used (research proposal §5.6).
- **Evaluation (RQ5):** a scripted question set (the 6 questions in research proposal §5.6) checked for factual consistency with the tables, hallucination rate, and time-on-task vs the dashboard alone in a small user study.
- **Model:** LLM provider chosen by the team (hosted API or a local open-weights model). Keys go in `.env`, never in code.

## E2: Adaptive bidding
1. **Thompson sampling per term:** sample θ ~ Beta posterior, set bid = θ·c·(1−τ), then clip. This is a natural extension of the EB model (Chapelle & Li, 2011).
2. **Contextual bandit** (LinTS/LinUCB) over discretised bid multipliers, using features from the model table (Li et al., 2010).
3. **RL:** only if the bandits beat the static engine in the simulator *and* sensitivity runs show robustness (research proposal §5.4 caveat).
- Evaluated with the same replay harness and metrics, plus cumulative regret against the oracle.

## E4: Controlled automation (safety requirements from research proposal §5.7)
- User approval for every action above a configurable impact. Max bid and budget limits (reusing `decision.yaml`).
- An append-only audit log (who, what, before → after, why). Rollback to the previous bid when it is supported.
- Kill switch: automatic stop if daily spend exceeds k × the trailing average, or on API errors.
- **Report archiving:** Amazon keeps search-term data only for a limited period (domain primer §6), so the API ingester stores daily pulls.
- Live A/B on a small share of campaigns is the only valid test of real-world gains (SE-807 §9).

## E5: Platform
- FastAPI exposes the core functions. PostgreSQL replaces parquet. Next.js provides basic and advanced views (research proposal §5.1). Auth comes before any multi-user deployment.
