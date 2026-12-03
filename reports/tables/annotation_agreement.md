# In-domain annotation: automated (assistant) pass vs Amazon ESCI labels

_Generated from commit `2e67232`._ Assistant labels are a disclosed automated annotation, not human labels. Binary: E+S = relevant.

| comparison | n | accuracy_4class | kappa_4class | accuracy_binary | kappa_binary |
|---|---|---|---|---|---|
| assistant vs ESCI human label | 255 | 0.7333 | 0.5561 | 0.9255 | 0.6891 |
| assistant vs sampled negative (assumed I) | 45 | 0.9556 |  | 0.9778 |  |
