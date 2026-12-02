# ADR-0003: Beta–Binomial empirical Bayes as the primary forecasting baseline

- **Status:** accepted
- **Date:** 2026-12-02

## Context
SE-807 §5.2 requires a historical-average baseline. Raw historical CVR is very noisy for terms with few clicks, which are most terms. A weak baseline would inflate the apparent gain from ML.

## Decision
Use both a plain rolling mean (M1, the literal proposal baseline) **and** a Beta–Binomial EB estimator with per-product priors (M2). ML models must beat **M2** under the selection rule. M2 also supplies posterior intervals for the decision engine.

## Consequences
The baselines are honest and strong, and uncertainty comes for free. The ML gains we report will be smaller but credible.
