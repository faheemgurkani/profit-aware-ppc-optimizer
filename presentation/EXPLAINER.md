# Profit-aware PPC optimizer: the whole deck, explained simply

This file walks through every slide, chart and number in `presentation/index.html`, in the order you present them. Each idea gets a plain explanation, an everyday analogy and, where useful, a worked example. Every number here comes from the project's result tables (`reports/tables/`) and `ENGINE_V2_CHANGES.md`.

> **Keep in mind throughout:** all policy results come from a **simulator**. They are scenario estimates, not proven real-world gains.

---

## 0. The story in one paragraph

Amazon sellers pay for every click on their ads. They decide which search terms to bid more or less on, usually by looking at one ratio (ACOS) after only a handful of clicks. That is like judging a new employee after their first two hours.

We built a system that does four things:
1. **Estimates** each search term's true chance of turning a click into a sale (its conversion rate).
2. **Measures** how unsure that estimate is, as a range.
3. **Turns** the estimate into money: the expected profit per click.
4. **Acts** (raise, lower, block, promote) only when the evidence is strong enough, and otherwise waits.

We tested it in a simulator where we know the hidden truth. Our final engine, **v2_safe**, earns **$659 more** than our first engine in every one of 20 test runs. It makes **3.6× fewer wrong moves** than the aggressive alternative.

---

## 1. Vocabulary you need (two minutes)

| Term | Meaning | Example |
|---|---|---|
| **PPC** | Pay-per-click advertising. You pay each time someone clicks your ad. | Amazon Sponsored Products |
| **Search term** | The exact words a shopper typed before clicking your ad | "wireless earbuds for running" |
| **Search-term report** | Amazon's weekly table per search term: clicks, orders, spend, sales | See slide 3, "Search-term reports" |
| **Bid** | The most you'll pay for one click | $0.90 |
| **CPC** | Cost per click: what you actually paid. In this simulator it is 70–95% of the bid. | $0.80 |
| **CVR** | Conversion rate = orders ÷ clicks | 5 orders from 50 clicks = 10% |
| **ACOS** | Ad cost of sales = ad spend ÷ ad sales | $30 spent, $100 sold → 30% |
| **Contribution (margin)** | What one sale leaves you after product cost and Amazon fees, **before** ad cost | $25 price − $10 cost − $3.75 referral fee − $3.25 FBA fee = **$8** |
| **EV per click** | Expected value per click = CVR × contribution − CPC | 0.10 × $8 − $0.80 = **$0** (break-even) |
| **Break-even CVR** | The CVR where EV is exactly 0 = CPC ÷ contribution | $0.80 ÷ $8 = **10%** |
| **NEGATE** | Block a search term so your ad never shows for it again | Stop paying for "earbud case" |
| **HARVEST** | Copy a proven search term from an automatic campaign into an exact-match keyword you control | Promote a winner |
| **Auto / exact match** | Auto: Amazon picks the searches. Exact: you name the exact search. | |

**Why ACOS alone misleads:** ACOS ignores your margin.
- A 30% ACOS is great for a product that keeps 50% of its price as contribution.
- The same 30% ACOS loses money for a product that keeps only 20%.
- The ratio is the same, but the outcome is opposite. That is why our engine uses **contribution**, not ACOS.

---

## 2. Slide 1: the problem, and the live chart

**Problem statement:** "Sellers judge Amazon search terms by ACOS alone and change bids after a handful of clicks." That is two mistakes:
1. **The wrong yardstick.** ACOS has no margin in it.
2. **Too little evidence.** After 3 clicks and 1 order, the raw CVR is 33%. After 3 clicks and 0 orders, it is 0%. Both are mostly luck.

**Analogy:** a coin that lands heads twice in a row isn't proven to be rigged. You need more flips before you believe it.

**Tagline:** "Forecast conversion. Measure the uncertainty. Act only on evidence." These are the three jobs of the system.

### The live chart (an illustration, not real data)
It replays one imaginary search term receiving clicks one by one: 160 clicks, one every 55 ms. It restarts with fresh randomness after each run.

