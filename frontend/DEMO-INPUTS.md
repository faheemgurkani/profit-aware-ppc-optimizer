# Demo inputs

**Live console:** https://ppc-console-zeta.vercel.app (or run it locally: `uv run python frontend/server.py`).

Ready-made inputs for the console, each with the result it gives. Every result below came from
running these inputs through the live models (the same answers locally and on the hosted
console). "v1" is the old rule set, "v2_safe" the new one.

**Decisions:** Wait = keep the bid and collect more data · Lower / Raise = change the bid ·
Stop = add as a negative keyword · Promote = give the term its own exact keyword ·
Keep = leave the bid · Review = flag for a person.

**Reading a result:** "p" is the forecast share of clicks that become a sale, with its 80% range in
brackets. "Break-even" is the share needed to cover the cost per click at this bid. When the whole
range sits below break-even, the term is losing money for sure.

## Suggested running order (about 10 minutes)

1. **Data tab.** Press play once: load → clean → features → transform → split → train → use.
2. **Search term tab.** Click examples 03, 01, 04, 06 in the list on the left, in that order (see table A; the list runs 01 to 07 from the top). Then open
   *Your own search term* and type cases B1 (picture hangers) and B4 (Keep).
3. **Account tab.** Read the three numbers. Type `patio chairs` in the search box (C).
4. **Profit test tab.** Click **Quick check**: one store simulated live (about
   20–40 s hosted, 4 s locally). Walk through the dot plot, then click **Full test**. On the hosted
   console its 20 stores were precomputed with the same code when the site was built, so it
   returns in seconds; locally it runs live in about 1 minute. The page opens on the committed
   20-store result, so the numbers are visible before any run.

## A. The seven examples (Search term tab)

All seven use the Mkeke iPhone 11 case (contribution $8.90 per sale). Clicks and sales are totals
over eight weeks.

| Example | Search term · match · bid | Clicks / sales | p (80% range) | Break-even | v1 | v2_safe | What it shows |
|---|---|---|---|---|---|---|---|
| 01 Few clicks, clearly losing | iphone 11 clear case · auto · $1.20 | 3 / 0 | 3.6% (0.8–8.5%) | 11.0% | Wait | **Lower $1.20 → $0.84** | The whole range is below break-even, so v2_safe acts even on 3 clicks. v1 waits for 15. |
| 02 Few clicks, unclear | iphone 11 phone case · auto · $1.20 | 8 / 1 | 7.0% (1.8–13.9%) | 11.0% | Wait | **Wait** | The range straddles break-even, so both wait. v1 aggressive lowers here, possibly wrongly. |
| 03 Two lucky clicks | iphone 11 case · auto · $0.60 | 2 / 1 | 14.4% (5.7–25.9%) | 5.5% | Wait | **Wait** | 1 sale in 2 clicks looks like 50%. The forecast shrinks it to 14%, and the range is too wide to raise on. Without the uncertainty check the engine raises. |
| 04 Unrelated search | garden hose nozzle · auto · $1.20 | 16 / 0 | 1.6% (0.1–4.3%) | 11.0% | Lower $1.20 → $0.84 | **Stop** | Relevance 0.35, below the 0.72 bar, so v2_safe stops it at 15 clicks instead of 25. |
| 05 Losing for weeks | iphone 11 pro max case · auto · $1.20 | 32 / 0 | 1.5% (0.6–3.2%) | 11.0% | Lower $1.20 → $0.84 | **Stop** | Relevant (0.82) but clearly losing with 25+ clicks, so the term is negated. |
| 06 Proven winner | clear iphone 11 case shockproof · auto · $0.50 | 200 / 32 | 15.0% (12.0–18.1%) | 4.6% | Promote | **Promote** (exact at $0.60) | Clearly profitable on auto match, so it gets its own exact keyword. Both agree. |
| 07 Profitable, bid too low | iphone 11 case clear · exact · $0.40 | 160 / 32 | 16.1% (12.3–19.9%) | 3.7% | Raise $0.40 → $0.48 | **Raise $0.40 → $0.48** | Already exact. The target bid is far above $0.40, so it raises, capped at +20% a week. |

## B. Cases to type in (Search term tab, *Your own search term*)

Pick the product from the list, type the term, set the bid and match type, and fill **the same
clicks and sales into all eight weeks**.

