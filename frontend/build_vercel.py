"""Assemble the hosted console for Vercel: `uv run python frontend/build_vercel.py` → dist/ppc-console/

The bundle holds only what the console needs at runtime: the ppc_optimizer package, configs, the
simulated account (as pickles, so pyarrow is not needed), the trained models, MiniLM as numpy
weights (so torch is not needed), the committed result tables and the static front end.
Deploy it with `cd dist/ppc-console && npx vercel deploy --prod`. Run `make all` first so
data/ and models/ exist.
"""

from __future__ import annotations

import json
import pickle
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "dist" / "ppc-console"
sys.path[:0] = [str(ROOT / "src"), str(HERE)]

# pinned to the versions the models were trained and pickled with (uv.lock)
REQUIREMENTS = """numpy==2.5.5
pandas==3.1.2
scipy==1.18.1
scikit-learn==1.9.1
pandera==0.36.0
pydantic==2.14.4
typer==0.29.3
PyYAML==6.0.4
tokenizers==0.23.3
"""
# Fluid compute (the default): one vCPU and up to 300 s per request. Without it, Hobby instances
# get less CPU and a 60 s cap, and one simulated store took 33-48 s there: too close to the cap.
VERCEL_JSON = '{\n  "fluid": true,\n  "functions": { "app.py": { "maxDuration": 300 } }\n}\n'
FRAMES = ["data/synthetic/products.parquet", "data/synthetic/terms.parquet",
          "data/synthetic/units.parquet", "data/synthetic/search_term_report.parquet",
          "data/processed/relevance.parquet"]  # fmt: skip
FILES = ["models/forecaster.pkl", "models/relevance_calibrators.pkl",
         "reports/tables/forecast_summary.json", "frontend/core.py", "frontend/api.py",
         "frontend/minilm.py", "frontend/lexical.py"]  # fmt: skip


def _python_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Store text columns without pyarrow, so the pickles load where pyarrow is not installed."""
    df = df.copy()
    for c in df.columns:
        textual = isinstance(df[c].dtype, pd.StringDtype) or df[c].dtype == object
        if textual and df[c].map(lambda v: isinstance(v, str) or v is None or v != v).all():
            df[c] = df[c].astype(pd.StringDtype("python", na_value=np.nan))
    df.columns = pd.Index(list(df.columns), dtype=pd.StringDtype("python", na_value=np.nan))
    if b"pyarrow" in pickle.dumps(df):
        raise RuntimeError("a column still needs pyarrow to unpickle")
    return df


def main() -> None:
    link = OUT / ".vercel"  # keep the project link from `vercel deploy` across rebuilds
    kept = link.exists() and shutil.copytree(link, OUT.parent / ".vercel-link", dirs_exist_ok=True)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "frontend").mkdir(parents=True)
    if kept:
        shutil.move(OUT.parent / ".vercel-link", link)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "src" / "ppc_optimizer", OUT / "src" / "ppc_optimizer", ignore=ignore)
    shutil.copytree(ROOT / "configs", OUT / "configs", ignore=ignore)
    shutil.copytree(HERE / "static", OUT / "frontend" / "static")
    for f in FILES:
        (OUT / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, OUT / f)
    for f in (ROOT / "reports" / "tables").glob("*.csv"):
        shutil.copy2(f, OUT / "reports" / "tables" / f.name)
    for f in FRAMES:
        dst = (OUT / f).with_suffix(".pkl")
        dst.parent.mkdir(parents=True, exist_ok=True)
        _python_strings(pd.read_parquet(ROOT / f)).to_pickle(dst)
    minilm = ROOT / "models" / "minilm_numpy"
    if not (minilm / "weights.npz").exists():
        from minilm import export

        export(minilm)
    shutil.copytree(minilm, OUT / "models" / "minilm_numpy")
    # count the TF-IDF/BM25 corpus once here, so the hosted relevance call does not (about 9 s)
    from core import Core

    with open(OUT / "models" / "lexical.pkl", "wb") as fh:
        pickle.dump(Core()._lexical(), fh)
    print("precomputing the preset simulated stores (about 2 minutes)…", flush=True)
    # precompute the preset tests with this exact code: the full test (stores 3000-3019) and the
    # high-noise stress test (6000-6004). Simulations are deterministic per seed: a live run on the
    # host gives the same rows to within cents (floating-point differences between machines). The
    # hosted vCPU needs about 18 s a store, too slow for a 20-store demo, so these are served from
    # the cache. Quick check and any other seed or scenario still run live.
    from core import SIM_POLICIES

    core = Core()
    jobs = [("base", s) for s in range(3000, 3020)] + [("high_noise", s) for s in range(6000, 6005)]
    cache = {f"{sc}|{s}": core.run_seed(s, sc, SIM_POLICIES) for sc, s in jobs}
    (OUT / "reports" / "tables" / "sim_cache.json").write_text(json.dumps(cache))
    shutil.copy2(HERE / "vercel_app.py", OUT / "app.py")
    (OUT / "requirements.txt").write_text(REQUIREMENTS)
    (OUT / ".python-version").write_text("3.12\n")
    (OUT / "vercel.json").write_text(VERCEL_JSON)
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1e6
    print(f"bundle: {OUT} ({size:.0f} MB of files, plus the packages in requirements.txt)")


if __name__ == "__main__":
    main()
