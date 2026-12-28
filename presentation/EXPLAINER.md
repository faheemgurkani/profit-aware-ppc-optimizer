# Profit-aware PPC optimizer: the whole deck, explained simply

This file walks through every slide, chart and number in `presentation/index.html`, in the order you present them. Each idea gets a plain explanation, an everyday analogy and, where useful, a worked example. Every number here comes from the project's result tables (`reports/tables/`) and `ENGINE_V2_CHANGES.md`.

> A timed 7-minute speaking script is in `presentation/SCRIPT.md`.
>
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

## 4.5 Slide 4: how the data is loaded, prepared, split and used

An animated slide in seven steps (the same animation is the Data tab of the console, `frontend/static/dataflow.js`). Each step is one key press.

1. **Load.** ESCI (real, Apache-2.0): 601,354 search–product pairs over 29,844 searches, labels E/S/C/I. Simulator (synthetic): `search_term_report.parquet`, 27,069 rows × 16 columns, 182 days, 1,058 terms, 60 products. `ground_truth.parquet` holds the true conversion rates and only the evaluation reads it.
2. **Clean and validate.** Amazon headers mapped case-insensitively to canonical names; `$` and `%` strings parsed; terms lower-cased; IDs hashed. CTR, CPC, ACOS, ROAS and CVR are dropped and later recomputed from sums, because an average of daily ratios is not the weekly ratio. Checks: types (pandera), counts ≥ 0, clicks ≤ impressions (flagged, not deleted), duplicates summed.
3. **Weekly roll-up and features.** Days become 26 weeks (W-SUN), the last week marked provisional. Every row looks back over 1, 2, 4 and 8 weeks *before* its target week, never at it or after it. Result: 52 features, a model table of 33,621 × 67. Target: orders ÷ clicks in the target week.
4. **Transform and regularise.** log1p on counts and money (long right tails); logit on rates (clipped to [0.0001, 0.9999]); median imputation plus an "ACOS missing" indicator; standardisation so one penalty fits all weights; empirical-Bayes Beta prior per product that pulls thin terms toward their product's rate. Regularisation: L2 on the logistic weights (C = 1), the Bayes prior, and for LightGBM early stopping (51 rounds) and at least 50 rows per leaf.
5. **Split without leakage.** Forecaster by time, never shuffled: fold 1 trains on weeks 1–15 and validates on 16–17 (7,320 / 1,027 rows), fold 2 on 1–17 / 18–19 (8,347 / 1,092), fold 3 on 1–19 / 20–21 (9,439 / 1,046); final test weeks 22–25 (2,178 rows) opened once. Relevance: a 5,000-query ESCI subset split by query 70/15/15 (3,500 / 750 / 750 searches; 70,759 / 14,685 / 15,258 pairs); calibration and threshold fitted on validation only. Rule sets: development seeds 2000–2009, confirmation 3000–3019 (held out, run once), stress tests 6000+.
6. **Train and select.** M0–M4 compared on validation log loss with a paired bootstrap; a more complex model is accepted only if its gain is significant. M2 beats M0, M3 beats M2 (0.0040 lower, 95% CI [0.0015, 0.0066]); M4's 0.0009 is not significant, so M3 is chosen. Final-test log loss: M0 0.3506, M1 0.6197, M2 0.3248, M3 0.3193, M4 0.3202. M3 is log/logit → median imputation → standardise → L2 logistic regression with click weights → p̂ with an 80% interval (82.6% coverage). Relevance: MiniLM → cosine → Platt calibration → threshold 0.7217 → test macro-F1 0.609.
7. **Decide and evaluate.** The models score every term (1,523 in about 0.1 s); the rule sets decide; the simulator replays 4 weeks in 20 worlds with the same random draws for every policy; only here is the hidden truth used, giving +$659 per world for v2_safe over v1, 20 of 20.

## 5. Slide 5: the machine-learning core, the four ideas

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

## 7. Slide 6: the results, chart by chart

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

## 8. Slide 7: verdicts, stress tests, next steps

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

## 12. Every line on every slide, decoded

This section goes through the deck **line by line**. It covers every heading, label, axis, number and footer, including the text that only appears when you step through a slide. Each entry says *what it means* and *what it tells the audience about our results*. If a word is on screen, it is explained here.

### First, five statistical words that appear on the slides

| Word | Plain meaning | How to say it out loud |
|---|---|---|
| **Mean** | The average over the 20 simulated worlds | "On average across 20 worlds…" |
| **95% CI [a, b]** | A confidence interval: the range where the true average difference most plausibly lies. If it doesn't include 0, the difference is real, not luck. | "We're 95% confident the gain is between $601 and $719." |
| **p-value** | If there were truly *no* difference, how often would we see a result this consistent by chance? Smaller means more convincing. Below 0.05 is the usual bar. | "p < 0.001: less than a 1-in-1,000 chance this is luck." |
| **Holm-adjusted p** | The p-value made stricter because we ran 7 comparisons at once, which prevents "test enough things and something looks significant" | "Even after correcting for multiple tests…" |
| **n.s.** | Not significant: the evidence is too weak to claim a difference | "No measurable difference." |

### Slide 1: title and problem

