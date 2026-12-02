"""Canonical project paths (resolved from the repository root)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIGS = ROOT / "configs"
DATA = ROOT / "data"
RAW = DATA / "raw"
ESCI = DATA / "external" / "esci"
SYNTHETIC = DATA / "synthetic"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
LABELS = DATA / "labels"
MODELS = ROOT / "models"
FIGURES = ROOT / "reports" / "figures"
TABLES = ROOT / "reports" / "tables"
