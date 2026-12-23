# Presentation script (7 minutes)

For `presentation/index.html`, 7 slides, checked step by step against the deck.

- **[→]** means press the right arrow for the next step. The first step of every slide shows on arrival; after a slide's last step, **[→]** moves to the next slide.
- *On screen* notes say what appears at that step and what to point at. Only the quoted lines are spoken.
- Times are targets, with the running total in brackets. Slides 1–4 have timings. Slides 5–7 are written for understanding, not time: for each step they say how to read the chart, then give an example, an analogy, what it means, why we do it and what it yields (the small italic labels). Pick what your audience needs.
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

## Slide 5 · Machine-learning core

*On screen:* "Four ideas that make the engine work", with four tabs: Shrink thin data, Honest intervals, Semantic relevance, Gate on the interval. The first tab shows on arrival; each **[→]** opens the next. The footer says the diagrams are illustrations, but every number comes from the real test sets.

> This slide shows the four ideas inside our engine, one tab each.

### Tab 1 · Shrink thin data

*On screen:* left, a chart of dots. Each dot is one search term. Height = its raw sale rate (orders ÷ clicks, 0–60%). Left to right = how many clicks it has (1, 3, 10, 30, 100, 300; squeezed so all fit). Bigger dot = more clicks. Hollow circles mark where each dot started; trails show how far it moved toward the dashed line, the product's typical rate. Right: two small tables of log-loss scores.

*How to read it*
> Each dot is one search term. The higher it sits, the more often its clicks turned into sales, and the further right, the more clicks we've seen. Watch the dots move: each one slides from its hollow circle toward the dashed line, which is the typical sale rate for that product.

*Example*
> Take a term with 2 clicks and 1 sale. On paper, that's a 50% sale rate, an amazing term. But it's one lucky sale. Now take a term with 200 clicks and 40 sales: 20%, and that one is solid. Empirical Bayes treats them differently. If the product's terms usually convert at about 10%, the 2-click term gets pulled down to around 14%, while the 200-click term barely moves, to about 19%.

*Analogy*
> It's like a new restaurant with a single five-star review. You don't believe it's the best restaurant in town yet. You assume it's probably about as good as similar restaurants, until more reviews come in. A restaurant with 2,000 reviews, you take at its word.

*Why*
> Sellers make most of their decisions on terms with only a handful of clicks, exactly where raw rates swing wildly. Acting on those swings means raising bids on lucky terms and cutting unlucky ones.

*What it yields: the scores on the right*
> We measure prediction quality with **log loss**, a penalty score where lower is better. It punishes confident mistakes hardest. If you say "90% chance of a sale" and there's no sale, that's a big penalty; say "10%" and there's no sale, and it's tiny. On terms with only one to four clicks, a simple rolling average scores **0.825**, and our model scores **0.305**, almost three times better. Over all terms, it's **0.620** against **0.319**. So the biggest gain is exactly where the data is thinnest.
>
> We also tried a bigger, more complex model, LightGBM. It wasn't significantly better, so we kept the simpler one: **logistic regression** on top of these shrunk estimates. Simpler is easier to trust and explain.

**[→]**

### Tab 2 · Honest intervals

*On screen:* four bars, one per group of terms by clicks of history: under 5, 5–19, 20–49, 50+. Bar height = how often the true rate fell inside our 80% range: 81.9%, 84.3%, 85.6%, 71.5%. Dashed line = the 80% target. The white lines above the bars show how wide the range is, getting shorter from left to right. Big number: 82.6%. Right: the features the model relies on most.

*How to read it*
> Our model never gives just one number. It gives a range: "we're **80% sure** the true sale rate is between here and here." This chart checks whether that promise is honest. Each bar is a group of terms, sorted by how many clicks they've had. Its height is how often the true rate actually landed inside our range. The dashed line is the 80% we promised.

*Example*
> Suppose for one term we say "between 7% and 18%". If we make a hundred promises like that, about 80 should turn out right. We got **82.6%** overall, so we keep our promise, slightly on the safe side.

