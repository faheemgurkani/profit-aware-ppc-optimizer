# Relevance scorers on the 300 in-domain pairs (assistant labels as reference)

_Generated from commit `2e67232`._ n = 300; thresholds from ESCI-val.

| scorer | threshold | precision_rel | recall_rel | f1_rel | precision_irr | recall_irr | f1_irr | macro_f1 | pr_auc | roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|
| R1_tfidf | 0.7351 | 0.9184 | 0.8145 | 0.8633 | 0.6058 | 0.7975 | 0.6885 | 0.7759 | 0.9095 | 0.8205 |
| R2_bm25 | 0.7238 | 0.9348 | 0.7783 | 0.8494 | 0.5776 | 0.8481 | 0.6872 | 0.7683 | 0.8984 | 0.8126 |
| R3_minilm | 0.7217 | 0.9198 | 0.7783 | 0.8431 | 0.5664 | 0.8101 | 0.6667 | 0.7549 | 0.9251 | 0.8693 |