| On screen | Meaning | What it tells the audience |
|---|---|---|
| SE-807 Machine Learning · MS-AIAS, NUST | The course and programme | Context |
| Profit-aware PPC optimizer | The project name. "Profit-aware" means decisions use **profit** (contribution minus cost), not ACOS. | The core difference from what sellers do |
| Forecast conversion. Measure the uncertainty. Act only on evidence. | The system's three jobs: forecaster, intervals, gate | The whole method in one line |
| Problem: sellers judge … by ACOS alone and change bids after a handful of clicks | Two failures: the wrong metric (no margin) and too little data (noise) | Why a new method is needed |
| Abdul Ahad 538491 · Muhammad Faheem 583671 · Dr. Neelma Naz, Instructor | The team, with registration numbers, and the instructor | – |
| Legend: Model estimate / 80% interval / Raw orders ÷ clicks / Illustration | The solid line is the Bayesian estimate, the band is the 80% range and the dotted line is the naive rate. "Illustration" means synthetic, not results. | Raw rates lie early on, and the model is steadier |
| Y-axis 0–40%, X-axis 0–160 | Conversion rate against the number of clicks so far | – |
| Break-even | The CVR where profit per click = 0 (here 10%) | The line a decision must clear |
| Clicks N · Orders K | The evidence accumulated so far | – |
| WAIT · collect data → RAISE bid · interval clears break-even | The engine's decision updating live | **The key idea:** act when the *range* clears break-even, not after a fixed click count |

### Slide 2: research questions

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Research questions: three questions, three testable claims | Each RQ becomes a claim that can be proven wrong | Scientific framing |
| RQ1 · Forecasting: Does ML forecast conversion better than averages? | Is our model more accurate than "orders ÷ clicks"? | Answered on slide 5: **yes** (log loss 0.319 vs 0.620) |
| RQ2 · Relevance and margin: does semantic relevance improve the actions? | Does knowing what the term *means* help decisions? | Answered by H3: **not measurably, yet** |
| RQ3 · Uncertainty: can uncertainty gates stop premature changes? | Can confidence ranges prevent rash moves? | Answered by H1 and H2: **yes** |
| H1: The interval-gated engine earns more true profit than v1 | "Interval-gated" means it acts only when the EV range clears 0. "True profit" is measured against the simulator's hidden truth. | Confirmed: +$659 |
| H2: Far fewer wrong actions than the aggressive variant, zero violations | Safety claim | Confirmed: 224 vs 796, with 0 violations |
| H3: Relevance adds profit over the same engine without it | The cleanest test of relevance: the same engine, with only relevance removed | Not confirmed: +$19, n.s. |
| The connecting lines | Which question each claim answers: RQ1 → H1, RQ3 → H1 and H2, RQ2 → H3 | – |
| Design · development seeds 2000–2009 | Practice worlds used while building | We tuned only here |
| Freeze · v2_safe and hypotheses fixed | Choices locked before the test | No cherry-picking |
| Confirm · untouched seeds 3000–3019 | 20 brand-new worlds, run once | The headline numbers come from here |
| Stress · three scenarios, seeds 6000–6004 | Harder worlds | Robustness |
| Footer: hypotheses fixed before the confirmation run | – | **Why the results are credible** |

### Slide 3: architecture (one step per box)

| On screen | Meaning | What it tells the audience |
|---|---|---|
| From raw search terms to a safe bid action | The pipeline's purpose | – |
| Solid arrows / moving dots | Data flowing between stages. The highlighted box's incoming arrows glow. | – |
| Dashed line: "Ground truth for evaluation only" | The simulator's hidden true CVR goes **only** to the evaluation box, never to the models | No cheating: models never see the answer |
| ESCI benchmark: E Exact, S Substitute, C Complement, I Irrelevant | Amazon's human-labelled query–product pairs (§4) | Real language, real labels |
| Simulator: a strip of 26 week bars. "Weeks 0–17 · history with seller drift", "18–21 · policies act" | 18 weeks of history in which the simulated seller randomly changes bids, then 4 weeks where each strategy controls the account and gets scored. The last few bars are unused. | The test window is the 4 weeks after the history |
| Search-term reports table (Term A/B/C; Illustrative rows) | What a seller sees. Note Term A: 2 clicks, 1 order, ACOS 8%. ACOS says "great", but 2 clicks prove nothing. | The "handful of clicks" problem in one row |
| Features: Mean \|SHAP\| bars (Term CVR all weeks 0.297, Relevance 0.169, EB posterior mean 0.067, Product CVR 8 weeks 0.046) | Which inputs drive the forecast most (§5.2). They come from LightGBM, on the logit (log-odds) scale, averaged over the holdout terms. | History matters most; relevance is the #2 clue |
| Relevance NLP: 0 · unrelated … 1 · same meaning, threshold 0.7217, "tuned on ESCI validation" | Above 0.7217 counts as relevant. The threshold was set on validation data, not the test or the simulator. | No tuning on test data |
| Forecaster: 0.351 / 0.620 / 0.325 / **0.319** / 0.320 | Holdout log loss of the global rate, rolling mean, EB, logistic (selected, underlined) and LightGBM | RQ1: ML beats the averages |
| Decision engine: RAISE / LOWER / NEGATE / HARVEST / WAIT with their conditions | The five actions (§4, box 7) | Every action has a rule and a reason |
| Policy evaluation: 20 × 4 · Paired · Wilcoxon · 95% CI | 20 worlds × 4 weeks; same worlds for every strategy (common random numbers); a signed-rank test with Holm correction; bootstrap confidence intervals | How we prove the claims (§6.3) |
| Dashboard: Reason · Interval · Limits · Export | Every recommendation shows its reason code, EV range and guardrails, and can be exported | Explainability: a seller can see *why* |
| Footer: "Select a stage or step with the arrow keys" | Presenter hint | – |