*Analogy*
> It's a weather forecaster. If she says "80% chance of rain" on a hundred days, it should rain on about eighty of them. If it rains on all hundred, or only on thirty, you stop trusting her forecasts.

*What else it shows*
> The white lines are the width of the range. For terms with under 5 clicks, it's wide, about **16 percentage points**. For terms with 50 or more, it's narrow, about **7**. More evidence means more certainty, as it should. The one weak spot is the busiest terms, at 71.5%, slightly overconfident. We don't hide it.

*Why it matters*
> Our decision rule, on the last tab, acts only when this range is clearly on one side of break-even. If the range lied, the rule would act on false confidence. Honest ranges are what make the caution safe.

*The list on the right*
> These are the clues the model leans on most: the term's own sale history first, then relevance, then the shrunk estimate from tab 1.

**[→]**

### Tab 3 · Semantic relevance

*On screen:* left, a "meaning space". The search sits in the centre, and products are dots around it, labelled E (exact), S (substitute), C (complement) and I (irrelevant). Closer to the centre = closer in meaning. The dashed ring at a similarity of 0.72 is the cut-off. Right: two bar charts of scores, macro-F1 (axis from 0.5) and PR-AUC (axis from 0.8), for TF-IDF, BM25, MiniLM (used) and a hybrid.

*How to read it*
> Relevance asks one question: does this search actually match the product we're advertising? We treat it as **yes or no**. Exact matches and substitutes, things the shopper might buy instead, count as yes. Complements and irrelevant products count as no. Our language model, **MiniLM**, turns the search and each product title into points in a "meaning space". The closer a dot is to the centre, the closer its meaning. Anything inside the dashed ring counts as yes.

*Example*
> "Apple charger" and a "braided Lightning cable" share no words at all, but they mean the same thing to a shopper, and MiniLM puts them close together. "iPhone 11 case" and "iPhone 11 screen protector" share almost every word, but you'd never buy one instead of the other, so MiniLM keeps them apart. Keyword methods get both of these wrong.

*Analogy*
> It's the difference between a shop assistant who understands what you're looking for and one who only matches the exact words you said.

*The scores on the right*
> The top chart is **macro-F1**. It scores how well the model gets **both** the yes cases and the no cases right, and counts the two equally. Why not plain accuracy? Because 79% of pairs are yes. A lazy model that always says "yes" would be 79% accurate while being useless at spotting bad matches; its macro-F1 would be only about 0.44. MiniLM scores **0.609**, beating the keyword methods TF-IDF at 0.583 and BM25 at 0.578. The bottom chart, **PR-AUC**, scores how well good matches are ranked above bad ones, and it tells the same story: **0.879**.
>
> The hybrid, all three combined, is only 0.002 better, not worth running three models. One more step, **Platt scaling**, turns MiniLM's similarity score into a true probability, so 0.8 really means "about 80% likely relevant".

*Why it matters*
> If a search clearly doesn't match the product, there's no point paying for those clicks while we wait for proof. Low relevance lets the engine stop a bad term sooner: after 15 clicks instead of 25.

**[→]**

### Tab 4 · Gate on the interval

*On screen:* each row is one search term (illustrative). The bar = its range of profit per click; the small square = the best guess. The vertical line = zero: left of it loses money, right of it earns. Bold rows have 15 or more clicks. The action on the right of each row (LOWER, WAIT, RAISE) changes when the switch at the top moves from "v1 engine" to "v2_safe". The big number, the share of terms left waiting, drops to 67%.

*How to read it*
> This is where everything comes together into a decision. For each term, we work out its **profit per click**: the chance of a sale, times the profit we make on a sale, minus what the click costs. Because the chance of a sale is a range, from tab 2, the profit is a range too. That's each bar. Left of the zero line, a click loses money; right of it, a click earns money.

*Example*
> Say a product sells for $40 with a 30% margin, so each sale makes us $12, and a click costs 80 cents.
> - If the term's sale chance is somewhere between 2% and 5%, every click makes between −56 and −20 cents. **Whole bar left of zero:** we're sure it's losing, so we **lower** the bid and spend less on it.
> - Between 8% and 14%, every click makes between +16 and +88 cents. **Whole bar right of zero:** we're sure it earns, so we **raise** the bid to win more of these clicks.
> - Between 4% and 12%, we're somewhere between −32 and +64 cents. The bar **crosses zero**, so we can't tell yet, and we **wait** for more clicks.

