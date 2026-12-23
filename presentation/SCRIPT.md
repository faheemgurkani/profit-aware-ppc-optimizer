# Presentation script (7 minutes)

For `presentation/index.html`, 7 slides. **[→]** means press the right arrow for the next step; the first step of every slide shows on arrival, and after a slide's last step **[→]** moves to the next slide. Times are targets; the running total is in brackets. Spoken text is about 1,000 words: 7 minutes at a steady 145 words a minute. Numbers in **bold** are the ones to say clearly. Details behind every line are in `EXPLAINER.md` (§16 for labels, preprocessing, metrics and the decision rule).

---

## Slide 1 · Title and problem · 0:40 [0:40]

> Amazon sellers pay per click and set a bid for each search term. Most judge a term by ACOS and change the bid after a handful of clicks. Two flaws: ACOS ignores margin, and a handful of clicks is mostly noise.
>
> Our system does three things: **forecast** each term's conversion rate, **measure** how uncertain that forecast is, and **act only on evidence**.
>
> On the chart, the raw orders-per-click rate swings early on; our estimate is steadier, and the decision moves from WAIT to RAISE only when the whole **80% interval** clears break-even.

## Slide 2 · Research questions · 0:45 [1:25]

> We had three research questions. **RQ1:** can machine learning forecast conversion better than historical averages? **RQ2:** do semantic relevance and product margin give better actions? **RQ3:** can uncertainty gates stop premature bid changes?

**[→]**

> We turned them into three testable hypotheses. **H1:** our interval-gated engine, v2_safe, earns more true profit than our first engine, v1. **H2:** it makes far fewer wrong actions than an aggressive variant, with zero guardrail violations. **H3:** relevance adds profit over the same engine without it.

**[→]**

> Protocol: we tuned only on development worlds, **seeds 2000 to 2009**, froze the engine and hypotheses, then ran once on **20 untouched worlds, seeds 3000 to 3019**, and stress-tested.

## Slide 3 · Architecture · 0:55 [2:20]

Press **[→]** once per box as you name it.

> Text comes from Amazon's **ESCI** dataset: real searches and products, labelled Exact, Substitute, Complement or Irrelevant. **[→]** Ad performance comes from our **simulator**: no public search-term reports exist, and the simulator knows each term's **true conversion rate**, so we can score whether a decision was right. That truth goes only to evaluation, the dashed line; models never see it. **[→]** The simulator writes reports laid out like Amazon's Search Term report. **[→]** From them we build features; by SHAP, the strongest are the term's own conversion history and relevance. **[→]** The relevance model scores each search against the product, **[→]** the forecaster predicts the conversion rate with an interval, **[→]** and the decision engine chooses raise, lower, negate, harvest or wait. **[→]** Evaluation compares strategies on the same 20 worlds with paired tests, **[→]** and the dashboard shows every decision with its reason, interval and limits.

## Slide 4 · The data · 1:15 [3:35]

Seven steps: step 1 shows on arrival, then one **[→]** per step.

> **Load.** ESCI gives **601,354** search–product pairs; the simulated report, **27,069 rows by 16 columns** over 26 weeks and 60 products.

**[→]**

> **Clean.** Headers map to one schema, every row is validated, and ratio columns are dropped, to be recomputed from sums.

**[→]**

> **Features.** Days become weeks. Each row looks back over 1, 2, 4 and 8 weeks, strictly **before** the week it predicts: **52 features**, no look-ahead.

**[→]**

> **Transform and regularise.** Log-scaling for counts and money, logit for rates, median imputation with a missing flag, and standardisation, all **fitted on training rows only**. Regularisation: an **L2 penalty** on the logistic weights, and an **empirical-Bayes prior** that pulls thin terms toward their product's rate.

**[→]**

> **Split, without leakage.** The forecaster is split by **time**: three rolling folds, and a final test of weeks 22 to 25, opened once. Relevance is split **70/15/15 by query**, so no search appears in two parts. The rule sets are split by **world**: development, confirmation and stress.

**[→]**

> **Train and select** on validation log loss, **[→]** and finally **use**: score, decide, replay, and only then compare with the hidden truth.

## Slide 5 · Machine-learning core · 1:45 [5:20]

Four tabs: tab 1 shows on arrival, then one **[→]** per tab.