### Slide 5: machine-learning core

**Tab 1: Shrink thin data**

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Dots, "Raw orders ÷ clicks", Y-axis 0–60% | Each dot is a term at its raw CVR. Bigger dots mean more clicks. | Thin terms scatter to extremes |
| "Shrunk toward the prior: thin terms move most", hollow circles, trails | Hollow circles are the old positions; trails show how far each estimate moved | EB corrects noisy terms and leaves well-evidenced ones alone |
| Product prior (dashed) | The typical CVR for that product, learned from data | – |
| Clicks per term (log scale) · illustration | The x-axis is compressed so 1, 3, 10, 30, 100 and 300 are evenly spaced. The data is illustrative. | – |
| Log loss, terms with 1–4 clicks (holdout): Rolling 0.825 / EB 0.312 / Logistic 0.305 | On thin terms, the rolling mean is 2.7× worse | **RQ1 answer**, strongest where data is thinnest |
| Log loss, all terms: 0.620 / 0.325 / 0.319 | The same picture across all terms | – |
| Selected: logistic regression on EB features. LightGBM added nothing significant. | Logistic regression uses the EB estimate as an input. LightGBM's +0.0009 gain had a CI that included 0. | We chose the simplest model that significantly helps |

**Tab 2: Honest intervals**

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Bars 81.9% / 84.3% / 85.6% / 71.5% · under | The share of terms whose hidden true CVR fell inside the 80% range, by how many clicks of history the term had | Honest for most terms; overconfident for 50+ click terms |
| 80% target (dashed) | What a perfectly calibrated 80% interval would hit | Bars near the line are good |
| White lines under the bars; "Interval width (lines above) narrows as evidence grows" | The average interval width: 0.162 → 0.132 → 0.097 → 0.068 | More data gives a tighter range, as it should |
| **82.6%** of terms had their true conversion rate inside the interval, against an 80% target | Overall coverage | We can trust the ranges the gate relies on |
| Top features, mean \|SHAP\| | As on slide 3 | – |

**Tab 3: Semantic relevance**

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Rings, a Query in the centre, E/S/C/I dots | Meaning space: closer means more similar (illustration) | How embeddings separate relevant from irrelevant |
| Similarity 0.72 (dashed ring) | The decision threshold | Inside counts as relevant |
| ESCI test set, relevant vs irrelevant | The evaluation task: E+S = relevant, C+I = irrelevant | – |
| Macro-F1 (axis from 0.5): TF-IDF 0.583, BM25 0.578, **MiniLM · used 0.609**, Hybrid 0.611 | Balanced accuracy over both classes. The axis starts at 0.5 to make the gaps visible. | Meaning beats word overlap |
| PR-AUC (axis from 0.8): 0.836 / 0.850 / **0.879** / 0.880 | Ranking quality | Same conclusion |
| "· used" | MiniLM was chosen. The hybrid's +0.002 isn't worth running three scorers. | Simplicity rule again |

**Tab 4: Gate on the interval**

| On screen | Meaning | What it tells the audience |
|---|---|---|
| EV per click = p̂ × margin − CPC | p̂ ("p-hat") is the forecast CVR. Margin is the contribution per sale; CPC is the cost per click. | Profit, not ACOS |
| judged on its 80% interval, not its point estimate | Decisions use EV_lo and EV_hi | Caution built into the rule |
| Rows "3 clicks … 2 clicks" (bold = 15+ clicks), bars, squares | Each row is an illustrative term's EV range and best guess | – |
| ← Loses money · EV = 0 · Earns → | The zero line | A range entirely on one side means a confident decision |
| Toggle v1 engine → v2_safe; WAIT / LOWER / RAISE | v1 waits on all thin terms. v2_safe lowers the confidently losing ones. | The v2 change, visualised |
| 87% → 67% of terms left waiting | Real abstention rates from the confirmation run | v2 acts on far more terms |
| v1 waits on every term under 15 clicks … / v2 waits only while the interval spans zero. Early action is a confident LOWER only: reversible and cost-saving. | The two rules in words | Asymmetric caution |
| Footer: mechanism diagrams are illustrations; all metrics are from the holdout and ESCI test sets | Charts that *explain* are synthetic; every *number* is real | Honesty about what is shown |

### Slide 6: results

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Every replication, every policy | A strip plot: one dot per world per policy, with a tick at the average and the average as a label | The whole distribution, not just averages |
| True profit per replication → ($ axis, −$1,000 to $2,000+) | Total true profit over 4 weeks across 60 products | – |
| Row averages: Oracle $2,389 · No gates $2,224 · v1 aggressive $2,052 · v2 $2,027 · **v2_safe $1,933** · v2_safe − relevance $1,914 · v1 $1,274 · ACOS-only $636 · Fixed rule $634 · No-op −$387 | The full ranking (§7) | Our engines earn about 3× the seller rules; doing nothing loses money |
| More profit, far fewer wrong actions | A scatter: x = wrong actions, y = profit; up and left is better | v2_safe gives the best profit for its level of safety |
| Wrong actions per replication → / ↑ True profit | Axis labels | – |
| Paired tests: what is significant | The forest plot (§7, step 3) | Which differences are real |
| v2_safe minus … · Wins · p (Holm) | Column headers: the comparison, how many of the 20 worlds v2_safe won, and the corrected p-value | – |
| "+$659 [601, 719]" style labels | Average paired difference [95% CI] | – |
| "0.60 · n.s." | Relevance: not significant | H3 fails |
| ← v2_safe earns less · v2_safe earns more → | Direction of the $0 line | Bars left of 0 are policies that earn more than v2_safe (with more mistakes) |
| KPI +$659 · vs v1, wins 20 of 20 | The H1 headline | – |
| KPI 87% → 67% · terms left waiting | The gate change | – |
| KPI 81% · of oracle profit (v1: 53%) | $1,933 ÷ $2,389. v1 reached $1,274 ÷ $2,389. | We closed most of the gap to the ceiling |
| KPI 3.6× fewer · wrong actions vs v1 aggressive | 796 ÷ 224 | The H2 headline |
| KPI 0 · constraint violations | No bid ever broke a guardrail | Safe by construction |
| Footer: held-out confirmation, 20 replications × 4 weeks, seeds 3000–3019. Simulated scenario estimates. | Where the numbers come from and what they are | Not real-world gains |

