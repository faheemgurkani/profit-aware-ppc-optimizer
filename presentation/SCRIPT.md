# Presentation script (7 minutes)

For `presentation/index.html`, 7 slides, checked step by step against the deck.

- **[→]** means press the right arrow for the next step. The first step of every slide shows on arrival; after a slide's last step, **[→]** moves to the next slide.
- *On screen* notes say what appears at that step and what to point at. Only the quoted lines are spoken.
- Times are targets, with the running total in brackets. Spoken text is about 1,070 words: about 7:15 at a steady 145 words a minute. To finish in 7:00, shorten slide 5.
- Numbers in **bold** are the ones to say clearly. The background for every line is in `EXPLAINER.md` (§12 decodes every slide; §16 covers labels, preprocessing, metrics and the decision rule).

---

## Slide 1 · Title and problem · 0:55 [0:55]

*On screen:* the title, "Forecast conversion. Measure the uncertainty. Act only on evidence.", the problem statement, and a chart that plays by itself. Dotted line: raw orders ÷ clicks. Solid line: model estimate. Grey band: 80% interval. Dashed line: break-even at 10%. Bottom right: the live decision. The chart is marked "Illustration".

> Amazon sellers pay per click and set a bid for each search term. Most judge a term by ACOS alone and change the bid after a handful of clicks: ACOS ignores margin, and a few clicks are mostly noise.
>
> Our system does three things: **forecast** each term's conversion rate, **measure** how uncertain it is, and **act only on evidence**.
>
> On the chart, the dotted line is the raw rate, orders divided by clicks. It jumps around because a few clicks are mostly luck. The solid line is our estimate, and the grey band is the range the true rate is likely in. The dashed line is **break-even**, the rate at which a click pays for itself.
>
> While the band still **crosses** break-even, we can't tell yet whether the term makes or loses money, so we **WAIT** and collect more clicks. Once the **whole band sits above** break-even, even the worst case is profitable, so we **RAISE** the bid. Had it sat wholly below, we would lower it.

## Slide 2 · Research questions · 0:45 [1:40]

*On screen:* RQ1–RQ3 on the left.

> We had three research questions. **RQ1:** does machine learning forecast conversion better than averages? **RQ2:** do semantic relevance and margin improve the actions? **RQ3:** can uncertainty gates stop premature changes?

**[→]** *On screen:* H1–H3 on the right, with lines linking each question to its claim.

> Each becomes a testable claim. **H1**, from RQ1 and RQ3: the interval-gated engine earns more true profit than our first engine, v1. **H2**, from RQ3: far fewer wrong actions than an aggressive variant, with zero violations. **H3**, from RQ2: relevance adds profit over the same engine without it.

**[→]** *On screen:* the timeline, Design → Freeze → Confirm → Stress.

> We designed and tuned only on development worlds, **seeds 2000 to 2009**. We froze v2_safe and the hypotheses, ran once on **20 untouched worlds, seeds 3000 to 3019**, then stress-tested on three harder scenarios.

## Slide 3 · Architecture · 1:10 [2:50]

*On screen:* the pipeline diagram. The highlighted box changes at each step, and its detail appears in the panel below.

> **ESCI** gives real searches and products, labelled by people as Exact, Substitute, Complement or Irrelevant.

**[→]** *Simulator: a 26-week strip, weeks 0–17 history, 18–21 policies act.*

> The **simulator** builds 26 weeks of traffic on them: weeks 0 to 17 are history, and in weeks **18 to 21** each policy runs the account. Its true conversion rates go only to evaluation, along the dashed line.

**[→]** *Search-term reports: Term A, 2 clicks, 1 order, ACOS 8%.*

> What a seller sees: Term A has 2 clicks, 1 order, 8% ACOS. ACOS calls it a winner; two clicks prove nothing.

**[→]** *Features: mean |SHAP| bars.*

> By SHAP, the strongest features are the term's own conversion history, **0.297**, then relevance, **0.169**.

**[→]** *Relevance NLP: a 0-to-1 scale with the threshold.*

> Relevance uses MiniLM embeddings, thresholded at **0.7217** on ESCI validation.

**[→]** *Forecaster: holdout log loss for five models.*

> The forecaster gives next week's conversion with an 80% interval; logistic regression has the lowest log loss, **0.319**.

