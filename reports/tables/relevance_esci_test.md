# Relevance scorers on ESCI test

_Generated from commit `3064c7c`._ ESCI small/US, 1500 queries, 29,943 val+test pairs; metrics on test; thresholds tuned on val.

| scorer | threshold | precision_rel | recall_rel | f1_rel | precision_irr | recall_irr | f1_irr | macro_f1 | pr_auc | roc_auc | macro_f1_ci | pr_auc_ci | pairs_per_sec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1_tfidf | 0.7351 | 0.8295 | 0.8360 | 0.8328 | 0.3386 | 0.3282 | 0.3333 | 0.5830 | 0.8357 | 0.5977 | [0.564, 0.602] | [0.817, 0.854] | 7930.5844 |
| R2_bm25 | 0.7238 | 0.8296 | 0.8165 | 0.8230 | 0.3242 | 0.3443 | 0.3340 | 0.5785 | 0.8501 | 0.6149 | [0.560, 0.598] | [0.831, 0.867] | 21953.4150 |
| R3_minilm | 0.7217 | 0.8455 | 0.8128 | 0.8288 | 0.3642 | 0.4192 | 0.3898 | 0.6093 | 0.8789 | 0.6761 | [0.589, 0.630] | [0.864, 0.892] | 367.7202 |
| R5_hybrid | 0.7261 | 0.8471 | 0.8081 | 0.8271 | 0.3642 | 0.4299 | 0.3943 | 0.6107 | 0.8805 | 0.6784 | [0.590, 0.630] | [0.866, 0.894] |  |
