# Search-term relevance design (T-B1 … T-B7)

SE-807 §5.3: compare TF-IDF/text similarity with sentence embeddings for scoring how well a customer query matches a product, and check quality on a small, consistently annotated set. The module supports harvesting and *cautious* negative-keyword suggestions, and it **never excludes a term on similarity alone**.

## 1. Task definition

Input: (search term *q*, product text *x_j*), where *x_j* = title + " . " + bullet points (truncated to 256 tokens) + " . " + brand. Output: a score s(q, j) ∈ [0, 1] and a binary decision `relevant = s ≥ τ`.

## 2. Data

| Set | Source | Size | Labels | Use |
|---|---|---|---|---|
| ESCI-train/val/test | ESCI small, US locale, fixed-seed sample of 5,000 queries (about 50–80k pairs) | 70/15/15 split **grouped by query_id** | E,S → 1; C,I → 0 | Main benchmark |
| ESCI-4class | Same | Same | E/S/C/I | Appendix: score distributions by class |
| **In-domain** | 300 (term, product) pairs sampled from the simulator, stratified by ESCI label and click volume | 300 | 3 annotators, majority vote | Shows the module works on *our* catalogue; measures agreement |

Supervised scorers are not trained in the core scope. Every scorer is zero-shot, and only the threshold τ is tuned on ESCI-val. Fine-tuning a bi-encoder on ESCI-train is an optional stretch (T-B4b).

## 3. Scorers

| ID | Scorer | Notes |
|---|---|---|
| R1 | **TF-IDF cosine** | Word 1–2-grams, sublinear TF. Fitted on the product corpus plus training queries |
| R2 | **BM25** | Sparse-matrix BM25 (k1 = 1.5, b = 0.75) with corpus-wide IDF; Platt-calibrated (see §4) |
| R3 | **Bi-encoder** `sentence-transformers/all-MiniLM-L6-v2` | Normalised embeddings and cosine similarity. Product embeddings are cached in `data/processed/` |
| R4 | Cross-encoder `cross-encoder/ms-marco-MiniLM-L-6-v2` (optional) | Upper-bound reference, run on a subsample if it is slow on CPU |
| R5 | Hybrid (optional) | Logistic regression on [R1, R2, R3] fitted on ESCI-val. Checks whether lexical and semantic signals complement each other |

## 4. Evaluation

> **As implemented (T-B5).** Raw scores (cosine, BM25, logits) are mapped to P(relevant) with **Platt
> scaling fitted on ESCI-val**. This gives every scorer, and the engine's `max_relevance`, one shared
> meaning. BM25 is implemented on sparse matrices with corpus-wide IDF (no per-query normalisation),
> because simulator terms usually have one product each. The selected scorer is the one with the best
> *val* macro-F1 among R1–R3. R5 (hybrid) and R4 (cross-encoder, 300-query subsample) are reported for
> reference. The in-domain check uses the simulator terms' **real ESCI labels**. The 300-pair *human*
> annotation sheet is generated at `data/labels/annotation_round1.csv` for the team. Its κ is
> reported once the three annotators have filled it in. **No labels are invented.**


- Threshold τ per scorer = arg max macro-F1 on ESCI-val. Scorers are then compared on ESCI-test at that τ.
- Metrics: precision, recall and F1 for the *irrelevant* class, which matters most for negation; macro-F1; PR-AUC; ROC-AUC.
- Uncertainty: 1,000 bootstrap resamples **over queries** for 95 % CIs. McNemar's test for the paired R1-vs-R3 decisions.
- Cost: encoding throughput (pairs/s) on a laptop CPU, recorded in the results table.
- Error analysis: 30 misclassified examples per scorer are categorised (brand mismatch, accessory/complement, spelling, multilingual, unit/size mismatch).

## 5. In-domain annotation (T-B6)

Follow `docs/03-experiments/annotation-guidelines.md`.
1. A pilot of 30 pairs, labelled by all three annotators, followed by a discussion to refine the guidelines.
2. 300 pairs, labelled **independently**.
3. Fleiss' κ for the three annotators and pairwise Cohen's κ. Target κ ≥ 0.6 ("substantial"). If κ < 0.6, revise the rubric and relabel the disputed items.
4. The majority-vote label is stored in `data/labels/search_term_relevance_labels.csv`, which is committed because it contains no personal data.

## 6. How relevance is used downstream (T-B7)

- `relevance_score` = the selected scorer's output for every (simulator term, product) pair. It becomes (a) a **feature** for forecasting and (b) **evidence** in the decision engine.
- **Negation rule:** NEGATE requires *both* low relevance (s < `negation.max_relevance`) *and* conversion evidence (enough clicks and the upper EV bound < 0). Low relevance with weak evidence yields **REVIEW** ("looks irrelevant, not enough data to prove it").
- **Harvest rule:** HARVEST requires orders ≥ 3, relevance ≥ 0.6 and a lower EV bound > 0.
