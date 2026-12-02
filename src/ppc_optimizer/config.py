"""YAML config loading. Configs live in configs/ and are the single source of parameters."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ppc_optimizer.paths import CONFIGS


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML config; relative names resolve against configs/."""
    p = Path(path)
    if not p.exists():
        p = CONFIGS / p
    with p.open() as fh:
        return yaml.safe_load(fh)