> **Shrink thin data.** The forecaster's label is per click, one for an order and zero otherwise, scored with **log loss**. A more complex model is kept only if a **paired bootstrap** on the same rows gives a 95% interval for its gain that excludes zero. Empirical Bayes beats the global rate, **logistic regression** on EB features beats EB, and LightGBM's gain includes zero, so we keep logistic regression: **0.319** against **0.620** for the rolling mean, and **0.305 against 0.825** on terms with one to four clicks, exactly where data is thinnest.

**[→]**

> **Honest intervals.** Each forecast has an **80% interval** from a Beta posterior re-centred on the estimate. It contains the true rate **82.6%** of the time and narrows as clicks grow.

**[→]**

> **Relevance** is **binary classification**: Exact and Substitute are relevant, Complement and Irrelevant are not. With 79% relevant, we use **macro-F1**, the average of both classes' F1. MiniLM compares **meaning** in embedding space rather than shared words; **Platt scaling** turns its cosine score into a probability, thresholded at **0.7217** on validation. It reaches **0.609**, against 0.583 for TF-IDF and 0.578 for BM25.

**[→]**

> **The gate.** Expected profit per click is **p-hat times profit per sale, minus cost per click**, computed at both ends of the interval. If even the optimistic end loses, lower or negate; if even the pessimistic end earns, raise or harvest; otherwise wait. It's a deterministic rule with guardrails, not another learned model. v1 waited on every term under 15 clicks; v2_safe waits only while the interval spans zero, so terms left waiting fall from **87% to 67%**.

## Slide 6 · Results · 0:50 [6:10]

> These are the 20 held-out worlds. Each dot is one world. The oracle, which sees the true rates, sets the ceiling at **$2,389**. v2_safe earns **$1,933**, v1 **$1,274**, the common seller rules about **$635**, and doing nothing loses money.

**[→]**

> Here profit is plotted against wrong actions, where a wrong action is a raise or harvest on a truly unprofitable term, or a lower or negate on a profitable one. Ungated engines earn a little more but make far more mistakes; v2_safe gives the best profit for its safety.

**[→]**

> Paired tests, Holm-corrected: v2_safe beats v1 by **$659**, 95% CI **601 to 719**, in **20 of 20** worlds. That is **81%** of oracle profit against 53% for v1, **3.6 times fewer** wrong actions than v1 aggressive, and **zero** guardrail violations.

## Slide 7 · Verdicts · 0:50 [7:00]

> **H1 confirmed:** plus $659, p below 0.001. **H2 confirmed:** 224 against 796 wrong actions, and 87% of moves in the right direction against 77%. **H3 not confirmed:** relevance adds $19, p 0.60, because the term's conversion history already carries that signal; SHAP shows the model uses relevance, not that it adds information.

**[→]**

> The conclusion holds under weak relevance, high noise and a nine-week history. Next: relevance on **cold-start terms** with no clicks, v2_safe as the default, and validation on real seller reports.
>
> In one sentence: in 20 untouched worlds, the interval-gated engine earned **81%** of the best possible profit, with **about a quarter** of the aggressive alternative's mistakes. Thank you.

---

## If there are questions (short answers)

| Question | Answer |
|---|---|
| Why synthetic data? | Search-term reports are private to each seller and kept about 65 days. The simulator also knows the true conversion rate, so we can score decisions against the truth. Text and labels are real (ESCI, Apache-2.0). |
| Is there a real dataset like it? | The Criteo Sponsored Search Conversion Log: real, but CC BY-NC-SA, so non-commercial and share-alike. |
| Why logistic regression, not LightGBM? | LightGBM's gain was 0.0009 with a CI including zero. Simplest model that significantly helps. |
| What is the paired bootstrap? | Same rows for both models, resample rows thousands of times, 95% range of the loss gap; real if it excludes zero. |
| Why macro-F1? | 79% of pairs are relevant, so accuracy rewards always saying "relevant". Macro-F1 averages both classes equally. |
| Why Platt calibration? | Cosine similarity isn't a probability. A one-feature logistic fit on validation makes it one, without reordering pairs. |
| How do you avoid leakage? | Features use only past weeks; scalers and imputers fit on training rows; relevance split by query; final test and confirmation seeds opened once. |
| What regularisation? | L2 (C = 1), the empirical-Bayes prior, LightGBM early stopping and min 50 rows per leaf. |
| Is the decision rule learned? | No. An expected-profit rule on both ends of the interval, thresholds tuned on development seeds only. |
| What is a bid? | The most a seller pays per click in Amazon's auction; actual cost is 70–95% of it in the simulator. |
| Are the dollar gains real? | They are simulated scenario estimates. The next step is validating on real seller reports. |
