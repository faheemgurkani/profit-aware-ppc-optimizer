# Related tools and positioning

**Purpose:** the research proposal, Phase 1, asks us to "study the strengths and weaknesses of existing commercial solutions". This is a **feature-level** survey based on public product pages. We have **not** benchmarked any of these tools, so no performance claims are made. Task T-X2 should refresh it.

## Categories of existing solutions

| Category | Typical examples | How they decide | Typical gaps relative to our aims |
|---|---|---|---|
| **Native Amazon tools** | Amazon Ads console bid suggestions, dynamic bidding (down only / up and down), rule-based bidding, budget rules | Amazon's own models, optimising *Amazon-side* objectives (sales/ACOS) | No access to seller COGS, so not profit-aware. Opaque. |
| **Rule-engine SaaS** | Many seller tools offer "if ACOS > X and clicks > N then lower bid by Y %" rule builders | User-written thresholds | Thresholds ignore sparsity (domain primer §5). ACOS-centric. |
| **"AI" bid-management SaaS** | Several vendors market ML-driven bidding for Amazon Ads | Proprietary models, often target-ACOS or target-ROAS | Usually a black box. Margin awareness varies. Uncertainty is rarely exposed to the user. |
| **Spreadsheets / bulk files** | Manual search-term report analysis | Human judgement | Slow, inconsistent, error-prone at scale. |
| **LLM search-term triage** (2025–26 trend) | Blog guides on using general LLMs to classify search terms | LLM judgement on text | No conversion evidence. Hallucination risk. Not calibrated. |

## What we take from them

- **Rule-based actions are interpretable and trusted.** Our engine keeps an explicit rule layer, and the ML only *feeds* it.
- **Native tools optimise Amazon's metrics.** Margin awareness is the main gap. SE-807 §4 calls it "profit-aware recommendations".
- **Thresholds such as "10 clicks, no sale" are common.** They are our **fixed-rule baseline** (`configs/decision.yaml → baselines.fixed_rule`).
- **ACOS targets are standard.** They are our **ACOS-only baseline**.

## Differentiation (claimed only after evaluation)

1. Contribution-margin EV per click instead of ACOS.
2. Explicit abstention ("collect more data") driven by calibrated intervals.
3. Relevance as supporting evidence, never as the sole reason to negate.
4. Every action carries reason codes and the numbers behind them.
5. An ablation study that measures how much each of (1)–(3) contributes.
