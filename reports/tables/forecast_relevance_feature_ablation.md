# EXP-F2: forecasting with vs without the relevance feature (holdout, all buckets)

_Generated from commit `b542112`._ delta > 0 means relevance helps.

| model | log_loss_with_relevance | log_loss_without | mae_vs_truth_with | mae_vs_truth_without | delta_log_loss |
|---|---|---|---|---|---|
| M3_logistic | 0.3193 | 0.3191 | 0.0306 | 0.0310 | -0.0002 |
| M4_lightgbm | 0.3202 | 0.3201 | 0.0307 | 0.0302 | -0.0001 |
