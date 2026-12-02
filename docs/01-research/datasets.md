# Datasets and data provenance

**Decision (ADR-0001):** use the public **ESCI** dataset together with a **ground-truth PPC simulator** built on it. The team has no authorised seller reports, and SE-807 §5.1 allows synthetic or public data "to demonstrate the workflow, not to claim real-world advertising improvements". Real reports can be added later through `data/report_adapter.py` without changing any downstream code.

## 1. Amazon Shopping Queries Dataset (ESCI)

| Item | Value |
|---|---|
| Source | https://github.com/amazon-science/esci-data |
| Paper | Reddy et al., 2022, arXiv:2206.06588 |
| Licence | Apache-2.0, as stated in the repository. Re-confirm in T-A1 and record the commit hash below |
| Locales | us, es, jp |
| Scale | About 130k unique queries and about 2.6M (query, product) judgements in the large version. The *small* version (the KDD Cup Task 1 subset) has fewer queries. **Record the exact counts after download in T-A1**, because secondary sources disagree |
| Labels | `E` Exact, `S` Substitute, `C` Complement, `I` Irrelevant |

**Files**
- `shopping_queries_dataset_examples.parquet` has the columns example_id, query, query_id, product_id, product_locale, esci_label, small_version, large_version and split.
- `shopping_queries_dataset_products.parquet` has the columns product_id, product_title, product_description, product_bullet_point, product_brand, product_color and product_locale.
- `shopping_queries_dataset_sources.csv` has the columns query_id and source.

**How we use it**
1. **Relevance task (WS-B).** Use the US locale and the small version. Labels are binarised as E+S → 1 and C+I → 0, and the split is grouped by `query_id` so that no query appears in two splits.
2. **Simulator seed (WS-A).** Real product titles and descriptions form the catalogue. Each product's *real* judged queries become its search terms, and the ESCI class drives the latent CVR. This gives realistic text, a realistic relevance mix, and a known link between relevance and conversion. The strength of that link is a *simulator assumption*, which is stated in `simulator-design.md` §7.

**Provenance log (T-A1)**
| Field | Value |
|---|---|
| Download date | 2026-12-02 |
| Source | `media.githubusercontent.com/media/amazon-science/esci-data/main/shopping_queries_dataset/` (Git LFS objects, `main` branch on that date) |
| File sizes | examples 51,286,808 B; products 1,108,857,465 B (checked by `scripts/download_esci.py`) |
| Row counts (US) | small: 601,354 pairs / 29,844 queries / 482,105 products; large: 1,818,825 pairs / 97,345 queries / 1,215,851 products |
| Label mix (US) | small: E 43.5 %, S 35.1 %, I 16.9 %, C 4.5 %; large: E 68.6 %, S 20.3 %, I 8.9 %, C 2.2 % |
| Judged queries per product | small: median 1 (only 1,683 products with ≥ 8); large: 14,203 products with ≥ 8. **This is why the simulator catalogue uses the large version** |
| Subsets used | relevance: 5,000 small/US queries (seed 42), grouped 70/15/15 split; simulator: 60 large/US products with ≥ 12 judged queries (seed 42) |

## 2. Synthetic Sponsored Products reports (simulator output)

The simulator writes `data/synthetic/search_term_report.parquet` in the canonical *SearchTermDaily* schema, with an **Amazon-style CSV export** alongside it. The CSV is there to test the adapter on realistic headers. It also writes `ground_truth.parquet`, which holds the latent CVR, true CPC distribution and true EV per term-week. That file is **only** read by `evaluation/policy_eval.py` and must never be used as a model input. A unit test enforces this in T-C7.

### Benchmark ranges used to validate the simulator (T-A5)

These figures come from third-party aggregators (seller tools), not from Amazon, and they disagree with each other. We use them as **plausibility ranges**, not as targets.

| Metric | Plausible range | Sources |
|---|---|---|
| CTR (Sponsored Products) | ~0.3 % – 0.6 % | Ad Badger 2025 benchmarking; SellerApp 2026 benchmark report |
| CVR | ~8 % – 15 % (category-dependent) | Ad Badger; Perpetua benchmarking analysis |
| ACOS | ~20 % – 36 % | Ad Badger (avg ≈ 30 %); Trellis benchmarks |
| CPC | ~$0.4 – $2.5 (category-dependent) | AMZScout PPC benchmarks; Helium 10 quarterly benchmark reports |
| Click sparsity | Most terms receive < 10 clicks / month | Typical long tail; check against the simulated distribution |

Links:
- https://www.adbadger.com/blog/2025-amazon-benchmarking-insights-trends-for-optimal-performance/
- https://www.sellerapp.com/assets/new/advertising/sellerapp-benchmark-report-2026.pdf
- https://perpetua.io/blog-amazon-us-ppc-advertising-benchmarking-analysis/
- https://gotrellis.com/resources/blog/amazon-advertising-benchmarks/
- https://amzscout.net/blog/amazon-ppc-benchmarks/
- https://www.helium10.com/app/uploads/2025/10/2025-Q3-SMB_Benchmark_Report.pdf

## 3. Real reports (optional, future)

If a team member obtains **authorised**, anonymised Search Term report exports:
- Put them in `data/raw/` (gitignored). **Never commit them.**
- Remove portfolio and campaign names if they could identify the seller. Hash any IDs.
- Record written permission and the anonymisation steps in this file.
- Product costs are usually not in Ads reports, so add a `data/raw/products.csv` (asin, price, cogs, fba_fee).
- Results on real data can only show *forecasting and relevance* quality. Policy evaluation still needs the simulator or a live controlled test (SE-807 §9).

## 4. Data ethics checklist

- [ ] No personal data. Search terms are aggregated queries, but check for emails or phone numbers in real exports.
- [ ] No credentials in the repo (`.env` is gitignored, and `.env.example` holds only names).
- [ ] Licence of every dataset recorded.
- [ ] Synthetic results are always labelled "simulated" in figures and in the report.
