# Model selection (paired bootstrap on per-click log loss)

_Generated from commit `b542112`._ delta > 0 means the candidate is better.

| current | candidate | delta_logloss | ci_low | ci_high | delta_sparse_1_4 | accepted |
|---|---|---|---|---|---|---|
| M0_global | M1_rolling | -0.2668 | -0.3194 | -0.2256 | -0.5292 | False |
| M0_global | M2_eb | 0.0291 | 0.0200 | 0.0387 | 0.0116 | True |
| M2_eb | M3_logistic | 0.0040 | 0.0015 | 0.0066 | 0.0083 | True |
| M3_logistic | M4_lightgbm | 0.0009 | -0.0014 | 0.0031 | 0.0010 | False |
