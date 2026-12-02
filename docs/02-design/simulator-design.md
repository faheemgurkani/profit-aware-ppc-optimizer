# Simulator design (T-A4, T-A5)

## 1. Why a simulator

Historical logs cannot show what would have happened under a different bid (SE-807 §9; Bottou et al., 2013). A simulator whose **latent CVR and EV are known** lets us (i) score forecasts against the *true* rate, not only noisy observed rates, (ii) run recommendation policies in a **closed loop** and measure their *true* profit, and (iii) count **unsafe actions**, meaning decisions that are wrong given the ground truth. The price is that every result depends on the simulator's assumptions. We therefore state them (§7), validate them against benchmarks (§6) and run sensitivity checks.

> **Implementation notes (v1.0, T-A4).** ESCI is *query-centric*: in the small version almost every
> product is judged for only one query. The catalogue is therefore drawn from the **large** version
> (60 products with ≥ 12 judged queries, chosen greedily so that query families do not overlap). At most 40
> judged queries are kept per product. **Sampled negatives** are added at 20 % of that count: queries that are
> Exact for *other* catalogue products, labelled I and `label_source = sampled`. They mimic loose
> auto-targeting matches. Match types are **auto** (close-/loose-match) and **exact** (seller-created or
> harvested). Phrase and broad are not simulated in v1.0. The simulator was tuned once against benchmarks
> (T-A5). Final aggregates: account CTR 0.30 %, CVR 10.4 %, ACOS 32 %, CPC $0.94; 86 % of term-month
> blocks have < 10 clicks; 15 % of unit-weeks are budget-limited. All configuration lives in
> `configs/simulator.yaml`.

## 2. Entities

- **Product** *j*: an ESCI product (US). Price P_j ~ LogNormal, clipped to [$8, $150]. COGS_j = s_j·P_j with s_j ~ U(0.25, 0.45). Referral fee = 0.15·P_j. FBA_j = min(3.20 + 0.02·P_j, 9.0). Contribution c_j = P_j − COGS_j − referral − FBA_j. Products with c_j ≤ 0 are re-drawn.
- **Search term** *q* for product *j*: the ESCI queries judged for *j*, with labels E/S/C/I. Each (j, q) pair has:
  - latent CVR: θ_jq ~ Beta(a_ℓ, b_ℓ) × exp(η_j) with η_j ~ N(0, 0.25²), where ℓ = ESCI label and θ is capped at 0.6;
  - base volume: V_q ~ LogNormal(3.0, 1.4) searches per day (heavy tail);
  - base CTR: ctr_ℓ by label.
- **Structure**: one campaign per product, with an **auto** ad group (all terms eligible) and a **manual** ad group (exact/phrase/broad keywords drawn from the E and S terms). Initial bids b ~ U(0.5, 1.5). Daily budgets B ~ U(15, 60).

## 3. Daily generative process

For day *d*, product *j*, eligible term *q* and current bid *b*:

1. Demand: D = V_q · season(d) · holiday(d).
2. Impression share won: σ(b) = 1 / (1 + exp(−k (b − b₀))), with b₀ = 0.9 and k = 3.
3. Impressions: I ~ NegBin(mean = D·σ(b), shape r = 2).
4. Clicks: K ~ Binomial(I, ctr_ℓ).
5. CPC: each click costs b·u with u ~ U(0.70, 0.95), so spend = Σ cost, and spend ≤ b·K.
6. Budget: clicks are processed in random order and stop when the campaign's daily spend reaches B. The cut-off is recorded in the ground truth only.
7. Orders: each click converts with probability θ_jq(t), units ~ 1 + Poisson(0.15), and the sale value is P_j·units.
8. Attribution lag: each order is assigned to day d + δ with δ ~ `lag_pmf` (7 days). The **report** credits the order back to the *click date*, but only once δ has elapsed relative to the export date. This reproduces how the last week stays incomplete.

### Dynamics
- Weekly seasonality: season(d) = 1 + A·sin(2π·dow/7), with A = 0.10.
- logit θ follows a random walk with σ = 0.02 per week. With probability 0.03 per term-week there is a structural break, a jump of N(0, 0.3²) on the logit scale.
- Holiday weeks (configurable) multiply demand by 1.4.

## 4. Outputs

| File | Content | Who may read it |
|---|---|---|
| `search_term_report.parquet` | SearchTermDaily (observed) | Everything |
| `search_term_report.csv` | Same, with **Amazon-style headers** (adapter test) | Adapter tests |
| `products.parquet` | Catalogue + economics | Everything |
| `bids.parquet` | Bid history per keyword/target | Features, engine |
| `ground_truth.parquet` | θ_jq(t), expected CPC, true EV/click, ESCI label per term-week | **Evaluation only** |

## 5. Closed-loop policy replay (T-C6)

```
for week w in [W0, W0 + H):
    recs = policy(observed_data_up_to(w-1))      # engine, baseline, or ablation
    apply recs: new bids (clipped), negatives (term ineligible), harvests (new exact keyword)
    simulate 7 days with SAME random streams across policies (common random numbers)
score: Σ true expected contribution − spend, plus observed profit; unsafe actions vs ground truth
```

**Common random numbers.** Each (week, day) gets a seeded RNG stream keyed only by (seed, week, day), and latent-CVR dynamics use a separate (seed, week) stream. Every policy therefore sees identical CVR paths and near-identical traffic draws. An earlier draft keyed streams by (term, day), so two policies facing the same demand see the same random draws. This sharply reduces the variance of policy *differences*. Runs use 20 replications with different master seeds.

## 6. Validation (T-A5, notebook `02_simulator_validation`)

Pass criteria, with ranges taken from `docs/01-research/datasets.md` §2:
- Aggregate CTR within 0.2–0.8 %. Aggregate CVR within 6–15 %. Aggregate ACOS within 15–45 % at the initial bids. Median CPC within $0.4–$1.5.
- ≥ 60 % of terms have < 10 clicks over 4 weeks (long tail).
- Within a term, the observed CVR (orders/clicks) converges to θ as clicks grow. This is a sanity check of the binomial process.
- Changing the seed changes the realisations but not the aggregate ranges.

If a check fails, tune `configs/simulator.yaml` and record the change in the validation notebook.

## 7. Assumptions and threats to validity (go into the final report)

1. **The relevance→CVR link is imposed** through ESCI labels. This favours the relevance component by construction. Mitigation: run a sensitivity setting where the label effect is weak (`latent_cvr` classes closer together) and report both.
2. The bid response is a fixed logistic curve without competitor reactions.
3. CPC is a simple discount of the bid. There is no placement or top-of-search modelling.
4. There are no organic or halo effects, and attributed sales equal incremental sales *inside the simulator*. Not true in reality (Blake et al., 2015).
5. Stationarity is limited to drift and breaks, with no real Q4 dynamics beyond a multiplier.

All policy results are labelled **"simulated scenario estimates"**.
