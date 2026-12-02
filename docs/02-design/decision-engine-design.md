# Decision engine design (T-C1 … T-C8, T-C11)

SE-807 §5.4: combine conversion forecasts with CPC, contribution margin, campaign limits and evidence thresholds. Recommend keeping, reviewing, lowering or raising bids within preset limits, with budgets, minimum evidence and "no action" outcomes enforced.

## 1. Inputs per term (as of week w)

From the forecast: p̂, p_lo, p_hi. From the history: clicks_8w, orders_8w, spend_8w, the recent CPC (8-week mean, falling back to the bid × 0.8) and the current bid. From the product: c, the margin and the break-even ACOS. From relevance: s. From the config: every threshold.

## 2. Economic quantities (T-C1)

```
c          = price − cogs − referral_fee − fba_fee
EV_point   = p̂   · c − CPC
EV_lo      = p_lo · c − CPC        # pessimistic
EV_hi      = p_hi · c − CPC        # optimistic
b_target   = p̂ · c · (1 − τ)       # τ = target_profit_share (0.30)
```

**Ablation `no_margin`:** c is replaced by AOV × target_ACOS. This is what an ACOS-only system implicitly assumes, so the engine sees revenue instead of profit.

## 3. Action logic (T-C2), evaluated top to bottom; the first match wins

| # | Condition | Action | Reason codes |
|---|---|---|---|
| 0 | Term already negated, or paused by the user | — (skip) | |
| 1 | clicks_8w < `min_clicks_bid_change` **or** (p_hi − p_lo) > `max_interval_width` | **COLLECT_MORE_DATA** | `LOW_EVIDENCE`, plus `LOW_RELEVANCE_UNCONFIRMED` if s < max_relevance |
| 2 | EV_hi < 0 **and** s < `max_relevance` **and** clicks_8w ≥ `min_clicks_negate` | **NEGATE** | `CONFIDENT_UNPROFITABLE`, `LOW_RELEVANCE` |
| 3 | EV_hi < 0 (relevance adequate, or not enough clicks to negate) | **LOWER** toward b_target | `CONFIDENT_UNPROFITABLE` |
| 4 | EV_lo > 0 **and** orders_8w ≥ `harvest.min_orders` **and** s ≥ `harvest.min_relevance` **and** match_type ≠ exact | **HARVEST** (create an exact keyword at clip(b_target)), keep the source | `PROVEN_WINNER` |
| 5 | EV_lo > 0 **and** b_target > bid·(1 + deadband) | **RAISE** toward b_target | `CONFIDENT_PROFITABLE`, `HEADROOM` |
| 6 | EV_point < 0 **and** b_target < bid·(1 − deadband) | **LOWER** toward b_target | `LIKELY_UNPROFITABLE` |
| 7 | s < max_relevance (but rules 1–3 did not fire) | **REVIEW** | `LOW_RELEVANCE_UNCONFIRMED` |
| 8 | Otherwise | **KEEP** | `WITHIN_TARGET` |

**Post-hoc exploratory variant `full_asym`:** the evidence gate blocks only RAISE, NEGATE and HARVEST. LOWER remains allowed on thin evidence, because it is reversible and caps downside. This variant was added after the first smoke run showed that the symmetric gate also blocks bid decreases on unprofitable sparse terms. It is reported separately as **exploratory**. `full` remains the pre-specified primary policy.

**Ablation `no_uncertainty`:** the low-evidence gate in rule 1 is removed, and p_lo = p_hi = p̂.
**Ablation `no_relevance`:** s is treated as 1 for HARVEST and as 0 for NEGATE. That makes NEGATE depend only on EV_hi < 0 and clicks.

## 4. Constraints (hard, enforced after the rules, unit-tested)

