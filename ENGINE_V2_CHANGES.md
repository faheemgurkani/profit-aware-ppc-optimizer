# Engine v2: what changed and why

This update improves the **decision engine**, the part of the pipeline that turns conversion forecasts and relevance scores into bid and keyword actions.

The original engine (`full`) and every result in the final report are **unchanged and still reproducible**. Engine v2 is added alongside it as new, opt-in policies.

> All results are from the ground-truth simulator: **scenario estimates, not real-world gains.**

---

## 1. Why: two weaknesses in v1

The v1 policy evaluation showed two problems:

1. **The engine was too cautious.** It abstained (`COLLECT_MORE_DATA`) on **87 %** of search terms and earned only about half of the oracle's profit.
2. **Relevance hurt profit (RQ2).** Removing relevance from the engine *increased* profit by $215 (p < 0.001).

We diagnosed both on **development seeds 2000–2004**, joining every decision to the simulator's true conversion rate. The script is `scripts/engine_v2_diagnose.py`.

| Finding | Value |
|---|---|
| Abstentions caused by the hard "< 15 clicks" gate | **98 %** (median abstained term: 2 clicks) |
| Abstained terms whose EV interval was already confidently negative, and how often that was correct | 9,536 terms, **97 %** truly unprofitable |
| Abstained terms whose EV interval was already confidently positive, and how often that was correct | 3,076 terms, **85 %** truly profitable |
| Relevance → truly profitable, AUC on sparse terms (< 15 clicks) | **0.67** (informative) |
| Relevance → truly profitable, AUC on data-rich terms (≥ 15 clicks) | **0.49** (no information) |
| Negations made without the relevance veto, and how often they were correct | 262, **97.7 %** correct |

**Conclusions:**
- The engine stacked two safety layers. The EV interval (EV_lo / EV_hi) already accounts for sample size, yet a crude click count was applied on top of it.
- Relevance was used only as a veto on negation for terms with ≥ 25 clicks. That is exactly where it carries no information. Where it *is* informative (sparse terms), the click gate never let it act.
- The 0.35 "low relevance" cut-off was hand-set, and irrelevant (I) terms average 0.48, so it rarely fired.

---

## 2. What changed

### Decision rules: `src/ppc_optimizer/decision/rules.py`
A new function, `_decide_v2`, implements the v2 rule set:

| | v1 (`full`) | **v2_safe** (proposed) |
|---|---|---|
| Evidence gate | Abstain if < 15 clicks **or** interval too wide | Abstain only if the interval is too wide **or** (< 15 clicks **and** the EV interval does not exclude zero) |
| Early action on sparse data | None | Only a **confident LOWER** (EV_hi < 0): reversible and cost-saving. No early RAISE |
| Point-estimate LOWER (rule 6) | ≥ 15 clicks | Unchanged (≥ 15 clicks) |
| Negation | EV_hi < 0 **and** relevance < 0.35 **and** ≥ 25 clicks | EV_hi < 0 **and** (≥ 25 clicks **or** (low relevance **and** ≥ 15 clicks)) |
| "Low relevance" threshold | 0.35 (hand-set) | **0.7217**: the MiniLM macro-F1 threshold tuned on **ESCI validation** data |
| NEGATE reason code | Always `LOW_RELEVANCE` | `LOW_RELEVANCE` or `SUSTAINED_LOSS`, whichever applies |

All bid limits, step limits and the dead-band are unchanged.

### New policies
| Policy | Purpose |
|---|---|
| `v2` | Interval gate; early action in both directions (confident RAISE and LOWER) |
| **`v2_safe`** | **Proposed engine**: early action only as a confident LOWER |
| `v2_safe_norel` | **Control for RQ2:** v2_safe with relevance removed everywhere (forecaster feature and rules) |
| `v2_no_relevance` | Control: v2 rules with every term treated as relevant |
| `v2_low_all` | Control: early negation for every term, i.e. the lower click threshold *without* relevance |
| `v2_norel_all` | Control: v2 with relevance removed everywhere |
| `v2r`, `v2r_safe` | Test of a relevance-informed EB prior (see below); **no benefit, dropped** |

