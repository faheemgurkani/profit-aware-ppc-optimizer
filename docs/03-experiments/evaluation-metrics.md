# Evaluation metrics: definitions

Notation per evaluation row *i* (term-week): clicks K_i, orders O_i, observed y_i = O_i/K_i, prediction p_i, weight w_i = K_i. In the simulator θ_i is the true CVR.

## 1. Forecasting (SE-807 §8 row 1)

| Metric | Formula | Why |
|---|---|---|
| Weighted MAE | Σ w_i ·\|y_i − p_i\| / Σ w_i | Interpretable error in CVR points |
| Weighted RMSE | √(Σ w_i (y_i − p_i)² / Σ w_i) | Penalises large misses |
| **Binomial log loss** (per click) | −Σ [O_i log p_i + (K_i − O_i) log(1 − p_i)] / Σ K_i, with p clipped to [1e-6, 1 − 1e-6] | Proper scoring rule. **Primary selection metric** |
| Brier (per click) | Σ [O_i (1 − p_i)² + (K_i − O_i) p_i²] / Σ K_i | Proper, bounded. Called "Brier score" in SE-807 §8 |
| ECE | Σ_b (W_b / W) · \|ȳ_b − p̄_b\| over 10 equal-width bins of p, weighted by clicks | Calibration diagnostic |
| MAE vs truth (simulator only) | Σ w_i \|θ_i − p_i\| / Σ w_i | Removes binomial noise |
| Interval coverage / width | Share of θ_i (or y_i) inside [p_lo, p_hi]; mean width | Uncertainty quality |

Click buckets: [1–4], [5–19] and [20+] clicks in the **target** week. The feature-history bucket (clicks_8w) is also reported.

## 2. Relevance (SE-807 §8 row 2)

Positive class = relevant (E+S). We also report the *irrelevant* class separately, because that is the negation use case.
- Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = 2PR/(P+R).
- **Macro-F1** = the mean of F1 over {relevant, irrelevant}. **Primary.**
- PR-AUC (average precision) and ROC-AUC, which do not depend on the threshold.
- Agreement: Cohen's κ = (p_o − p_e)/(1 − p_e). Fleiss' κ for 3 raters.

## 3. Decisions and policies (SE-807 §8 rows 3–4; research proposal §7)

Computed per replication over the replay horizon and summed over terms:

| Metric | Definition |
|---|---|
| **True contribution profit** | Σ_terms Σ_days (θ·c·K − spend), using the latent θ and the realised clicks. This removes conversion luck |
| Realised profit | Σ (orders·c − spend) |
| Profit per ad dollar | True profit / Σ spend |
| ACOS, ROAS | Σ spend / Σ sales, and its inverse, over the horizon |
| **Constraint violations** | Number of bids outside [min, max] or step limits, plus budgets outside their share bounds. **Must be 0** |
| **Unsafe actions** | #NEGATE where true EV/click > 0 at the term's CPC, plus #RAISE where true EV/click < 0. Also reported as a rate per 100 actions |
| False-negation cost | Σ over wrongly negated terms of (foregone true profit over the horizon) |
| Abstention rate | #COLLECT_MORE_DATA / #terms evaluated |
| Action count | #non-KEEP actions, a proxy for seller workload |
| Decision accuracy (simulator) | Share of actions whose *direction* matches the oracle's |

## 4. Prototype (SE-807 §8 row 5)

- Response time: wall-clock time for `ppc recommend` on the full simulated dataset, and first paint of the Recommendations page (target < 3 s).
- Explanation clarity: a 5-point Likert rating by 3–5 classmates on 10 random recommendations ("I understand why this action was suggested"). Report the median and IQR. This is optional if time runs short.
- End-to-end demo: a fresh clone followed by `make setup all app` works. Checked in M5.
