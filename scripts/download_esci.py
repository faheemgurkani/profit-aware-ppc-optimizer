"""Download the Amazon ESCI Shopping Queries Dataset into data/external/esci (T-A1).

Source: https://github.com/amazon-science/esci-data (Apache-2.0).
Files: shopping_queries_dataset_{examples,products}.parquet, shopping_queries_dataset_sources.csv
"""

from __future__ import annotations

import sys
import urllib.request

from ppc_optimizer.paths import ESCI

BASE = "https://github.com/amazon-science/esci-data/raw/main/shopping_queries_dataset/"
FILES = [
    "shopping_queries_dataset_examples.parquet",
    "shopping_queries_dataset_products.parquet",
    "shopping_queries_dataset_sources.csv",
]


def main() -> int:
    ESCI.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = ESCI / name
        if dest.exists():
            print(f"exists: {dest}")
            continue
        print(f"downloading {name} …")
        urllib.request.urlretrieve(BASE + name, dest)  # noqa: S310 (fixed, trusted URL)
    print("done; verify file sizes and record the commit hash in docs/01-research/datasets.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