### Other files
| File | Change |
|---|---|
| `src/ppc_optimizer/simulation/policies_replay.py` | Registers the v2 policies. Fits one forecaster per variant: default, `relprior` (relevance-informed prior) or `norel` (no relevance) |
| `src/ppc_optimizer/features/build.py` | Optional relevance-informed empirical-Bayes prior: one prior per (product, relevant / not relevant), with fallback to the product prior. **Off by default**, so v1 features are unchanged |
| `configs/decision.yaml` | New `engine_v2.relevance_threshold: 0.7217` |
| `tests/test_constraints.py` | The bid-limit / step-size safety test now covers every v2 policy |
| `scripts/engine_v2_experiment.py` | Runs the policy comparison for any seed range and scenario, and writes the `engine_v2_*` tables |
| `scripts/engine_v2_diagnose.py` | The diagnosis in §1 |

### New safety measure
The v1 metric `unsafe_actions` counts only NEGATE on a profitable term and RAISE on an unprofitable term. It ignores **lowering the bid on a profitable term**, which made the post-hoc `full_asym` variant look safer than it is.

The v2 tables add:
- `harmful_lower`: LOWER on a truly profitable term
- `bad_harvest`: HARVEST of a truly unprofitable term
- **`wrong_actions`** = unsafe + harmful_lower + bad_harvest

---

## 3. How it was evaluated

To avoid tuning on the evaluation data, we separated design from confirmation:

1. **Design:** every variant was developed and compared on **development seeds 2000–2009** only (`engine_v2_dev_base_*`).
2. **Freeze:** `v2_safe` was selected, and the hypotheses below were fixed, before any confirmation run. The selection rule: among variants within the CI of the best profit, pick the one with the fewest wrong actions.
3. **Confirmation:** one run on **untouched seeds 3000–3019**: 20 replications × 4 weeks from week 18, common random numbers (`engine_v2_confirm_base_*`).
4. **Sensitivity:** untouched seeds 6000–6004 (5 replications) under the three `ppc sensitivity` scenarios (`engine_v2_sensitivity_*`).

Statistics as in v1: paired Wilcoxon signed-rank with Holm correction, plus bootstrap 95 % CIs.

**Hypotheses:**
- **H1:** v2_safe earns more true profit than `full`.
- **H2:** v2_safe makes fewer wrong actions than `full_asym`, with 0 constraint violations.
- **H3 (RQ2):** v2_safe earns more than `v2_safe_norel`, i.e. relevance adds profit.

---

## 4. Results (confirmation, seeds 3000–3019)

| Policy | True profit | Unsafe (v1 metric) | Wrong actions | Direction accuracy | Abstention | Violations |
|---|---|---|---|---|---|---|
| `full` (v1) | $1,274 | 3.4 | 81 | 0.856 | 87 % | 0 |
| `full_asym` (v1, post-hoc) | $2,052 | 2.4 | 796 | 0.773 | 36 % | 0 |
| `v2` | $2,027 | 34.3 | 251 | 0.871 | 62 % | 0 |
| **`v2_safe`** | **$1,933** | **4.9** | **224** | **0.870** | **67 %** | **0** |
| `v2_safe_norel` | $1,914 | 3.7 | 228 | 0.867 | 67 % | 0 |
| `no_uncertainty` | $2,224 | 131.7 | 987 | 0.773 | 0 % | 0 |
| `acos_only` | $636 | 411.1 | 1,429 | 0.706 | 0 % | 0 |
| `fixed_rule` | $634 | 281.1 | 330 | 0.754 | 0 % | 0 |
| `no_op` | −$387 | 0 | 0 | – | – | 0 |
| `oracle` | $2,389 | 0 | 473 | 0.891 | 0 % | 0 |

**Paired comparisons, v2_safe minus each policy:**