### Slide 7: verdicts

| On screen | Meaning | What it tells the audience |
|---|---|---|
| Uncertainty pays. Relevance has not earned its place yet. | H1 and H2 hold; H3 doesn't | An honest bottom line |
| Confirmed · H1: +$659 over v1, 95% CI [601, 719], p < 0.001 | §8 | – |
| Confirmed · H2: 224 vs 796 wrong actions; direction accuracy 0.870 vs 0.773 | Direction accuracy is the share of moves that pointed the right way: 87% vs 77% | – |
| Not confirmed · H3: +$19 from relevance, p = 0.60; the forecaster already carries it | The term's history already encodes what relevance would add | – |
| Stress panels: Weak relevance link / High noise / Short history, 9 weeks; rows v1 engine, **v2_safe**, v1 aggressive; $ and a small number | True profit and wrong actions per scenario (§8) | The conclusion survives harder worlds |
| Stress test · true profit · wrong actions | The panel legend | – |
| Next: cold-start terms with zero clicks · Make v2_safe the default · Validate on real seller reports | Future work (§8) | – |
| Footer: stress tests, 5 replications per scenario | A small sample, so the results are consistent but not formally significant | – |

---

## 13. What the results mean, question by question

### RQ1: Can ML forecast conversion better than averages? **Yes.**
- **Evidence:** holdout log loss of 0.319 for logistic regression, against 0.620 for the rolling mean. On thin terms (1–4 clicks) it is 0.305 against 0.825.
- **Meaning:** a naive average is badly wrong exactly where sellers make most of their decisions. Shrinkage (EB) gives most of the improvement; logistic regression adds a small, significant gain. More complex models (LightGBM) add nothing measurable.
- **What to say:** "Most of the value is in handling thin data correctly, not in a bigger model."

### RQ2: Do relevance and margin give better recommendations? **Not measurably, in this simulator.**
- **Relevance (H3):** +$19, CI [−39, 80], p = 0.60. Removing relevance from the forecaster also leaves log loss unchanged (0.3193 with it, 0.3191 without).
- **But relevance is #2 in SHAP. Why no gain?** SHAP measures how much the model *uses* a feature, not how much it *adds* beyond the others.
  - When relevance is removed, the term's conversion history carries the same information, so accuracy stays the same.
  - **Analogy:** two witnesses who saw the same thing. The jury listens to both, but dropping one doesn't change the verdict.
- **Margin:** in the original v1 ablation, replacing the true contribution with an ACOS-style value changed profit by −$37, which is not significant (CI [−103, 29], p = 0.31).
  - The full profit framework still beats the ACOS-based seller rules by about $1,300.
  - That gap comes from the whole method (forecasts, intervals and the gate), not from margin alone.
- **What we did fix:** in v1, relevance *cost* $215, because it vetoed actions on data-rich terms where it carries no information. In v2 that harm is gone.
- **What to say:** "Relevance should matter for brand-new terms with no clicks, where there is no history to lean on. That is our next experiment."

### RQ3: Can uncertainty gates stop premature changes? **Yes, if the gate is the interval and not a click count.**
- **H1:** gating on the interval earns **+$659** over gating on clicks, winning in **20 of 20** worlds.
- **H2:** compared with acting on thin evidence (v1 aggressive), it makes **3.6× fewer wrong actions** for at most a ~6% profit difference.
  - Compared with no gate at all, it makes **4.4× fewer** wrong actions (224 vs 987) for ~13% less simulated profit.
- **What to say:** "Uncertainty is not a brake on profit. It is a filter that removes bad moves. The click-count gate was the expensive part, not the uncertainty."

### The single sentence to remember
> In 20 untouched simulated worlds, the interval-gated engine earned 81% of the best possible profit, with a quarter of the mistakes of the aggressive alternatives and no rule violations, and relevance did not change the outcome.

---

## 14. Things someone might bring up from the report or the code

- **"The report shows v1 earning $1,177, but the slides say $1,274."**
  - The report's v1 evaluation used a **different set of 20 worlds** (the original ablation run).
  - The slides use the engine-v2 confirmation seeds 3000–3019.
  - Within each run, every policy faced the same worlds, so comparisons are fair *within* a table, not across tables.