*What each action does*
> - **Raise:** bid more, so the ad shows more often for a term that makes money.
> - **Lower:** bid less, so we stop overpaying for a term that loses money.
> - **Negate:** stop showing the ad for that search at all, when it keeps losing or doesn't match the product.
> - **Harvest:** give a proven winner its own exact keyword, so we can control its bid directly.
> - **Wait:** change nothing and collect more evidence.

*Now watch the switch*
> Our first engine, **v1**, had a blunt rule: wait on every term with fewer than 15 clicks, no matter what. Even a term that was obviously losing money kept costing us. Our final engine, **v2_safe**, waits only when the bar crosses zero. On thin data, it allows just one kind of action, a **lower**, because lowering a bid is cheap and easy to undo, while raising on a guess spends real money. That's why the 9-click row still waits even though its bar is on the earning side: it's too early to spend more on it. The share of terms left waiting drops from **87% to 67%**.

*Analogy*
> Think of a volume knob. Turning it down when the music is clearly too loud is safe: you can always turn it back up. Turning it up on a hunch can hurt.

*Why it's built this way*
> This is a fixed, transparent rule, not another learned model. Every decision comes with its reason and its range, and bids always stay within limits: $0.20 to $4.00, and no more than 20% up or 30% down in one step.

## Slide 6 · Results

*On screen:* "Every replication, every policy". Each row is one bidding strategy. Each dot = the true profit it made in one of the 20 test worlds; the number on the right = its average. Further right = more profit. A row of five big numbers at the bottom stays for all three steps.

*How to read it*
> Now the results, from the 20 test worlds that were never used while building. Each row is one bidding strategy. Each dot is how much **real profit** it made in one world, measured against the true sale rates, so luck doesn't count. Further right is better. Twenty dots per row show how consistent each strategy is, not just its average.

*Example*
> - The top row, the **oracle**, cheats: it's given the true sale rates. It shows the best anyone could do, **$2,389**.
> - Our **v2_safe** makes **$1,933** on average.
> - Our first engine, v1, makes **$1,274**.
> - The rules sellers commonly use, "cut the bid if ACOS is high" and "block after 10 clicks with no sale", make only about **$635**.
> - Doing nothing at all **loses** $387.

*Analogy*
> The oracle is a student who sat the exam with the answer key. Nobody can beat that score, but it tells us how close to perfect we got.

*The five numbers at the bottom*
> - **+$659** more than v1, winning in 20 of 20 worlds.
> - **87% → 67%** of terms left waiting: we act more often.
> - **81%** of the oracle's profit, against 53% for v1.
> - **3.6 times fewer** wrong moves than the aggressive version.
> - **0** rule violations: no bid ever went outside its limits.

**[→]**

*On screen:* "More profit, far fewer wrong actions". Each dot = one strategy in one world. Up = more profit. Right = more wrong actions. Top-left is best.

*How to read it*
> Profit isn't the whole story. This chart puts profit going **up** and mistakes going **right**. A **wrong action** is a move the truth shows was a mistake: raising the bid on a term that actually loses money, giving a loser its own keyword, or lowering or blocking a term that actually makes money. The best place to be is **top-left**: lots of profit, few mistakes.

*Example*
> In a typical test world, v2_safe makes about **224** wrong moves. The aggressive version makes about **796**, and the version with no safety check at all about **987**.

*Analogy*
> Two drivers on the same route. One drives recklessly and arrives a couple of minutes earlier, but has far more near-misses. The other arrives slightly later with almost none. Which one would you hand your car to?

*What it means*
> The strategies without our safety check sit far to the right: they earn a little more, but with three to four times as many mistakes. In a real account, those mistakes are blocked winners that never come back, and money spent on losers.

**[→]**

