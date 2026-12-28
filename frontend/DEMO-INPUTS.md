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
2. **Search term tab.** Click examples 03, 01, 04, 06 in the list on the left, in that order (see table A; the list runs 01 to 07 from the top). Then use the
   **Inputs** panel above the decision for cases B1 (picture hangers) and B4 (Keep).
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

## B. Cases to build with the inputs (Search term tab, *Inputs* panel)

Every input is a fixed choice, so each case below takes a few clicks: pick the **product**, pick
the **search term** from its list (real ESCI searches, grouped by label), step the **bid** with
− and + ($0.10 a click, $0.20 to $4.00), choose **Auto** or **Exact**, and pick one of the five
**last eight weeks** patterns. **Add a week** pushes a new week of 5 clicks onto the history and
drops the oldest. The decision updates after every change; there is no button to press.

| # | Product | Search term · match · bid | Last eight weeks | p (80% range) | Break-even | v1 | v2_safe | What it shows |
|---|---|---|---|---|---|---|---|---|
| B1 | Picture Hangers (contribution $0.71) | picture hangers without nails heavy duty · auto · $0.60 | 200 clicks, 32 sales | 16.3% (13.3–19.4%) | 69.0% | Lower $0.60 → $0.42 | **Stop** | Converts well but earns 71¢ a sale, so no bid can pay for it. Margin matters, not just conversion. |
| B2 | Picture Hangers | same, bid **$0.20** (the minimum) | 200 clicks, 32 sales | 13.0% (10.0–16.1%) | 22.5% | Keep | **Stop** | Even at the lowest bid it loses. v1 can't go lower and keeps paying; v2_safe stops. |
| B3 | Arboleaf Digital Scale (contribution $32.52) | bmi scales digital weight and body fat · exact · $0.90 | 200 clicks, 32 sales | 18.3% (15.2–21.6%) | 2.3% | Raise $0.90 → $1.08 | **Raise $0.90 → $1.08** | A high-margin winner, raised by the +20% weekly cap. Switch the match to **Auto** and both say **Promote** (exact keyword at $1.08). |
| B4 | Mkeke iPhone 11 case | iphone 11 case · exact · $1.20 | 200 clicks, 32 sales | 16.6% (13.6–19.7%) | 11.0% | Keep | **Keep** | Profitable, and the rules find the bid already within the target range, so nothing changes. |
| B5 | Mkeke iPhone 11 case | shelves for wall (labelled irrelevant) · auto · $1.20 | 200 clicks, 32 sales | 12.5% (9.5–15.7%) | 11.0% | Keep | **Review** | The sales look fine, but relevance 0.43 is far below the 0.72 bar. v2_safe does not stop a term that sells; it flags it for a person. |
| B6 | Mkeke iPhone 11 case | bathroom scale (labelled irrelevant) · auto · $1.20 | 32 clicks, no sale | 1.1% (0.1–2.7%) | 11.0% | Lower $1.20 → $0.84 | **Stop** | Unrelated (relevance 0.40) and clearly losing, so v2_safe stops it instead of only lowering the bid. |
| B7 | Jenga Classic Game | big jenga · auto · $1.20 | 1 click, no sale, then **Add a week: 5 clicks, no sale** twice (11 clicks) | 1.9% (0.9–4.0%) | 13.4% | Wait | **Lower $1.20 → $0.84** | Only 11 clicks, but even the top of the range is far below break-even. Add one more week (16 clicks) and v1 lowers too: it waits for 15 clicks, whatever the numbers say. |

**Relevance only (no history needed):** open *How it decided* and look at step 1 while you switch
terms. The same words score differently per product: `iphone 11 case` is 0.87 on the Mkeke
iPhone 11 case and 0.35 on Pure Protein Bars, where the dataset labels it irrelevant. Each score
shows the TF-IDF, BM25 and MiniLM views.

**Note on "1 click, no sale".** A term needs at least one click to be scored, so the console has
no all-zero history; the smallest pattern is a single click.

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