```
new_bid = clip(b_target,
               bid · (1 − max_step_down), bid · (1 + max_step_up))
new_bid = clip(new_bid, min_bid, max_bid)
round to 0.01
```
- `constraint_violations` must equal 0 in every run (asserted).
- NEGATE never applies to an exact-match keyword that the seller created manually; the engine downgrades it to LOWER and REVIEW. Seller-protected terms are configurable.
- The bid response is not assumed (SE-807 §5.4). The engine moves bids toward the target in bounded steps and relies on the next cycle's data, rather than predicting the click response.

## 5. Budget allocation (T-C5)

> **As implemented.** The total defaults to the **current** total daily budget (`total_daily_budget: current`). Each campaign moves at most ±50 % per cycle (`max_change`), within [0.5 %, 10 %] of the total, and never above 2 × its trailing peak daily spend. Campaigns with a negative pessimistic value get `NEGATIVE_PESSIMISTIC_VALUE`.


For each campaign *k* the engine estimates the marginal value per dollar v_k = Σ_terms EV_lo·clicks / Σ spend, using the pessimistic estimate. It then solves:

```
maximise   Σ_k v_k · x_k
subject to Σ_k x_k = B_total
           B_total·min_share ≤ x_k ≤ B_total·max_share
           x_k ≤ cap_k   (2 × the trailing max daily spend; prevents allocating unspendable budget)
```
This is solved with `scipy.optimize.linprog(method="highs")`. A linear objective gives a corner solution, and the share bounds keep it diversified. The output is the recommended daily budget per campaign, with a reason code `BUDGET_SHIFT_TO_HIGHER_VALUE`. Campaigns with v_k < 0 get their minimum share and the flag `UNPROFITABLE_CAMPAIGN`.

## 6. Explanations (T-C4, T-C11)

Each recommendation carries:
- `reason_codes`, a list of the codes above;
- `explanation`, a plain sentence filled from a template, for example: *"LOWER bid $1.20 → $0.90: predicted CVR 3.1 % (80 % range 1.8–4.9 %) × $8.25 margin = $0.26 expected value per click, vs $0.95 CPC. 42 clicks in 8 weeks is enough evidence."* For COLLECT_MORE_DATA the sentence matches SE-807 §5.5: *"High cost, low predicted conversion, but only 6 clicks — not enough to pause. Keep bid; re-check after 15 clicks."*;
- `evidence`, the numbers used (clicks, orders, spend, p̂, interval, c, CPC);
- `shap_top3`, the top-3 SHAP features if the GBM is the selected model.

## 7. Baseline policies (T-C3)

| Policy | Logic |
|---|---|
| **ACOS-only** | If ACOS_8w > target_ACOS → bid × 0.9. If ACOS_8w < target_ACOS and orders > 0 → bid × 1.1. Zero sales and spend > 0 → bid × 0.9. Same clipping |
| **Fixed rule** | clicks_8w ≥ 10 and orders = 0 → NEGATE. ACOS < 20 % → bid × 1.1. ACOS > 40 % → bid × 0.9 |
| **No-op** | Keep everything. Profit floor |
| **Oracle** (simulator only) | Uses the true θ in the full engine without gates. Profit ceiling, never deployable |

## 8. Evaluation (T-C7, T-C8)

Every policy runs in closed-loop replay (`simulator-design.md` §5) from week 18 for a 4-week horizon, with 20 replications and common random numbers. Metrics are defined in `evaluation-metrics.md` §3:
- **true contribution profit**, Σ(θ·c·clicks) − spend, plus the realised profit;
- ACOS and ROAS;
- constraint violations;
- **unsafe actions**: NEGATE on a term with true EV > 0 at the current CPC, or RAISE on a term with true EV < 0;
- abstention rate;
- number of actions, because fewer actions means less seller effort.

The ablation table is full vs `no_margin` vs `no_relevance` vs `no_uncertainty` vs ACOS-only vs fixed rule vs no-op vs oracle. It answers SE-807 RQ2/RQ3 and research proposal RQ1/RQ3/RQ4.