| What you see | What it is |
|---|---|
| **Dotted line**, raw orders ÷ clicks | Jumps wildly at first. Two lucky orders early on can show 40%. |
| **Solid line**, model estimate | Starts from a sensible prior guess of 10% and moves slowly as evidence arrives. This is Bayesian updating. |
| **Shaded band**, 80% interval | "We're 80% sure the true rate is inside here." It is wide at first and narrows as clicks accumulate. |
| **Dashed line**, break-even (10%) | Above it, each click earns money. Below it, each click loses money. |
| **WAIT / RAISE / LOWER chip** | WAIT while the band still crosses break-even. RAISE once the whole band is above it. LOWER once the whole band is below it. |

**How the estimate is computed:**
- The chart uses a **Beta–Binomial model**.
- The starting belief is Beta(1.5, 13.5), whose mean is 1.5 ÷ 15 = 10%.
- After *n* clicks and *k* orders, the belief becomes Beta(1.5 + k, 13.5 + n − k).
- The term's true rate is randomly 20–25%, so the engine eventually becomes confident enough to RAISE.

**What it teaches:** the right moment to act is not "after N clicks". It is **when the uncertainty band clears the break-even line**. That idea is the heart of our final engine, v2.

---

## 3. Slide 2: research questions → hypotheses → protocol

### The three research questions (fixed by the course brief)
1. **RQ1 (forecasting):** can ML forecast conversion better than simple historical averages?
2. **RQ2 (relevance and margin):** does knowing how relevant a search term is to the product, plus the product's margin, give better actions?
3. **RQ3 (uncertainty):** can uncertainty checks stop premature bid changes and blocks?

### The three hypotheses (testable claims, fixed before the final test)
| | Claim | Answers |
|---|---|---|
| **H1** | The interval-gated engine (v2_safe) earns more true profit than our first engine (v1) | RQ1 + RQ3: good forecasts plus a smart gate make money |
| **H2** | v2_safe makes far fewer wrong actions than the aggressive variant ("v1 aggressive"), with zero rule violations | RQ3: the gate prevents harm |
| **H3** | Relevance adds profit: v2_safe beats the same engine with relevance removed | RQ2 |

The curved lines on the slide show this mapping: RQ1 → H1, RQ3 → H1 and H2, RQ2 → H3.

### The protocol timeline: why our results are trustworthy
1. **Design:** we built and compared every engine variant on **development seeds 2000–2009** only. A seed is one simulated world.
2. **Freeze:** we picked v2_safe and wrote down H1–H3 **before** looking at any test data.
3. **Confirm:** one single run on **untouched seeds 3000–3019**: 20 new worlds.
4. **Stress:** three harder worlds (seeds 6000–6004) to check the result still holds.

**Analogy:** you study with practice papers (development), decide your answers (freeze), then sit a sealed exam you've never seen (confirm). If you tuned on the exam itself, your score would be inflated. This is how we avoid fooling ourselves.

---

## 4. Slide 3: the architecture, box by box

Read the diagram left to right. The arrows show data flowing; the moving dots are packets of data. Each box is explained below in the same order the slide steps through it.

### 1. ESCI benchmark
Amazon's public **Shopping Queries dataset**: real shopper searches paired with real products. People labelled each pair with one of four classes:
- **E (Exact):** the product is what the shopper asked for.
- **S (Substitute):** close enough to replace it.
- **C (Complement):** goes with it, like a case for a phone.
- **I (Irrelevant):** not related.

We use ESCI for two things: to build a realistic simulated catalogue, and to train and test the relevance scorer.

### 2. Simulator
We can't get real seller data with known answers, so we built a **ground-truth simulator**. It is a fake but realistic Amazon ad account:
- **60 products** from ESCI, each with up to 40 search terms. Prices are around $25, with realistic costs and Amazon fees.
- **One automatic and one exact-match ad group** per product.
- Every search term has a **hidden true CVR**, which depends on its ESCI class:

  | Class | Hidden true CVR, on average |
  |---|---|
  | Exact | 12% |
  | Substitute | 6% |
  | Complement | 2.4% |
  | Irrelevant | 0.6% |

  Each product has its own multiplier on top.
- **Realistic messiness:**
  - Traffic is very uneven, so most terms get only a few clicks.
  - Conversion drifts week to week.
  - Some terms change suddenly (structural breaks).
  - There is weekly seasonality.
  - In the history period, the "seller" makes random bid changes.
- **26 weeks.** Weeks 0–17 are history. Our policies act in weeks **18–21**, and we score them there.

**Why it matters:** because we *know* the hidden truth, we can measure **true profit** and spot every **wrong action**. Real data can never give you that. This is the "Ground truth for evaluation only" dashed line on the slide: the truth goes to the scorer, never to the models.