- **"Did you re-run it?"**
  - Yes. Re-running the confirmation on a second machine (20 worlds, seeds 3000–3019) reproduced the conclusions: v2_safe beat v1 by **+$681**, CI [612, 749], 20/20 wins. Relevance was still not significant (+$51, p = 0.43). The wrong-action ratio was again about 3.7× (219 vs 815).
  - The exact dollar figures shift by a few percent because some generated data files (not in git) differ between machines.
  - In that re-run, v1 aggressive's profit edge over v2_safe ($57) was **not** significant (p = 0.43), unlike the committed run (−$119, p = 0.001). So only claim that "v1 aggressive earns slightly more" carefully: "similar profit, far more mistakes".
- **"Isn't 'no uncertainty gates' simply the best?"** In simulated profit it is close to the top. But it makes about 1,000 wrong moves per run, including about 124 "unsafe" ones, such as raising bids on losers or blocking winners. Real sellers can't absorb that, and blocked winners never come back.

---

## 15. Where the data comes from

**Short answer.** The *text* is real and the *ad performance* is synthetic.
- **Real:** Amazon's public **Shopping Queries dataset (ESCI)**. It gives us real product titles, real shopper searches and human relevance labels. Licence: **Apache-2.0**. Source: github.com/amazon-science/esci-data (Reddy et al., 2022).
- **Synthetic:** the clicks, spend, orders and sales. Our simulator generates them for those real products and searches.

**Why the performance data is synthetic**
1. **No public data exists.** A real Search Term report lives only inside a seller's own Amazon Ads account, and Amazon keeps it for only about 65 days. No public dataset of these reports exists, and we had no authorised seller data.
2. **The course allows it.** The brief accepts synthetic data "to demonstrate the workflow".
3. **The simulator knows the truth.** It knows each term's true conversion rate, so we can score whether a decision was *actually* right. Real data can never tell you that.

### 15.1 What the data looks like

**ESCI (real), the US slice we use.** Each row is one (search, product) pair with a label:
- **E** Exact, **S** Substitute, **C** Complement or **I** Irrelevant.

| Item | Small version (relevance task) | Large version (simulator catalogue) |
|---|---|---|
| Pairs | 601,354 | 1,818,825 |
| Unique searches | 29,844 | 97,345 |
| Label mix | E 43.5%, S 35.1%, I 16.9%, C 4.5% | E 68.6%, S 20.3%, I 8.9%, C 2.2% |
| What we take | 5,000 searches, split 70/15/15 **by query** | 60 products, each with ≥ 12 judged searches |

**Synthetic Search Term report**
- Files: `data/synthetic/search_term_report.parquet`, plus an Amazon-style `.csv` copy.
- Size: **27,069 rows × 16 columns**.
- Coverage: 182 days (26 weeks), 60 products and 1,058 different search terms. 21,702 rows are auto and 5,367 are exact.
- Rows: one row = one search term on one day in one ad group. Like Amazon's own report, a row appears only when that term got at least one click.

| Column group | Columns |
|---|---|
| Keys | `date`, `campaign_id/name`, `ad_group_id/name`, `targeting`, `match_type`, `search_term`, `product_id` |
| Counts and money | `impressions`, `clicks`, `spend`, `orders`, `units`, `sales` |

Example row:

| date | search_term | match | impressions | clicks | spend | orders | sales |
|---|---|---|---|---|---|---|---|
| 2026-01-05 | mini projector | auto | 1,301 | 2 | $1.06 | 0 | $0 |

The CSV copy uses Amazon's real header names, for example `Customer Search Term`, `7 Day Total Orders (#)` and `Cost Per Click (CPC)`. This lets the same adapter later read a real export unchanged.

A separate `ground_truth.parquet` holds each term's hidden true conversion rate. Only the evaluation code reads it; it is never a model input.

### 15.2 How it is pre-processed (`src/ppc_optimizer/data/` and `features/`)
1. **Adapter** (`report_adapter.py`).
   - Maps Amazon's header names to our names, ignoring case and spaces.
   - Parses `$` and `%` strings, lower-cases the search terms, and hashes campaign and ad-group names into IDs.
   - **Drops every ratio column** (CTR, CPC, ACOS, ROAS, conversion rate), because averaging ratios is a classic bug.
2. **Validation** (`schema.py`).
   - Types are checked, and counts must be ≥ 0.
   - `clicks ≤ impressions` is checked: violations are flagged, not deleted.
   - Duplicate rows are summed.
3. **Weekly roll-up.**
   - Daily rows are summed per term per week.
   - Every ratio is recomputed from the sums.
   - The last week is marked "provisional", because Amazon's 7-day attribution is still incomplete then.
4. **Model table** (`build_model_table`): **33,621 rows × 67 columns**, one row per term per target week. It contains:
   - totals and rates over the last 1, 2, 4 and 8 weeks;
   - lifetime totals, term age and trends;
   - price, contribution and margin;
   - the relevance score;
   - the product's empirical-Bayes prior;
   - the target: next week's orders ÷ clicks.

   **Only weeks before the target week are used**, which makes the table leakage-safe.
5. **Splits are by time, never random.** The forecaster needs at least 10 training weeks. The last 4 weeks are a holdout that is untouched until the final evaluation.

### 15.3 How each piece is used

| Data | Used for |
|---|---|
| ESCI small (5,000 searches) | Train and test the relevance scorers: TF-IDF, BM25, MiniLM and the calibrator. The 0.7217 threshold is tuned on validation. |
| ESCI large (60 products) | The simulator's catalogue and its search terms. The ESCI class sets each term's hidden conversion rate. |
| Synthetic report → model table | Train and select the conversion forecaster (M0–M3) and its 80% interval. |
| Forecasts + prices | The decision engine (v1, v2_safe and the others). |
| Simulator + ground truth | Closed-loop replay: true profit and wrong decisions per policy, over 20 worlds. |

