# Domain primer: Amazon Sponsored Products PPC

> Read this first if you are new to Amazon advertising. It defines every metric and mechanism the models and the decision engine rely on. Formulas here are canonical; code in `src/ppc_optimizer/decision/economics.py` and `evaluation/metrics.py` must match them.

## 1. How Sponsored Products works

- A **seller** advertises a product (ASIN/SKU) inside a **campaign** → **ad group** structure.
- **Targeting** is either *keyword targeting* (manual: the seller chooses keywords and a **match type**) or *automatic targeting* (Amazon chooses the queries).
- When a shopper types a **customer search term** (the query), Amazon runs an auction among eligible ads. Advertisers pay **per click** (CPC). The price is set by the auction, never above the advertiser's **bid**. Amazon describes it as a second-price-style auction, so CPC is usually below the bid (see Edelman, Ostrovsky & Schwarz, 2007 for the GSP auction model).
- Each campaign has a **daily budget**. When the budget runs out the ads stop serving for the day. That lost traffic is not visible in the reports.

### Match types

| Match type | Ad is eligible when the search term… | Typical use |
|---|---|---|
| **Exact** | equals the keyword, allowing close variants (plurals, misspellings) | Proven converting terms ("harvested") |
| **Phrase** | contains the keyword phrase in order | Controlled discovery |
| **Broad** | contains all keyword words in any order, plus related terms | Discovery |
| **Auto** | Amazon matches it from the listing content | Discovery, finding new terms |
| **Negative exact / phrase** | Prevents the ad from showing for that term | Cutting waste |

**Harvesting** means promoting a search term that converts well in auto/broad/phrase to its own exact-match keyword, so it gets its own bid. **Negating** means adding a term as a negative keyword. The research proposal calls these "keyword harvesting, suitable match types, and negative keywords" (§5.2).

## 2. Metrics

Let *I* = impressions, *K* = clicks, *S* = spend, *O* = attributed orders, *R* = attributed sales (revenue), *U* = units.

| Metric | Formula | Notes |
|---|---|---|
| CTR | K / I | Click-through rate |
| CPC | S / K | Average cost per click (≤ bid) |
| **CVR** | O / K | Conversion rate. **Primary ML target** (SE-807 §5.2) |
| ACOS | S / R | Advertising cost of sales; lower is "better" but it **ignores margin** |
| ROAS | R / S = 1 / ACOS | Return on ad spend |
| TACoS | S / total sales (ad + organic) | Needs account-level sales. Not available in our data |
| AOV | R / O | Average order value |

### Attribution
Sponsored Products reports credit orders and sales to a click inside a **7-day attribution window**. The report columns are labelled "7 Day Total Orders (#)", "7 Day Total Sales" and so on. Two consequences:
1. **Delayed feedback.** The latest 7 days of any report are incomplete, because orders keep arriving (Chapelle, 2014). Our feature pipeline treats the most recent week as *provisional* and never uses it as a training target.
2. **Attributed ≠ incremental.** An attributed sale might have happened anyway, organically. Field experiments in paid search show that incrementality can be far below the attributed figures (Blake, Nosko & Tadelis, 2015). We therefore never claim incremental profit, only *attributed contribution*. This also covers the research proposal's point about "advertising-attributed sales vs total account sales" (§5.5).

## 3. Unit economics: why ACOS alone is misleading

For a product with price *P*:

- **COGS** = landed cost per unit
- **Referral fee** = a share of the price, ≈ 15 % in most categories
- **FBA fee** = fulfilment fee per unit, which depends on size and weight
- **Contribution per unit (before ads)** *c* = P − COGS − referral − FBA
- **Contribution margin** *m* = c / P
- **Break-even ACOS** = m. At ACOS = m, ad spend uses up all the contribution.
- **Target ACOS** = m × (1 − target profit share)

**Worked example.** Product A has P = $25, COGS $8, referral $3.75 and FBA $5.0, so c = $8.25 and break-even ACOS = 33 %. Product B has P = $25, COGS $14, referral $3.75 and FBA $5.0, so c = $2.25 and break-even ACOS = 9 %. A keyword with 20 % ACOS is **profitable for A and loses money for B**. An ACOS-only rule ("keep anything below 25 %") treats both the same way. This is the core motivation for profit-aware decisions (SE-807 §2, §4).

## 4. The decision signal

Expected contribution per click (SE-807 §5.4):

$$\text{EV/click} = \hat p \cdot c - \text{CPC}$$

where *p̂* is the predicted CVR. At the break-even point *p̂·c = CPC*, which gives the **break-even CVR** *p\* = CPC / c*. With uncertainty, the engine works with a lower bound *p̂_L* (pessimistic) and an upper bound *p̂_U* (optimistic):

- EV_L = p̂_L·c − CPC > 0 → confidently profitable at the current CPC. Candidate for **RAISE**.
- EV_U = p̂_U·c − CPC < 0 → confidently unprofitable. Candidate for **LOWER**, or **NEGATE** if relevance is also low.
- EV_L < 0 < EV_U → **not enough evidence**. Choose KEEP or COLLECT_MORE_DATA.

**Bid target.** Choose the bid at which expected profit per click keeps a target share *τ* of the contribution: *b\* = p̂ · c · (1 − τ)*. The *actual* change is limited by step and min/max constraints, because the click response to bids is unknown and non-linear (SE-807 §5.4: "will not assume that raising a bid causes a proportional increase in clicks").

## 5. Why sparse data dominates

Most search terms receive very few clicks. With a true CVR of 10 %, a term has a (0.9)^10 ≈ 35 % chance of showing **zero orders after 10 clicks**. A common seller rule is "negate after 10 clicks with no sale". That rule would therefore wrongly kill about a third of good terms. This is the quantitative motivation for shrinkage and uncertainty gates (SE-807 RQ3, research proposal RQ4). See `docs/02-design/forecasting-design.md` §4.

## 6. Reports we model

The **Sponsored Products Search Term report** has one row per (date, campaign, ad group, targeting, match type, customer search term). Its columns are listed in `docs/02-design/data-schema.md`. Amazon keeps search-term data for a limited look-back period, about 65 days according to third-party documentation. So real deployments must **archive reports on a schedule**, a requirement for extension E4.

## References
See `literature-review.md` → *References* (Edelman et al. 2007; Chapelle 2014; Blake et al. 2015).