*On screen:* "Paired tests: what is significant". Each row compares v2_safe with one other strategy. The square = the average profit difference; the short line through it = its likely range (95% confidence interval). The vertical line is $0: right means v2_safe earns more, left means it earns less. "Wins" = how many of the 20 worlds v2_safe did better. "p (Holm)" = how likely the difference is just luck; "n.s." means not significant.

*How to read it*
> This chart answers the key question: which differences are **real**, and which could just be luck? Each row compares v2_safe with one other strategy. The square is how much more, or less, v2_safe earned on average, and the short line through it is the range the true difference almost certainly falls in. If that line **doesn't touch zero**, the difference is real.

*Why "paired"*
> Every strategy plays the exact same 20 worlds, with the same shoppers and the same random events. So we compare them world by world, like two runners on the same track on the same day. That way, the difference comes from the strategy, not from one getting easier conditions.

*Example*
> - Against v1: **+$659**, with a range of **$601 to $719**, and v2_safe wins in **all 20** worlds. Clearly real.
> - Against the seller rules: about **+$1,300**, also 20 of 20.
> - With and without relevance: just **+$19**, with a range from −$39 to +$80. The line crosses zero, so there's no real difference. That is our honest negative result.
> - The bolder strategies at the bottom earn a little more: **$119** more for v1 aggressive and $291 for no safety check. That's the price of safety, and it buys about 3.6 times fewer mistakes.

*The p column*
> The p column is the chance of seeing a result this consistent by pure luck. Under 0.001 means less than one in a thousand. Because we tested seven comparisons at once, we made each test stricter, the **Holm correction**, the same way buying more lottery tickets makes a "lucky win" less surprising.

*Analogy*
> The price of safety is like an insurance premium: you pay a little every month, and in return you avoid the big disasters.

## Slide 7 · Verdicts

*On screen:* headline "Uncertainty pays. Relevance has not earned its place yet." Three cards, one per claim, each with a big number and "Confirmed" or "Not confirmed".

*What each card says*
> Back to our three claims.
> - **H1, confirmed:** our careful engine earns **$659** more than our first engine, with less than a one-in-a-thousand chance that's luck. So good forecasts plus a smart gate make more money.
> - **H2, confirmed:** **224** wrong moves against **796** for the aggressive version. And when it does act, **87** of every 100 moves point the right way, against 77. Caution prevents harm.
> - **H3, not confirmed:** relevance adds only **$19**, which could easily be luck.

*Why H3 failed*
> Relevance does help predict sales; it's the second most important clue. But by the time a term has enough clicks to act on, its own sales history already tells us the same thing, so relevance adds nothing new.

*Analogy*
> A reference letter is very useful when you hire someone new. After a year of watching their work, you don't need the letter anymore.

**[→]**

*On screen:* three panels, one per harder world: "Weak relevance link", "High noise", "Short history, 9 weeks". Each shows v1, v2_safe and v1 aggressive. Bars = profit; the small number on the right = wrong actions.

*How to read it*
> Finally, we made the worlds deliberately harder, to see if the result breaks. First, relevance becomes a weaker clue. Second, shoppers behave much more randomly. Third, we have only nine weeks of history instead of eighteen. The bars are profit, and the small numbers are mistakes.

*Example*
> In the weak-relevance world, v1 makes **$1,531**, v2_safe **$2,141**, and the aggressive version **$2,254**, but with **663** mistakes against v2_safe's **193**. v1 makes the fewest mistakes, 78, only because it barely acts at all, and it leaves about $600 on the table.

*What it means*
> In every harder world, v2_safe still beats v1, by **$567 to $644**, and the aggressive version still makes about three times as many mistakes. The conclusion holds even when conditions get worse.

*What's next, and why*
> - **Cold-start terms:** brand-new searches with zero clicks, where there's no history at all. That's where relevance should finally pay off.
> - **v2_safe as the default** engine.
> - **Real seller reports**, to check the simulated gains in a real account.

*Close*
> In one sentence: on 20 brand-new worlds, our careful engine earned **81%** of the best possible profit, with about **a quarter** of the mistakes of the aggressive alternative, and without ever breaking a rule. Thank you.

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
