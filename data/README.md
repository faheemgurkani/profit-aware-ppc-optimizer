# data/

Everything here is **gitignored**, except this file, `.gitkeep` files and `labels/*.csv`.

| Folder | Content | Produced by |
|---|---|---|
| `external/esci/` | ESCI parquet/csv (Apache-2.0) | `make esci` (T-A1) |
| `raw/` | Optional real Search Term report exports + `products.csv` (authorised, anonymised only) | Manual |
| `synthetic/` | Simulator output: `search_term_report.parquet/.csv`, `products.parquet`, `bids.parquet`, `ground_truth.parquet` (evaluation only!) | `make simulate` (T-A4) |
| `interim/` | Canonical `search_term_daily.parquet` | Adapter (T-A3) |
| `processed/` | `model_table`, `forecasts`, `relevance`, `recommendations`, ESCI splits | `make features/train/relevance/recommend` |
| `labels/` | Team relevance annotations (committed) | T-B6 |

See `docs/02-design/data-schema.md` for the schemas and `docs/01-research/datasets.md` for provenance.
