# Glossary

| Term | Meaning |
|---|---|
| **ACOS** | Advertising Cost of Sales = spend / attributed sales |
| **Abstention** | The engine returns COLLECT_MORE_DATA instead of acting, because evidence is weak |
| **Attribution window** | Period after a click in which an order is credited to the ad (7 days for SP) |
| **AOV** | Average order value = sales / orders |
| **Break-even ACOS** | ACOS at which ad spend uses up the full contribution = contribution margin |
| **Beta–Binomial / EB** | Model of CVR as Beta-distributed across terms; empirical Bayes fits the prior from data and shrinks noisy rates |
| **Brier score** | Mean squared error of probabilistic predictions (proper scoring rule) |
| **Common random numbers** | Using identical random streams across simulated policies to reduce variance of comparisons |
| **Conformal prediction** | Distribution-free method to build prediction intervals with coverage guarantees |
| **Contribution (c)** | Price − COGS − referral fee − fulfilment fee, per unit, before advertising |
| **CPC** | Cost per click = spend / clicks |
| **CTR** | Click-through rate = clicks / impressions |
| **CVR** | Conversion rate = orders / clicks |
| **ECE** | Expected calibration error |
| **ESCI** | Amazon Shopping Queries Dataset; labels Exact / Substitute / Complement / Irrelevant |
| **EV/click** | Expected contribution per click = p̂·c − CPC |
| **full_asym** | Post-hoc exploratory engine variant whose evidence gate blocks only RAISE/NEGATE/HARVEST, letting reversible bid decreases through |
| **Harvesting** | Promoting a converting search term to its own exact-match keyword |
| **Match type** | Exact / phrase / broad / auto targeting rule |
| **Negative keyword** | Term excluded so the ad no longer shows for it |
| **Hybrid interval** | Engine uncertainty interval: Beta-posterior half-widths re-centred on the selected model's prediction |
| **Oracle policy** | Simulator-only policy that knows true CVR — an upper bound |
| **ROAS** | Return on ad spend = sales / spend = 1/ACOS |
| **Search Term report** | Amazon Ads report of customer queries that produced clicks, per targeting |
| **SP** | Sponsored Products |
| **TACoS** | Total ACOS = ad spend / total (ad + organic) sales |
| **Unsafe action** | NEGATE on a truly profitable term, or RAISE on a truly unprofitable one (simulator ground truth) |
