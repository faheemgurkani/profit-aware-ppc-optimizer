# Dashboard design (T-C9)

The prototype uses **Streamlit + Plotly** (SE-807 §7; ADR-0004). It reads only from `data/processed/*` and `reports/tables/*` and never trains models, so it stays fast (SE-807 §8 measures "response time").

## Pages

| Page | Purpose | Main elements |
|---|---|---|
| **Home** | Context and data status | Data source badge (SIMULATED / REAL), date range, last run id and config hash, a short explanation of the method |
| **1 Overview** | Account health | KPI row: spend, sales, attributed contribution, ACOS, ROAS, CVR (week over week). Spend/sales and profit trend lines. Table of campaigns with break-even ACOS vs actual ACOS |
| **2 Forecasts** | Model output and trust | Term selector. Weekly CVR history with p̂ and the 80 % band. Reliability diagram. Metrics by click bucket. SHAP global importance |
| **3 Search Terms** | Relevance and harvesting | Table of terms with clicks, orders, relevance score and ESCI-style category. Filter for "low relevance + spend". Harvest candidates |
| **4 Recommendations** | Main deliverable | Filterable table: action badge, bid now → new, EV/click range, reason, evidence. Expanding a row shows the full explanation and SHAP top-3. Counts per action, including COLLECT_MORE_DATA. **Export CSV** in Amazon bulk-sheet-like columns, for manual upload only |
| **5 Experiments** | Results for the report | Forecast model comparison table, relevance comparison table, ablation table and profit distribution across replications. Read from `reports/tables` |

## Wireframe: Recommendations

```
┌ Filters: [Campaign ▾] [Action ▾ RAISE LOWER NEGATE HARVEST KEEP COLLECT REVIEW] [Min clicks ⎯⎯●]
├ KPIs:   RAISE 42 | LOWER 61 | NEGATE 9 | HARVEST 12 | COLLECT_MORE_DATA 310 | REVIEW 18
├ Table
│  Term                 Match   Clicks  Orders  p̂ (80%)        EV/click        Bid → New   Action
│  "wireless earbuds"   broad   48      7       11.8% (8–16)   +$0.41..+$0.92  0.85 → 1.02  RAISE ▸
│  "earbud case"        auto    31      0       1.1% (0–3.4)   −$0.84..−$0.66  0.70 → —     NEGATE ▸
│  └▸ Why: confident unprofitable (upper EV < 0) AND low relevance 0.21; 31 clicks ≥ 25 …
└ [Download CSV]
```

## Non-functional requirements
- First paint < 3 s on the course laptop with the simulated data (about 50k rows). Use `st.cache_data`.
- Colour-blind-safe palette. Action badges use colour *and* text.
- Every number that is a prediction is labelled as one ("predicted", "range"), separate from observed numbers (research proposal §5.6).
- A "SIMULATED DATA" banner appears whenever the source is the simulator.