**[→]** *Decision engine: RAISE, LOWER, NEGATE, HARVEST, WAIT.*

> The engine raises or lowers when expected profit is confidently above or below zero, negates a sustained loss, harvests a proven converter into an exact keyword, and **waits while the interval spans zero**.

**[→]** *Policy evaluation: 20 × 4, paired, Wilcoxon, 95% CI.*

> Evaluation replays every policy on the same 20 worlds and random draws, with Wilcoxon, Holm and bootstrap intervals.

**[→]** *Dashboard.*

> The dashboard shows each action's reason, interval and limits.

## Slide 4 · The data · 1:05 [3:55]

*On screen:* a seven-chip step bar, with the current step's title and sentence above the animation.

> **Load.** ESCI gives **601,354** pairs; the simulated report, **27,069 rows by 16 columns** over 26 weeks and 60 products. Ground truth stays locked.

**[→]** *Clean: headers mapped with arrows, ratio columns struck through, checklist.*

> **Clean.** Headers map to one schema, rows are validated, and ratio columns are dropped, to be recomputed from sums.

**[→]** *Features: daily bars group into weeks; brackets show the 1-, 2-, 4- and 8-week windows before week 18.*

> **Features.** Days become weeks, and each row looks back over 1, 2, 4 and 8 weeks, strictly **before** the week it predicts. That gives **52 features** and no look-ahead.

**[→]** *Transform: five panels: log, logit, imputation, standardise, shrinkage.*

> **Transform and regularise.** Log-scaling for skewed counts, logit for rates, median imputation with a missing flag, and standardisation, all **fitted on training rows only**. Regularisation: an **L2 penalty** on the weights, and the **empirical-Bayes prior** pulling thin terms toward their product's rate.

**[→]** *Split: three time folds, the locked test, the ESCI bar, the seed boxes.*

> **Split, without leakage.** The forecaster by **time**: three rolling folds, and a final test, weeks 22 to 25, opened once. Relevance **70/15/15 by query**. Rule sets by **world**.

**[→]** *Train: the log-loss ladder and the inside of M3.*

> **Train and select** on validation log loss,

**[→]** *Use: boxes with moving packets; ground truth enters only at the last box.*

> and **use**: score, decide, replay, and only then compare with the hidden truth.

## Slide 5 · Machine-learning core · 1:45 [5:40]

*On screen:* four tabs. "Shrink thin data" shows on arrival.

*Shrink thin data: dots move from raw rates toward the dashed product prior. Right: log loss on 1–4-click terms and on all terms.*

> Each dot is a term at its raw rate; empirical Bayes pulls it toward its product's prior, thin terms most. The label is per click, one for an order, scored with **log loss**, which punishes confident wrong probabilities. On one-to-four-click terms, the rolling mean scores **0.825** against **0.305** for logistic regression; overall, **0.620** against **0.319**. A complex model is kept only if a **paired bootstrap** interval for its gain excludes zero, so LightGBM was not chosen.

**[→]** *Honest intervals: coverage bars by clicks of history against the dashed 80% target, and 82.6%.*

> Each bar is how often the true rate fell inside our 80% interval: **82 to 86%** for most terms, 71.5% for 50-plus clicks. Overall, **82.6%**, and the interval narrows as evidence grows.

**[→]** *Semantic relevance: the meaning-space rings with E/S/C/I dots and the 0.72 ring. Right: macro-F1 and PR-AUC.*

> Relevance is **binary classification**: Exact and Substitute are relevant, Complement and Irrelevant are not. Inside the 0.72 ring counts as relevant. With 79% relevant, we use **macro-F1**, the average of both classes' F1. MiniLM reaches **0.609**, against 0.583 for TF-IDF and 0.578 for BM25; the hybrid's extra 0.002 isn't worth three scorers. **Platt scaling**, fitted on validation, makes the cosine score a probability.

**[→]** *Gate on the interval: rows of EV intervals around the zero line. The toggle moves from v1 engine to v2_safe; the counter drops to 67%.*

