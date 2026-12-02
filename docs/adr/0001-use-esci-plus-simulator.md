# ADR-0001: Use the ESCI dataset plus a ground-truth PPC simulator

- **Status:** accepted
- **Date:** 2026-12-02
- **Deciders:** project team

## Context
No authorised Amazon Ads reports are available, and no public dataset combines search-term-level PPC performance with product costs. SE-807 §5.1 allows public or synthetic data for demonstrating the workflow. SE-807 §9 also notes that historical logs cannot answer counterfactual bid questions.

## Decision
- Use **ESCI** (Reddy et al., 2022; Apache-2.0) for the relevance task, and as the source of real product text and judged queries.
- Build a **simulator** seeded by ESCI that emits Amazon Search Term report rows plus hidden ground truth. It is used for forecasting experiments and for closed-loop policy evaluation.
- Keep a **report adapter**, so real exports can be added without downstream changes.

## Consequences
- Policy evaluation becomes possible, with unsafe actions measurable against the truth.
- Results are scenario estimates. The simulator's assumptions (`simulator-design.md` §7) become the main threat to validity, so sensitivity runs are mandatory.
- The relevance→CVR link is imposed by design, so the relevance ablation must be read with care.

## Alternatives considered
- *Kaggle "Amazon ads" datasets:* our searches found no Sponsored Products search-term dataset with clear provenance and licence.
- *Purely random synthetic data:* no realistic text, so the relevance module cannot be tested.
- *Waiting for real data:* blocks the course deadline.