| v2_safe vs | Profit difference | 95 % CI | Wins | p (Holm) |
|---|---|---|---|---|
| `full` | **+$659** | [601, 719] | 20/20 | < 0.001 |
| `acos_only` | +$1,296 | [1228, 1366] | 20/20 | < 0.001 |
| `fixed_rule` | +$1,299 | [1233, 1373] | 20/20 | < 0.001 |
| `full_asym` | −$119 | [−166, −69] | 2/20 | 0.001 |
| `v2` | −$94 | [−165, −28] | 8/20 | 0.066 |
| `v2_safe_norel` | +$19 | [−39, 80] | 10/20 | 0.60 |
| `no_uncertainty` | −$291 | [−350, −230] | 0/20 | < 0.001 |

### Verdicts
- **H1: confirmed.**
  - v2_safe earns +$659 more than v1 (20/20 wins).
  - Abstention fell from 87 % to 67 %.
  - It reaches **81 %** of the oracle's profit, against 53 % for v1.
- **H2: confirmed.**
  - v2_safe makes 224 wrong actions against 796 for `full_asym` (3.6× fewer).
  - Direction accuracy is 0.870 vs 0.773, with 0 constraint violations.
  - `full_asym` earns $119 (6 %) more, but only by cutting bids on about 790 truly profitable terms per run.
- **H3 (RQ2): not confirmed.**
  - The v1 harm from relevance (−$215) is gone, but relevance now adds only +$19, which is not significant.
  - In this simulator the conversion forecast already carries the relevance signal (it is a model feature). Once a term has ~15 clicks, its own history makes relevance redundant.
  - We expect relevance to matter most for **zero-click (cold-start) terms**, which the current evaluation does not cover.
- **Relevance-informed prior (`v2r`):** no benefit over v2 on the development seeds (−$2), so it was not carried forward.

### Sensitivity (seeds 6000–6004, 5 replications each)
| Scenario | `full` | **`v2_safe`** | `full_asym` | `v2_safe_norel` | Wrong actions: v2_safe / full_asym |
|---|---|---|---|---|---|
| Weak relevance link | $1,531 | **$2,141** | $2,254 | $2,113 | 193 / 663 |
| High noise | $1,342 | **$1,986** | $2,045 | $1,916 | 238 / 760 |
| Short history (9 wks) | $1,239 | **$1,806** | $1,955 | $1,857 | 211 / 766 |

- v2_safe beats v1 by $567–$644 in every scenario and every replication.
- With 5 replications the smallest attainable Wilcoxon p is 0.0625, so these results are consistent rather than formally significant.

---

## 5. Reproduce

Run the base pipeline first (`make all`). Then:

```bash
# confirmation (≈ 15 min)
uv run python scripts/engine_v2_experiment.py --seed0 3000 --reps 20 --label confirm

# sensitivity
for s in weak_relevance_link high_noise short_history; do
  uv run python scripts/engine_v2_experiment.py --seed0 6000 --reps 5 --label sensitivity --scenario $s
done

# development-phase comparison of all variants
uv run python scripts/engine_v2_experiment.py --seed0 2000 --reps 10 --label dev --best v2r \
  --policies full full_asym v2 v2_safe v2r v2r_safe v2_no_relevance v2_low_all \
             v2_norel_all no_uncertainty acos_only fixed_rule no_op oracle

# diagnosis (§1)
uv run python scripts/engine_v2_diagnose.py --seed0 2000 --reps 5
```

**Output tables** (`reports/tables/`), each as `_by_rep`, `_means` and `_paired`:
- `engine_v2_dev_base_*`
- `engine_v2_confirm_base_*`
- `engine_v2_sensitivity_<scenario>_*`

**Tests:** `uv run pytest` (78 tests, including the constraint test for every v2 policy).

## 6. Not yet changed

`ppc recommend`, `ppc evaluate`, the dashboard and the final report still use v1 (`full`). Making `v2_safe` the default is a separate decision for the team.
