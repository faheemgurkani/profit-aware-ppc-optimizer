"""Write metric tables (Markdown + CSV) and figures to reports/ (T-X3 support)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from ppc_optimizer.paths import FIGURES, ROOT, TABLES


def git_hash() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def to_markdown(df: pd.DataFrame, floatfmt: str = "{:.4f}") -> str:
    def fmt(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else floatfmt.format(v)
        return str(v)

    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def write_table(
    df: pd.DataFrame,
    name: str,
    title: str | None = None,
    note: str | None = None,
    floatfmt: str = "{:.4f}",
) -> Path:
    """Write ``reports/tables/<name>.md`` (with provenance header) and ``<name>.csv``."""
    TABLES.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLES / f"{name}.csv", index=False)
    head = f"# {title or name}\n\n"
    head += f"_Generated from commit `{git_hash()}`._"
    if note:
        head += f" {note}"
    path = TABLES / f"{name}.md"
    path.write_text(head + "\n\n" + to_markdown(df, floatfmt) + "\n")
    return path


def write_json(obj: dict, name: str) -> Path:
    TABLES.mkdir(parents=True, exist_ok=True)
    p = TABLES / f"{name}.json"
    p.write_text(json.dumps(obj, indent=2, default=float))
    return p


def figure_path(name: str) -> Path:
    FIGURES.mkdir(parents=True, exist_ok=True)
    return FIGURES / f"{name}.png"