### 15.4 A real dataset with a similar structure

No public dataset matches an Amazon Search Term report exactly. The closest real one is the **Criteo Sponsored Search Conversion Log Dataset** from Criteo AI Lab (ailab.criteo.com).

**What it is**
- Real logs from Criteo Predictive Search: a sample of **90 days of live traffic**.
- **Each row is one click** on a product ad shown after a shopper searched.
- Size: about 6.4 GB uncompressed, or 310 MB compressed.

**Main fields**
| Field | Meaning |
|---|---|
| `Sale` | Did the click lead to a purchase within 30 days? |
| `SalesAmountInEuro` | Revenue of that sale |
| `time_delay_for_conversion` | Time from click to purchase |
| `product_price` | Price of the advertised product |
| Click timestamp | When the click happened |
| Other features | Anonymised product, category, brand, device and audience features |

`Sale`, `SalesAmountInEuro`, `time_delay_for_conversion` and `product_price` (recorded mostly for sales) all reveal the outcome. They must never be used as model inputs.

**Licence**
- The dataset page carries the **Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA 4.0)** licence text, plus Criteo's dataset terms of use.
- In practice: free for research and coursework with attribution, **not for commercial use**, and derived data must use the same licence.
- Confirm the exact wording in the README that comes with the download before redistributing anything.

**How it compares with our data**
| | Our synthetic report | Criteo Sponsored Search log |
|---|---|---|
| Unit | term × day (aggregated) | one click |
| Clicks, sales, revenue | yes | yes |
| Spend / CPC | yes | **no** |
| Search text | yes (real ESCI searches) | **no** (anonymised) |
| True conversion rate known | yes (simulator) | no |
| Licence | ours + ESCI Apache-2.0 | CC BY-NC-SA 4.0 (non-commercial) |

**How it would plug in.** Group clicks by product (or another hashed ID) and week, then sum clicks and sales. That gives the same "clicks / orders per week" history our model table is built from. This dataset could therefore test the **forecasting half on real, sparse, delayed conversions**. It cannot test relevance, because it has no search text, or bidding, because it has no costs and no counterfactual truth. Policy evaluation still needs the simulator.

**Other public advertising data**
- Criteo's Attribution and 1 TB click logs, and Avazu CTR logs: real, but display or click-through data, not search terms with costs.
- Kaggle "PPC campaign performance" files: campaign level and often synthetic, under CC0 licences.
- Neither type is closer to our setting than the Criteo sponsored-search log.

### 15.5 In brief

It's partly synthetic: the product text and shopper searches are real, but all the ad performance numbers are generated.

- Real part: Amazon's public Shopping Queries dataset (ESCI): real product titles, real shopper searches and human relevance labels. Licence: Apache-2.0.
- Synthetic part: the clicks, spend, orders and sales. Our simulator generates them for 60 of those products: 27,069 rows over 26 weeks, laid out like Amazon's Search Term report. It's synthetic because those reports only exist inside a seller's own ad account, so no public copy exists. The simulator also knows each search's true conversion rate, which lets us score whether a decision was actually right.
- Closest real public match: the Criteo Sponsored Search Conversion Log. It is 90 days of real live traffic, one row per click on a product ad shown after a search, with whether it led to a sale, the sale amount, the delay to purchase and the product price. It has no search text and no ad costs, so it could test our forecasting on real data but not relevance or bidding.
- Licence: Criteo's dataset page carries Creative Commons BY-NC-SA licence text (attribution, non-commercial, share-alike). The page only loads in a browser, so I couldn't read it in full. Confirm the exact terms in the README that comes with the download before reusing it.

I added this as section 15 of presentation/EXPLAINER.md. It covers the shape of both datasets, how the data is cleaned and turned into weekly model rows, what each piece is used for, and the Criteo comparison. It's committed and pushed to main.

