# Presentation script (7 minutes)

For `presentation/index.html`, 7 slides, checked step by step against the deck.

- **[→]** means press the right arrow for the next step. The first step of every slide shows on arrival; after a slide's last step, **[→]** moves to the next slide.
- *On screen* notes say what appears at that step and what to point at. Only the quoted lines are spoken.
- Times are targets, with the running total in brackets. Spoken text is about 1,350 words: about 9 minutes at a steady 145 words a minute. Lines marked *(optional)* save about 30 seconds. Slides 5–7 explain every chart in plain words, which takes longer; to finish in 7:00, shorten slides 3 and 4.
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

## Slide 5 · Machine-learning core · 2:45 [6:40]

*On screen:* four tabs, one per idea. "Shrink thin data" shows on arrival. Each **[→]** opens the next tab.

*Shrink thin data. Left: each dot is one search term. Up = its raw sale rate (orders ÷ clicks). Right = more clicks (squeezed scale: 1, 3, 10, 30, 100, 300). Bigger dot = more clicks. Dots slide from a hollow circle (raw rate) toward the dashed line (the product's typical rate). Right: two small score tables.*

> First idea: **don't trust thin data**. Each dot is a search term: its height is its raw sale rate, and further right means more clicks. On the left, one lucky sale makes a term look like a 50% converter. Watch the dots slide toward the dashed line, the product's typical rate. Thin terms move a lot; busy terms barely move. That's **empirical Bayes**.
>
> On the right, **log loss** is a penalty score: lower is better, and confident mistakes cost the most. On terms with one to four clicks, a rolling average scores **0.825** and ours **0.305**. Over all terms, it's **0.620** against **0.319**.
>
> *(optional)* A bigger model, LightGBM, wasn't significantly better, so we kept the simpler logistic regression.

**[→]** *Honest intervals. Four bars, one per group of terms by number of clicks. Bar height = how often the true rate landed inside our range. Dashed line = the 80% target. White lines = how wide the range is. Big number: 82.6%.*

> Every forecast comes with a range: "we're **80% sure** the true rate is in here." Each bar is a group of terms, by number of clicks, and its height is how often the truth really landed inside. The dashed line is the 80% we promised. We hit **82.6%** overall, and the white lines show the range narrowing as clicks build up.

**[→]** *Semantic relevance. Left: the search in the centre, products around it as dots labelled E, S, C, I. Closer = closer in meaning. Dashed ring = the cut-off. Right: two score charts; their axes start at 0.5 and 0.8 so the gaps show.*

> Third, **relevance**: does the search match our product? It's a yes-or-no question: Exact and Substitute are yes, Complement and Irrelevant are no. **MiniLM** puts the search in the centre and products around it by meaning; inside the dashed ring counts as yes. **Macro-F1** scores getting both the yes and the no cases right, counted equally, because 79% of pairs are yes. MiniLM scores **0.609**, beating the keyword methods, because it understands meaning, not just shared words.
>
> *(optional)* "Apple charger" and "Lightning cable" share no words, but MiniLM still knows they match.

**[→]** *Gate on the interval. Each row is one search term. The bar = its range of profit per click; the square = the best guess. Vertical line = zero: left loses money, right earns. Bold rows have 15+ clicks. The switch moves from "v1 engine" to "v2_safe"; the actions on the right change, and the big number drops to 67%.*

> Last, **the decision**. Each bar is a term's profit per click, shown as a range: the chance of a sale, times the profit per sale, minus what the click costs. Left of zero loses money; right of zero earns.
>
> **Whole bar left:** we're sure it loses, so we **lower** the bid and spend less. **Whole bar right:** we're sure it earns, so we **raise** it to win more clicks. **Bar crossing zero:** we can't tell yet, so we **wait**.
>
> Watch the switch. v1 waited on every term under 15 clicks, even clear losers. v2_safe waits only when the bar crosses zero, and on thin data it allows only a lower, which is cheap and easy to undo. That's why the 9-click row still waits. Waiting drops from **87% to 67%**.

## Slide 6 · Results · 1:25 [8:05]

*On screen:* "Every replication, every policy". Each row is one bidding strategy. Each dot = its true profit in one of the 20 test worlds; the number on the right = its average. Further right = more profit. The five big numbers at the bottom stay for all three steps.

> Now the results, from 20 test worlds. Each row is a strategy, and each dot is its real profit in one world, so further right is better. The **oracle** cheats by knowing the true rates, so it shows the best possible: **$2,389**. v2_safe makes **$1,933**, our first engine **$1,274**, the usual seller rules about **$635**, and doing nothing loses money.

**[→]** *"More profit, far fewer wrong actions". Each dot = one strategy in one world. Up = more profit. Right = more wrong actions. Top-left is best.*

> Up is profit; right is **wrong actions**, moves the truth shows were mistakes, like raising a loser or cutting a winner. **Top-left** is best. Strategies without our safety check sit far right: a bit more profit, many more mistakes.

**[→]** *"Paired tests: what is significant". Each row compares v2_safe with one other strategy. Square = average profit difference; line = its likely range (95% confidence interval). Vertical line = $0: right means v2_safe earns more. "Wins" = how many of the 20 worlds v2_safe won. "p (Holm)" = how likely the difference is just luck.*

> Which differences are **real**? Each row compares v2_safe with another strategy. The square is the profit difference, and the line is its likely range. If the line misses zero, the difference is real, not luck.
>
> Against v1: **$659** more, winning **20 of 20** worlds. Against the seller rules: about **$1,300**. Relevance: **$19**, and the line crosses zero, so no real effect. The bolder strategies earn a little more, but make about **3.6 times** the mistakes. The bottom row: **81%** of the best possible profit, and **no** guardrail broken.
>
> *(optional)* The p column is the chance a result is luck, made stricter because we ran seven comparisons at once.

## Slide 7 · Verdicts · 0:50 [8:55]

*On screen:* three cards, one per claim, each with a big number and "Confirmed" or "Not confirmed".

> Our claims. **H1, confirmed:** $659 more than v1, with under a one-in-a-thousand chance of luck. **H2, confirmed:** 224 mistakes against 796. **H3, not confirmed:** relevance adds only $19, because by the time a term has enough clicks to act on, its own history already says what relevance would.
>
> *(optional)* Like a reference letter: useful for a new hire, but not after a year of watching their work.

**[→]** *Three panels, one per harder world. Bars = profit; small number on the right = mistakes.*

> In harder worlds, with weaker relevance, noisier shoppers and only nine weeks of history, v2_safe still beats v1, by **$567 to $644**. Next: relevance for brand-new terms with no clicks, v2_safe as the default, and real seller data.
>
> On 20 brand-new worlds, our careful engine earned **81%** of the best possible profit, with about **a quarter** of the mistakes. Thank you.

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