| # | Product | Search term · match · bid | Every week | p (80% range) | Break-even | v1 | v2_safe | What it shows |
|---|---|---|---|---|---|---|---|---|
| B1 | Picture Hangers (contribution $0.71) | no damage picture hangers · auto · $0.60 | 10 clicks, 1 sale | 9.2% (5.4–13.3%) | 69.0% | Lower $0.60 → $0.42 | **Stop** | Converts well but earns 71¢ a sale, so no bid can pay for it. Margin matters, not just conversion. |
| B2 | Picture Hangers | same, bid **$0.20** (the minimum) | 10 clicks, 1 sale | 7.6% (3.8–11.7%) | 22.5% | Keep | **Stop** | Even at the lowest bid it loses. v1 can't go lower and keeps paying; v2_safe stops. |
| B3 | Arboleaf Digital Scale (contribution $32.52) | smart scale for body weight · exact · $0.80 | 10 clicks, 2 sales | 18.9% (13.9–24.2%) | 2.0% | Raise $0.80 → $0.96 | **Raise $0.80 → $0.96** | A high-margin winner. Switch the match to **auto** and both say **Promote** instead. |
| B4 | Mkeke iPhone 11 case | iphone 11 case clear · exact · $0.40 | 12 clicks, 1 sale | 6.6% (3.7–9.7%) | 3.7% | Keep | **Keep** | Profitable and the bid is already near target (within 5%), so nothing changes. |
| B5 | Mkeke iPhone 11 case | phone case · auto · $0.40 | 12 clicks, 1 sale | 6.5% (3.6–9.7%) | 3.7% | Keep | **Review** | Profitable, but relevance (0.720) is just under the 0.722 bar. A broad term may not mean this product, so a person checks. Without uncertainty checks it would be promoted. |
| B6 | Mini Projector (CiBest) | wifi router · auto · $0.90 | 2 clicks, 0 sales | 4.2% (0.3–8.3%) | 10.3% | Lower $0.90 → $0.63 | **Stop** | Unrelated (relevance 0.50), stopped at 16 clicks. |
| B7 | Apple EarPods | iphone 11 case · auto · $0.90 | 2 clicks, 0 sales | 2.1% (0.0–5.7%) | 7.2% | Lower $0.90 → $0.63 | **Stop** | The same words that are relevant for the case (0.87) are not for EarPods (0.61). Relevance is per product. |
| B8 | Jenga Classic Game | jenga game · auto · $1.00 | weeks 1–6: 0, week 7: 2 clicks, week 8: 3 clicks, no sales | 3.0% (1.4–6.5%) | 11.2% | Wait | **Lower $1.00 → $0.70** | Only 5 clicks, but even the top of the range is far below break-even. v1 waits until the term has 15 clicks. To watch that happen, open *Experiment: add new weeks of data* and press *Add a week* a few times. |

**Relevance only (no history needed):** in the case B1 panel, try `iphone 11 case` on the case
(relevant, 0.87), on Apple EarPods (0.61), and `garden hose nozzle` on the case (0.35). Each score
shows the TF-IDF, BM25 and MiniLM views.

## C. The whole account (Account tab)

- 1,523 search terms are decided in about 0.1 s. v1 leaves **88%** waiting, v2_safe **68%**.
- The biggest change: **311** terms go from Wait to Lower the bid, and 60 from Lower to Stop.
  No term gets a higher bid earlier than before.
- Search `patio chairs`: 407 clicks and 32 sales at $1.43. v1 lowers the bid; v2_safe stops it,
  because the patio set earns $3.57 per sale and even 32 sales don't cover the clicks.

## D. Does it make more money? (Profit test tab)

| Run | What to expect |
|---|---|
| **Quick check** (store 3000, live: about 20–40 s hosted, 4 s locally) | Perfect knowledge $2,463 · no uncertainty checks $2,230 · v1 aggressive $2,124 · **v2_safe $2,030** · v1 $1,396 · ACOS-only $666 · do nothing −$116. Headline: +$634 vs v1, 3.5× fewer wrong decisions than v1 aggressive (243 vs 856), 82% of perfect knowledge |
| **Full test** (stores 3000–3019: precomputed on the hosted console, live locally in about 1 minute) | **v2_safe $1,958 average · +$681 vs v1 · ahead in 20 of 20 stores · 3.7× fewer wrong decisions than v1 aggressive (219 vs 815) · 82% of perfect knowledge** · no bid limit broken |
| **Stress test: high noise** (stores 6000–6004, precomputed on the hosted console) | v2_safe $2,005 with 237 wrong decisions · v1 $1,368 / 94 · v1 aggressive $2,073 / 765 · v2_safe beats v1 by $637 in 5 of 5 |

**Why the full test differs slightly from the slides.** The slides show $1,933 / +$659 / 81% from
the committed run (`reports/tables/engine_v2_confirm_*`). A live run on this machine gives
$1,958 / +$681 / 82%. Policies that ignore relevance match the committed table to the cent:
perfect knowledge $2,389, do nothing −$387, ACOS-only $636, and v2_safe without relevance in
store 3000. Only the relevance-using policies move, which points to a slightly different
`data/processed/relevance.parquet`. That file is rebuilt on each machine and not stored in git.
The conclusions don't change: same ranking, still ahead in 20 of 20 stores.

## If something goes wrong in the demo

- **The first visit after a quiet period can take 10–20 s.** The server is starting and loading the
  models; the status reads "Starting the server…" and retries by itself. Open the link a minute
  before you present, and run one Quick check to warm it up.
- **Someone asks whether the Full test is live.** On the hosted console it was precomputed with this
  same code, and the status line says so. Quick check is always live. To run all 20 stores live,
  use the local console.
- **A full test shows "too many simulated stores".** The browser retries by itself. Another
  person running a test on the same server at the same time slows both runs.
- **No network.** Run it locally: `uv run python frontend/server.py`, then open
  http://127.0.0.1:8600.