### 3. Search-term reports
What a seller actually sees: weekly clicks, orders, spend and ACOS per term. The slide's example rows are illustrative. Most rows are thin; in our test set, **85% of rows had only 1–4 clicks**.

### 4. Features
Numbers computed from **past weeks only** for each term. They are the inputs to the forecaster:
- Rolling clicks, orders, spend and CVR over 1, 2, 4 and 8 weeks.
- CTR (click-through rate), CPC and the term's age.
- The product's own CVR.
- The **empirical-Bayes prior** (explained in §5.1).
- The **relevance score**.
- Margin and match type.

**Leakage rule:** a feature for week *t* may only use data from weeks before *t*. Using the future to predict the future is cheating, and a test checks that we never do it.

### 5. Relevance NLP
A language model, **MiniLM**, scores how well each search term matches the product, from 0 (unrelated) to 1 (same meaning). Above the **0.7217 threshold**, a term counts as "relevant". Details are in §5.3.

### 6. Forecaster
Predicts **next week's CVR** for every term (p̂), with an **80% interval**. The selected model is **logistic regression** on the features above.

The numbers on the slide are **holdout log loss**, where lower is better:

| Model | Log loss |
|---|---|
| Global rate | 0.351 |
| Rolling mean | 0.620 |
| Empirical Bayes | 0.325 |
| **Logistic (selected)** | **0.319** |
| LightGBM | 0.320 |

### 7. Decision engine
Turns the forecast into one action per term, inside hard safety limits:
- The bid always stays between **$0.20 and $4.00**.
- It moves up at most **+20%** and down at most **−30%** per week.
- Changes under **5%** are skipped. This is the dead-band, which avoids pointless fiddling.

| Action | When |
|---|---|
| **RAISE** | Even the pessimistic EV is above 0 |
| **LOWER** | Even the optimistic EV is below 0, or the best estimate is below 0 and the ideal bid is lower |
| **NEGATE** | Confidently losing money for a sustained time (block the term) |
| **HARVEST** | A proven, relevant converter (≥ 3 orders) in an automatic campaign: promote it to exact match |
| **WAIT** (`COLLECT_MORE_DATA`) | The interval still spans 0, so the evidence is not strong enough |

**The "ideal" (target) bid:** p̂ × contribution × (1 − 0.30). In other words, spend at most 70% of the expected contribution on ads and keep 30% as profit.

### 8. Policy evaluation
Every policy (our engines, the baselines and the oracle) is replayed on **the same simulated worlds with the same random draws**. True profit and mistakes are then measured against the hidden truth. Details are in §6.

### 9. Dashboard
A Streamlit web app. It shows each recommendation with its **reason code**, its EV range and the guardrails, and can export the recommendations. The reasons are what make the system explainable. Example codes:
- `CONFIDENT_UNPROFITABLE`
- `LOW_EVIDENCE`
- `PROVEN_WINNER`

---

## 5. Slide 4: the machine-learning core, the four ideas

### 5.1 "Shrink thin data": empirical Bayes and the forecasting models

**The problem:** a term with 2 clicks and 1 order has a raw CVR of 50%. That is almost certainly luck.

**Analogy:** a new restaurant with one 5-star review isn't better than a restaurant with 2,000 reviews averaging 4.6 stars. You mentally **pull the lone review toward the typical restaurant** until more reviews come in.

