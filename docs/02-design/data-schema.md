# Data schema

Canonical names are `snake_case`. Money is in report currency (float64). Counts are int64. Dates are `datetime64[ns]`, naive, in marketplace local time. Implemented as pandera schemas in `src/ppc_optimizer/data/schema.py` (T-A3).

## 1. Amazon Search Term report → canonical mapping

Header names have varied across report versions and marketplaces. The adapter matches them **case-insensitively and after stripping**, and also accepts the listed aliases.

| Amazon column (Sponsored Products Search Term report) | Canonical | Type | Notes |
|---|---|---|---|
| Date / Start Date | `date` | date | Daily report |
| Portfolio name | `portfolio` | str, nullable | Dropped or hashed for real data |
| Currency | `currency` | str | |
| Campaign Name | `campaign_name` | str | `campaign_id` = stable hash |
| Ad Group Name | `ad_group_name` | str | `ad_group_id` = stable hash |
| Targeting | `targeting` | str | Keyword text, or `*` / auto target expression |
| Match Type | `match_type` | {exact, phrase, broad, auto, -} | Lower-cased. Auto rows have `-` in some exports |
| Customer Search Term | `search_term` | str | Lower-cased, whitespace-normalised |
| Impressions | `impressions` | int ≥ 0 | |
| Clicks | `clicks` | int ≥ 0 | ≤ impressions (checked; violations flagged, not dropped) |
| Click-Thru Rate (CTR) | — | — | **Dropped**; recomputed |
| Cost Per Click (CPC) | — | — | **Dropped**; recomputed |
| Spend | `spend` | float ≥ 0 | Currency strings parsed |
| 7 Day Total Sales | `sales` | float ≥ 0 | |
| Total Advertising Cost of Sales (ACOS) | — | — | **Dropped** |
| Total Return on Advertising Spend (ROAS) | — | — | **Dropped** |
| 7 Day Total Orders (#) | `orders` | int ≥ 0 | ≤ clicks *not* guaranteed (multi-order clicks) → flag |
| 7 Day Total Units (#) | `units` | int ≥ 0 | |
| 7 Day Conversion Rate | — | — | **Dropped** |
| 7 Day Advertised SKU Units / Sales | `adv_sku_units`, `adv_sku_sales` | nullable | Kept for halo analysis |
| 7 Day Other SKU Units / Sales | `other_sku_units`, `other_sku_sales` | nullable | |

**Rule:** store only additive quantities and recompute every ratio after aggregation. Averaging ratios is a classic bug.

Product linkage: Search Term reports do not contain the ASIN. In the simulator, each ad group advertises one product, so `ad_group_id → product_id` comes from the campaign structure. For real data, a `data/raw/ad_group_products.csv` mapping is required.

## 2. Canonical tables

### SearchTermDaily (`data/interim/search_term_daily.parquet`)
Key: (`date`, `campaign_id`, `ad_group_id`, `targeting`, `match_type`, `search_term`). Unique. Duplicates are summed and logged.
Columns: key + `product_id`, `impressions`, `clicks`, `spend`, `orders`, `units`, `sales`, `bid` (simulator, or the bid history if known).

### Product (`data/processed/products.parquet`)
`product_id`, `title`, `text` (title + bullets + brand), `price`, `cogs`, `referral_fee`, `fba_fee`, `contribution` (= c), `margin` (= c/price), `breakeven_acos`.

### SearchTermWeekly
Same key with `week` (week ending Sunday) instead of `date`. Contains sums of the additive columns, `days_active`, and `is_provisional` (true if the week overlaps the final 7 days of the data, when attribution is still incomplete).

### ModelTable (`data/processed/model_table.parquet`)
| Column group | Columns |
|---|---|
| Keys | term key, `product_id`, `week` (target week t) |
| Lag features (w ∈ {1,2,4,8}) | `clicks_w`, `impr_w`, `orders_w`, `spend_w`, `sales_w`, `cvr_w`, `ctr_w`, `cpc_w`, `acos_w` |
| Cumulative | `clicks_all`, `orders_all`, `term_age_weeks` |
| Trends | `spend_trend` (slope of last 4 weeks), `cvr_delta` (w1 − w4) |
| Static | `match_type`, `price`, `contribution`, `margin`, `relevance_score` |
| Shrinkage prior | `eb_alpha`, `eb_beta`, `eb_mean` (fitted on train weeks only) |
| Target | `clicks_t` (weight), `orders_t`, `cvr_t` = orders_t / clicks_t |

### Forecast, Relevance, Recommendation
See `system-architecture.md` §3. The Recommendation schema also has `run_id`, `as_of_week`, `policy` (full | ablation | baseline) and `config_hash`.

## 3. Validation checks (pandera + custom)
- Non-negative counts and money. clicks ≤ impressions (flag). orders ≤ units (flag).
- No future dates. No duplicate keys after aggregation.
- `match_type` is in the allowed set.
- Every `ad_group_id` maps to exactly one `product_id`.
- The cleaning log records the rows dropped or flagged, and why.
