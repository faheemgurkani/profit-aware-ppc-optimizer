# Relevance annotation guidelines (T-B6)

**Goal.** Decide, for each (search term, product) pair: *if a shopper typed this search term, saw this product ad and clicked it, could the product reasonably satisfy what they were looking for?*

## Labels

| Label | Meaning | Examples (product = "Anker wireless earbuds, Bluetooth 5.3, black") |
|---|---|---|
| **E: Exact** | The product matches the query in every specified aspect | "wireless earbuds", "anker bluetooth earbuds" |
| **S: Substitute** | Does not match some aspect, but could serve as a functional substitute | "sony wireless earbuds" (other brand), "wireless earbuds white" (other colour) |
| **C: Complement** | Not what was asked for, but could be used together with it | "earbud case", "usb c charger" |
| **I: Irrelevant** | Unrelated, or fails a central aspect | "wired headphones 3.5mm"?, "kids bicycle" |

These match the ESCI definitions (Reddy et al., 2022), so our in-domain labels can be compared with the benchmark. For the binary task: **E, S → relevant (1); C, I → not relevant (0)**.

## Decision procedure

1. Identify the query's **core product type** (earbuds, case, charger …). If the product is a different type → C (if used together) or I.
2. Check **hard constraints** in the query: brand, compatibility (e.g. "for iphone 15"), size/quantity, gender/age, key spec. A violated hard constraint that makes the product unusable for the need → I. One that is merely a preference → S.
3. Otherwise → E.
4. **Unsure?** Choose the more conservative label (S over E, C over I) and tick `unsure=1`. Do not search the web for the product. Judge only from the title and bullets shown.

## Edge cases (agreed in the pilot; extend this list)

- Misspellings and plurals do not change the label.
- Queries in another language: label by meaning if understood, otherwise `unsure=1`.
- Too generic ("gift for him"): S if the product is a plausible answer, otherwise I.
- Brand-only queries ("anker"): E if the brand matches, otherwise I.
- "wired" query vs wireless product: **I**, because the core attribute contradicts it. In the table above this example has a "?" deliberately; resolve it in the pilot discussion.

## Process

1. Pilot: 30 pairs, all three annotators, then a 20-minute discussion to update this file.
2. Main round: 300 pairs in `data/labels/annotation_round1.csv`. Each annotator fills **only their own column** (`label_ahad`, `label_wahab`, `label_faheem`, plus `unsure_*`). Do not look at the others' columns.
3. Compute Fleiss' κ and pairwise Cohen's κ (`relevance/evaluate.py`). Target ≥ 0.6.
4. Adjudicate disagreements → `final_label`, using the majority, or a discussion if all three differ. Save to `data/labels/search_term_relevance_labels.csv`.

## File format

`pair_id, search_term, product_id, product_title, label_ahad, label_wahab, label_faheem, unsure_ahad, unsure_wahab, unsure_faheem, final_label, notes`

## Status (3 Dec 2026)

`data/labels/annotation_round1.csv` contains 300 pairs. Column `label_assistant` holds a **disclosed automated annotation**: an AI assistant applied this rubric using only the search term and the product title, and **did not** see the ESCI labels. The three human columns are still empty and can be filled at any time. Afterwards, `make annotation` reports Fleiss' and Cohen's κ.

Agreement of the automated pass with Amazon's human ESCI labels (255 pairs that have one) is in `reports/tables/annotation_agreement.md`: binary (E+S vs C+I) κ ≈ 0.69, 4-class κ ≈ 0.56. The automated labels must not be presented as human judgements.
