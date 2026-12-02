# Conversion-rate forecasting design (T-A6 … T-A11)

SE-807 §5.2 is the **primary ML task**: estimate next-period CVR for a search term from earlier data, compare a rolling historical average, a regularised regression and a gradient-boosted model, and check calibration on sparse keywords.

## 1. Prediction unit and target

- **Unit:** a term key, (campaign_id, ad_group_id, targeting, match_type, search_term), observed weekly. The week ends on Sunday.
- **Target week t:** CVR_t = orders_t / clicks_t, weighted by clicks_t.
- **Zero-click weeks** (clicks_t = 0) have an undefined target. They are **excluded from the loss and the metrics**, but the model still makes a prediction for them, and the decision engine uses it.
- **Provisional weeks:** weeks inside the last 7 days of the data have incomplete attribution. They are never used as targets.
- **Simulator bonus:** we also score against the **true latent θ_t**. Its error is free of binomial noise, so it measures the model directly.

## 2. Leakage-safe features

Every feature for target week *t* is computed from weeks ≤ t−1, through one function `rolling_features(weekly, as_of=t-1)`. The list is in `data-schema.md` §2 (ModelTable).

**Leakage rules, enforced by `tests/test_no_leakage.py`:**
1. No feature may use rows with `week ≥ t`.
2. Shrinkage priors (`eb_alpha`, `eb_beta`) and any target encodings are fitted on **training weeks only**, separately for each CV fold.
3. Relevance scores are static text features, so they cannot leak.
4. Scaling and encoding are fitted inside the sklearn pipeline on the training fold only.

## 3. Models (in order of complexity)

| ID | Model | Details |
|---|---|---|
| M0 | **Global mean** | Click-weighted training CVR. Sanity floor |
| M1 | **Rolling mean** | Σorders / Σclicks over the last 4 weeks. Falls back to the product mean, then the global mean, when there are no clicks. This is the proposal's "historical average" |
| M2 | **Beta–Binomial EB** | Prior Beta(α_g, β_g) per product (group g), fitted by method of moments on training data with a minimum prior strength α+β ≥ 2. Prediction = (α + O_hist)/(α + β + K_hist), using the last 8 weeks |
| M3 | **Logistic regression (L2)** | Rows expanded as (orders, clicks − orders) via `sample_weight`. Features: log1p counts, EB mean, logit of past CVR, match type, margin, relevance. `C` tuned on validation |
| M4 | **LightGBM** | `objective="cross_entropy"` (labels in [0, 1]) with `weight = clicks_t`. Early stopping on validation weighted log loss. Monotone constraint +1 on `eb_mean` (optional, tested) |
| M5 | XGBoost (optional) | `reg:logistic` with the same weights. Run only if time allows |

**Selection rule (as implemented):** move from the current choice to the next model only if its click-weighted log loss improves *overall* with the 95 % paired-bootstrap CI excluding 0, **and** it is not worse on average in the 1–4 click bucket. Otherwise keep the simpler model. This follows SE-807 §5.2: "the simplest model that provides a meaningful improvement".

**Calibration step:** if the ECE of M3 or M4 is more than 0.01 on validation, fit isotonic regression on validation predictions and report both the raw and calibrated versions.

## 4. Uncertainty

> **As implemented (T-A10).** The engine needs uncertainty about the **latent** CVR θ, not about next
> week's noisy observed rate. The engine interval is therefore the **hybrid**: Beta-posterior
> half-widths re-centred on the selected model's point estimate. Split-conformal intervals (Mondrian
> by history-click bucket, scores normalised by binomial noise) are reported as a *predictive-coverage
> diagnostic for observed CVR*. They are not used for decisions. EB priors fall back to the global
> prior when a product has fewer than 8 terms with clicks, or when the between-term variance estimate
> is ≤ 0. Without this fallback, 36 % of priors were over-confident and θ-coverage was 53 %. With it,
> holdout θ-coverage of the engine interval is ≈ 81 % (nominal 80 %).


The decision engine needs an interval [p_lo, p_hi] for each term. The default level is 80 % (α = 0.2, from the config).

1. **Beta posterior (M2):** the posterior Beta(α + O, β + K − O). The interval comes from quantiles of that Beta. It widens automatically when clicks are few.
2. **Split-conformal (M3/M4):** non-conformity score |y − p̂| on a calibration split, which is the last validation fold. It uses a **click-weighted** quantile and is **Mondrian by click bucket**, meaning a separate quantile per bucket, so that sparse terms get wider bands. The result is clipped to [0, 1].
3. **Hybrid (default for the engine):** the point estimate comes from the selected model. The interval width is the *maximum* of the conformal and Beta-posterior widths. This is conservative by design.

**Coverage check:** empirical coverage of θ_t in the simulator, and of observed CVR on real data, reported for each bucket. Target: 80 % ± 5 %.

## 5. Validation scheme

```
weeks: 1 ............................................ 26
       |------ train (expanding) ------|-val-|           fold 1
       |---------- train ---------------|-val-|          fold 2
       |------------- train -------------------|-val-|   fold 3
                                                |-TEST-| final 4 weeks (touched once)
```
- `min_train_weeks = 10` and `n_folds = 3`. Each validation block is 2 weeks. Test = weeks 23–26, minus the provisional final days.
- Hyper-parameters are tuned on the folds. The final model is refit on all weeks before the test block.

## 6. Metrics (definitions in `docs/03-experiments/evaluation-metrics.md`)

- Click-weighted MAE and RMSE on CVR, binomial log loss, Brier score (per click), ECE with 10 bins, and reliability diagrams.
- Each one is reported **overall and per click bucket**: [1–4], [5–19], [20+]. This is required by SE-807 §9.
- In the simulator, MAE against true θ is reported as well.
- Also: training and inference time.

## 7. Explainability

SHAP TreeExplainer on M4 gives global importance (beeswarm) and the top-3 features per prediction. These are attached to recommendations by `decision/explain.py` (T-C11).

## 8. Expected outcome (hypothesis, not a claim)

We expect M2 (EB) to beat M1 clearly in the sparse buckets, and M4 to beat M2 mainly in the 20+ bucket and where relevance and margin features matter. If M4 does not beat M2, we report that and select M2. That outcome would still be a valid and useful result.