Sources:
- [ESCI dataset (GitHub)](https://github.com/amazon-science/esci-data)
- [Criteo Sponsored Search Conversion Log Dataset](https://ailab.criteo.com/criteo-sponsored-search-conversion-log-dataset/)
- [Criteo dataset terms of use](https://ailab.criteo.com/wpautoterms/terms-of-use-criteo-dataset)
- [Adbrew: Amazon Search Terms Report](https://adbrew.io/blog/amazon-search-terms-report)
- [Trellis: SP Search Term report](https://gotrellis.com/resources/reports/amazon-ads-st-manual-report)
- [cih468/Criteo_Conversion (column notes)](https://github.com/cih468/Criteo_Conversion)
- [Kaggle PPC Campaign Performance Data (CC0)](https://www.kaggle.com/datasets/aashwinkumar/ppc-campaign-performance-data)

---

## 16. Questions and answers: labels, preprocessing, models, metrics and decisions

In order: the data's labels, what we predict, how the data is prepared, the models, how they are scored and tested, the results, and how the predictions become one bid decision.

### 16.1 What do the ESCI labels mean, and what kind of classification does that make?

Each search–product pair in Amazon's ESCI dataset has one of four labels (shares from the US small version):
- **E, Exact (43.5%):** the product is what the shopper searched for ("mini projector" → a mini projector).
- **S, Substitute (35.1%):** not quite it, but it could replace it ("apple charger" → a third-party Lightning cable).
- **C, Complement (4.5%):** goes with it, but isn't it ("phone case" → a screen protector).
- **I, Irrelevant (16.9%):** unrelated ("garden hose nozzle" → an iPhone case).

We merge the four labels into two classes, so the task is **binary classification**:
- **Relevant (1) = E + S:** the shopper might buy it instead.
- **Not relevant (0) = C + I:** the shopper wouldn't buy it in place of what they searched for.

What follows from that:
- **The classes are imbalanced:** about 79% of pairs are relevant. A model that answers "relevant" every time would already score high accuracy, so we score with **macro-F1**, which weights both classes equally (§16.6).
- **No classifier is trained on the labels:** MiniLM gives a similarity score between the search and the product title. Platt scaling, fitted on the validation set, turns that score into a probability (§16.5). A threshold of 0.7217, also picked on validation to maximise macro-F1, makes the yes/no call.
- **Ad decisions use the probability, not the yes/no:** a low relevance score (such as 0.35) is what lets the new rules stop a bad search term sooner.

### 16.2 What are we predicting, and what are the labels for each model?

We predict two things, and both feed one decision: what to do with each search term's bid next week.

| | Relevance model | Conversion forecaster |
|---|---|---|
| Question | Is this search relevant to the product? | How likely is a click to turn into a sale? |
| Label | 1 if ESCI marks the pair E or S, 0 if C or I | Per click: 1 if it led to an order, 0 if not. In practice, next week's orders ÷ clicks for each search term. |
| Model used | MiniLM (`all-MiniLM-L6-v2`) + Platt calibration | M3, logistic regression on empirical-Bayes features |
| Metric | Macro-F1 | Log loss, plus interval coverage |
| Output used by the rules | Calibrated relevance probability | p̂ (predicted conversion rate) with an 80% interval |

### 16.3 Did we scale and regularise the data?

Yes. Most of it is for the conversion forecaster (M3). The relevance side needs very little.

**Cleaning and features (first)**
- **Ratios recomputed from sums:** ratio columns (CTR, CPC, ACOS, ROAS, CVR) are dropped and recomputed from summed counts after days are rolled up to weeks. An average of daily ratios is not the weekly ratio.
- **Row checks:** types enforced by a pandera schema; counts must be zero or more; clicks can't exceed impressions (bad rows are flagged, not deleted); duplicates are summed.
- **No look-ahead:** features use only the weeks before the week being predicted (windows of 1, 2, 4 and 8 weeks, 52 features).
- **Click weighting:** each term-week counts as many training examples as it had clicks: its sales count as 1s and the rest of its clicks as 0s. A term with 50 clicks counts more than one with 2.

**Scaling and transforms (M3)**
- **log(1 + x)** on counts and money (clicks, orders, spend, sales, price). These have long right tails, and this squashes them.
- **Logit, log(p / (1 − p)),** on rates (conversion rate, click-through rate, priors). Rates are first clipped to [0.0001, 0.9999] so 0 and 1 don't blow up. This stretches rates near 0 and 1 onto an open scale, which suits a logistic model.
- **Median imputation:** missing values are filled with the training median. ACOS is undefined when there are no sales, so a "missing ACOS" flag tells the model it was filled in.
- **Standardisation:** every feature gets mean 0 and standard deviation 1, so one penalty treats all weights fairly.
- **Fitted on training rows only:** the medians, means and standard deviations come from the training data and are reused on validation and test, so nothing leaks.

**Regularisation**
- **L2 penalty** on the logistic regression weights (C = 1) keeps the weights small, so the model doesn't overfit noisy terms.
- **Empirical-Bayes shrinkage:** each product gets a prior rate learned from the data. A term with few clicks is pulled toward its product's rate; a term with many clicks keeps its own rate. It regularises the data itself, and its outputs are also features for M3.
- **LightGBM (M4, compared but not chosen):** early stopping on validation (51 rounds), at least 50 rows per leaf, learning rate 0.05.

**Relevance (MiniLM)**
- The model's own tokenizer handles the text (it is uncased), and the pretrained model is used as is, not fine-tuned on our data, so no further scaling or regularisation is needed.
- Platt calibration rescales the similarity score into a probability.

### 16.4 What do the relevance models have in common, and why does MiniLM win?

- **What they share:** all three turn the search and the product title into numbers and measure how similar the two are.
  - **TF-IDF and BM25** count shared words, giving rare words more weight.
  - **MiniLM** is a small pretrained sentence-embedding model. It turns each text into a meaning vector, and we compare the two vectors with cosine similarity.
- **The same last two steps for all three:** Platt calibration turns the score into a probability, and a threshold tuned on validation makes the yes/no call. So yes, it is classification.
- **Why MiniLM is better:** it compares meaning, not words.
  - "apple charger" → "Lightning cable" share no words, so keyword methods miss the match. MiniLM catches it.
  - "iphone 11 case" → "iphone 11 screen protector" share most words, so keyword methods think it matches. MiniLM sees the difference.

### 16.5 What is Platt calibration?

It turns a raw score into an honest probability.
- **The problem:** MiniLM's cosine similarity is a score, not a probability. A similarity of 0.6 doesn't mean "60% chance this search is relevant".
- **The fix:** fit a tiny logistic regression with one input (the similarity) and one output (relevant or not). It learns an S-shaped curve, probability = 1 / (1 + e^−(a·score + b)), fitted on the **validation** set.
- **What it gives us:** after calibration, a probability of 0.8 really means about 80% of such pairs are relevant. That matters because the decision rule uses relevance as a probability, for example to stop ads sooner when relevance is low.
- **It never reorders pairs:** the curve only goes up, so ranking is unchanged. The 0.7217 threshold is applied to the calibrated probabilities.
- **Penalty:** very weak (C = 10,000), so the curve follows the data rather than being held back.

### 16.6 What do the metrics mean?

- **F1** is the harmonic mean of precision (of the pairs we call relevant, how many are) and recall (of the truly relevant pairs, how many we find).
- **Macro-F1:** compute F1 for "relevant" and F1 for "not relevant" separately, then take the plain average. Each class counts equally, so the model must also get the small "not relevant" class right. (Micro or weighted F1 would let the 79% majority dominate.)
- **PR-AUC:** how well the scores rank relevant pairs above irrelevant ones, over every possible threshold.
- **Log loss:** the average of −log(probability given to what actually happened). It rewards good probabilities and punishes being confidently wrong. Lower is better.
- **Interval coverage:** each forecast comes with an "80% likely range". That range should contain the true rate 80% of the time.

### 16.7 What does "paired bootstrap" mean here?

- **Paired:** both models predict the *same* rows, so we compare their loss row by row. A row that's hard for one is hard for the other, so that difficulty cancels out.
- **Bootstrap:** draw the rows again at random, with repeats, thousands of times, and recompute the average gap each time. That gives a 95% range for the true gap.
- **The verdict:** if the range doesn't include zero, the gain is real.
  - M2 vs M0: log loss 0.029 lower, accepted.
  - M3 vs M2: 0.0040 lower, 95% CI [0.0015, 0.0066], accepted.
  - M4 vs M3: 0.0009 lower, but the range includes 0, so LightGBM's small gain could be luck and we keep the simpler M3.
- The same idea, with Wilcoxon signed-rank tests and Holm correction, compares the rule sets across the 20 worlds (§6.3).

### 16.8 What are the results?

- **Relevance (ESCI test set):** MiniLM macro-F1 **0.609** [0.589, 0.630], against TF-IDF 0.583 and BM25 0.578. PR-AUC 0.879. A hybrid of all three reaches only 0.611, not worth running three scorers.
- **Forecaster (final test, weeks 22–25):** M3 log loss **0.319**, against 0.351 for the global average rate and 0.620 for the rolling mean. On thin terms (1–4 clicks): 0.305 against 0.825.
- **Intervals:** the true rate falls inside the 80% interval **82.6%** of the time, so the stated uncertainty can be trusted.
- **Decisions (20 held-out worlds, seeds 3000–3019):**
  - **+$659** per simulated store over the old rules (v1), 95% CI [601, 719], in **20 of 20** worlds.
  - **81%** of the profit possible with perfect knowledge (v1: 53%).
  - **3.6× fewer wrong actions** than the aggressive old rules (224 vs 796), and 0 guardrail violations. A wrong action is a change that the true rates show was a mistake (§6.2).
- **The honest caveat:** relevance added only +$19 (p = 0.60), so in this simulator its benefit isn't proven (RQ2, H3). The term's own conversion history already carries the same signal.

All profit results come from the simulator, not real ad accounts.

### 16.9 What is a bid?

- **The bid** is the most a seller will pay for one click on their ad, set per search term. Amazon runs an auction: a higher bid wins more ad slots, which means more clicks and more spend.
- **What you pay:** the actual cost per click is a bit less than the bid; in our simulator it is 70–95% of it.
- **Guardrails:** bids stay within $0.20–$4.00 and move at most +20% or −30% in one step.

### 16.10 How do the predictions become one decision? Is there a separate model?

- **No separate model.** It's a fixed decision rule built on expected profit, not a learned model.
- **One formula combines them:** expected profit per click = p̂ × profit per sale − cost per click, where profit per sale is price × margin.
- **It is worked out twice,** at the low and the high end of the 80% range:
  - Even the optimistic (high) end loses money → **LOWER** the bid, or **NEGATE** (stop showing ads for that search) if relevance is low or the loss has lasted.
  - Even the pessimistic (low) end makes money → **RAISE** the bid, or **HARVEST** a proven winner into its own exact keyword.
  - The range crosses break-even → **WAIT** for more data.
- **Relevance speeds up the stop:** a search judged unrelated can be negated at 15 clicks instead of 25.
- **Guardrails** limit how far a bid can move, and odd cases are flagged for a person to review.
- **Tuning:** the rule's settings were tuned only on the development worlds (seeds 2000–2009), then tested once on the 20 held-out worlds.
- **How it helps:** it stops sellers reacting to noise, such as two lucky clicks, while still cutting clear losers early.

### 16.11 How do the two data licences differ?

| | **Apache-2.0** (ESCI, which we use) | **CC BY-NC-SA 4.0** (Criteo, the comparable real dataset) |
|---|---|---|
| Made for | Software, though often used for datasets | Creative works and data |
| Commercial use | Allowed | Not allowed (NC = non-commercial) |
| Credit required | Keep the licence and notices, and say what you changed | Credit the source (BY = attribution) |
| Sharing changed versions | Any licence, even closed | Same licence only (SA = share-alike) |
| Patents | Explicit patent grant | Says nothing about patents |

Both allow a university project. With Apache-2.0, the project could also be used commercially. With Criteo, it would have to stay non-commercial, and any dataset derived from it would have to carry the same licence.