**Empirical Bayes (EB)** does exactly that:
1. For each product, it learns a **prior** (the typical CVR of that product's terms) from the training data.
2. It blends the prior with the term's own counts: estimate = (α + orders) ÷ (α + β + clicks).
   - With few clicks, the prior dominates.
   - With many clicks, the term's own data dominates.
3. "Empirical" means the prior is learned from the data itself, not invented by hand.

**The chart (illustration):**
- Dots start at their raw CVR.
- The animation pulls each dot toward the dashed **product prior** line.
- Small dots (few clicks) move far. Large dots (many clicks) barely move.
- Hollow circles mark where each dot started.

**The five forecasting models we compared**, simplest first:

| ID | Model | What it does | Analogy |
|---|---|---|---|
| M0 | Global mean | One average CVR for everything | "Every restaurant is 4 stars" |
| M1 | Rolling mean | Orders ÷ clicks over the last 4 weeks | Believe the last few reviews blindly |
| M2 | Empirical Bayes | Shrinks each term toward its product's prior | Blend a restaurant's reviews with the city average |
| M3 | **Logistic regression** (selected) | A weighted formula of all the features, squashed to a probability between 0 and 1. It uses L2 regularisation (to stop it over-fitting) and weights each row by its clicks. | A careful judge who weighs many clues |
| M4 | LightGBM | Hundreds of small decision trees, each correcting the previous ones' errors (gradient boosting) | A committee of specialists |

#### The metric: log loss (lower is better)
It punishes **confident wrong predictions** very hard. For example:
- You predict 0% and an order happens. That is a huge penalty.
- You predict 10% and an order happens. That is a moderate penalty.

That is exactly the failure of the rolling mean on thin data: after 2 clicks and 0 orders, it says "0%" with full confidence.

**Bars on the slide, real holdout results:**

| | Rolling mean | Empirical Bayes | Logistic |
|---|---|---|---|
| Terms with 1–4 clicks | 0.825 | 0.312 | **0.305** |
| All terms | 0.620 | 0.325 | **0.319** |

The rolling mean is **2.7× worse** on thin terms. Shrinkage fixes most of that, and logistic regression adds a little more.

**How we chose M3, our selection rule:**
- We move to a more complex model only if it beats the simpler one by a **statistically significant** margin, using a paired bootstrap confidence interval that must exclude 0.
- It must also not get worse on sparse terms.

| Step | Result |
|---|---|
| M0 → M1 | **Rejected**: the rolling mean was worse than even the global mean |
| M0 → M2 | Accepted |
| M2 → M3 | Accepted (+0.004, CI excludes 0) |
| M3 → M4 | **Rejected** (+0.0009, CI [−0.0014, 0.0031] includes 0) |

That is why the slide says "LightGBM added nothing significant". **The simplest model that meaningfully helps wins.** It is easier to explain, faster, and less likely to over-fit.

**Validation design:**
- **Expanding-window cross-validation:** train on early weeks, validate on the next ones, and repeat 3 times.
- Then one final **holdout** of the last 4 weeks, touched only once.
- Time order is always respected. You can't train on the future.

### 5.2 "Honest intervals": calibrated 80% ranges

**Why we need a range, not just a number:** "CVR = 12%" means something very different with 3 clicks than with 300. The engine needs to know **how sure** it is.

**How the interval is built:**
- The **centre** is the logistic model's prediction.
- The **width** comes from the Beta posterior, the same EB maths as §5.1, which widens automatically when clicks are few.
- We also checked a second method, **split-conformal** intervals. These are distribution-free bands sized from past errors, with a separate band per click bucket. We used them only as a diagnostic, not for decisions.

**"Calibrated" means honest:**
- If we say "80% sure", the truth should land inside the range about 80% of the time.
- Overconfident would be 50%. Uselessly cautious would be 99%.

**The 82.6% on the slide:** on the holdout, the simulator's *hidden true CVR* fell inside our 80% interval **82.6%** of the time. That is very close to the 80% target, with a slight lean towards caution.

**Bar chart: coverage by how much history a term has:**

| Clicks of history | Coverage | Interval width (the white lines below the bars) |
|---|---|---|
| Under 5 | 81.9% | 0.162 (wide) |
| 5–19 | 84.3% | 0.132 |
| 20–49 | 85.6% | 0.097 |
| 50+ | **71.5% (under)** | 0.068 (narrow) |

- Widths shrink as evidence grows, as they should.
- **Honest limitation:** for 50+ click terms, the interval becomes so narrow that the true rate, which **drifts week to week**, sometimes slips outside. The model is a bit overconfident there.

**"Top features, mean |SHAP|":**
- **SHAP** says how much each input pushed a prediction up or down. Averaged over all terms, it ranks feature importance.
- **Analogy:** splitting a restaurant bill fairly by what each person actually ordered.
- SHAP is computed on **LightGBM**, because tree models have exact, fast SHAP. LightGBM uses the same features as the selected model.

| Feature | Mean \|SHAP\| | What it is |
|---|---|---|
| Term CVR, all weeks | 0.297 | The term's own full history |
| **Relevance score** | **0.169** | MiniLM's score |
| EB posterior mean | 0.067 | The shrunk estimate |
| Product CVR, 8 weeks | 0.046 | How the product converts in general |

**Takeaway:** a term's own track record matters most, and **relevance is the second strongest clue**. This matters later, in §8 H3.

### 5.3 "Semantic relevance": MiniLM sentence embeddings

**The problem:** is "running earbuds sweatproof" relevant to the product "Wireless Sport Earphones, IPX7"? They share almost no words, but they mean the same thing.

**Embeddings:**
- MiniLM (`all-MiniLM-L6-v2`) turns any text into a list of 384 numbers, a point in "meaning space".
- Texts that mean similar things land close together.
- Relevance = **cosine similarity** between the search term's point and the product's point (its title, bullet points and brand).
- **Analogy:** a map where cities are placed by culture, not geography. Nearby means similar.

**The chart (illustration):**
- The query sits in the centre.
- Exact matches (E) cluster closest, then Substitutes (S), Complements (C), and Irrelevant (I) furthest out.
- The dashed ring is the **0.72 similarity threshold**: inside means "relevant".

**The four scorers we compared on the ESCI test set:**

| Scorer | How it works | Macro-F1 | PR-AUC |
|---|---|---|---|
| TF-IDF | Counts shared words, weighting rare words more | 0.583 | 0.836 |
| BM25 | A smarter word-overlap score, the classic search-engine formula | 0.578 | 0.850 |
| **MiniLM (used)** | Meaning-based embeddings | **0.609** | **0.879** |
| Hybrid | A logistic regression combining all three scores | 0.611 | 0.880 |

We also tried a **cross-encoder** on a subsample. It reads query and product together, which is more accurate but far too slow for every pair.

**Reading the metrics:**
- **Macro-F1** averages the F1 score of the "relevant" class and the "irrelevant" class equally. F1 balances precision ("when I say relevant, am I right?") and recall ("do I find all the relevant ones?").
  - "Macro" matters because ESCI is about 80% relevant. A lazy model that says "relevant" to everything would look good on plain accuracy but terrible on macro-F1.
- **PR-AUC** measures how well the scores *rank* relevant above irrelevant, across all thresholds. 1.0 is perfect.
- **Note:** the slide's bar axes start at 0.5 and 0.8 so that the differences are visible.

**Why MiniLM and not Hybrid?** The hybrid needs all three scorers running for just +0.002, which is within noise. The simpler choice wins, the same rule as for the forecaster.

**The threshold 0.7217** was tuned on ESCI's **validation** split to maximise macro-F1, never on the simulator's test data.

**Honest note:** separating irrelevant from relevant is genuinely hard. The F1 for the *irrelevant* class alone is only about 0.39. Relevance is a useful clue, not an oracle.

### 5.4 "Gate on the interval": the decision rule, and v1 vs v2

**The formula:** EV per click = p̂ × margin − CPC.
- **Worked example:** p̂ = 12%, contribution $8, CPC $0.80 → 0.12 × 8 − 0.80 = **+$0.16 per click**.

We compute EV at both ends of the interval:
- **EV_lo**, using the pessimistic CVR.
- **EV_hi**, using the optimistic CVR.

The engine judges on these, **not on the point estimate**.

**Analogy:** a doctor who doesn't operate just because the most likely diagnosis is X. They act when even the cautious reading of the tests points the same way.

**Chart (illustrative terms):**
- Each row is a term. The bar is its EV interval, and the square is its best guess.
- The vertical line is EV = 0. Left of it loses money, right of it earns.
- Bold rows have 15 or more clicks.

**v1 engine (our first design):**
- A hard rule: **wait on any term with fewer than 15 clicks**, whatever its interval says.
- Result: it waited on **87%** of terms. Diagnosis showed that 99% of those waits were caused by the click rule, and that the median waiting term had just 2 clicks.

**v2_safe (final design):**
- **The interval itself is the gate.** A term with few clicks may act **if its interval already excludes 0**.
- "Safe" adds one restriction: early action is only a **confident LOWER**, never an early RAISE.
  - A LOWER is reversible and saves money.
  - An early RAISE spends more on a guess.
- On the chart, you see the thin-data rows flip from WAIT to LOWER when the toggle switches to v2_safe.
- The 9-click term whose whole interval is positive still WAITs: no early RAISE.

**Result:** terms left waiting fall from **87% → 67%**.

**Why this works (from our diagnosis on development seeds):**
- Of the terms v1 made wait whose interval was *already* confidently negative, **97% were truly unprofitable**.
- v1 was making them wait for nothing, while paying for their clicks.

**Relevance in v2:**
- A low-relevance term can be **NEGATED** after 15 clicks instead of 25, because that is where relevance carries information.
- In v1, relevance was only a veto on terms with 25 or more clicks. There it carried *no* information (AUC 0.49, a coin flip), and it was actually hurting profit (−$215).

---

## 6. The evaluation framework (how we know)

### 6.1 What gets compared (the 10 "policies")

| Name on slides | What it is | Why it's there |
|---|---|---|
| **v2_safe (proposed)** | Interval gate; only early LOWER | Our answer |
| v2 | Interval gate; early LOWER **and** early RAISE | A bolder sibling |
| v2_safe − relevance | v2_safe with relevance removed everywhere, from both the forecaster and the rules | The control for H3 |
| v1 engine | First design: hard 15-click wait | The control for H1 |
| v1 aggressive | v1, but bid decreases are allowed on any evidence. This was added after the fact, so it is exploratory. | The control for H2: high profit, many mistakes |
| No uncertainty gates | Acts on the point estimate alone, never waits | Shows what the gate costs and saves |
| ACOS-only rule | ACOS > 30% → −10% bid; ACOS < 30% with sales → +10% | What sellers commonly do |
| Fixed click rule | Block after 10 clicks with 0 orders; raise if ACOS < 20%; lower if ACOS > 40% | Another common rule of thumb |
| No-op | Change nothing | The floor |
| Oracle (ceiling) | Our rules, but fed the **hidden true CVR**, with no gate needed | Roughly the best achievable |

**Why the oracle still makes "wrong actions" (473):**
- It uses an *estimated* CPC, while the truth is scored at the real cost.
- The true rate drifts after the decision.
- So it is a ceiling for **profit**, not a perfect judge of every single move.

### 6.2 The metrics

| Metric | Meaning |
|---|---|
| **True profit** | Over weeks 18–21, summed over all 60 products: (true CVR × clicks × contribution) − ad spend. It uses the hidden true CVR, so luck doesn't count. |
| **Wrong actions** | NEGATE on a truly profitable term + RAISE on a truly unprofitable term + LOWER on a truly profitable term + HARVEST of a truly unprofitable term |
| **Direction accuracy** | Of all moves (raise, harvest, lower, negate), the share that pointed the right way |
| **Abstention rate** | The share of term-decisions that said WAIT |
| **Constraint violations** | Bids outside $0.20–$4.00 or steps beyond +20% / −30%. This must be 0, and a unit test enforces it. |

**Why we added "wrong actions":** v1's original "unsafe" count ignored **lowering bids on profitable terms**. That made "v1 aggressive" look safe when it was quietly starving about 790 good terms per run.

### 6.3 The statistics, simply

- **20 replications:** 20 independent simulated worlds (seeds 3000–3019), each run for 4 weeks.
- **Common random numbers (paired design):** every policy faces the *same* 20 worlds with the same shopper behaviour, so differences come from the policy alone.
  - **Analogy:** testing two tyre brands on the same car, same track and same weather.
- **Paired difference:** for each world, v2_safe's profit minus the other policy's profit. That gives 20 numbers.
- **Bootstrap 95% CI:** resample those 20 differences thousands of times to get a range for the true average difference.
  - If the range excludes 0, the difference is real.
- **Wilcoxon signed-rank test:** asks whether the 20 differences are consistently on one side of 0. It uses ranks, so one extreme world can't dominate.
- **Holm correction:** we run 7 comparisons, and more tests mean more chances of a fluke, so Holm tightens the p-values. "p (Holm)" on the slide is the corrected value.
- **"Wins":** in how many of the 20 worlds v2_safe earned more.

---

## 7. Slide 5: the results, chart by chart

### Step 1: "Every replication, every policy" (strip plot)
- **Each dot** is one simulated world's total true profit for that policy, so each row has 20 dots.
- The **vertical tick** is the policy's average, and the dollar label is that average.
- v2_safe's dots are bright white. The oracle's are hollow.

| Policy | Mean true profit |
|---|---|
| Oracle | $2,389 |
| No uncertainty gates | $2,224 |
| v1 aggressive | $2,052 |
| v2 | $2,027 |
| **v2_safe** | **$1,933** |
| v2_safe − relevance | $1,914 |
| v1 engine | $1,274 |
| ACOS-only rule | $636 |
| Fixed click rule | $634 |
| No-op | −$387 |

**What it says:**
1. Both common seller rules earn only about a third of what our engines earn.
2. Doing nothing *loses* money. The starting bids pay for many irrelevant, unprofitable clicks.
3. The tight spread of v2_safe's dots means its results are consistent from world to world.

### Step 2: "More profit, far fewer wrong actions" (scatter)
- The **same dots** fly to new positions:
  - **x** = wrong actions in that world.
  - **y** = true profit.
- **Up and to the left is best:** more money, fewer mistakes.

**What it says:**
- v2_safe sits in the **top-left**: high profit with about 224 wrong actions.
- "No uncertainty gates" and "v1 aggressive" earn a bit more, but sit far to the right (about 987 and 796 wrong actions).
- The ACOS-only rule is bottom-right, the worst of both: low profit and about 1,429 wrong actions.
- v1 engine sits far left (few mistakes, about 81) but much lower: it waits too often to earn.

**This is the core trade-off.** v2_safe gives up a little profit to avoid a large number of bad moves.

**Why fewer wrong moves matter even if the simulated profit is slightly lower:**
- In real accounts, a wrong NEGATE removes a good term **permanently**. You never collect data on it again.
- Wrong LOWERs starve your best sellers.
- Every bad move also costs the seller's trust in the tool.

### Step 3: "Paired tests: what is significant" (forest plot)
- Each row is "v2_safe minus that policy", in dollars per 4-week run.
- The **square** is the average difference, and the **bar** is its 95% confidence interval.
- Filled squares mean the CI is entirely above 0, so v2_safe is significantly better.
- A bar crossing the **$0 line** means "no real difference".

| v2_safe minus … | Difference | 95% CI | Wins | p (Holm) | Reading |
|---|---|---|---|---|---|
| v1 engine | **+$659** | [601, 719] | 20/20 | < 0.001 | Clearly better: **H1 ✔** |
| ACOS-only rule | +$1,296 | [1228, 1366] | 20/20 | < 0.001 | Crushes the seller rule |
| Fixed click rule | +$1,299 | [1233, 1373] | 20/20 | < 0.001 | Crushes the seller rule |
| v2_safe − relevance | +$19 | [−39, 80] | 10/20 | 0.60 | **No real difference: H3 ✘** |
| v2 | −$94 | [−165, −28] | 8/20 | 0.066 | v2 earns slightly more, but not significantly after correction, and v2 makes 7× more "unsafe" moves (34.2 vs 4.9) |
| v1 aggressive | −$119 | [−166, −69] | 2/20 | 0.001 | It earns about 6% more, but with 3.6× the wrong actions |
| No uncertainty gates | −$291 | [−350, −230] | 0/20 | < 0.001 | It earns about 15% more, but with 4.4× the wrong actions |

### The KPI row
| KPI | Meaning |
|---|---|
| **+$659**, wins 20 of 20 | v2_safe vs v1, in every single world |
| **87% → 67%** terms left waiting | The gate now lets confident thin-data decisions through |
| **81%** of oracle profit (v1: 53%) | $1,933 ÷ $2,389, against $1,274 ÷ $2,389 |
| **3.6× fewer** wrong actions vs v1 aggressive | 796 ÷ 224 |
| **0** constraint violations | Every bid stayed inside the safety limits |

Also: v2_safe's **direction accuracy** was 0.870, against 0.773 for v1 aggressive.

---

## 8. Slide 6: verdicts, stress tests, next steps

### The three verdicts
- **H1 confirmed: +$659** over v1, 95% CI [601, 719], p < 0.001. The interval gate turns forecasts into profit.
- **H2 confirmed: 224 vs 796** wrong actions. Direction accuracy is 0.870 vs 0.773, with zero violations.
- **H3 not confirmed: +$19** from relevance, p = 0.60. Why, when relevance was the #2 SHAP feature?
  - Relevance *does* help predict conversion. But by the time the engine acts (around 15 clicks), the term's **own history already tells the same story**, so the extra information is redundant.
  - **Analogy:** a reference letter matters for a new hire, but after a year of watching their work, you no longer need it.
  - We still fixed v1's problem: relevance used to *cost* $215, and now it is neutral.
  - We expect relevance to matter most for **zero-click (cold-start) terms**, which this evaluation doesn't cover.

**Slide headline:** "Uncertainty pays. Relevance has not earned its place yet." That is H1 and H2 yes, H3 no, stated honestly.

### Stress tests (seeds 6000–6004, 5 worlds each)
Each panel shows true profit, as bars and $, and wrong actions, as the small number on the right.

| Scenario | What we changed | v1 engine | **v2_safe** | v1 aggressive |
|---|---|---|---|---|
| Weak relevance link | Relevance tells you less about conversion | $1,531 / 78 | **$2,141 / 193** | $2,254 / 663 |
| High noise | Much noisier shopper behaviour | $1,342 / 93 | **$1,986 / 238** | $2,045 / 760 |
| Short history, 9 weeks | Far less past data to learn from | $1,239 / 102 | **$1,806 / 211** | $1,955 / 766 |

**What it says:** the pattern holds in every scenario.
- v2_safe beats v1 by **$567–$644**, in every world.
- v1 aggressive earns a little more but makes about **3× the wrong actions**.

**Caveat:** with only 5 worlds per scenario, the smallest possible Wilcoxon p-value is 0.0625. So these results are **consistent**, not formally significant.

### Next steps
1. **Cold-start terms** with zero clicks, where relevance should finally pay off.
2. **Make v2_safe the default.** Today the dashboard and the final report still use v1.
3. **Validate on real seller reports.** Everything so far is simulated.

---

## 9. Honest limitations (say these before someone asks)

1. **Simulated data.** True profit needs the hidden truth, which only a simulator has. Real-world gains are unproven.
2. **The simulator shapes the answer.** For example, we built conversion to depend on the ESCI class, so relevance-like signals matter by construction.
3. **Coverage dips for data-rich terms** (71.5% for 50+ clicks), because the true rate drifts.
4. **v1 aggressive and v2 were explored after seeing v1's results.** That is why we froze v2_safe on development seeds and confirmed it on untouched ones.
5. **Relevance labels in-domain** came from an automated pass, as disclosed in the report, not from human annotators.
6. **The stress tests have small samples** (5 worlds each).
7. **Reproducibility across machines:** re-running gives the same conclusions, but the dollar amounts move by a few percent (see §14).

---

## 10. Likely questions, with short answers

- **Why not just use the most accurate model (LightGBM)?** It wasn't significantly more accurate (+0.0009, CI includes 0). The simpler logistic model is equally good, faster and easier to explain.
- **Why is the rolling mean so bad?** On thin data it predicts extreme 0% and 100% rates with full confidence, and log loss punishes that heavily.
- **Why 80% intervals and not 95%?** 95% would be so wide that the engine would almost never act. 80% balances caution and action, and the gate already demands that the *whole* interval clears 0.
- **Why does "no uncertainty gates" earn more (about 15%)?** In this simulator, aggressive action pays on average. But it makes 4.4× the wrong moves, and those are costlier in reality than the simulator can capture. One example is permanently blocked good terms.
- **Why only LOWER early, not RAISE?** A LOWER is reversible and cuts cost. An early RAISE spends more money on a guess. Asymmetric risk calls for asymmetric rules.
- **What does "paired" buy you?** It removes world-to-world luck. Both policies face identical shoppers, so the difference is purely the policy.
- **Is +$659 per what?** Per 4-week run of the whole simulated account (60 products), averaged over 20 worlds.

---

## 11. Number cheat sheet

| Fact | Value |
|---|---|
| Products / weeks / evaluation window | 60 / 26 / weeks 18–21 |
| Confirmation worlds | 20 (seeds 3000–3019) |
| Selected forecaster | Logistic regression (M3) |
| Holdout log loss, all terms: rolling / EB / logistic / LightGBM / global | 0.620 / 0.325 / 0.319 / 0.320 / 0.351 |
| Holdout log loss, 1–4 clicks: rolling / EB / logistic | 0.825 / 0.312 / 0.305 |
| Interval coverage (target 80%) | 82.6% |
| Relevance scorer | MiniLM: macro-F1 0.609, PR-AUC 0.879, threshold 0.7217 |
| v2_safe vs v1 | +$659 [601, 719], 20/20 wins |
| Waiting rate | 87% → 67% |
| Share of oracle profit | 81% (v1: 53%) |
| Wrong actions: v2_safe vs v1 aggressive | 224 vs 796 (3.6×) |
| Relevance effect (H3) | +$19, p = 0.60, not significant |
| Constraint violations | 0 |

---

