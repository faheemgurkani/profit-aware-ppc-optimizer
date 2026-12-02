"""Download the Amazon ESCI Shopping Queries Dataset into data/external/esci (T-A1).

Source: https://github.com/amazon-science/esci-data (Apache-2.0). The parquet files are
stored with Git LFS, so they are fetched from the media.githubusercontent.com endpoint.

    uv run python scripts/download_esci.py
"""

from __future__ import annotations

import shutil
import sys
import urllib.request

from ppc_optimizer.paths import ESCI

BASE = "https://media.githubusercontent.com/media/amazon-science/esci-data/main/shopping_queries_dataset/"
FILES = {
    "shopping_queries_dataset_examples.parquet": 51_286_808,
    "shopping_queries_dataset_products.parquet": 1_108_857_465,
}


def main() -> int:
    ESCI.mkdir(parents=True, exist_ok=True)
    for name, size in FILES.items():
        dest = ESCI / name
        if dest.exists() and dest.stat().st_size == size:
            print(f"ok (cached): {dest.name}")
            continue
        print(f"downloading {name} ({size / 1e6:.0f} MB) …", flush=True)
        tmp = dest.with_suffix(".part")
        with urllib.request.urlopen(BASE + name) as r, tmp.open("wb") as fh:  # noqa: S310
            shutil.copyfileobj(r, fh, length=1 << 20)
        if tmp.stat().st_size != size:
            print(f"size mismatch for {name}: {tmp.stat().st_size} != {size}", file=sys.stderr)
            return 1
        tmp.rename(dest)
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