> Expected profit per click is **p-hat times margin, minus cost per click**, judged on its 80% interval. A bar wholly left of zero confidently loses; wholly right, confidently earns. v1 waited on every term under 15 clicks. v2_safe waits only while the interval spans zero, and below 15 clicks acts only with a **confident LOWER**, reversible and cost-saving, which is why the 9-click row waits. Waiting falls from **87% to 67%**. It's a deterministic rule with guardrails, not another model.

## Slide 6 · Results · 0:50 [6:30]

*On screen:* a strip plot with one dot per world for each policy and the average on the right. The KPI row is at the bottom.

> On the 20 held-out worlds, the oracle, which sees the true rates, sets the ceiling at **$2,389**. v2_safe earns **$1,933**, v1 **$1,274**, the seller rules about **$635**, and doing nothing loses money.

**[→]** *A scatter of profit against wrong actions; up and left is better.*

> A wrong action is a raise or harvest on a truly unprofitable term, or a lower or negate on a profitable one. Engines without our gate sit far right: more mistakes for a little more profit.

**[→]** *A forest plot of v2_safe minus each policy, with wins and Holm p-values.*

> Paired, Holm-corrected: v2_safe beats v1 by **$659**, CI **601 to 719**, in **20 of 20** worlds, and the seller rules by about **$1,300**. Relevance: **+$19**, not significant. v1 aggressive earns $119 more: the price of **3.6 times fewer** wrong actions. That's **81%** of oracle profit, against 53% for v1, with **zero** violations.

## Slide 7 · Verdicts · 0:45 [7:15]

*On screen:* "Uncertainty pays. Relevance has not earned its place yet." and three verdicts.

> **H1 confirmed:** +$659, p below 0.001. **H2 confirmed:** 224 against 796 wrong actions, direction accuracy 0.870 against 0.773. **H3 not confirmed:** +$19, p 0.60: by the time the engine acts, the term's own history already carries what relevance knows.

**[→]** *Three stress panels: profit bars and wrong-action counts for v1, v2_safe and v1 aggressive.*

> Under weak relevance, high noise and a nine-week history, v2_safe still beats v1 by **$567 to $644**. Next: relevance for **cold-start terms**, v2_safe as the default, and real seller reports.
>
> In 20 untouched worlds, the interval-gated engine earned **81%** of the best possible profit, with about a quarter of the aggressive alternative's mistakes. Thank you.

---

## If there are questions (short answers)

| Question | Answer |
|---|---|
| Why synthetic data? | Search-term reports are private to each seller and kept about 65 days. The simulator also knows the true conversion rate, so decisions can be scored against the truth. The text and labels are real (ESCI, Apache-2.0). |
| Is there a real dataset like it? | The Criteo Sponsored Search Conversion Log. It's real, but CC BY-NC-SA, so non-commercial and share-alike. |
| Why logistic regression, not LightGBM? | LightGBM's gain was 0.0009, with a CI that includes zero. We use the simplest model that significantly helps. |
| What is the paired bootstrap? | Both models are scored on the same rows; we resample the rows thousands of times to get a 95% range for the loss gap. The gain is real if that range excludes zero. |
| Why macro-F1? | 79% of pairs are relevant, so accuracy rewards always saying "relevant". Macro-F1 averages the two classes equally. |
| Why Platt calibration? | Cosine similarity isn't a probability. A one-feature logistic fit on validation turns it into one, without reordering pairs. |
| Relevance is second in SHAP, so why no profit gain? | SHAP measures how much the model uses a feature, not what it adds beyond the others. Without relevance, log loss is unchanged (0.3193 vs 0.3191). |
| Why does v2_safe earn less than v1 aggressive? | It refuses early raises on thin data. It earns $119 less for 3.6× fewer wrong actions. |
| How do you avoid leakage? | Features use only past weeks; scalers and imputers are fitted on training rows; relevance is split by query; the final test and the confirmation seeds were opened once. |
| What regularisation? | L2 (C = 1), the empirical-Bayes prior, and for LightGBM, early stopping and at least 50 rows per leaf. |
| Is the decision rule learned? | No. It's an expected-profit rule applied to both ends of the interval, with thresholds tuned on the development seeds only. |
| What is a bid? | The most a seller pays per click in Amazon's auction. In the simulator, the actual cost is 70–95% of it. |
| Are the dollar gains real? | They are simulated scenario estimates. The next step is validating on real seller reports. |
