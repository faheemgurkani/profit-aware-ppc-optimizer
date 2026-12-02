# Policy comparison and ablations

_Generated from commit `d81c44e`._ SIMULATED scenario estimates; 20 replications × 4 weeks from week 18; common random numbers.

| policy | true_profit_mean | unsafe_actions_mean | abstention_rate_mean | acos_mean | profit_diff_vs_full | profit_diff_ci95 | wilcoxon_p | wilcoxon_p_holm |
|---|---|---|---|---|---|---|---|---|
| full | 1177.248 | 4.950 | 0.875 | 0.256 |  |  |  |  |
| no_margin | 1140.274 | 5.650 | 0.875 | 0.251 | -36.974 | [-103, 29] | 0.312 | 0.312 |
| no_relevance | 1391.819 | 5.650 | 0.896 | 0.244 | 214.571 | [149, 280] | 0.000 | 0.000 |
| no_uncertainty | 2047.879 | 153.800 | 0.000 | 0.214 | 870.631 | [801, 941] | 0.000 | 0.000 |
| acos_only | 434.364 | 424.100 | 0.000 | 0.293 | -742.884 | [-824, -662] | 0.000 | 0.000 |
| fixed_rule | 565.190 | 289.700 | 0.000 | 0.288 | -612.058 | [-696, -528] | 0.000 | 0.000 |
| no_op | -555.895 | 0.000 | 0.000 | 0.345 | -1733.143 | [-1835, -1632] | 0.000 | 0.000 |
| oracle | 2281.231 | 0.000 | 0.000 | 0.203 | 1103.983 | [1010, 1198] | 0.000 | 0.000 |
| full_asym | 1942.091 | 4.350 | 0.390 | 0.214 | 764.842 | [703, 827] | 0.000 | 0.000 |
